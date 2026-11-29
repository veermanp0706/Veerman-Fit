"""Apple Gezondheid: dagelijkse sync via een iOS-opdracht en eenmalige import van de export (zip)."""
import datetime as dt
import os
import re
import threading
import time
import zipfile
import xml.etree.ElementTree as ET

HK_TYPES = {
    "HKQuantityTypeIdentifierBodyMass": "weight",
    "HKQuantityTypeIdentifierBodyFatPercentage": "bodyfat",
    "HKQuantityTypeIdentifierDietaryEnergyConsumed": "energy",
    "HKQuantityTypeIdentifierDietaryProtein": "protein",
    "HKQuantityTypeIdentifierDietaryCarbohydrates": "carbs",
    "HKQuantityTypeIdentifierDietaryFatTotal": "fat",
}

# namen die de opdracht mag sturen
ALIASES = {
    "weight": "weight", "gewicht": "weight", "bodymass": "weight",
    "bodyfat": "bodyfat", "vet": "bodyfat", "vetpercentage": "bodyfat", "lichaamsvet": "bodyfat",
    "energy": "energy", "energie": "energy", "calorieen": "energy", "kcal": "energy",
    "protein": "protein", "eiwit": "protein", "eiwitten": "protein",
    "carbs": "carbs", "koolhydraten": "carbs",
    "fat": "fat", "vetten": "fat", "vettotaal": "fat",
}

INSERT = "INSERT OR IGNORE INTO measurements(type, ts, day, value, source) VALUES(?, ?, ?, ?, ?)"

_NUM = re.compile(r"-?\d+(?:[.,]\d+)?")


def parse_number(text):
    """'84,2 kg' -> 84.2 ; '21.4%' -> 21.4"""
    if isinstance(text, (int, float)):
        return float(text)
    m = _NUM.search(str(text).replace(" ", " "))
    if not m:
        raise ValueError("geen getal: %r" % text)
    return float(m.group(0).replace(",", "."))


def parse_date(text):
    """ISO 8601 of Apple-exportformaat ('2026-11-29 07:02:13 +0100') -> aware datetime."""
    s = str(text).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?)\s*([+-]\d{2}):?(\d{2})$", s)
    if m:
        s = "{}T{}{}:{}".format(*m.groups())
    s = s.replace("Z", "+00:00")
    d = dt.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.astimezone()  # lokale tijd van de add-on
    return d


def normalize(kind, value, unit=""):
    unit = (unit or "").lower()
    if kind == "weight" and unit in ("lb", "lbs"):
        value *= 0.45359237
    elif kind == "bodyfat" and value <= 1:
        value *= 100            # Apple bewaart vet als fractie (0,214)
    elif kind == "energy" and unit == "kj":
        value /= 4.184
    return round(value, 3)


def row(kind, when, value, source):
    utc = when.astimezone(dt.timezone.utc).replace(microsecond=0)
    local_day = when.astimezone().date().isoformat()
    return (kind, utc.isoformat(), local_day, value, source)


# --- sync vanuit de opdracht ---------------------------------------------------

def _as_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return v
    return [x for x in re.split(r"[\r\n]+", str(v)) if x.strip()]


def sync(store, payload):
    """Accepteert:
       {"type": "gewicht", "values": "84,2\\n84,0", "dates": "2026-11-29T07:02:13+01:00\\n..."}
       {"type": "weight", "samples": [{"value": 84.2, "date": "..."}]}
       of een lijst van zulke objecten. Geeft {"ontvangen": n, "nieuw": m} terug."""
    items = payload if isinstance(payload, list) else [payload]
    rows, received = [], 0
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("verwacht een object")
        raw_type = re.sub(r"[^a-z]", "", str(item.get("type", "")).lower())
        kind = ALIASES.get(raw_type)
        if not kind:
            raise ValueError("onbekend type: %r" % item.get("type"))
        unit = item.get("unit", "")
        pairs = []
        if "samples" in item:
            pairs = [(s.get("value"), s.get("date")) for s in item["samples"]]
        else:
            values, dates = _as_list(item.get("values")), _as_list(item.get("dates"))
            if len(values) != len(dates):
                raise ValueError("values en dates zijn niet even lang (%d en %d)" % (len(values), len(dates)))
            pairs = list(zip(values, dates))
        for value, date in pairs:
            received += 1
            rows.append(row(kind, parse_date(date), normalize(kind, parse_number(value), unit), "sync"))
    new = store.executemany(INSERT, rows) if rows else 0
    store.set("last_sync", {"at": dt.datetime.now().replace(microsecond=0).isoformat(),
                            "received": received, "new": new})
    return {"ontvangen": received, "nieuw": new}


