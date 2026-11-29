"""Vaste avondmaaltijden, het weekmenu, de boodschappen en je voedingswaarden uit Gezondheid (Lifesum)."""
import datetime as dt
import json
import random
import re

NUTRIENTS = ("energy", "protein", "carbs", "fat")
DAYS = ["ma", "di", "wo", "do", "vr", "za", "zo"]
FRESH_DAYS = 14  # "lege dagen invullen" kiest maaltijden die je zo lang niet at

# Boodschappen indelen op trefwoord; wat niet past komt onder "Overig".
GROUPS = [
    ("Groente en fruit", "groente sla kool boerenkool spinazie andijvie wortel ui uien knoflook prei paprika tomaat tomaten "
     "komkommer courgette aubergine broccoli bloemkool sperziebonen boontjes champignon champignons aardappel aardappelen "
     "krieltjes zoete avocado appel banaan citroen limoen peer mais taugé bosui gember peterselie koriander basilicum "
     "rucola pompoen biet bieten erwten doperwten spitskool witlof radijs"),
    ("Vlees en vis", "kip kipfilet kipdij kipdijfilet gehakt rundergehakt varkensgehakt rookworst worst spek spekjes "
     "bacon ham biefstuk riblap lap draadjesvlees shoarma zalm zalmfilet vis kabeljauw tonijn garnalen pangasius "
     "kibbeling schnitzel hamburger slavink karbonade tofu tempeh vegaburger"),
    ("Zuivel en eieren", "melk kaas geraspte room kookroom slagroom yoghurt kwark boter roomboter ei eieren creme "
     "crème fraiche mozzarella feta parmezaan zure"),
    ("Voorraad", "rijst pasta spaghetti macaroni penne mie noedels couscous bulgur brood wraps wrap tortilla tacoschelpen "
     "taco bloem meel olie olijfolie saus tomatensaus passata pesto bouillon blokje kruiden zout peper sambal ketjap "
     "sojasaus seroendeng kokosmelk bonen kidneybonen kikkererwten linzen mosterd mayonaise ketchup azijn suiker honing "
     "paneermeel pindakaas satesaus currypasta curry"),
]
_GROUP_WORDS = [(g, set(words.split())) for g, words in GROUPS]


def _int(v, lo=0, hi=10000):
    if v in (None, ""):
        return None
    n = int(round(float(str(v).replace(",", "."))))
    if not lo <= n <= hi:
        raise ValueError("waarde buiten bereik")
    return n


def monday(day=None):
    d = day or dt.date.today()
    return d - dt.timedelta(days=d.weekday())


def parse_day(text):
    return dt.date.fromisoformat(str(text)[:10])


def group_of(name):
    words = re.findall(r"[a-zà-ÿ]+", name.lower())
    for g, vocab in _GROUP_WORDS:
        if any(w in vocab for w in words):
            return g
    # samengestelde woorden: "kipdijfilet", "volkorenpasta"
    joined = "".join(words)
    for g, vocab in _GROUP_WORDS:
        if any(len(v) > 3 and v in joined for v in vocab):
            return g
    return "Overig"


