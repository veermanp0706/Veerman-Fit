"""Apple Gezondheid-sensoren uit de Home Assistant Companion-app.

Gewicht en vetpercentage zijn losse metingen (tabel measurements). Stappen, afstand, verdiepingen,
slaap en rusthartslag zijn één waarde per dag (tabel daily).

De Companion-app zet elke nieuwe meting als sensortoestand in Home Assistant. Fit leest die
sensoren elke paar minuten uit en bewaart elke nieuwe meting. Bij het kiezen van een sensor (en bij
het opstarten) wordt ook de historie uit Home Assistant opgehaald, zodat er niets gemist wordt
als de add-on even uit stond."""
import datetime as dt
import threading
import time

import health
import notify

POINT_KINDS = ("weight", "bodyfat")
DAILY_KINDS = ("steps", "distance", "floors", "sleep", "rhr")
KINDS = POINT_KINDS + DAILY_KINDS
CUMULATIVE = ("steps", "distance", "floors")   # tellen op tijdens de dag: hoogste waarde van de dag telt
UPSERT_MAX = ("INSERT INTO daily(type, day, value, at) VALUES(?, ?, ?, ?) ON CONFLICT(type, day) DO UPDATE SET "
              "value = MAX(daily.value, excluded.value), at = excluded.at WHERE excluded.value > daily.value")
UPSERT_LAST = ("INSERT INTO daily(type, day, value, at) VALUES(?, ?, ?, ?) ON CONFLICT(type, day) DO UPDATE SET "
               "value = excluded.value, at = excluded.at WHERE excluded.at > daily.at AND excluded.value != daily.value")
OUTLIER = 0.25
INSERT_STATUS = ("INSERT OR IGNORE INTO measurements(type, ts, day, value, source, status, added) "
                 "VALUES(?, ?, ?, ?, ?, ?, ?)")
POLL_S = 300
BACKFILL_DAYS = 10  # standaard bewaart Home Assistant 10 dagen historie


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


WORDS = {
    "weight": ("body_mass", "weight", "gewicht", "lichaamsgewicht"),
    "bodyfat": ("body_fat", "bodyfat", "lichaamsvet", "vetpercentage"),
    "steps": ("steps", "stappen", "step_count"),
    "distance": ("distance", "afstand", "walking_running"),
    "floors": ("floors", "flights", "verdiepingen", "trappen"),
    "sleep": ("sleep", "slaap"),
    "rhr": ("resting_heart", "resting heart", "rusthartslag"),
}
NOT_WORDS = {
    "weight": ("lean", "vetvrij"),
    "distance": ("cycling", "swimming", "wheelchair", "fiets", "zwem", "snow", "downhill"),
    "sleep": ("deep", "rem", "core", "awake", "diep", "wakker", "in_bed", "inbed", "kern"),
    "steps": ("cadence", "pace", "tempo"),
    "floors": ("descended", "afgedaald"),
}
UNITS = {"weight": ("kg", "kilogram", "kilograms", "lb", "lbs"), "bodyfat": ("%", "percent"),
         "steps": ("steps", "stappen", "count"), "distance": ("km", "m", "mi"), "floors": ("floors", "verdiepingen"),
         "sleep": ("h", "hr", "hours", "uur", "min"), "rhr": ("bpm", "count/min", "slagen/min")}


def _score(kind, eid, name, unit, device_class):
    text = (eid + " " + name).lower()
    score = 0
    if any(w in text for w in WORDS[kind]):
        score += 10
    if any(w in text for w in NOT_WORDS.get(kind, ())):
        score -= 8
    if unit.lower() in UNITS[kind]:
        score += 3
    if kind == "weight" and device_class == "weight":
        score += 3
    if "iphone" in text or "health" in text or "gezondheid" in text:
        score += 1
    return score


def candidates():
    """Alle sensoren met een getal als waarde, per soort gesorteerd: de waarschijnlijkste bovenaan.
    Zo kun je altijd zelf de juiste kiezen, ook als de naam anders is dan verwacht."""
    out = {k: [] for k in KINDS}
    try:
        all_states = notify.states()
    except Exception as e:  # noqa: BLE001 - geen HA = geen sensoren
        print("sensoren zoeken:", e)
        return out
    for s in all_states:
        eid = s.get("entity_id", "")
        if not eid.startswith("sensor."):
            continue
        a = s.get("attributes", {}) or {}
        unit = a.get("unit_of_measurement") or ""
        name = a.get("friendly_name") or eid
        if _num(s.get("state")) is None and s.get("state") not in ("unknown", "unavailable"):
            continue
        for kind in KINDS:
            out[kind].append({"entity_id": eid, "name": name, "unit": unit, "state": s.get("state"),
                              "score": _score(kind, eid, name, unit, a.get("device_class"))})
    for kind in KINDS:
        out[kind].sort(key=lambda i: (-i["score"], i["name"].lower()))
    return out


