"""SQLite-opslag in /data. Eén verbinding, beschermd met een lock."""
import json
import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    day        TEXT NOT NULL,          -- lokale datum JJJJ-MM-DD
    level      INTEGER NOT NULL,
    started    TEXT NOT NULL,          -- ISO, lokale tijd
    finished   TEXT,                   -- NULL = niet afgerond
    duration_s INTEGER
);
CREATE INDEX IF NOT EXISTS sessions_day ON sessions(day);
CREATE TABLE IF NOT EXISTS sets (
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    exercise   TEXT NOT NULL,
    set_no     INTEGER NOT NULL,
    value      INTEGER NOT NULL,       -- herhalingen of seconden
    PRIMARY KEY (session_id, exercise, set_no)
);
CREATE TABLE IF NOT EXISTS measurements (
    type   TEXT NOT NULL,              -- weight, bodyfat, energy, protein, carbs, fat
    ts     TEXT NOT NULL,              -- UTC ISO, op de seconde
    day    TEXT NOT NULL,              -- lokale datum
    value  REAL NOT NULL,
    source TEXT NOT NULL,              -- import of sync
    PRIMARY KEY (type, ts, value)
);
CREATE INDEX IF NOT EXISTS measurements_day ON measurements(type, day);
CREATE TABLE IF NOT EXISTS meals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    ingredients TEXT NOT NULL DEFAULT '',  -- een ingredient per regel
    kcal        INTEGER,                   -- jouw portie
    protein     INTEGER,                   -- gram eiwit, jouw portie
    tip         TEXT NOT NULL DEFAULT '',  -- slimmer alternatief voor jouw bord
    created     TEXT NOT NULL,
    updated     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS food_items (      -- één gelogd product uit een voedingsapp (Lifesum), via Gezondheid
    app      TEXT NOT NULL,
    uuid     TEXT NOT NULL,                     -- HKExternalUUID: uniek per gelogd product
    day      TEXT NOT NULL,                     -- lokale datum
    ts       TEXT NOT NULL,
    meal     TEXT NOT NULL,                     -- ontbijt, lunch, diner, snack
    name     TEXT NOT NULL DEFAULT '',
    amount   TEXT NOT NULL DEFAULT '',
    energy REAL, protein REAL, carbs REAL, fat REAL, fiber REAL, sugar REAL, satfat REAL,
    sodium REAL, potassium REAL, cholesterol REAL,
    imp      TEXT,                              -- id van de import die het product het laatst zag
    PRIMARY KEY (app, uuid)
);
CREATE INDEX IF NOT EXISTS food_items_day ON food_items(day);
CREATE TABLE IF NOT EXISTS daily (           -- één waarde per dag uit de sensoren: stappen, afstand, verdiepingen, slaap, rusthartslag
    type  TEXT NOT NULL,
    day   TEXT NOT NULL,                       -- lokale datum
    value REAL NOT NULL,
    at    TEXT,                                -- laatste update (ISO)
    PRIMARY KEY (type, day)
);
CREATE TABLE IF NOT EXISTS menu (
    day     TEXT PRIMARY KEY,              -- lokale datum JJJJ-MM-DD
    meal_id INTEGER NOT NULL
);
"""


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript(SCHEMA)
            cols = [r[1] for r in self.db.execute("PRAGMA table_info(sessions)").fetchall()]
            if "plan" not in cols:  # sinds 0.3.0: de samengestelde oefeningen per training
                self.db.execute("ALTER TABLE sessions ADD COLUMN plan TEXT")
            mcols = [r[1] for r in self.db.execute("PRAGMA table_info(measurements)").fetchall()]
            if "status" not in mcols:  # sinds 0.3.0: 'ok', 'afwijkend' of 'verborgen'
                self.db.execute("ALTER TABLE measurements ADD COLUMN status TEXT NOT NULL DEFAULT 'ok'")
                self.db.execute("ALTER TABLE measurements ADD COLUMN added TEXT")
            if "app" not in mcols:
                self.db.execute("ALTER TABLE measurements ADD COLUMN app TEXT NOT NULL DEFAULT ''")
            self.db.commit()

    def query(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def one(self, sql, args=()):
        rows = self.query(sql, args)
        return rows[0] if rows else None

    def execute(self, sql, args=()):
        with self.lock:
            cur = self.db.execute(sql, args)
            self.db.commit()
            return cur.lastrowid

    def executemany(self, sql, rows):
        """Geeft het aantal echt ingevoegde/gewijzigde rijen terug."""
        with self.lock:
            before = self.db.total_changes
            self.db.executemany(sql, rows)
            self.db.commit()
            return self.db.total_changes - before

    def get(self, key, default=None):
        row = self.one("SELECT value FROM settings WHERE key = ?", (key,))
        if row is None:
            return default
        try:
            return json.loads(row["value"])
        except ValueError:
            return default

    def set(self, key, value):
        self.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )
