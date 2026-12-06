"""Voeding per maaltijd uit de producten die Lifesum naar Gezondheid schrijft (tabel food_items)."""
import calendar
import datetime as dt

MEALS = ["ontbijt", "lunch", "diner", "snack"]
MEAL_NAMES = {"ontbijt": "Ontbijt", "lunch": "Lunch", "diner": "Diner", "snack": "Snacks"}
LOW_KCAL = 800        # dagen met minder kcal zijn waarschijnlijk niet volledig gelogd
EXTRAS = ("fiber", "sugar", "satfat", "sodium")
NUTR = ("energy", "protein", "carbs", "fat") + EXTRAS


def _d(text):
    return dt.date.fromisoformat(str(text)[:10])


def has_data(store):
    return bool(store.one("SELECT 1 AS x FROM food_items LIMIT 1"))


def _sum_cols():
    return ", ".join(f"SUM(COALESCE({c}, 0)) AS {c}" for c in NUTR)


def _days(store, start, end):
    """{dag: {"meals": {maaltijd: {voedingsstoffen, items}}, totaal..., "water": ml}}"""
    rows = store.query(f"SELECT day, meal, COUNT(*) AS items, {_sum_cols()} FROM food_items "
                       "WHERE day BETWEEN ? AND ? GROUP BY day, meal", (start.isoformat(), end.isoformat()))
    out = {}
    for r in rows:
        day = out.setdefault(r["day"], {"meals": {}, **{c: 0.0 for c in NUTR}, "items": 0})
        day["meals"][r["meal"]] = {**{c: r[c] for c in NUTR}, "items": r["items"]}
        for c in NUTR:
            day[c] += r[c]
        day["items"] += r["items"]
    for r in store.query("SELECT day, MAX(value) AS v FROM measurements WHERE type = 'water' AND status = 'ok' "
                         "AND day BETWEEN ? AND ? GROUP BY day", (start.isoformat(), end.isoformat())):
        out.setdefault(r["day"], {"meals": {}, **{c: 0.0 for c in NUTR}, "items": 0})["water"] = r["v"]
    return out


def _complete(day):
    return day.get("energy", 0) >= LOW_KCAL


def _meal_rows(day_or_avg, total):
    rows = []
    for m in MEALS:
        x = day_or_avg["meals"].get(m)
        if not x:
            rows.append({"meal": m, "name": MEAL_NAMES[m], "energy": 0, "share": 0, "protein": 0, "carbs": 0, "fat": 0,
                         "items": 0})
            continue
        rows.append({"meal": m, "name": MEAL_NAMES[m], "energy": round(x["energy"]),
                     "share": round(x["energy"] / total * 100) if total else 0,
                     "protein": round(x["protein"]), "carbs": round(x["carbs"]), "fat": round(x["fat"]),
                     "items": x.get("items", 0)})
    return rows


def _macros(x):
    kc = {"protein": x["protein"] * 4, "carbs": x["carbs"] * 4, "fat": x["fat"] * 9}
    tot = sum(kc.values()) or 1
    return {k: {"g": round(x[k]), "pct": round(kc[k] / tot * 100)} for k in kc}


def _extras(x):
    return {"fiber": round(x.get("fiber", 0)), "sugar": round(x.get("sugar", 0)), "satfat": round(x.get("satfat", 0)),
            "sodium": round(x.get("sodium", 0)), "water": round(x["water"]) if x.get("water") else None}


def day_view(store, day, goal=None):
    day = _d(day)
    d = _days(store, day, day).get(day.isoformat(), {"meals": {}, **{c: 0.0 for c in NUTR}, "items": 0})
    total = d["energy"]
    return {"kind": "dag", "day": day.isoformat(), "goal": goal, "energy": round(total), "items": d["items"],
            "complete": _complete(d), "meals": _meal_rows(d, total), "macros": _macros(d), "extras": _extras(d)}


def _range(kind, ref):
    if kind == "week":
        start = ref - dt.timedelta(days=ref.weekday())
        return start, start + dt.timedelta(days=6)
    start = ref.replace(day=1)
    return start, ref.replace(day=calendar.monthrange(ref.year, ref.month)[1])


def _period_avg(days):
    good = [d for d in days.values() if _complete(d)]
    n = len(good)
    if not n:
        return None, 0
    avg = {"meals": {}, **{c: sum(d[c] for d in good) / n for c in NUTR}}
    for m in MEALS:
        avg["meals"][m] = {c: sum(d["meals"].get(m, {}).get(c, 0) for d in good) / n for c in NUTR}
    waters = [d["water"] for d in good if d.get("water")]
    avg["water"] = sum(waters) / len(waters) if waters else None
    return avg, n