def guess(cands):
    return {k: (cands[k][0]["entity_id"] if cands[k] and cands[k][0]["score"] >= 10 else "") for k in KINDS}


class SensorSync(threading.Thread):
    def __init__(self, store):
        super().__init__(daemon=True)
        self.store = store
        self.lock = threading.Lock()

    def config(self, cands=None):
        """Gekozen sensoren. Zolang je niets zelf gekozen hebt, vult Fit lege plekken automatisch in."""
        stored = dict(self.store.get("sensors") or {})
        cfg = {k: stored.get(k, "") for k in KINDS}
        manual = self.store.get("sensors_manual")
        # zelf gekozen? dan alleen nog soorten invullen die je nooit gezien hebt (nieuw sinds 0.9.0)
        open_kinds = [k for k in KINDS if not cfg[k] and (not manual or k not in stored)]
        if open_kinds:
            g = guess(cands if cands is not None else candidates())
            changed = False
            for k in open_kinds:
                if g[k]:
                    cfg[k], changed = g[k], True
            if changed:
                self.store.set("sensors", cfg)
        return cfg

    def run(self):
        time.sleep(5)
        first = True
        while True:
            try:
                self.sync(backfill=first)
                first = False
            except Exception as e:  # noqa: BLE001
                print("sensoren:", e)
            time.sleep(POLL_S)

    def _store(self, kind, unit, rows):
        out = []
        for value, changed in rows:
            v = _num(value)
            if v is None or not changed:
                continue
            when = health.parse_date(changed)
            r = health.row(kind, when, health.normalize(kind, v, unit), "sensor")
            # na een herstart van HA krijgt dezelfde meting een nieuwe tijd: zelfde dag + waarde = al bekend
            if self.store.one("SELECT 1 FROM measurements WHERE type = ? AND day = ? AND ABS(value - ?) < 0.001",
                              (kind, r[2], r[3])):
                continue
            out.append(r + (self._status(kind, r[3]), dt.datetime.now().replace(microsecond=0).isoformat()))
        return self.store.executemany(INSERT_STATUS, out) if out else 0

    def _store_daily(self, kind, unit, rows):
        out = []
        for value, changed in rows:
            v = _num(value)
            if v is None or not changed or v < 0 or (v == 0 and kind in ("sleep", "rhr")):
                continue
            when = health.parse_date(changed)
            out.append((kind, when.astimezone().date().isoformat(), health.normalize(kind, v, unit),
                        when.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat()))
        out.sort(key=lambda r: r[3])
        return self.store.executemany(UPSERT_MAX if kind in CUMULATIVE else UPSERT_LAST, out) if out else 0

    def _status(self, kind, value):
        """'afwijkend' als de waarde meer dan 25% afwijkt van het midden van de laatste 30 dagen."""
        since = (dt.date.today() - dt.timedelta(days=30)).isoformat()
        vals = sorted(r["value"] for r in self.store.query(
            "SELECT value FROM measurements WHERE type = ? AND status = 'ok' AND day >= ?", (kind, since)))
        if len(vals) < 2:
            return "ok"
        mid = vals[len(vals) // 2]
        return "afwijkend" if mid and abs(value - mid) / mid > OUTLIER else "ok"

    def sync(self, backfill=False):
        """Leest de gekozen sensoren uit. Met backfill ook de historie van de afgelopen dagen."""
        with self.lock:
            cfg = self.config()
            new, last = 0, {}
            for kind in KINDS:
                eid = cfg.get(kind)
                if not eid:
                    continue
                st = notify.state(eid)
                unit = (st.get("attributes", {}) or {}).get("unit_of_measurement", "")
                rows = [(st.get("state"), st.get("last_changed"))]
                if backfill:
                    start = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=BACKFILL_DAYS)).isoformat()
                    rows += [(h.get("state"), h.get("last_changed")) for h in notify.history(eid, start)]
                new += self._store(kind, unit, rows) if kind in POINT_KINDS else self._store_daily(kind, unit, rows)
                v = _num(st.get("state"))
                if v is not None:
                    last[kind] = {"value": round(health.normalize(kind, v, unit), 1), "at": st.get("last_changed")}
            status = {"at": dt.datetime.now().replace(microsecond=0).isoformat(), "new": new, "last": last}
            self.store.set("sensor_status", status)
            return status
