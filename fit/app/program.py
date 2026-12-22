"""Oefeningenbibliotheek (64 oefeningen zonder hulpmiddelen) en het samenstellen van een training.

Bronnen: US Army FM 7-22 / ATP 7-22.02 (Preparation Drill, Conditioning Drills 1-3, 4 for the Core,
Hip Stability Drill, ACFT) en US Marine Corps-oefeningenlijsten, aangevuld met calisthenics-basis.

Elke oefening heeft een groep, een moeilijkheid (1-5), een soort (herhalingen of tijd) en een
basisdoel voor niveau 3. Het niveau (1-6) schaalt het doel en bepaalt welke moeilijkheden meedoen.
"""
import random

# key: (naam, groep, moeilijkheid, soort, basisdoel, per_kant, uitleg)
_LIB = {
    # --- Duwen ---
    "knee_pushup": ("Knie-push-up", "push", 1, "reps", 15, False, "Knieën op de grond, lichaam in één lijn van knie tot hoofd. Zak tot je borst bijna de grond raakt."),
    "pushups": ("Push-up", "push", 2, "reps", 15, False, "Handen iets breder dan je schouders, lichaam in één lijn. Zak tot je borst bijna de grond raakt."),
    "wide_pushup": ("Brede push-up", "push", 2, "reps", 12, False, "Handen ruim buiten schouderbreedte. Meer borst, minder triceps."),
    "plank_pike": ("Plank naar pike", "push", 2, "reps", 10, False, "Vanuit hoge plank je heupen hoog duwen tot een omgekeerde V, en gecontroleerd terug."),
    "shoulder_taps": ("Schoudertikken", "push", 2, "time", 30, False, "Hoge plank. Tik afwisselend met je hand je andere schouder aan, zonder met je heupen te draaien."),
    "hand_release": ("Hand-release push-up", "push", 3, "reps", 10, False, "Zak helemaal tot de grond, til je handen kort op, en druk jezelf weer omhoog. Uit de ACFT."),
    "diamond_pushup": ("Diamant-push-up", "push", 3, "reps", 10, False, "Handen dicht bij elkaar onder je borst, duimen en wijsvingers raken elkaar. Ellebogen langs je lichaam."),
    "single_leg_pushup": ("Eenbenige push-up", "push", 3, "reps", 8, False, "Push-up met één been van de grond. Wissel elke herhaling van been. Uit Conditioning Drill 1."),
    "pike_pushup": ("Pike push-up", "push", 3, "reps", 8, False, "Heupen hoog in een omgekeerde V. Buig je armen tot je hoofd bijna de grond raakt. Traint je schouders."),
    "t_pushup": ("8-tels T-push-up", "push", 4, "reps", 8, False, "Push-up, en draai daarna in een zijplank met je arm recht omhoog. Wissel van kant. Uit Conditioning Drill 2."),
    "spiderman_pushup": ("Spiderman push-up", "push", 4, "reps", 8, False, "Breng tijdens het zakken je knie naar je elleboog aan dezelfde kant. Wissel elke herhaling."),
    "plyo_pushup": ("Plyo-push-up", "push", 5, "reps", 6, False, "Duw jezelf zo explosief omhoog dat je handen even loskomen. Land zacht met gebogen armen."),
    # --- Benen en billen ---
    "calf_raise": ("Kuitheffen", "legs", 1, "reps", 20, False, "Kom rustig op je tenen, houd even vast en zak gecontroleerd terug."),
    "squats": ("Squat", "legs", 1, "reps", 20, False, "Voeten op schouderbreedte. Zak tot je bovenbenen horizontaal zijn, knieën boven je tenen, borst omhoog."),
    "rear_lunge": ("Achterwaartse lunge", "legs", 1, "reps", 10, True, "Stap naar achteren en zak tot je achterste knie bijna de grond raakt. Uit de Preparation Drill."),
    "bridge": ("Bruggetje", "legs", 1, "reps", 15, False, "Op je rug, knieën gebogen. Duw je heupen omhoog tot je lichaam een rechte lijn is. Uit 4 for the Core."),
    "squat_bender": ("Squat bender", "legs", 2, "reps", 12, False, "Buig voorover met gestrekte benen, kom omhoog en zak door in een squat met je armen naar voren."),
    "lunges": ("Voorwaartse lunge", "legs", 2, "reps", 10, True, "Stap naar voren en zak tot beide knieën 90 graden zijn. Duw jezelf terug."),
    "lateral_lunge": ("Zijwaartse lunge", "legs", 2, "reps", 8, True, "Stap ruim opzij, buig dat been en houd het andere gestrekt. Duw terug naar het midden."),
    "y_squat": ("Y-squat", "legs", 2, "reps", 12, False, "Squat met je armen in een Y boven je hoofd. Houd je borst omhoog. Uit Conditioning Drill 3."),
    "wall_sit": ("Muurzit", "legs", 2, "time", 45, False, "Rug tegen de muur, zak tot je knieën 90 graden zijn en houd vast."),
    "turn_lunge": ("Lunge met draai", "legs", 3, "reps", 8, True, "Lunge, en draai je bovenlichaam met gestrekte armen naar het voorste been. Uit Conditioning Drill 2."),
    "sl_deadlift": ("Eenbenige deadlift", "legs", 3, "reps", 8, True, "Op één been: kantel voorover tot je lichaam en achterste been horizontaal zijn. Uit Conditioning Drill 3."),
    "sl_bridge": ("Eenbenig bruggetje", "legs", 3, "reps", 10, True, "Bruggetje met één been gestrekt in de lucht. Houd je heupen recht."),
    "power_jump": ("Squatsprong", "legs", 3, "reps", 10, False, "Zak in een halve squat en spring explosief omhoog. Land zacht door je knieën. Uit Conditioning Drill 1."),
    "staggered_jump": ("Wisselsprong-squat", "legs", 4, "reps", 10, False, "Squat met één voet voor, spring en wissel in de lucht van voet. Uit Conditioning Drill 3."),
    "frog_jump": ("Kikkersprongen", "legs", 4, "reps", 8, False, "Diepe squat, spring zo ver mogelijk naar voren en land weer in een squat. Spring daarna terug."),
    # --- Core ---
    "quadraplex": ("Quadraplex", "core", 1, "reps", 8, True, "Op handen en knieën: strek je arm en het andere been tegelijk en houd even vast. Uit 4 for the Core."),
    "plank": ("Plank", "core", 2, "time", 45, False, "Ellebogen onder je schouders, lichaam in één rechte lijn. Buik aanspannen en rustig blijven ademen."),
    "side_bridge": ("Zijplank", "core", 2, "time", 30, True, "Op je zij op één elleboog, lichaam in een rechte lijn. Halverwege van kant wisselen. Uit 4 for the Core."),
    "bent_leg_raise": ("Gebogen beenheffen", "core", 2, "reps", 12, False, "Op je rug, knieën 90 graden gebogen. Til je benen tot je bovenbenen verticaal staan. Uit 4 for the Core."),
    "flutter_kicks": ("Flutter kicks", "core", 2, "time", 30, False, "Op je rug, benen gestrekt net boven de grond. Trap snel en klein op en neer. Handen onder je billen."),
    "bicycle": ("Fietsen op de rug", "core", 2, "reps", 20, False, "Handen achter je hoofd, breng je elleboog naar de andere knie terwijl je het andere been strekt."),
    "body_twist": ("Romptwist", "core", 2, "reps", 12, False, "Op je rug, knieën omhoog. Laat je benen gecontroleerd naar links en rechts zakken. Uit de Preparation Drill."),
    "climbers": ("Mountain climbers", "core", 2, "time", 30, False, "Vanuit een hoge plank: knieën afwisselend snel naar je borst. Heupen laag en stil houden."),
    "tuck_twist": ("Leg tuck met twist", "core", 3, "reps", 12, False, "Zittend, steunend op je handen: trek je knieën naar je borst en strek ze weer. Uit Conditioning Drill 1."),
    "hollow_hold": ("Hollow hold", "core", 3, "time", 30, False, "Op je rug: schouders en benen net los van de grond, onderrug in de grond gedrukt. Houd vast."),
    "leg_levers": ("Beenheffen", "core", 3, "reps", 10, False, "Op je rug met gestrekte benen. Til ze tot verticaal en laat ze langzaam zakken tot net boven de grond."),
    "v_up": ("V-up", "core", 4, "reps", 10, False, "Plat op je rug, kom tegelijk met bovenlichaam en benen omhoog en reik naar je tenen. Uit Conditioning Drill 1."),
    # --- Rug en houding ---
    "superman": ("Superman", "back", 1, "reps", 12, False, "Op je buik: til armen, borst en benen tegelijk een stukje op en houd even vast."),
    "prone_row": ("Prone row", "back", 1, "reps", 12, False, "Op je buik, armen naar voren. Trek je ellebogen naar achteren en knijp je schouderbladen samen. Uit de Preparation Drill."),
    "swimmer": ("Zwemmer", "back", 2, "time", 30, False, "Op je buik: til afwisselend je arm en het andere been op, alsof je zwemt. Uit Conditioning Drill 2."),
    "ytw": ("Y-T-W", "back", 2, "reps", 8, False, "Op je buik: til je armen op in een Y, daarna een T en daarna een W. Dat is één ronde."),
    "snow_angel": ("Omgekeerde sneeuwengel", "back", 2, "reps", 10, False, "Op je buik, armen net los van de grond. Beweeg ze langzaam van je heupen naar boven je hoofd en terug."),
    "back_widow": ("Back widow", "back", 1, "reps", 12, False, "Op je rug, knieën gebogen, ellebogen naast je lichaam. Duw je ellebogen in de grond zodat je bovenrug loskomt, houd even vast en zak terug."),
    "w_raise": ("W-raise", "back", 1, "reps", 12, False, "Op je buik, ellebogen gebogen in een W naast je schouders. Til armen en borst een stukje op en knijp je schouderbladen samen."),
    "good_morning": ("Good morning", "back", 2, "reps", 15, False, "Staand, handen achter je hoofd, knieën licht gebogen. Kantel met een rechte rug voorover tot bijna horizontaal en kom terug."),
    "reverse_plank": ("Omgekeerde plank", "back", 3, "time", 30, False, "Zittend, handen achter je heupen. Duw je heupen omhoog tot je lichaam een rechte lijn is van schouders tot hielen en houd vast."),
    # --- Conditie ---
    "half_jacks": ("Halve jacks", "cardio", 1, "reps", 25, False, "Spring je voeten uit elkaar en breng je armen tot schouderhoogte. Uit Conditioning Drill 2."),
    "jumping_jacks": ("Jumping jacks", "cardio", 1, "reps", 30, False, "Spring je voeten uit elkaar en klap je handen boven je hoofd. Terug en herhalen."),
    "high_knees": ("Hoge knieën", "cardio", 2, "time", 30, False, "Ren op de plaats en breng je knieën tot heuphoogte. Armen bewegen mee."),
    "straddle_run": ("Straddle run", "cardio", 2, "reps", 20, False, "Ren op de plaats met grote passen naar voren en achteren. Uit Conditioning Drill 3."),
    "crab_walk": ("Krabloop", "cardio", 2, "time", 30, False, "Zittend op handen en voeten, heupen omhoog. Loop op handen en voeten naar voren en terug."),
    "half_squat_laterals": ("Half-squat zijwaarts", "cardio", 3, "reps", 12, False, "Blijf in een halve squat en stap snel zijwaarts, heen en weer. Uit Conditioning Drill 3."),
    "speed_skaters": ("Speed skaters", "cardio", 3, "reps", 16, False, "Spring zijwaarts op één been en zet het andere achter je, als een schaatser. Wissel van kant."),
    "march": ("Marcheren met hoge knieën", "cardio", 2, "time", 40, False, "Stevig marcheren op de plaats: knie tot heuphoogte en armen actief mee. Zonder te springen, dus stil."),
    "stepback_burpee": ("Burpee zonder sprong", "cardio", 2, "reps", 8, False, "Handen naar de grond, stap één voor één naar achteren in een plank, stap terug en kom rustig omhoog. Stil."),
    "bear_crawl": ("Beerloop", "cardio", 3, "time", 30, False, "Op handen en voeten met je knieën net boven de grond. Kruip naar voren en achteren."),
    "burpees": ("Burpee", "cardio", 3, "reps", 8, False, "Handen naar de grond, voeten naar achteren in een plank, terug, opstaan en een klein sprongetje."),
    "tuck_jump": ("Tuck jump", "cardio", 4, "reps", 8, False, "Spring recht omhoog en trek je knieën naar je borst. Land zacht. Uit Conditioning Drill 3."),
    "eight_count": ("8-tels body builder", "cardio", 4, "reps", 6, False, "Squat, plank, push-up, terug naar plank, squat en opstaan. Een klassieker van de mariniers."),
    # --- Stabiliteit ---
    "lateral_leg_raise": ("Zijwaarts beenheffen", "stability", 1, "reps", 10, True, "Op je zij op je elleboog. Til je bovenste been gestrekt op en laat het langzaam zakken. Uit de Hip Stability Drill."),
    "leg_over": ("Been-over", "stability", 1, "reps", 8, True, "Op je rug, armen opzij. Zwaai één gestrekt been omhoog en over naar de andere kant. Uit de Hip Stability Drill."),
    "fire_hydrant": ("Fire hydrant", "stability", 1, "reps", 10, True, "Op handen en knieën: til je gebogen knie opzij tot heuphoogte en zak weer. Uit de oefeningen van de mariniers."),
}

