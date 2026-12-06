"""Reeksen voor de grafieken: gewicht, vetpercentage, consistentie, voortgang per oefening."""
import datetime as dt

import program

PERIODS = {"week": 7, "maand": 30, "jaar": 365, "alles": None}
ALL_SINCE = dt.date(2024, 1, 1)            # "alles" begint op 1 januari 2024
WINDOW = {"week": 3, "maand": 7, "jaar": 14, "alles": 28}  # dagen voor het voortschrijdend gemiddelde


def _daily(store, kind, since=None):
    sql = "SELECT day, AVG(value) AS v FROM measurements WHERE type = ? AND status = 'ok'"
    args = [kind]
    if since:
        sql += " AND day >= ?"
        args.append(since.isoformat())
    sql += " GROUP BY day ORDER BY day"
    return [(r["day"], r["v"]) for r in store.query(sql, args)]


def _moving_avg(points, days=7):
    """Gemiddelde over de afgelopen `days` kalenderdagen, per punt."""
    out, window = [], []
    for day, v in points:
        d = dt.date.fromisoformat(day)
        window.append((d, v))
        window = [(wd, wv) for wd, wv in window if (d - wd).days < days]
        out.append((day, sum(wv for _, wv in window) / len(window)))
    return out


def _weekly(points):
    """Te veel punten? Per week middelen (maandag als datum)."""
    buckets = {}
    for day, v in points:
        d = dt.date.fromisoformat(day)
        monday = (d - dt.timedelta(days=d.weekday())).isoformat()
        buckets.setdefault(monday, []).append(v)
    return [(k, sum(vs) / len(vs)) for k, vs in sorted(buckets.items())]


def series(store, kind, days=None, since=None, window=7):
    if since is None and days:
        since = dt.date.today() - dt.timedelta(days=days - 1)
    # voor het voortschrijdend gemiddelde een venster extra meenemen
    raw = _daily(store, kind, since - dt.timedelta(days=window - 1) if since else None)
    ma = _moving_avg(raw, window)
    if since:
        cut = since.isoformat()
        raw = [p for p in raw if p[0] >= cut]
        ma = [p for p in ma if p[0] >= cut]
    if len(raw) > 140:
        raw, ma = _weekly(raw), _weekly(ma)
    if not raw:
        return {"points": [], "ma": [], "last": None, "delta": None}
    r = lambda pts: [[d, round(v, 2)] for d, v in pts]
    newest = latest(store, kind)  # de meest recente losse meting, niet het daggemiddelde
    return {"points": r(raw), "ma": r(ma), "last": round(newest["value"], 1) if newest else round(raw[-1][1], 1),
            "delta": round(ma[-1][1] - ma[0][1], 1) if len(ma) > 1 else 0.0}


def latest(store, kind):
    return store.one("SELECT day, ts, value FROM measurements WHERE type = ? AND status = 'ok' "
                     "ORDER BY ts DESC, rowid DESC LIMIT 1", (kind,))


def raw_measurements(store, kind, days=14):
    """Alle losse metingen van de laatste dagen, voor controle."""
    since = (dt.date.today() - dt.timedelta(days=days - 1)).isoformat()
    rows = store.query("SELECT day, ts, value, source, status FROM measurements WHERE type = ? AND day >= ? "
                       "ORDER BY ts DESC, rowid DESC", (kind, since))
    for r in rows:
        r["tijd"] = dt.datetime.fromisoformat(r["ts"]).astimezone().strftime("%d-%m %H:%M")
    per_day = {}
    for r in rows:
        if r["status"] == "ok":
            per_day.setdefault(r["day"], []).append(r["value"])
    return {"type": kind, "metingen": rows,
            "per_dag": {d: {"aantal": len(v), "gemiddelde": round(sum(v) / len(v), 2), "min": min(v), "max": max(v)}
                        for d, v in per_day.items()}}


def consistency(training, weeks=12):
    days = training.trained_days()
    t = dt.date.today()
    # begin op een maandag, zodat elke kolom een week is
    start = t - dt.timedelta(days=t.weekday()) - dt.timedelta(weeks=weeks - 1)
    cells = []
    for i in range(weeks * 7):
        d = start + dt.timedelta(days=i)
        cells.append(None if d > t else (d in days))
    trained = sum(1 for c in cells if c)
    return {"cells": cells, "per_week": round(trained / weeks, 1)}


def exercise_progress(store, weeks=8):
    """Beste set per week, voor de oefeningen die de laatste weken het vaakst gedaan zijn."""
    t = dt.date.today()
    monday = t - dt.timedelta(days=t.weekday())
    start = monday - dt.timedelta(weeks=weeks - 1)
    rows = store.query(
        "SELECT s.day, x.exercise, MAX(x.value) AS best FROM sets x JOIN sessions s ON s.id = x.session_id "
        "WHERE s.finished IS NOT NULL AND s.day >= ? GROUP BY s.day, x.exercise",
        (start.isoformat(),),
    )
    count, out = {}, {}
    for r in rows:
        key = r["exercise"]
        if key not in program.EXERCISES:
            continue
        count[key] = count.get(key, 0) + 1
        w = (dt.date.fromisoformat(r["day"]) - start).days // 7
        series = out.setdefault(key, [None] * weeks)
        if 0 <= w < weeks:
            series[w] = r["best"] if series[w] is None else max(series[w], r["best"])
    top = sorted(out, key=lambda k: (-count[k], program.EXERCISES[k]["name"]))[:10]
    return {"weeks": weeks, "series": {k: out[k] for k in top},
            "names": {k: program.EXERCISES[k]["name"] for k in top},
            "kinds": {k: program.EXERCISES[k]["kind"] for k in top}}
