BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS characters(id TEXT PRIMARY KEY,profile TEXT NOT NULL,created TEXT NOT NULL,updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS progress(character TEXT REFERENCES characters(id),entity TEXT,state TEXT NOT NULL,rev INTEGER NOT NULL CHECK(rev>0),updated TEXT NOT NULL,PRIMARY KEY(character,entity));
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,character TEXT REFERENCES characters(id),entity TEXT,before_state TEXT,after_state TEXT,rev INTEGER,updated TEXT,source TEXT);
CREATE INDEX IF NOT EXISTS events ON history(character,id DESC);
PRAGMA user_version=1;
COMMIT;
