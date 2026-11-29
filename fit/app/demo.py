"""Demomodus: vult een aparte database (demo.db) met een jaar nepgeschiedenis."""
import datetime as dt
import math
import random

import health
import program


def seed(store):
    if store.get("demo_seeded"):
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

    # trainingen: 10 weken, niveau 2 -> 3, af en toe een rustdag; vandaag nog niet
    rest_days = {3, 9, 13, 20, 23, 30, 37, 41, 44, 51, 58, 62, 66}
    for i in range(70, 0, -1):
        if i in rest_days:
            continue
        d = today - dt.timedelta(days=i)
        level = 2 if i > 40 else 3
        start = dt.datetime.combine(d, dt.time(7, 15))
        sid = store.execute(
            "INSERT INTO sessions(day, level, started, finished, duration_s) VALUES(?, ?, ?, ?, ?)",
            (d.isoformat(), level, start.isoformat(), (start + dt.timedelta(minutes=14)).isoformat(), 14 * 60 + rnd.randint(0, 90)),
        )
        for key, (sets, target) in program.LEVELS[level].items():
            for s in range(1, sets + 1):
                bonus = (70 - i) // 20 if program.EXERCISES[key]["kind"] == "reps" else (70 - i) // 8
                value = target + rnd.choice([-1, 0, 0, 1]) + bonus
                store.execute("INSERT INTO sets(session_id, exercise, set_no, value) VALUES(?, ?, ?, ?)",
                              (sid, key, s, max(1, value)))
    store.set("level", 3)
    store.set("level_since", (dt.datetime.combine(today - dt.timedelta(days=40), dt.time(0, 0))).isoformat())
    store.set("demo_seeded", True)