class Meals:
    def __init__(self, store):
        self.store = store

    # --- maaltijden --------------------------------------------------------
    def all(self):
        today = dt.date.today().isoformat()
        year = today[:4]
        rows = self.store.query("SELECT id, name, ingredients, kcal, protein, tip FROM meals "
                                "ORDER BY name COLLATE NOCASE")
        stats = {r["meal_id"]: r for r in self.store.query(
            "SELECT meal_id, MAX(day) AS last, SUM(CASE WHEN substr(day,1,4) = ? THEN 1 ELSE 0 END) AS times "
            "FROM menu WHERE day <= ? GROUP BY meal_id", (year, today))}
        for r in rows:
            st = stats.get(r["id"])
            r["last"] = st["last"] if st else None
            r["times"] = st["times"] if st else 0
        return rows

    def save(self, body):
        name = (body.get("name") or "").strip()
        if not name:
            raise ValueError("geef de maaltijd een naam")
        lines = [l.strip() for l in (body.get("ingredients") or "").splitlines() if l.strip()]
        vals = (name[:80], "\n".join(lines)[:2000], _int(body.get("kcal"), 0, 5000),
                _int(body.get("protein"), 0, 500), (body.get("tip") or "").strip()[:500])
        now = dt.datetime.now().isoformat(timespec="seconds")
        if body.get("id"):
            mid = int(body["id"])
            if not self.store.one("SELECT id FROM meals WHERE id = ?", (mid,)):
                raise ValueError("maaltijd niet gevonden")
            self.store.execute("UPDATE meals SET name=?, ingredients=?, kcal=?, protein=?, tip=?, updated=? "
                               "WHERE id=?", vals + (now, mid))
        else:
            mid = self.store.execute("INSERT INTO meals(name, ingredients, kcal, protein, tip, created, updated) "
                                     "VALUES(?,?,?,?,?,?,?)", vals + (now, now))
        return {"id": mid, "meals": self.all()}

    def delete(self, body):
        mid = int(body["id"])
        self.store.execute("DELETE FROM menu WHERE meal_id = ? AND day >= ?", (mid, dt.date.today().isoformat()))
        self.store.execute("DELETE FROM meals WHERE id = ?", (mid,))
        return {"meals": self.all()}

    # --- weekmenu ----------------------------------------------------------
    def week(self, start=None):
        start = monday(parse_day(start) if start else None)
        end = start + dt.timedelta(days=6)
        meals = {m["id"]: m for m in self.all()}
        planned = {r["day"]: r["meal_id"] for r in self.store.query(
            "SELECT day, meal_id FROM menu WHERE day BETWEEN ? AND ?", (start.isoformat(), end.isoformat()))}
        today = dt.date.today().isoformat()
        days = []
        for i in range(7):
            d = (start + dt.timedelta(days=i)).isoformat()
            m = meals.get(planned.get(d))
            days.append({"day": d, "dow": DAYS[i], "today": d == today,
                         "meal": {k: m[k] for k in ("id", "name", "kcal", "protein", "tip")} if m else None})
        with_kcal = [x["meal"]["kcal"] for x in days if x["meal"] and x["meal"]["kcal"] is not None]
        chosen = sum(1 for x in days if x["meal"])
        iso = start.isocalendar()
        return {"start": start.isoformat(), "end": end.isoformat(), "weeknr": iso[1], "days": days,
                "chosen": chosen, "with_kcal": len(with_kcal),
                "avg_kcal": round(sum(with_kcal) / len(with_kcal)) if with_kcal else None}

    def set_day(self, body):
        day = parse_day(body["day"]).isoformat()
        mid = body.get("meal_id")
        if mid in (None, ""):
            self.store.execute("DELETE FROM menu WHERE day = ?", (day,))
        else:
            mid = int(mid)
            if not self.store.one("SELECT id FROM meals WHERE id = ?", (mid,)):
                raise ValueError("maaltijd niet gevonden")
            self.store.execute("INSERT INTO menu(day, meal_id) VALUES(?, ?) "
                               "ON CONFLICT(day) DO UPDATE SET meal_id = excluded.meal_id", (day, mid))
        return self.week(day)

    def fill(self, body, rng=None):
        """Lege dagen vullen met maaltijden die je de laatste weken niet at en die deze week nog niet staan."""
        rng = rng or random.Random()
        wk = self.week(body.get("week"))
        empty = [d["day"] for d in wk["days"] if not d["meal"]]
        if not empty:
            return wk
        start = parse_day(wk["start"])
        since = (start - dt.timedelta(days=FRESH_DAYS)).isoformat()
        recent = {r["meal_id"] for r in self.store.query(
            "SELECT meal_id FROM menu WHERE day >= ? AND day < ?", (since, wk["start"]))}
        in_week = {d["meal"]["id"] for d in wk["days"] if d["meal"]}
        ids = [m["id"] for m in self.all()]
        if not ids:
            raise ValueError("voeg eerst maaltijden toe")
        fresh = [i for i in ids if i not in recent and i not in in_week]
        rng.shuffle(fresh)
        # te weinig verse maaltijden: vul aan met wat het langst geleden is, maar nooit dubbel in de week
        rest = [m["id"] for m in sorted(self.all(), key=lambda m: m["last"] or "")
                if m["id"] not in fresh and m["id"] not in in_week]
        pool = fresh + rest
        for day, mid in zip(empty, pool):
            self.store.execute("INSERT OR REPLACE INTO menu(day, meal_id) VALUES(?, ?)", (day, mid))
        return self.week(wk["start"])

    # --- boodschappen ------------------------------------------------------
    def shopping(self, start=None):
        wk = self.week(start)
        items, without = {}, []
        meals = {m["id"]: m for m in self.all()}
        for d in wk["days"]:
            if not d["meal"]:
                continue
            m = meals[d["meal"]["id"]]
            lines = [l for l in m["ingredients"].splitlines() if l.strip()]
            if not lines:
                if m["name"] not in without:
                    without.append(m["name"])
                continue
            for line in lines:
                key = line.strip().lower()
                it = items.setdefault(key, {"key": key, "name": line.strip(), "count": 0, "meals": []})
                it["count"] += 1
                if m["name"] not in it["meals"]:
                    it["meals"].append(m["name"])
        checked = set(self.store.get("boodschappen:" + wk["start"], []))
        groups = {}
        for it in items.values():
            it["have"] = it["key"] in checked
            groups.setdefault(group_of(it["name"]), []).append(it)
        order = [g for g, _ in GROUPS] + ["Overig"]
        out = [{"name": g, "items": sorted(groups[g], key=lambda i: i["name"].lower())} for g in order if g in groups]
        return {"start": wk["start"], "end": wk["end"], "meals": wk["chosen"], "groups": out, "without": without}

    def check(self, body):
        start = monday(parse_day(body["week"])).isoformat()
        key = "boodschappen:" + start
        checked = set(self.store.get(key, []))
        item = str(body["item"]).lower()
        if body.get("have"):
            checked.add(item)
        else:
            checked.discard(item)
        self.store.set(key, sorted(checked))
        return {"ok": True}


