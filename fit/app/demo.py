"""Demomodus: vult een aparte database (demo.db) met een jaar nepgeschiedenis."""
import datetime as dt
import math
import random

import health
import program


def seed_daily(store, rnd, today):
    """Stappen, afstand, verdiepingen, slaap en rusthartslag: een jaar, vandaag nog niet af."""
    out = []
    for i in range(365, -1, -1):
        d = (today - dt.timedelta(days=i)).isoformat()
        weekend = (today - dt.timedelta(days=i)).weekday() >= 5
        steps = max(1500, rnd.gauss(8200 if weekend else 7400, 2300))
        if i == 0:
            steps = 5380
        km = steps * 0.00076
        out += [("steps", d, round(steps)), ("distance", d, round(km, 2)), ("floors", d, rnd.randint(2, 14))]
        out.append(("sleep", d, round(min(9.5, max(5.0, rnd.gauss(7.2, 0.6))), 2)))
        out.append(("rhr", d, round(62 - 4 * (365 - i) / 365 + rnd.uniform(-1.5, 1.5))))
    at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    store.executemany("INSERT OR REPLACE INTO daily(type, day, value, at) VALUES(?, ?, ?, ?)",
                      [(k, d, v, at) for k, d, v in out])


def seed(store):
    if store.get("demo_seeded"):
        if not store.get("demo_daily"):   # demo van voor 0.9.0
            seed_daily(store, random.Random(7), dt.date.today())
            store.set("demo_daily", True)
        return
    rnd = random.Random(42)
    today = dt.date.today()

    # gewicht en vet: een jaar, licht dalend met ruis
    rows = []
    for i in range(365, -1, -1):
        d = today - dt.timedelta(days=i)
        if rnd.random() < 0.25:
            continue
        frac = (365 - i) / 365
        w = 89.0 - 4.8 * frac + 0.5 * math.sin(i / 9) + rnd.uniform(-0.4, 0.4)
        f = 23.9 - 2.5 * frac + rnd.uniform(-0.3, 0.3)
        when = dt.datetime.combine(d, dt.time(7, rnd.randint(0, 40))).astimezone()
        rows.append(health.row("weight", when, round(w, 1), "import"))
        rows.append(health.row("bodyfat", when, round(f, 1), "import"))
    store.executemany(health.INSERT, rows)
    seed_daily(store, rnd, today)

    # trainingen: 10 weken via het echte rooster, niveau 2 -> 3, af en toe een rustdag; vandaag nog niet
    import json
    rest_days = {3, 9, 13, 20, 23, 30, 37, 41, 44, 51, 58, 62, 66}
    recent, rot = [], 0
    for i in range(70, 0, -1):
        if i in rest_days:
            continue
        d = today - dt.timedelta(days=i)
        level = 2 if i > 40 else 3
        day = program.ROTATION[rot % len(program.ROTATION)]
        plan = program.generate(level, day, recent, anchor_due=(rot % 6 == 0), drill_index=rot // 6, rng=rnd)
        recent = [e["key"] for e in plan["exercises"]]
        rot += 1
        start = dt.datetime.combine(d, dt.time(7, 15))
        bare = {"day": plan["day"], "day_name": plan["day_name"],
                "exercises": [{k: e[k] for k in ("key", "sets", "target", "kind", "name", "group")} for e in plan["exercises"]]}
        sid = store.execute(
            "INSERT INTO sessions(day, level, started, finished, duration_s, plan) VALUES(?, ?, ?, ?, ?, ?)",
            (d.isoformat(), level, start.isoformat(), (start + dt.timedelta(minutes=18)).isoformat(),
             18 * 60 + rnd.randint(0, 120), json.dumps(bare)),
        )
        for e in plan["exercises"]:
            for s in range(1, e["sets"] + 1):
                value = e["target"] + rnd.choice([-1, 0, 0, 1, 2]) * (5 if e["kind"] == "time" else 1)
                store.execute("INSERT INTO sets(session_id, exercise, set_no, value) VALUES(?, ?, ?, ?)",
                              (sid, e["key"], s, max(1, value)))
    store.set("rotation", rot)
    store.set("level", 3)
    store.set("level_since", (dt.datetime.combine(today - dt.timedelta(days=40), dt.time(0, 0))).isoformat())
    store.set("demo_seeded", True)
    store.set("demo_daily", True)
