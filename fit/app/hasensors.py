"""Gewicht en vetpercentage uit de Apple Gezondheid-sensoren van de Home Assistant Companion-app.

De Companion-app zet elke nieuwe meting als sensortoestand in Home Assistant. Fit leest die
sensoren elke paar minuten uit en bewaart elke nieuwe meting. Bij het kiezen van een sensor (en bij
het opstarten) wordt ook de historie uit Home Assistant opgehaald, zodat er niets gemist wordt
als de add-on even uit stond."""
import datetime as dt
import threading
import time

import health
import notify

KINDS = ("weight", "bodyfat")
OUTLIER = 0.25
INSERT_STATUS = ("INSERT OR IGNORE INTO measurements(type, ts, day, value, source, status, added) "
                 "VALUES(?, ?, ?, ?, ?, ?, ?)")
INFERRED = "sensor-gelijk"  # gewicht afgeleid: zelfde als de vorige weging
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
}
NOT_WORDS = {"weight": ("lean", "vetvrij")}
UNITS = {"weight": ("kg", "kilogram", "kilograms", "lb", "lbs"), "bodyfat": ("%", "percent")}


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
        # zelf gekozen? dan alleen nog soorten invullen die je nooit gezien hebt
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
        """Slaat alleen echt nieuwe metingen op: een andere waarde dan de vorige meting.
        (De sensor geeft na een herstart of een nieuwe ronde vaak dezelfde weging opnieuw door, met een nieuwe tijd.)
        Uitzondering: een gelijk vetpercentage telt wel als er rond dat moment een nieuw gewicht is gemeten."""
        out, parsed = [], []
        for value, changed in rows:
            v = _num(value)
            if v is None or not changed:
                continue
            when = health.parse_date(changed)
            parsed.append(health.row(kind, when, health.normalize(kind, v, unit), "sensor"))
        for r in sorted(parsed, key=lambda r: r[1]):
            if self.store.one("SELECT 1 FROM measurements WHERE type = ? AND ts = ?", (kind, r[1])):
                continue
            prev = self.store.one("SELECT value FROM measurements WHERE type = ? AND ts < ? ORDER BY ts DESC, rowid DESC LIMIT 1",
                                  (kind, r[1]))
            prev_v = out[-1][3] if out else (prev["value"] if prev else None)
            if prev_v is not None and abs(prev_v - r[3]) < 0.001 and not (kind == "bodyfat" and self._new_weight_near(r[1])):
                continue
            out.append(r + (self._status(kind, r[3]), dt.datetime.now().replace(microsecond=0).isoformat()))
        if not out:
            return 0
        n = self.store.executemany(INSERT_STATUS, out)
        for r in out:
            if kind == "weight":
                # een echt nieuw gewicht vervangt een afgeleid gewicht rond hetzelfde moment
                self._drop_inferred_near(r[1])
            elif kind == "bodyfat":
                self._infer_weight(r[1], r[2])
        return n

    def _infer_weight(self, ts, day):
        """Weegt de weegschaal hetzelfde als de vorige keer, dan verandert de gewichtssensor in Home Assistant niet en
        komt er geen nieuwe meting binnen. Een nieuw vetpercentage zonder gewicht erbij betekent dus: zelfde gewicht als
        vorige keer. Dat gewicht slaan we op het moment van de vetmeting op."""
        if self._new_weight_near(ts):
            return False
        prev = self.store.one("SELECT value FROM measurements WHERE type = 'weight' AND ts < ? AND status = 'ok' "
                              "ORDER BY ts DESC LIMIT 1", (ts,))
        if not prev:
            return False
        self.store.execute(INSERT_STATUS, ("weight", ts, day, prev["value"], INFERRED, "ok",
                                           dt.datetime.now().replace(microsecond=0).isoformat()))
        return True

    def _drop_inferred_near(self, ts, hours=2):
        t = health.parse_date(ts)
        lo = (t - dt.timedelta(hours=hours)).astimezone(dt.timezone.utc).isoformat()[:19]
        hi = (t + dt.timedelta(hours=hours)).astimezone(dt.timezone.utc).isoformat()[:19]
        self.store.execute("DELETE FROM measurements WHERE type = 'weight' AND source = ? AND substr(ts, 1, 19) BETWEEN ? AND ?",
                           (INFERRED, lo, hi))

    def infer_missing_weights(self):
        """Eenmalig: vult het gewicht aan bij bestaande vetmetingen zonder gewicht (zelfde gewicht als de keer ervoor)."""
        n = 0
        with self.lock:
            for r in self.store.query("SELECT ts, day FROM measurements WHERE type = 'bodyfat' AND status = 'ok' ORDER BY ts"):
                n += self._infer_weight(r["ts"], r["day"])
        return n

    def _new_weight_near(self, ts, hours=2):
        t = health.parse_date(ts)
        lo = (t - dt.timedelta(hours=hours)).astimezone(dt.timezone.utc).isoformat()[:19]
        hi = (t + dt.timedelta(hours=hours)).astimezone(dt.timezone.utc).isoformat()[:19]
        return bool(self.store.one("SELECT 1 FROM measurements WHERE type = 'weight' AND substr(ts, 1, 19) BETWEEN ? AND ?",
                                   (lo, hi)))

    def cleanup_duplicates(self):
        """Eenmalig: haalt sensormetingen weg die dezelfde waarde hebben als de meting ervoor (zelfde regel als hierboven)."""
        removed = 0
        with self.lock:
            for kind in KINDS:
                prev = None
                for r in self.store.query("SELECT rowid AS id, ts, value, source FROM measurements WHERE type = ? "
                                          "ORDER BY ts, rowid", (kind,)):
                    dup = prev is not None and abs(prev - r["value"]) < 0.001
                    if dup and r["source"] == "sensor" and not (kind == "bodyfat" and self._new_weight_near(r["ts"])):
                        self.store.execute("DELETE FROM measurements WHERE rowid = ?", (r["id"],))
                        removed += 1
                        continue
                    prev = r["value"]
        return removed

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
                new += self._store(kind, unit, rows)
                v = _num(st.get("state"))
                if v is not None:
                    last[kind] = {"value": round(health.normalize(kind, v, unit), 1), "at": st.get("last_changed")}
            status = {"at": dt.datetime.now().replace(microsecond=0).isoformat(), "new": new, "last": last}
            self.store.set("sensor_status", status)
            return status