def nutrition(store, days=7):
    """Dagtotalen uit Gezondheid; gemiddelde over de laatste dagen met gegevens."""
    rows = store.query(
        "SELECT type, day, SUM(value) AS v FROM measurements WHERE type IN (?,?,?,?) AND status = 'ok' "
        "GROUP BY type, day ORDER BY day DESC", NUTRIENTS)
    per_day = {}
    for r in rows:
        per_day.setdefault(r["day"], {})[r["type"]] = r["v"]
    recent = sorted(per_day)[-days:]
    if not recent:
        return {"days": 0, "avg": None, "last_day": None, "daily": []}
    avg = {k: round(sum(per_day[d].get(k, 0) for d in recent) / len(recent)) for k in NUTRIENTS}
    daily = [{"day": d, **{k: round(per_day[d].get(k, 0)) for k in NUTRIENTS}} for d in recent]
    return {"days": len(recent), "avg": avg, "last_day": recent[-1], "daily": daily}


def energy_weekly(store, since=None):
    """Gemiddelde kcal per dag, per week (maandag als datum), voor Inzicht."""
    sql = "SELECT day, SUM(value) AS v FROM measurements WHERE type = 'energy' AND status = 'ok'"
    args = []
    if since:
        sql += " AND day >= ?"
        args.append(since.isoformat())
    rows = store.query(sql + " GROUP BY day ORDER BY day", args)
    buckets = {}
    for r in rows:
        buckets.setdefault(monday(parse_day(r["day"])).isoformat(), []).append(r["v"])
    return [[k, round(sum(v) / len(v))] for k, v in sorted(buckets.items())]