# Oefeningen met springen of rennen op de plaats (hoorbaar voor de buren of het gezin)
JUMPS = {"plyo_pushup", "power_jump", "staggered_jump", "frog_jump", "half_jacks", "jumping_jacks", "high_knees",
         "straddle_run", "speed_skaters", "burpees", "tuck_jump"}
# Bewegingspatroon van de beenoefeningen, zodat een benendag squat, lunge, heup en explosief/kuit afwisselt
LEG_PATTERN = {"squats": "squat", "y_squat": "squat", "wall_sit": "squat", "squat_bender": "squat",
               "lunges": "lunge", "rear_lunge": "lunge", "turn_lunge": "lunge", "lateral_lunge": "lunge",
               "bridge": "hinge", "sl_bridge": "hinge", "sl_deadlift": "hinge",
               "calf_raise": "power", "power_jump": "power", "staggered_jump": "power", "frog_jump": "power"}

EXERCISES = {k: {"key": k, "name": v[0], "group": v[1], "level": v[2], "kind": v[3], "base": v[4],
                 "per_side": v[5], "tip": v[6], "jump": k in JUMPS, "pattern": LEG_PATTERN.get(k)}
             for k, v in _LIB.items()}

GROUPS = {"push": "Duwen", "legs": "Benen", "core": "Core", "back": "Rug", "cardio": "Conditie", "stability": "Stabiliteit"}

