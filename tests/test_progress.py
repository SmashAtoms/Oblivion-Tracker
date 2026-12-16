from atlas.progress import *
import pytest, concurrent.futures


@pytest.fixture
def users(tmp_path, monkeypatch):
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path))
    init()
    with connection(True) as db:
        return [create(db, Profile(name=n))["id"] for n in ("DEMO A", "DEMO B")]


def test_delete_character_recovers_and_preserves_other_profile(users):
    a, b = users
    for cid in (a, b):
        mutate(
            cid, "demo", Change(revision=0, notes="DEMO log"), dict(type="locations")
        )
    with pytest.raises(HTTPException):
        remove_profile(a, "DEMO B")
    result = remove_profile(a, "DEMO A")
    bundle = Bundle.model_validate_json(
        (root() / "backups" / result["backup"]).read_bytes()
    )
    assert len(bundle.payload.profiles) == 2
    assert all(p.rows[0].state.notes == "DEMO log" for p in bundle.payload.profiles)
    with connection() as db:
        assert profile(db, b)["name"] == "DEMO B"
        assert state(db, b, "demo")[1] == 1
        for table in ("progress", "history"):
            assert db.execute(f"select character from {table}").fetchall()[0][0] == b
            assert db.execute(f"select count(*) from {table}").fetchone()[0] == 1
        with pytest.raises(HTTPException):
            profile(db, a)


def test_independent(users):
    a, b = users
    q = dict(type="quests", stages=[{"key": "a"}, {"key": "b"}])
    save = lambda rev, **kwargs: mutate(a, "demo", Change(revision=rev, **kwargs), q)
    assert not save(0, status="failed")["done"]
    assert save(1, done=True)["stages"] == {}
    assert save(2, done=False)["status"] == "failed"
    assert not save(3, stage="b", checked=True)["done"]
    assert not save(4, undo=True)["stages"]
    with pytest.raises(HTTPException):
        save(2, done=True)
    init()
    with connection() as db:
        assert state(db, b, "demo")[1] == 0
        assert state(db, a, "demo")[1] == 5
    with pytest.raises(RuntimeError), connection(True) as db:
        db.execute("delete from progress")
        raise RuntimeError()
    with connection() as db:
        assert state(db, a, "demo")[1] == 5


def test_inventory_race(users):
    def put(qty):
        try:
            return mutate(
                users[0],
                "i",
                Change(revision=0, quantity=qty),
                dict(type="items", sources=["i"]),
            )
        except HTTPException as e:
            return e.status_code

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        assert list(pool.map(put, [4, 8])).count(409) == 1
    assert mutate(
        users[0], "i", Change(revision=1, quantity=0), dict(type="items", sources=["i"])
    )["done"]
    save = backup()
    p = Bundle.model_validate_json((root() / "backups" / save["name"]).read_bytes())
    assert digest(p.payload.model_dump()) == save["sha256"]
    p.payload.profiles.clear()
    with pytest.raises(HTTPException):
        restore(p)
