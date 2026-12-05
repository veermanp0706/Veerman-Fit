"""Apple Gezondheid: hulpfuncties voor metingen en de eenmalige import van de export (zip)."""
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
    "HKQuantityTypeIdentifierDietaryFiber": "fiber",
    "HKQuantityTypeIdentifierDietarySugar": "sugar",
    "HKQuantityTypeIdentifierDietaryFatSaturated": "satfat",
    "HKQuantityTypeIdentifierDietarySodium": "sodium",
    "HKQuantityTypeIdentifierDietaryPotassium": "potassium",
    "HKQuantityTypeIdentifierDietaryCholesterol": "cholesterol",
    "HKQuantityTypeIdentifierDietaryWater": "water",
}
DIETARY_PREFIX = "HKQuantityTypeIdentifierDietary"
FOOD_COLUMNS = ("energy", "protein", "carbs", "fat", "fiber", "sugar", "satfat", "sodium", "potassium", "cholesterol")
MEALS = {"breakfast": "ontbijt", "lunch": "lunch", "dinner": "diner", "snack": "snack", "snacks": "snack"}


def food_upsert(col):
    return (f"INSERT INTO food_items(app, uuid, day, ts, meal, name, amount, imp, {col}) VALUES(?,?,?,?,?,?,?,?,?) "
            f"ON CONFLICT(app, uuid) DO UPDATE SET {col} = excluded.{col}, day = excluded.day, ts = excluded.ts, "
            f"meal = excluded.meal, name = excluded.name, amount = excluded.amount, imp = excluded.imp")

INSERT = "INSERT OR IGNORE INTO measurements(type, ts, day, value, source) VALUES(?, ?, ?, ?, ?)"
# import: onthoudt ook de app die de waarde schreef (sourceName); bestaande rijen houden hun status
INSERT_APP = ("INSERT INTO measurements(type, ts, day, value, source, app) VALUES(?, ?, ?, ?, ?, ?) "
              "ON CONFLICT(type, ts, value) DO UPDATE SET app = excluded.app WHERE measurements.app = ''")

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
    elif kind in ("sodium", "potassium", "cholesterol") and unit == "g":
        value *= 1000           # bewaren in mg
    elif kind == "water" and unit == "l":
        value *= 1000           # bewaren in ml
    return round(value, 3)


def row(kind, when, value, source):
    utc = when.astimezone(dt.timezone.utc).replace(microsecond=0)
    local_day = when.astimezone().date().isoformat()
    return (kind, utc.isoformat(), local_day, value, source)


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
                      "counts": st["counts"], "new": st["new"], "first_day": self._first_day(),
                      "survey": st.get("survey")}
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
        batch, root, in_corr = [], None, 0
        sv = Survey()
        imp = dt.datetime.now().strftime("%Y%m%d%H%M%S")
        food = {c: [] for c in FOOD_COLUMNS}
        food_apps = set()

        def flush_food():
            for c, rows in food.items():
                if rows:
                    self.store.executemany(food_upsert(c), rows)
                    rows.clear()
        for event, el in ET.iterparse(f, events=("start", "end")):
            if root is None and event == "start":
                root = el
                continue
            if el.tag == "Correlation":
                if event == "start":
                    in_corr += 1
                else:
                    in_corr -= 1
                    sv.correlation(el)
                    el.clear()
                continue
            if event != "end" or el.tag != "Record":
                continue
            htype = el.get("type") or ""
            if htype.startswith(DIETARY_PREFIX):
                sv.record(el, nested=in_corr > 0)
            kind = HK_TYPES.get(htype)
            if kind:
                try:
                    when = parse_date(el.get("startDate"))
                    value = normalize(kind, float(el.get("value")), el.get("unit"))
                    app = (el.get("sourceName") or "")[:60]
                    meta = {m.get("key"): m.get("value") for m in el.iter("MetadataEntry")} if kind in FOOD_COLUMNS else {}
                    uuid = meta.get("HKExternalUUID")
                    if uuid and not in_corr:
                        # een product uit een voedingsapp: per product bewaren, met maaltijd, naam en hoeveelheid
                        meal = MEALS.get((meta.get("Meal") or "").strip().lower(), "snack")
                        r = row(kind, when, value, "import")
                        food[kind].append((app, uuid, r[2], r[1], meal, (meta.get("HKFoodType") or "").strip()[:120],
                                           (meta.get("Amount") or "").strip(" ·")[:80], imp, value))
                        food_apps.add(app)
                        st["counts"]["producten"] = st["counts"].get("producten", 0) + (kind == "energy")
                    else:
                        batch.append(row(kind, when, value, "import") + (app,))
                    st["counts"][kind] = st["counts"].get(kind, 0) + 1
                except (TypeError, ValueError):
                    pass
            el.clear()
            if not in_corr:
                root.clear()
            if len(batch) >= 2000:
                st["new"] += self.store.executemany(INSERT_APP, batch)
                batch = []
                time.sleep(0)  # andere verzoeken voorrang geven
            if sum(len(v) for v in food.values()) >= 4000:
                flush_food()
                time.sleep(0)
        if batch:
            st["new"] += self.store.executemany(INSERT_APP, batch)
        flush_food()
        # producten die in Lifesum zijn verwijderd staan niet meer in de (volledige) export: opruimen
        for app in food_apps:
            self.store.execute("DELETE FROM food_items WHERE app = ? AND (imp IS NULL OR imp <> ?)", (app, imp))
        if food_apps:
            # de losse energie-/eiwitmetingen van vóór 0.6.0 zijn vervangen door de producten
            marks = ",".join("?" * len(food_apps))
            self.store.execute(f"DELETE FROM measurements WHERE type IN ('energy','protein','carbs','fat','fiber','sugar',"
                               f"'satfat','sodium','potassium','cholesterol') AND source = 'import' "
                               f"AND (app IN ({marks}) OR app = '')", tuple(food_apps))
        report = sv.report()
        self.store.set("health_survey", report)
        st["survey"] = report

    def _first_day(self):
        r = self.store.one("SELECT MIN(day) AS d FROM measurements")
        return r["d"] if r else None


