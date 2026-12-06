"""Apple Gezondheid: hulpfuncties voor metingen (komen binnen via de sensoren van de Home Assistant-app)."""
import datetime as dt
import re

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
    elif kind == "distance" and unit in ("m", "meter", "meters"):
        value /= 1000           # bewaren in km
    elif kind == "distance" and unit in ("mi", "mile", "miles"):
        value *= 1.609344
    elif kind == "sleep" and unit in ("min", "minutes", "minuten"):
        value /= 60             # bewaren in uren
    elif kind == "sleep" and unit in ("s", "sec", "seconds"):
        value /= 3600
    return round(value, 3)


def row(kind, when, value, source):
    utc = when.astimezone(dt.timezone.utc).replace(microsecond=0)
    local_day = when.astimezone().date().isoformat()
    return (kind, utc.isoformat(), local_day, value, source)