# --- import van de volledige export ---------------------------------------------

class _Counter:
    """Telt gelezen bytes, voor de voortgangsbalk."""
    def __init__(self, f, status):
        self.f, self.status, self.n = f, status, 0

    def read(self, size=-1):
        data = self.f.read(size)
        self.n += len(data)
        self.status["read"] = self.n
        return data


class Importer:
    def __init__(self, store, data_dir):
        self.store = store
        self.path = os.path.join(data_dir, "import.zip")
        self.status = {"state": "idle"}
        self.lock = threading.Lock()

    def busy(self):
        return self.status.get("state") in ("uploading", "parsing")

    def receive(self, rfile, length):
        """Schrijft de upload in stukken naar schijf en start daarna het inlezen."""
        with self.lock:
            if self.busy():
                raise RuntimeError("er loopt al een import")
            self.status = {"state": "uploading", "size": length, "received": 0}
        try:
            left = length
            with open(self.path, "wb") as out:
                while left > 0:
                    chunk = rfile.read(min(1 << 20, left))
                    if not chunk:
                        raise IOError("upload afgebroken")
                    out.write(chunk)
                    left -= len(chunk)
                    self.status["received"] = length - left
        except Exception as e:
            self.status = {"state": "error", "error": str(e)}
            raise
        threading.Thread(target=self._parse, daemon=True).start()

    def _parse(self):
        st = {"state": "parsing", "read": 0, "total": 1, "counts": {}, "new": 0}
        self.status = st
        try:
            with zipfile.ZipFile(self.path) as z:
                name = self._find_xml(z)
                st["total"] = z.getinfo(name).file_size or 1
                with z.open(name) as f:
                    self._iter(_Counter(f, st), st)
            result = {"at": dt.datetime.now().replace(microsecond=0).isoformat(),
                      "counts": st["counts"], "new": st["new"], "first_day": self._first_day()}
            self.store.set("last_import", result)
            self.status = {"state": "done", **result}
        except Exception as e:  # noqa: BLE001 - fout tonen in de app
            self.status = {"state": "error", "error": str(e)}
        finally:
            try:
                os.remove(self.path)
            except OSError:
                pass

    @staticmethod
    def _find_xml(z):
        # Engels: export.xml, Nederlands: Exporteren.xml. De cda-bestanden slaan we over.
        cands = [i for i in z.infolist()
                 if i.filename.lower().endswith(".xml") and "cda" not in i.filename.lower()
                 and "/workout-routes/" not in i.filename.lower()]
        if not cands:
            raise ValueError("geen export.xml gevonden in de zip")
        return max(cands, key=lambda i: i.file_size).filename

    def _iter(self, f, st):
        batch, root = [], None
        for event, el in ET.iterparse(f, events=("start", "end")):
            if root is None and event == "start":
                root = el
                continue
            if event != "end" or el.tag != "Record":
                continue
            kind = HK_TYPES.get(el.get("type"))
            if kind:
                try:
                    when = parse_date(el.get("startDate"))
                    value = normalize(kind, float(el.get("value")), el.get("unit"))
                    batch.append(row(kind, when, value, "import"))
                    st["counts"][kind] = st["counts"].get(kind, 0) + 1
                except (TypeError, ValueError):
                    pass
            el.clear()
            root.clear()
            if len(batch) >= 2000:
                st["new"] += self.store.executemany(INSERT, batch)
                batch = []
                time.sleep(0)  # andere verzoeken voorrang geven
        if batch:
            st["new"] += self.store.executemany(INSERT, batch)

    def _first_day(self):
        r = self.store.one("SELECT MIN(day) AS d FROM measurements")
        return r["d"] if r else None