# Drie-daagse cyclus (vanaf 0.5.0): elke spiergroep 2-3× per week met minstens 48 uur rust,
# duwen en rug ongeveer 1 op 1. Een slot is een groep of "groep:patroon".
# volgorde wisselt spiergroepen af: dezelfde groep komt nooit twee keer achter elkaar
DAY_TYPES = {
    "U": {"name": "Bovenlijf", "slots": ["push", "back", "push", "back", "core", "stability"], "anchor": "pushups"},
    "L": {"name": "Benen", "slots": ["legs:squat", "legs:hinge", "core", "legs:lunge", "legs:power", "stability"],
          "anchor": "squats"},
    "K": {"name": "Core en conditie", "slots": ["core", "cardio", "core", "back", "core", "cardio"], "anchor": "plank"},
    # oude dagtypes, alleen om eerdere trainingen te kunnen tonen
    "A": {"name": "Duwen en core", "slots": [], "anchor": None},
    "B": {"name": "Benen en conditie", "slots": [], "anchor": None},
    "C": {"name": "Rug, core en stabiliteit", "slots": [], "anchor": None},
    "D": {"name": "Drill-dag", "slots": [], "anchor": None},
}
ROTATION = ["U", "L", "K"]
WEEKLY_TARGET = {"push": 10, "back": 10, "legs": 10, "core": 10, "cardio": 6}  # sets per 7 dagen