def period_view(store, kind, ref):
    ref = _d(ref)
    start, end = _range(kind, ref)
    days = _days(store, start, end)
    avg, n = _period_avg(days)
    today = dt.date.today()
    series, d = [], start
    while d <= end:
        x = days.get(d.isoformat())
        series.append({"day": d.isoformat(), "future": d > today,
                       "meals": [round(x["meals"].get(m, {}).get("energy", 0)) if x else 0 for m in MEALS],
                       "energy": round(x["energy"]) if x else 0,
                       "complete": bool(x) and _complete(x), "logged": bool(x and x["items"])})
        d += dt.timedelta(days=1)
    pstart, pend = _range(kind, start - dt.timedelta(days=1))
    prev, _ = _period_avg(_days(store, pstart, pend))
    out = {"kind": kind, "start": start.isoformat(), "end": end.isoformat(), "days": series,
           "complete_days": n, "total_days": (min(end, today) - start).days + 1 if start <= today else 0,
           "incomplete": [s["day"] for s in series if s["logged"] and not s["complete"]],
           "avg": round(avg["energy"]) if avg else None,
           "prev_avg": round(prev["energy"]) if prev else None,
           "meals": _meal_rows(avg, avg["energy"]) if avg else [], "macros": _macros(avg) if avg else None,
           "extras": _extras(avg) if avg else None}
    if kind == "week":
        out["weeknr"] = start.isocalendar()[1]
    return out


def meal_items(store, day, meal):
    rows = store.query("SELECT name, amount, energy, protein, carbs, fat FROM food_items WHERE day = ? AND meal = ? "
                       "ORDER BY energy DESC", (_d(day).isoformat(), meal))
    tot = {c: sum((r[c] or 0) for r in rows) for c in ("energy", "protein", "carbs", "fat")}
    dayt = store.one("SELECT SUM(COALESCE(energy,0)) AS e FROM food_items WHERE day = ?", (_d(day).isoformat(),))
    return {"day": _d(day).isoformat(), "meal": meal, "name": MEAL_NAMES.get(meal, meal),
            "energy": round(tot["energy"]), "share": round(tot["energy"] / dayt["e"] * 100) if dayt and dayt["e"] else 0,
            "macros": _macros(tot),
            "items": [{"name": r["name"] or "Onbekend product", "amount": r["amount"],
                       **{c: round(r[c] or 0) for c in ("energy", "protein", "carbs", "fat")}} for r in rows]}


def nutrition_7d(store):
    """Voor de Lifesum-kaart: gemiddelde van de laatste 7 dagen met volledige gegevens (t/m gisteren)."""
    end = dt.date.today() - dt.timedelta(days=1)
    days = _days(store, end - dt.timedelta(days=6), end)
    avg, n = _period_avg(days)
    low = sum(1 for d in days.values() if d["items"] and not _complete(d))
    if not avg:
        return {"days": 0, "avg": None, "low": low}
    return {"days": n, "low": low, "last_day": max(k for k, v in days.items() if _complete(v)),
            "avg": {"energy": round(avg["energy"]), "protein": round(avg["protein"]),
                    "carbs": round(avg["carbs"]), "fat": round(avg["fat"])}}


def energy_weekly(store, since=None):
    """Gemiddelde kcal per dag per week (alleen volledige dagen), voor Inzicht."""
    sql = "SELECT day, SUM(COALESCE(energy, 0)) AS v FROM food_items"
    args = []
    if since:
        sql += " WHERE day >= ?"
        args.append(since.isoformat())
    rows = store.query(sql + " GROUP BY day ORDER BY day", args)
    buckets, low = {}, 0
    for r in rows:
        if r["v"] < LOW_KCAL:
            low += 1
            continue
        d = _d(r["day"])
        buckets.setdefault((d - dt.timedelta(days=d.weekday())).isoformat(), []).append(r["v"])
    return [[k, round(sum(v) / len(v))] for k, v in sorted(buckets.items())], low


def week_status(store, start, end, goal=None):
    """Per dag: 'ok' (volledig, binnen doel), 'over' (boven doel), 'low' (onvolledig) of None (niets gelogd)."""
    days = _days(store, _d(start), _d(end))
    out, d = [], _d(start)
    while d <= _d(end):
        x = days.get(d.isoformat())
        if not x or not x["items"]:
            st = None
        elif not _complete(x):
            st = "low"
        elif goal and x["energy"] > goal * 1.05:
            st = "over"
        else:
            st = "ok"
        out.append(st)
        d += dt.timedelta(days=1)
    return out
