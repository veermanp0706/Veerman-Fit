"""Oefeningen en het programma met zes niveaus."""

EXERCISES = {
    "pushups": {
        "name": "Push-ups", "kind": "reps",
        "tip": "Handen iets breder dan je schouders, lichaam in één lijn. Zak tot je borst bijna de grond raakt.",
    },
    "squats": {
        "name": "Squats", "kind": "reps",
        "tip": "Voeten op schouderbreedte. Zak tot je bovenbenen horizontaal zijn, knieën boven je tenen, borst omhoog.",
    },
    "plank": {
        "name": "Plank", "kind": "time",
        "tip": "Ellebogen onder je schouders, lichaam in één rechte lijn. Buik aanspannen en rustig blijven ademen.",
    },
    "lunges": {
        "name": "Lunges", "kind": "reps",
        "tip": "Stap naar voren en zak tot beide knieën 90 graden zijn. Wissel af; elke stap telt als één.",
    },
    "burpees": {
        "name": "Burpees", "kind": "reps",
        "tip": "Handen naar de grond, voeten naar achteren in een plank, terug, opstaan en een klein sprongetje.",
    },
    "climbers": {
        "name": "Mountain climbers", "kind": "time",
        "tip": "Vanuit een hoge plank: knieën afwisselend snel naar je borst. Heupen laag en stil houden.",
    },
}

ORDER = ["pushups", "squats", "plank", "lunges", "burpees", "climbers"]

# niveau -> oefening -> (sets, doel per set: herhalingen of seconden)
LEVELS = {
    1: {"pushups": (3, 8),  "squats": (3, 12), "plank": (1, 20), "lunges": (2, 8),  "burpees": (2, 4),  "climbers": (1, 20)},
    2: {"pushups": (3, 12), "squats": (3, 15), "plank": (1, 30), "lunges": (2, 10), "burpees": (2, 6),  "climbers": (1, 25)},
    3: {"pushups": (3, 15), "squats": (3, 20), "plank": (1, 45), "lunges": (2, 12), "burpees": (2, 8),  "climbers": (1, 30)},
    4: {"pushups": (3, 18), "squats": (3, 25), "plank": (2, 60), "lunges": (3, 12), "burpees": (3, 8),  "climbers": (2, 40)},
    5: {"pushups": (4, 18), "squats": (4, 25), "plank": (2, 75), "lunges": (3, 15), "burpees": (3, 10), "climbers": (2, 45)},
    6: {"pushups": (4, 22), "squats": (4, 30), "plank": (2, 90), "lunges": (3, 18), "burpees": (3, 12), "climbers": (2, 60)},
}
MAX_LEVEL = max(LEVELS)
SECONDS_PER_REP = {"pushups": 3, "squats": 3, "lunges": 3, "burpees": 5}


def plan(level):
    level = min(max(int(level), 1), MAX_LEVEL)
    out = []
    for key in ORDER:
        sets, target = LEVELS[level][key]
        ex = EXERCISES[key]
        out.append({"key": key, "name": ex["name"], "kind": ex["kind"], "tip": ex["tip"],
                    "sets": sets, "target": target})
    return out


def minutes(level, rest_s):
    """Geschatte duur in hele minuten, inclusief rust tussen sets."""
    total = 0
    n_sets = 0
    for key, (sets, target) in LEVELS[level].items():
        per_set = target if EXERCISES[key]["kind"] == "time" else target * SECONDS_PER_REP[key]
        total += sets * per_set
        n_sets += sets
    total += (n_sets - 1) * rest_s
    return max(1, round(total / 60))


def targets_met(level, values):
    """values: {oefening: [waarde per set]}. True als alle doelen gehaald zijn."""
    for key, (sets, target) in LEVELS[level].items():
        got = values.get(key, [])
        if len(got) < sets or any(v < target for v in got[:sets]):
            return False
    return True


def describe(level):
    """Korte omschrijving van een niveau, voor het voorstel om op te schuiven."""
    lv = LEVELS[level]
    return "push-ups {}×{}, plank {} s".format(lv["pushups"][0], lv["pushups"][1], lv["plank"][1])
