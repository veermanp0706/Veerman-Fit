"""Beweging en herstel uit de sensoren: stappen, afstand, verdiepingen, slaap en rusthartslag (tabel daily)."""
import datetime as dt

DEFAULT_STEP_GOAL = 8000


def step_goal(store):
    g = store.get("step_goal")
    return int(g) if g else DEFAULT_STEP_GOAL


def _value(store, kind, day):
    r = store.one("SELECT value FROM daily WHERE type = ? AND day = ?", (kind, day))
    return r["value"] if r else None


def _avg(store, kind, start, end):
    r = store.one("SELECT AVG(value) AS v, COUNT(*) AS n FROM daily WHERE type = ? AND day BETWEEN ? AND ?",
                  (kind, start.isoformat(), end.isoformat()))
    return r["v"] if r and r["n"] else None


def _latest(store, kind, since):
    return store.one("SELECT day, value, at FROM daily WHERE type = ? AND day >= ? ORDER BY day DESC LIMIT 1",
                     (kind, since.isoformat()))


def has_data(store):
    return bool(store.one("SELECT 1 FROM daily LIMIT 1"))


def today(store):
    """Alles voor de kaarten Beweging en Herstel op Vandaag."""
    t = dt.date.today()
    goal = step_goal(store)
    steps = _value(store, "steps", t.isoformat())
    sleep = _latest(store, "sleep", t - dt.timedelta(days=1))   # afgelopen nacht (staat op de dag van opstaan)
    rhr = _latest(store, "rhr", t - dt.timedelta(days=3))
    rhr_now = _avg(store, "rhr", t - dt.timedelta(days=6), t)
    rhr_then = _avg(store, "rhr", t - dt.timedelta(days=36), t - dt.timedelta(days=30))
    return {
        "goal": goal,
        "steps": int(steps) if steps is not None else None,
        "distance": _value(store, "distance", t.isoformat()),
        "floors": _value(store, "floors", t.isoformat()),
        "sleep": round(sleep["value"], 2) if sleep else None,
        "sleep_avg7": round(_avg(store, "sleep", t - dt.timedelta(days=7), t) or 0, 2) or None,
        "rhr": round(rhr["value"]) if rhr else None,
        "rhr_delta30": round(rhr_now - rhr_then) if rhr_now is not None and rhr_then is not None else None,
    }


def week(store, monday):
    """Per dag van de week: stappendoel gehaald (True/False) of None (geen gegevens of nog niet voorbij)."""
    goal = step_goal(store)
    t = dt.date.today()
    out = []
    for i in range(7):
        d = monday + dt.timedelta(days=i)
        v = _value(store, "steps", d.isoformat())
        if v is None or d > t:
            out.append(None)
        else:
            out.append(v >= goal if d < t else (True if v >= goal else None))
    return out


def _weekly(points):
    buckets = {}
    for day, v in points:
        d = dt.date.fromisoformat(day)
        buckets.setdefault((d - dt.timedelta(days=d.weekday())).isoformat(), []).append(v)
    return [[k, round(sum(vs) / len(vs), 2)] for k, vs in sorted(buckets.items())]


def series(store, kind, since):
    """Dagwaarden vanaf `since` (None = alles). Meer dan 140 dagen? Dan weekgemiddelden."""
    sql, args = "SELECT day, value FROM daily WHERE type = ?", [kind]
    if since:
        sql += " AND day >= ?"
        args.append(since.isoformat())
    rows = [[r["day"], round(r["value"], 2)] for r in store.query(sql + " ORDER BY day", args)]
    if not rows:
        return {"points": [], "avg": None, "last": None, "weekly": False}
    t = dt.date.today().isoformat()
    done = [r for r in rows if r[0] < t] if kind in ("steps", "distance", "floors") else rows
    vals = [v for _, v in done] or [rows[-1][1]]
    out = {"points": rows, "avg": round(sum(vals) / len(vals), 2), "last": rows[-1][1], "weekly": False}
    if kind == "steps":
        goal = step_goal(store)
        out["goal"] = goal
        out["goal_days"] = sum(1 for _, v in done if v >= goal)
        out["days"] = len(done)
    if kind == "sleep" and done:
        lo = min(done, key=lambda r: r[1])
        out["min"] = {"day": lo[0], "value": lo[1]}
    if kind == "rhr" and len(rows) > 1:
        out["delta"] = round(rows[-1][1] - rows[0][1])
    if len(rows) > 140:
        out["points"], out["weekly"] = _weekly(rows), True
    return out
