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
    # voeding uit "Lifesum": 3 weken, drie maaltijden per dag
    for i in range(21, 0, -1):
        d = today - dt.timedelta(days=i)
        for hour, share in ((8, .25), (12, .3), (18, .45)):
            when = dt.datetime.combine(d, dt.time(hour, 0)).astimezone()
            kcal = rnd.uniform(1800, 2400) * share
            rows += [health.row("energy", when, round(kcal), "import"),
                     health.row("protein", when, round(kcal * .3 / 4), "import"),
                     health.row("carbs", when, round(kcal * .42 / 4), "import"),
                     health.row("fat", when, round(kcal * .28 / 9), "import")]
    store.executemany(health.INSERT, rows)
    now = dt.datetime.now().isoformat(timespec="seconds")
    demo_meals = (
        ("Nasi met kip", "Rijst\nKipdijfilet\nWokgroente\nSeroendeng", 720, 42, "Halve portie rijst, dubbel groente"),
        ("Pasta bolognese", "Spaghetti\nRundergehakt\nTomatensaus\nUien\nWortel", 850, 38, "Volkoren pasta, extra groente door de saus"),
        ("Boerenkoolstamppot", "Aardappelen\nBoerenkool\nRookworst", 780, 30, "Halve rookworst, extra boerenkool"),
        ("Zalm met krieltjes", "Zalmfilet\nKrieltjes\nSperziebonen", 640, 40, ""),
        ("Tacos", "Tacoschelpen\nRundergehakt\nUien\nPaprika\nGeraspte kaas", 690, 36, "Twee tacos, rest salade"),
        ("Erwtensoep", "Spliterwten\nRookworst\nPrei\nWortel", 610, 34, ""),
        ("Pizza", "", None, None, "Halve pizza met een grote salade"))
    ids = []
    for name, ingr, kcal, prot, tip in demo_meals:
        ids.append(store.execute("INSERT INTO meals(name, ingredients, kcal, protein, tip, created, updated) "
                                 "VALUES(?,?,?,?,?,?,?)", (name, ingr, kcal, prot, tip, now, now)))
    start = today - dt.timedelta(days=today.weekday() + 21)
    for i in range(21 + today.weekday() + 3):
        if rnd.random() < 0.15:
            continue
        store.execute("INSERT OR REPLACE INTO menu(day, meal_id) VALUES(?, ?)",
                      ((start + dt.timedelta(days=i)).isoformat(), rnd.choice(ids)))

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
