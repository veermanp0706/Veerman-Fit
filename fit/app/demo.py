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
    # voeding uit "Lifesum": 70 dagen producten per maaltijd (zoals Lifesum ze via Gezondheid schrijft)
    PRODUCTS = {
        "ontbijt": [("Muesli crunchy", "1 Portie (50 g)", 210, 5, 32, 7), ("Halfvolle melk", "200 ml", 92, 7, 9, 3),
                    ("Volkoren brood", "2 Snee (70 g)", 180, 8, 30, 2), ("Ei", "2 middelgroot (110 g)", 150, 13, 1, 10),
                    ("Banaan", "1 middelgroot", 105, 1, 24, 0), ("Griekse yoghurt", "150 g", 145, 9, 6, 9)],
        "lunch": [("Volkoren brood", "2 Snee (70 g)", 180, 8, 30, 2), ("Kipfilet (beleg)", "3 Plakje (13 g)", 44, 9, 0, 1),
                  ("Geraspte kaas", "1 handje (20 g)", 80, 5, 0, 7), ("Hüttenkäse", "100 g", 98, 12, 3, 4),
                  ("Komkommer", "100 g", 12, 1, 2, 0), ("Appel", "1 middelgroot (180 g)", 72, 0, 17, 0),
                  ("Tomatensoep", "1 kom (250 ml)", 120, 4, 15, 4)],
        "diner": [("Rijst", "1 Portie (75 g)", 270, 5, 58, 1), ("Kipdijfilet", "150 g", 250, 30, 0, 14),
                  ("Wokgroente", "200 g", 60, 3, 9, 1), ("Spaghetti", "1 Portie (90 g)", 320, 11, 63, 2),
                  ("Rundergehakt", "125 g", 300, 24, 0, 22), ("Aardappelen", "200 g", 160, 4, 34, 0),
                  ("Boerenkool", "200 g", 70, 6, 6, 1), ("Rookworst", "½ stuk (100 g)", 300, 13, 3, 27)],
        "snack": [("Kruidnoten", "2 handje (40 g)", 180, 2, 28, 7), ("Pinda's", "1 handje (25 g)", 150, 7, 4, 12),
                  ("Proteïnereep", "1 reep (45 g)", 190, 15, 17, 7), ("Appel", "1 middelgroot (180 g)", 72, 0, 17, 0)],
    }
    TS = {"ontbijt": 8, "lunch": 12, "diner": 20, "snack": 15}
    uid, food_rows = 8940000000, []
    for i in range(70, -1, -1):
        d = today - dt.timedelta(days=i)
        partial = i == 0 or rnd.random() < 0.06          # vandaag en af en toe een dag half gelogd
        for meal, items in PRODUCTS.items():
            if partial and meal in ("diner", "snack" if i else "diner"):
                continue
            if i == 0 and meal == "snack":
                continue
            pick = rnd.sample(items, k=min(len(items), {"ontbijt": 3, "lunch": 4, "diner": 4, "snack": 2}[meal]))
            for name, amount, kcal, p, c, f in pick:
                uid += 1
                when = dt.datetime.combine(d, dt.time(TS[meal], 0))
                k = rnd.uniform(0.85, 1.15)
                food_rows.append(("Lifesum", str(uid), d.isoformat(), when.isoformat(), meal, name, amount,
                                  round(kcal * k), round(p * k, 1), round(c * k, 1), round(f * k, 1),
                                  round(c * k * 0.12, 1), round(c * k * 0.25, 1), round(f * k * 0.35, 1), round(kcal * k * 0.9)))
        if not partial:
            rows.append(health.row("water", dt.datetime.combine(d, dt.time(22, 0)).astimezone(), rnd.randint(1400, 2200), "import"))
    store.executemany("INSERT INTO food_items(app, uuid, day, ts, meal, name, amount, energy, protein, carbs, fat, "
                      "fiber, sugar, satfat, sodium) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", food_rows)
    store.set("kcal_goal", 2100)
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
