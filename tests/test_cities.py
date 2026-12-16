"""DEMO references for the local city reader."""

from tools.build_cities import residents, category, label


def test_city_reader_keeps_trades_and_piped_names_with_the_right_resident():
    text = """{{People|title=[[Oblivion:DEMO Inn|Inn]]|[[OB:Person 1|One]] {{Service Icon|Inn}}|[[OB:Person 2|Two]]}}
{{People|title=DEMO elsewhere|[[OB:Person 3|Three]]}}"""
    first, second = list(residents(text))
    assert label(first[0]) == "DEMO Inn"
    assert [label(v) for v in first[1]] == ["Person 1", "Person 2"]
    assert "Service Icon|Inn" in first[1][0]
    assert second == ("DEMO elsewhere", ["[[OB:Person 3|Three]]"])


def test_district_and_service_take_priority_over_default_landmark():
    assert category("DEMO", "Arcane University") == "Guilds & temples"
    assert category("DEMO Inn", "Market District") == "Inns & taverns"
    assert category("DEMO", "Market District") == "Shops & services"
    assert category("DEMO", "") == "Landmarks"