DRILLS = [
    ("Conditioning Drill 1", ["power_jump", "v_up", "climbers", "tuck_twist", "single_leg_pushup"]),
    ("Conditioning Drill 2", ["turn_lunge", "bicycle", "half_jacks", "swimmer", "t_pushup"]),
    ("4 for the Core + heupstabiliteit", ["bent_leg_raise", "side_bridge", "bridge", "quadraplex", "lateral_leg_raise", "leg_over"]),
    ("Conditioning Drill 3", ["y_squat", "sl_deadlift", "staggered_jump", "half_squat_laterals", "frog_jump", "tuck_jump"]),
]

MAX_LEVEL = 6
LEVEL_FACTOR = {1: 0.6, 2: 0.8, 3: 1.0, 4: 1.2, 5: 1.4, 6: 1.6}
LEVEL_SETS = {1: 2, 2: 2, 3: 3, 4: 3, 5: 3, 6: 4}
# moeilijkheid van de oefeningen per niveau: vooral op of net boven je niveau (makkelijker alleen als niets past)
DIFF_RANGE = {1: (1, 2), 2: (2, 3), 3: (3, 4), 4: (3, 5), 5: (4, 5), 6: (4, 5)}
SECONDS_PER_REP = {"burpees": 5, "eight_count": 7, "t_pushup": 5, "ytw": 6, "stepback_burpee": 6}
LEGACY = {  # oude vaste niveaus (v0.1/0.2), alleen om oude trainingen te beoordelen
    1: {"pushups": (3, 8), "squats": (3, 12), "plank": (1, 20), "lunges": (2, 8), "burpees": (2, 4), "climbers": (1, 20)},
    2: {"pushups": (3, 12), "squats": (3, 15), "plank": (1, 30), "lunges": (2, 10), "burpees": (2, 6), "climbers": (1, 25)},
    3: {"pushups": (3, 15), "squats": (3, 20), "plank": (1, 45), "lunges": (2, 12), "burpees": (2, 8), "climbers": (1, 30)},
    4: {"pushups": (3, 18), "squats": (3, 25), "plank": (2, 60), "lunges": (3, 12), "burpees": (3, 8), "climbers": (2, 40)},
    5: {"pushups": (4, 18), "squats": (4, 25), "plank": (2, 75), "lunges": (3, 15), "burpees": (3, 10), "climbers": (2, 45)},
    6: {"pushups": (4, 22), "squats": (4, 30), "plank": (2, 90), "lunges": (3, 18), "burpees": (3, 12), "climbers": (2, 60)},
}


