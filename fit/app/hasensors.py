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
POLL_S = 300
BACKFILL_DAYS = 10  # standaard bewaart Home Assistant 10 dagen historie


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def candidates():
    """Sensoren die bruikbaar lijken, per soort, met een voorkeur voor de meest waarschijnlijke."""
    out = {k: [] for k in KINDS}
    try:
        all_states = notify.states()
    except Exception:  # noqa: BLE001 - geen HA = geen sensoren
        return out
    for s in all_states:
        eid = s.get("entity_id", "")
        if not eid.startswith("sensor."):
            continue
        a = s.get("attributes", {})
        unit = (a.get("unit_of_measurement") or "").lower()
        name = (a.get("friendly_name") or eid)
        text = (eid + " " + name).lower()
        item = {"entity_id": eid, "name": name, "unit": a.get("unit_of_measurement") or "",
                "state": s.get("state")}
        if unit in ("kg", "lb", "lbs") and (a.get("device_class") == "weight" or any(
                w in text for w in ("weight", "gewicht", "body_mass", "lichaamsgewicht"))):
            out["weight"].append(item)
        elif unit == "%" and any(w in text for w in ("body_fat", "bodyfat", "lichaamsvet", "vetpercentage", "fat")):
            out["bodyfat"].append(item)
    return out


def guess(cands):
    return {k: (cands[k][0]["entity_id"] if cands[k] else "") for k in KINDS}


class SensorSync(threading.Thread):
    def __init__(self, store):
        super().__init__(daemon=True)
        self.store = store
        self.lock = threading.Lock()

    def config(self):
        cfg = self.store.get("sensors")
        if cfg is None:
            cfg = guess(candidates())
            if any(cfg.values()):
                self.store.set("sensors", cfg)
        return cfg or {k: "" for k in KINDS}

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
            out.append(r)
        return self.store.executemany(health.INSERT, out) if out else 0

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