# --- wat staat er aan voeding in de export? ------------------------------------------

class Survey:
    """Verzamelt tijdens de import wat voedingsapps (zoals Lifesum) naar Gezondheid schrijven:
    welke voedingsstoffen, met welke extra gegevens (metadata), of ze per product gegroepeerd zijn
    (HKCorrelationTypeIdentifierFood) en op welke tijdstippen, zodat we zien of maaltijden te herkennen zijn."""
    SAMPLES = 6

    def __init__(self):
        self.types = {}          # type -> bron -> {n, nested, first, last}
        self.meta = {}           # metadata-sleutel -> {n, samples}
        self.corr = {"n": 0, "children": 0, "sources": {}, "meta": {}}
        self.times = {}          # (bron, dag) -> set(tijdstippen) voor energie, laatste 90 dagen
        self.cut = (dt.date.today() - dt.timedelta(days=90)).isoformat()

    @staticmethod
    def _meta_add(store, key, value, limit):
        m = store.setdefault(key, {"n": 0, "samples": []})
        m["n"] += 1
        if value and value not in m["samples"] and len(m["samples"]) < limit:
            m["samples"].append(value[:80])

    def record(self, el, nested):
        t = el.get("type")[len(DIETARY_PREFIX):]
        src = (el.get("sourceName") or "?")[:60]
        start = el.get("startDate") or ""
        d = self.types.setdefault(t, {}).setdefault(src, {"n": 0, "nested": 0, "first": start, "last": start,
                                                         "unit": el.get("unit") or ""})
        d["n"] += 1
        d["nested"] += 1 if nested else 0
        d["first"], d["last"] = min(d["first"], start), max(d["last"], start)
        for m in el.iter("MetadataEntry"):
            self._meta_add(self.meta, m.get("key") or "?", m.get("value") or "", self.SAMPLES)
        if t == "EnergyConsumed" and not nested and start[:10] >= self.cut:
            self.times.setdefault((src, start[:10]), set()).add(start[11:16])

    def correlation(self, el):
        if el.get("type") != "HKCorrelationTypeIdentifierFood":
            return
        c = self.corr
        c["n"] += 1
        src = (el.get("sourceName") or "?")[:60]
        c["sources"][src] = c["sources"].get(src, 0) + 1
        c["children"] += sum(1 for x in el if x.tag == "Record")
        for m in el.findall("MetadataEntry"):
            self._meta_add(c["meta"], m.get("key") or "?", m.get("value") or "", self.SAMPLES)

    def report(self):
        per_src = {}
        hours = {}
        for (src, day), ts in self.times.items():
            per_src.setdefault(src, []).append(len(ts))
            for t in ts:
                h = int(t[:2]) if t[:2].isdigit() else 0
                hours.setdefault(src, [0] * 24)[h] += 1
        energy_times = {src: {"days": len(v), "avg_times_per_day": round(sum(v) / len(v), 1),
                              "hours": hours.get(src, [0] * 24)} for src, v in per_src.items()}
        return {"at": dt.datetime.now().replace(microsecond=0).isoformat(),
                "nutrients": self.types, "record_metadata": self.meta,
                "food_groups": {**self.corr, "avg_items": round(self.corr["children"] / self.corr["n"], 1)
                                if self.corr["n"] else 0},
                "energy_times_90d": energy_times}