def clamp_level(level):
    return min(max(int(level), 1), MAX_LEVEL)


def target(key, level):
    """Doel op jouw niveau. Een oefening die makkelijker is dan je niveau krijgt ~20% meer per niveau verschil,
    een zwaardere ~20% minder (tussen 0,6× en 1,8×)."""
    ex = EXERCISES[key]
    level = clamp_level(level)
    rel = min(1.8, max(0.6, 1 + 0.2 * (level - ex["level"])))
    raw = ex["base"] * LEVEL_FACTOR[level] * rel
    if ex["kind"] == "time":
        return max(10, int(round(raw / 5.0)) * 5)
    return max(3, int(round(raw)))


def progress(kind, base, prev_target, prev_values):
    """Doel dat met je meegroeit: vorige keer alle sets gehaald → ~10% meer (minstens 1 herhaling of 5 s);
    niet gehaald → hetzelfde doel als vorige keer. Nooit lager dan het doel van je niveau, nooit meer dan 2×."""
    if not prev_target or not prev_values:
        return base
    if min(prev_values) >= prev_target:
        step = 5 if kind == "time" else 1
        new = max(prev_target * 1.1, prev_target + step)
        new = int(-(-new // 5) * 5) if kind == "time" else int(-(-new // 1))
    else:
        new = prev_target
    return int(min(max(base, new), base * 2))


def item(key, level, sets=None):
    ex = EXERCISES[key]
    return {"key": key, "name": ex["name"], "group": ex["group"], "kind": ex["kind"], "tip": ex["tip"], "jump": ex["jump"],
            "per_side": ex["per_side"], "sets": sets or LEVEL_SETS[clamp_level(level)],
            "target": target(key, level)}


def _fits(e, slot, quiet):
    group, _, pattern = slot.partition(":")
    return e["group"] == group and (not pattern or e["pattern"] == pattern) and not (quiet and e["jump"])


def _pool(slot, level, exclude, quiet=False):
    lo, hi = DIFF_RANGE[clamp_level(level)]
    return [k for k, e in EXERCISES.items() if _fits(e, slot, quiet) and lo <= e["level"] <= hi and k not in exclude]


def _pick(slot, level, chosen, recent, rng, quiet):
    """Kies een oefening voor een slot: liefst op niveau en niet recent gedaan; anders steeds ruimer zoeken."""
    group = slot.split(":")[0]
    for pool in (_pool(slot, level, set(chosen) | set(recent), quiet), _pool(slot, level, set(chosen), quiet),
                 [k for k, e in EXERCISES.items() if _fits(e, slot, quiet) and k not in chosen],
                 _pool(group, level, set(chosen) | set(recent), quiet),
                 [k for k, e in EXERCISES.items() if _fits(e, group, quiet) and k not in chosen]):
        if pool:
            return rng.choice(pool)
    return None


def generate(level, day_type, recent=(), anchor_due=False, drill_index=0, rng=None, rest_s=30, quiet=False):
    """Stelt de oefeningen voor één training samen.
    recent: oefeningen uit de laatste trainingen (worden overgeslagen als er alternatieven zijn).
    quiet: geen spring- of renoefeningen."""
    rng = rng or random.Random()
    level = clamp_level(level)
    spec = DAY_TYPES[day_type]
    chosen, slots = [], list(spec["slots"])
    if level >= 3:   # stabiliteitsoefeningen zijn allemaal licht: vanaf niveau 3 een extra core (of rug na core)
        slots = [("back" if i and slots[i - 1] == "core" else "core") if sl == "stability" else sl
                 for i, sl in enumerate(slots)]
    if anchor_due and spec["anchor"]:
        a = EXERCISES[spec["anchor"]]
        for i, slot in enumerate(slots):
            if _fits(a, slot, quiet):
                chosen.append((i, spec["anchor"]))
                break
    taken = {i for i, _ in chosen}
    for i, slot in enumerate(slots):
        if i in taken:
            continue
        k = _pick(slot, level, [k for _, k in chosen], recent, rng, quiet)
        if k:
            chosen.append((i, k))
    chosen.sort()
    plan = {"day": day_type, "day_name": spec["name"], "quiet": bool(quiet),
            "exercises": [item(k, level) for _, k in chosen]}
    return fit_duration(plan, rest_s)


MIN_MINUTES, MAX_MINUTES = 12, 15
PLAN_VERSION = 4


def _ex_seconds(e):
    per = e["target"] if e["kind"] == "time" else e["target"] * SECONDS_PER_REP.get(e["key"], 3)
    if e.get("per_side") and e["kind"] == "reps":
        per *= 2
    return per


def fit_duration(plan, rest_s, lo=MIN_MINUTES, hi=MAX_MINUTES):
    """Past het aantal sets aan tot de training tussen lo en hi minuten duurt.
    Eerst sets weghalen bij de langste oefeningen (minimaal 2, zo nodig 1); te kort: sets erbij (max 4)."""
    ex = plan["exercises"]
    seconds = lambda: sum(e["sets"] * _ex_seconds(e) for e in ex) + max(0, sum(e["sets"] for e in ex) - 1) * rest_s
    for floor in (2, 1):
        while seconds() > hi * 60:
            cands = [e for e in ex if e["sets"] > floor]
            if not cands:
                break
            max(cands, key=lambda e: (e["sets"], _ex_seconds(e)))["sets"] -= 1
    while seconds() < lo * 60:
        cands = [e for e in ex if e["sets"] < 4]
        if not cands:
            break
        e = min(cands, key=lambda e: (e["sets"], _ex_seconds(e)))
        e["sets"] += 1
        if seconds() > hi * 60:
            e["sets"] -= 1
            break
    plan["v"] = PLAN_VERSION
    return plan


def alternatives(plan, index, level, quiet=False, any_group=False):
    """Oefeningen waarmee je de oefening op positie index kunt wisselen, de beste keuzes eerst."""
    current = plan["exercises"][index]
    in_plan = {e["key"] for e in plan["exercises"]}
    lo, hi = DIFF_RANGE[clamp_level(level)]
    out = []
    for k, e in EXERCISES.items():
        if k in in_plan or (not any_group and e["group"] != current["group"]):
            continue
        out.append({"key": k, "name": e["name"], "group": e["group"], "kind": e["kind"], "jump": e["jump"],
                    "per_side": e["per_side"], "target": target(k, level), "on_level": lo <= e["level"] <= hi})
    out.sort(key=lambda a: (a["group"] != current["group"], quiet and a["jump"], not a["on_level"], a["name"]))
    return out


def swap(plan, index, level, recent=(), rng=None, rest_s=30, key=None, quiet=False):
    """Vervangt de oefening op positie index: door `key` als die gegeven is, anders door een willekeurige uit
    dezelfde groep (stil als quiet)."""
    rng = rng or random.Random()
    current = plan["exercises"][index]
    in_plan = {e["key"] for e in plan["exercises"]}
    if key:
        if key not in EXERCISES or key in in_plan:
            raise ValueError("die oefening kan hier niet")
        new_key = key
    else:
        group = current["group"]
        pool = _pool(group, level, in_plan | set(recent), quiet) or _pool(group, level, in_plan, quiet) or \
            [k for k, e in EXERCISES.items() if _fits(e, group, quiet) and k not in in_plan]
        if not pool:
            return plan
        new_key = rng.choice(pool)
    new = item(new_key, level, sets=current["sets"])
    plan = dict(plan, exercises=list(plan["exercises"]))
    plan["exercises"][index] = new
    return fit_duration(plan, rest_s)


def make_quiet(plan, level, recent=(), rng=None, rest_s=30):
    """Vervangt alle springoefeningen in een plan door stille uit dezelfde groep."""
    for i, e in enumerate(plan["exercises"]):
        if EXERCISES.get(e["key"], {}).get("jump"):
            plan = swap(plan, i, level, recent, rng, rest_s, quiet=True)
    return dict(plan, quiet=True)


def minutes(plan, rest_s):
    total = sum(e["sets"] * _ex_seconds(e) for e in plan["exercises"])
    total += max(0, sum(e["sets"] for e in plan["exercises"]) - 1) * rest_s
    return max(1, round(total / 60))


def targets_met(plan_exercises, values):
    """values: {oefening: [waarde per set]}."""
    for e in plan_exercises:
        got = values.get(e["key"], [])
        if len(got) < e["sets"] or any(v < e["target"] for v in got[:e["sets"]]):
            return False
    return True


def legacy_plan(level):
    lv = LEGACY[clamp_level(level)]
    return [{"key": k, "sets": s, "target": t} for k, (s, t) in lv.items()]


def describe(level):
    return "push-ups {}×{}, plank {} s".format(LEVEL_SETS[clamp_level(level)], target("pushups", level), target("plank", level))
