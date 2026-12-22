"""Gewicht en vetpercentage: reeksen, laatste meting en losse metingen."""
import datetime as dt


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


def weighings(store, offset=0, limit=6):
    """Eén regel per weging: gewicht met het vetpercentage dat binnen 2 uur is gemeten. Nieuwste eerst."""
    rows = store.query("SELECT type, ts, day, value, source, status FROM measurements WHERE type IN ('weight', 'bodyfat') "
                       "ORDER BY ts DESC, rowid DESC")
    w = [r for r in rows if r["type"] == "weight"]
    f = [r for r in rows if r["type"] == "bodyfat"]
    t = lambda r: dt.datetime.fromisoformat(r["ts"])
    used, out = set(), []
    for r in w:
        best = None
        for i, x in enumerate(f):
            if i in used:
                continue
            gap = abs((t(x) - t(r)).total_seconds())
            if gap <= 7200 and (best is None or gap < best[0]):
                best = (gap, i)
        fat = None
        if best:
            used.add(best[1])
            fat = f[best[1]]
        out.append((r, fat))
    out += [(None, x) for i, x in enumerate(f) if i not in used]
    out.sort(key=lambda p: (p[0] or p[1])["ts"], reverse=True)

    def part(r):
        return None if not r else {"ts": r["ts"], "value": round(r["value"], 1), "status": r["status"], "source": r["source"]}

    items = []
    for wr, fr in out[offset:offset + limit]:
        first = wr or fr
        local = t(first).astimezone()
        sts = [x["status"] for x in (wr, fr) if x]
        status = "verborgen" if all(s == "verborgen" for s in sts) else "afwijkend" if "afwijkend" in sts else "ok"
        items.append({"day": first["day"], "time": local.strftime("%H:%M"), "weight": part(wr), "bodyfat": part(fr),
                      "status": status})
    first_day = min((r["day"] for r in rows), default=None)
    return {"items": items, "total": len(out), "offset": offset, "first_day": first_day}
