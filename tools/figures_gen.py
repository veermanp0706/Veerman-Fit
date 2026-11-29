#!/usr/bin/env python3
"""Genereert fit/app/static/figures-data.js: geanimeerde stokfiguren voor alle oefeningen.

Eén skelet met vaste segmentlengtes. Een houding bestaat uit absolute hoeken per segment
(0 = recht omlaag, 90 = naar voren/rechts, 180 = recht omhoog, -90 = naar achteren/links) en
een 'pin': het lichaamspunt dat op een vaste plek staat (bv. de tenen op de grond). Met 'solve'
draait een groep hoeken mee tot een tweede punt op de juiste hoogte staat (bv. handen op de grond).

    python3 tools/figures_gen.py            -> schrijft figures-data.js
    python3 tools/figures_gen.py --check    -> meldt punten die onder de grond zakken
"""
import json
import math
import os
import sys

GROUND = 122
L = {"torso": 38, "neck": 6, "head": 8, "ua": 20, "fa": 19, "th": 25, "sh": 25, "ft": 9}

BASE = {"t": 180, "nk": 0, "uaN": 0, "faN": 0, "uaF": 0, "faF": 0,
        "thN": 0, "shN": 0, "ftN": 90, "thF": 0, "shF": 0, "ftF": 90}


def d(a, n):
    r = math.radians(a)
    return (math.sin(r) * n, math.cos(r) * n)


def add(p, v):
    return (p[0] + v[0], p[1] + v[1])


def joints(p):
    H = (0.0, 0.0)
    S = add(H, d(p["t"], L["torso"]))
    nt = add(S, d(p["t"] + p["nk"], L["neck"]))
    head = add(S, d(p["t"] + p["nk"], L["neck"] + L["head"]))
    j = {"H": H, "S": S, "neck": nt, "head": head}
    for s in "NF":
        e = add(S, d(p["ua" + s], L["ua"]))
        j["elbow" + s] = e
        j["hand" + s] = add(e, d(p["fa" + s], L["fa"]))
        k = add(H, d(p["th" + s], L["th"]))
        j["knee" + s] = k
        a = add(k, d(p["sh" + s], L["sh"]))
        j["ankle" + s] = a
        j["toe" + s] = add(a, d(p["ft" + s], L["ft"]))
    return j


def place(p):
    j = joints(p)
    name, x, y = p["pin"]
    dx, dy = x - j[name][0], y - j[name][1]
    return {k: (v[0] + dx, v[1] + dy) for k, v in j.items()}


def solve(p):
    """Draai de genoemde hoeken met dezelfde delta tot joint op hoogte y staat."""
    if "solve" not in p:
        return p
    joint, y, params = p["solve"]
    lo, hi = -60.0, 60.0

    def err(delta):
        q = dict(p)
        for k in params:
            q[k] = p[k] + delta
        return place(q)[joint][1] - y

    # zoek een interval met tekenwisseling
    steps = [lo + i * 2 for i in range(61)]
    vals = [err(s) for s in steps]
    best = min(range(len(steps)), key=lambda i: abs(vals[i]))
    for i in range(len(steps) - 1):
        if vals[i] == 0 or vals[i] * vals[i + 1] < 0:
            a, b = steps[i], steps[i + 1]
            for _ in range(40):
                m = (a + b) / 2
                if err(a) * err(m) <= 0:
                    b = m
                else:
                    a = m
            best_delta = (a + b) / 2
            break
    else:
        best_delta = steps[best]
    q = dict(p)
    for k in params:
        q[k] = p[k] + best_delta
    return q


def P(**kw):
    p = dict(BASE)
    p.update(kw)
    return p


def frame(p):
    p = solve(p)
    j = place(p)
    f = lambda *names: " ".join("{:.1f},{:.1f}".format(*j[n]) for n in names)
    return {
        "lines": [
            f("H", "kneeF", "ankleF", "toeF"),
            f("S", "elbowF", "handF"),
            f("H", "S", "neck"),
            f("H", "kneeN", "ankleN", "toeN"),
            f("S", "elbowN", "handN"),
        ],
        "head": [round(j["head"][0], 1), round(j["head"][1], 1)],
        "_j": j,
    }


# ---------------------------------------------------------------------------
# Basishoudingen
# ---------------------------------------------------------------------------
FOOT = ("toeN", 132, GROUND)

def STAND(**kw):
    base = dict(pin=FOOT, uaN=10, faN=14, uaF=-6, faF=-2)
    base.update(kw)
    return P(**base)

def SQUAT(depth=1.0, **kw):
    """Squat; depth 1 = bovenbenen horizontaal."""
    th = 85 * depth
    base = dict(t=180 - 35 * depth, thN=th, thF=th, shN=-20 * depth, shF=-20 * depth, pin=FOOT)
    base.update(kw)
    return P(**base)

# Buikligging-familie (hoofd rechts). Tenen vast, lichaam draait tot handen/ellebogen op de grond.
PRONE_PIN = ("toeN", 52, GROUND)
BODY = ["t", "thN", "thF", "shN", "shF"]

def PLANK_HIGH(**kw):
    p = P(t=116, thN=-64, thF=-64, shN=-64, shF=-64, ftN=5, ftF=5, uaN=0, faN=0, uaF=0, faF=0,
          pin=PRONE_PIN, solve=("handN", GROUND, BODY))
    p.update(kw)
    return p

def PUSH_DOWN(**kw):
    p = P(t=104, thN=-76, thF=-76, shN=-76, shF=-76, ftN=5, ftF=5, uaN=-70, faN=25, uaF=-70, faF=25,
          pin=PRONE_PIN, solve=("handN", GROUND, BODY))
    p.update(kw)
    return p

def PLANK_ELBOW(**kw):
    p = P(t=100, thN=-80, thF=-80, shN=-80, shF=-80, ftN=5, ftF=5, uaN=0, faN=90, uaF=0, faF=90,
          pin=PRONE_PIN, solve=("elbowN", GROUND, BODY))
    p.update(kw)
    return p

# Ruglig (hoofd links, voeten rechts), heupen op de grond
SUP_PIN = ("H", 125, GROUND - 5)

def SUPINE(**kw):
    p = P(t=-90, thN=90, thF=90, shN=90, shF=90, ftN=180, ftF=180, uaN=-90, faN=-90, uaF=-90, faF=-90,
          pin=SUP_PIN)
    p.update(kw)
    return p

ARMS_FLOOR = dict(uaN=90, faN=90, uaF=90, faF=90)

# Buikligging plat (hoofd rechts)
FLAT_PIN = ("H", 110, GROUND - 5)

def PRONE_FLAT(**kw):
    p = P(t=90, thN=-90, thF=-90, shN=-90, shF=-90, ftN=-170, ftF=-170, uaN=95, faN=95, uaF=95, faF=95,
          pin=FLAT_PIN)
    p.update(kw)
    return p

# Handen en knieën (hoofd rechts)
def ALL_FOURS(**kw):
    p = P(t=92, uaN=0, faN=0, uaF=0, faF=0, thN=0, thF=0, shN=-90, shF=-90, ftN=-90, ftF=-90,
          pin=("kneeN", 100, GROUND), solve=("handN", GROUND, ["t"]))
    p.update(kw)
    return p


# ---------------------------------------------------------------------------
# Oefeningen: frames + timing. "hold" = herhaal vorige houding.
# ---------------------------------------------------------------------------
def seq(dur, *frames, times=None):
    n = len(frames)
    if times is None:
        times = [round(i / (n - 1), 3) for i in range(n)]
    return {"dur": dur, "frames": list(frames), "times": times}


def updown(a, b, dur=2.4):
    return seq(dur, a, b, b, a, a, times=[0, 0.4, 0.5, 0.9, 1])


FIG = {}

# --- Duwen -----------------------------------------------------------------
FIG["pushups"] = updown(PLANK_HIGH(), PUSH_DOWN())
FIG["knee_pushup"] = updown(
    PLANK_HIGH(thN=-30, thF=-30, shN=-100, shF=-100, ftN=-100, ftF=-100, pin=("kneeN", 95, GROUND),
               solve=("handN", GROUND, ["t", "thN", "thF"])),
    PUSH_DOWN(thN=-55, thF=-55, shN=-100, shF=-100, ftN=-100, ftF=-100, pin=("kneeN", 95, GROUND),
              solve=("handN", GROUND, ["t", "thN", "thF"])))
FIG["wide_pushup"] = updown(PLANK_HIGH(uaF=-14, faF=-14), PUSH_DOWN(uaN=-80, faN=10, uaF=-95, faF=-5))
FIG["diamond_pushup"] = updown(PLANK_HIGH(uaN=8, faN=8, uaF=8, faF=8), PUSH_DOWN(uaN=-55, faN=40, uaF=-55, faF=40))
BODY_N = ["t", "thN", "shN"]   # lichaam draait, alleen het steunbeen (nabij) draait mee
BODY_F = ["t", "thF", "shF"]
FIG["single_leg_pushup"] = updown(PLANK_HIGH(thF=-100, shF=-100, ftF=-170, solve=("handN", GROUND, BODY_N)),
                                  PUSH_DOWN(thF=-108, shF=-108, ftF=-170, solve=("handN", GROUND, BODY_N)))
FIG["hand_release"] = seq(3.0, PLANK_HIGH(), PUSH_DOWN(),
                          PLANK_HIGH(t=95, thN=-85, thF=-85, shN=-85, shF=-85, uaN=-100, faN=-150, uaF=-100, faF=-150,
                                     solve=("S", GROUND - 6, BODY)),
                          PUSH_DOWN(), PLANK_HIGH(), times=[0, 0.3, 0.5, 0.75, 1])
FIG["plank_pike"] = updown(
    PLANK_HIGH(),
    P(t=40, uaN=40, faN=40, uaF=40, faF=40, thN=-35, thF=-35, shN=-35, shF=-35, ftN=5, ftF=5,
      pin=PRONE_PIN, solve=("handN", GROUND, ["t", "uaN", "faN", "uaF", "faF"])), dur=3.0)
FIG["pike_pushup"] = updown(
    P(t=40, uaN=40, faN=40, uaF=40, faF=40, thN=-35, thF=-35, shN=-35, shF=-35, ftN=5, ftF=5,
      pin=PRONE_PIN, solve=("handN", GROUND, ["t", "uaN", "faN", "uaF", "faF"])),
    P(t=55, uaN=-30, faN=60, uaF=-30, faF=60, thN=-35, thF=-35, shN=-35, shF=-35, ftN=5, ftF=5,
      pin=PRONE_PIN, solve=("handN", GROUND, ["t"])))
FIG["shoulder_taps"] = seq(2.0, PLANK_HIGH(), PLANK_HIGH(uaN=-130, faN=150, solve=("handF", GROUND, BODY)), PLANK_HIGH(),
                           PLANK_HIGH(uaN=0, faN=0, uaF=-130, faF=150), PLANK_HIGH(), times=[0, 0.25, 0.5, 0.75, 1])
FIG["t_pushup"] = seq(3.4, PLANK_HIGH(), PUSH_DOWN(), PLANK_HIGH(), PLANK_HIGH(uaN=180, faN=180, nk=40, solve=("handF", GROUND, BODY)),
                      PLANK_HIGH(), times=[0, 0.25, 0.5, 0.75, 1])
FIG["spiderman_pushup"] = seq(2.8, PLANK_HIGH(),
                              PUSH_DOWN(thN=75, shN=-75, ftN=-30, pin=("toeF", 52, GROUND), solve=("handN", GROUND, BODY_F)),
                              PLANK_HIGH(),
                              PUSH_DOWN(thF=75, shF=-75, ftF=-30, solve=("handN", GROUND, BODY_N)),
                              PLANK_HIGH(), times=[0, 0.25, 0.5, 0.75, 1])
FIG["plyo_pushup"] = seq(1.8, PLANK_HIGH(), PUSH_DOWN(),
                         PLANK_HIGH(uaN=-10, faN=-10, uaF=-10, faF=-10, solve=("handN", GROUND - 14, BODY)),
                         PLANK_HIGH(), times=[0, 0.4, 0.65, 1])

# --- Benen -----------------------------------------------------------------
FIG["squats"] = updown(STAND(), SQUAT(uaN=90, faN=90, uaF=90, faF=90), dur=2.6)
FIG["squat_bender"] = seq(3.2, STAND(), STAND(t=100, uaN=-5, faN=-5, uaF=-5, faF=-5),
                          SQUAT(uaN=90, faN=90, uaF=90, faF=90), STAND(), times=[0, 0.3, 0.7, 1])
FIG["y_squat"] = updown(STAND(uaN=145, faN=145, uaF=135, faF=135),
                        SQUAT(uaN=150, faN=150, uaF=140, faF=140), dur=2.6)
FIG["wall_sit"] = seq(3.0, P(t=180, thN=90, thF=90, shN=0, shF=0, uaN=90, faN=90, uaF=90, faF=90, pin=FOOT),
                      P(t=180, thN=92, thF=92, shN=0, shF=0, uaN=92, faN=92, uaF=92, faF=92, pin=FOOT),
                      P(t=180, thN=90, thF=90, shN=0, shF=0, uaN=90, faN=90, uaF=90, faF=90, pin=FOOT))
FIG["wall_sit"]["deco"] = [[96, 20, 96, GROUND]]
FIG["calf_raise"] = updown(STAND(), STAND(ftN=35, ftF=35), dur=1.8)
LUNGE = dict(t=180, thN=80, shN=-5, thF=-25, shF=-95, ftF=-15)
FIG["lunges"] = updown(P(pin=("toeF", 100, GROUND), ftF=90),
                       P(pin=("toeF", 100, GROUND), **LUNGE, uaN=10, uaF=-10), dur=2.6)
FIG["rear_lunge"] = updown(STAND(), P(pin=FOOT, **LUNGE, uaN=10, uaF=-10), dur=2.6)
FIG["turn_lunge"] = seq(3.2, STAND(), P(pin=FOOT, **LUNGE, uaN=90, faN=90, uaF=-90, faF=-90),
                        P(pin=FOOT, **LUNGE, uaN=-80, faN=-80, uaF=80, faF=80), STAND(), times=[0, 0.35, 0.65, 1])
FIG["sl_deadlift"] = updown(STAND(), STAND(t=95, thF=-95, shF=-95, ftF=-170, uaN=-5, faN=-5, uaF=-5, faF=-5), dur=3.0)
FIG["power_jump"] = seq(2.4, STAND(), SQUAT(0.8, uaN=-50, faN=-50, uaF=-50, faF=-50),
                        STAND(uaN=150, faN=150, uaF=165, faF=165, ftN=20, ftF=20, pin=("toeN", 132, GROUND - 18)),
                        SQUAT(0.8, uaN=-50, faN=-50, uaF=-50, faF=-50), STAND(), times=[0, 0.3, 0.5, 0.7, 1])
STAG = dict(t=165, thN=70, shN=-15, thF=-10, shF=-60, ftF=30)
STAG2 = dict(t=165, thF=70, shF=-15, thN=-10, shN=-60, ftN=30)
FIG["staggered_jump"] = seq(2.6, P(pin=("toeF", 120, GROUND), **STAG, uaN=-40, uaF=40),
                            P(pin=("toeF", 120, GROUND - 16), t=180, thN=20, shN=10, thF=-15, shF=-20, ftF=60, uaN=150, uaF=150, faN=150, faF=150),
                            P(pin=("toeN", 120, GROUND), **STAG2, uaN=40, uaF=-40),
                            P(pin=("toeN", 120, GROUND - 16), t=180, thF=20, shF=10, thN=-15, shN=-20, ftN=60, uaN=150, uaF=150, faN=150, faF=150),
                            P(pin=("toeF", 120, GROUND), **STAG, uaN=-40, uaF=40), times=[0, 0.25, 0.5, 0.75, 1])
FROG = dict(uaN=20, faN=20, uaF=20, faF=20)
FIG["frog_jump"] = seq(2.8, SQUAT(1.1, **FROG, pin=("toeN", 105, GROUND)),
                       STAND(uaN=150, faN=150, uaF=150, faF=150, ftN=30, ftF=30, pin=("toeN", 130, GROUND - 16)),
                       SQUAT(1.1, **FROG, pin=("toeN", 150, GROUND)),
                       STAND(uaN=150, faN=150, uaF=150, faF=150, ftN=30, ftF=30, pin=("toeN", 130, GROUND - 16)),
                       SQUAT(1.1, **FROG, pin=("toeN", 105, GROUND)), times=[0, 0.25, 0.5, 0.75, 1])
FIG["lateral_lunge"] = updown(  # vooraanzicht
    P(thN=18, thF=-18, shN=18, shF=-18, ftN=90, ftF=-90, uaN=15, uaF=-15, pin=("toeF", 80, GROUND)),
    P(t=170, thN=75, shN=-5, thF=-50, shF=-50, ftN=90, ftF=-90, uaN=70, faN=70, uaF=60, faF=60, pin=("toeF", 80, GROUND)), dur=2.8)
BR_DOWN = SUPINE(thN=125, thF=125, shN=28, shF=28, ftN=90, ftF=90, uaN=95, faN=95, uaF=95, faF=95)
BR_UP = P(t=-70, thN=100, thF=100, shN=5, shF=5, ftN=90, ftF=90, uaN=95, faN=95, uaF=95, faF=95,
          pin=("S", 125 - 38, GROUND - 5))
BR_DOWN["pin"] = ("S", 125 - 38, GROUND - 5)
FIG["bridge"] = updown(BR_DOWN, BR_UP, dur=2.6)
FIG["sl_bridge"] = updown(dict(BR_DOWN, thF=150, shF=150), dict(BR_UP, thF=125, shF=125), dur=2.6)

# --- Core ------------------------------------------------------------------
FIG["plank"] = seq(3.2, PLANK_ELBOW(), PLANK_ELBOW(t=101, solve=("elbowN", GROUND, BODY)), PLANK_ELBOW())
FIG["side_bridge"] = seq(3.2, PLANK_ELBOW(uaF=170, faF=170, ftN=90, ftF=90),
                         PLANK_ELBOW(uaF=175, faF=175, ftN=90, ftF=90, thN=-75, thF=-75), PLANK_ELBOW(uaF=170, faF=170, ftN=90, ftF=90))
CL_N = PLANK_HIGH(thN=45, shN=-85, ftN=-20, pin=("toeF", 52, GROUND), solve=("handN", GROUND, ["t", "thF", "shF"]))
CL_F = PLANK_HIGH(thF=45, shF=-85, ftF=-20, solve=("handN", GROUND, ["t", "thN", "shN"]))
FIG["climbers"] = seq(0.9, CL_N, CL_F, CL_N)
FIG["quadraplex"] = seq(3.0, ALL_FOURS(),
                        ALL_FOURS(uaN=92, faN=92, thF=-88, shF=-88, ftF=-160, solve=("handF", GROUND, ["t"])),
                        ALL_FOURS(),
                        ALL_FOURS(uaF=92, faF=92, thN=-88, shN=-88, ftN=-160, pin=("kneeF", 100, GROUND)), ALL_FOURS(),
                        times=[0, 0.25, 0.5, 0.75, 1])
FIG["bent_leg_raise"] = updown(SUPINE(thN=115, thF=115, shN=60, shF=60, ftN=90, ftF=90, uaN=-80, faN=-90, uaF=-80, faF=-90),
                               SUPINE(thN=178, thF=178, shN=90, shF=90, uaN=-80, faN=-90, uaF=-80, faF=-90))
FIG["flutter_kicks"] = seq(0.9, SUPINE(thN=108, shN=108, thF=96, shF=96, uaN=-80, faN=-90, uaF=-80, faF=-90),
                           SUPINE(thN=96, shN=96, thF=108, shF=108, uaN=-80, faN=-90, uaF=-80, faF=-90),
                           SUPINE(thN=108, shN=108, thF=96, shF=96, uaN=-80, faN=-90, uaF=-80, faF=-90))
FIG["leg_levers"] = updown(SUPINE(thN=96, shN=96, thF=96, shF=96, uaN=-80, faN=-90, uaF=-80, faF=-90),
                           SUPINE(thN=172, shN=172, thF=172, shF=172, ftN=-100, ftF=-100, uaN=-80, faN=-90, uaF=-80, faF=-90))
FIG["hollow_hold"] = seq(3.0, SUPINE(t=-105, thN=103, shN=103, thF=103, shF=103, uaN=-105, faN=-105, uaF=-105, faF=-105),
                         SUPINE(t=-107, thN=105, shN=105, thF=105, shF=105, uaN=-107, faN=-107, uaF=-107, faF=-107),
                         SUPINE(t=-105, thN=103, shN=103, thF=103, shF=103, uaN=-105, faN=-105, uaF=-105, faF=-105))
FIG["v_up"] = updown(SUPINE(thN=92, shN=92, thF=92, shF=92, uaN=-92, faN=-92, uaF=-92, faF=-92),
                     SUPINE(t=-142, thN=142, shN=142, thF=142, shF=142, ftN=-120, ftF=-120, uaN=130, faN=130, uaF=130, faF=130))
FIG["bicycle"] = seq(1.6, SUPINE(t=-110, thN=150, shN=60, thF=100, shF=100, uaN=-170, faN=40, uaF=-170, faF=40, nk=-20),
                     SUPINE(t=-110, thF=150, shF=60, thN=100, shN=100, uaN=-170, faN=40, uaF=-170, faF=40, nk=-20),
                     SUPINE(t=-110, thN=150, shN=60, thF=100, shF=100, uaN=-170, faN=40, uaF=-170, faF=40, nk=-20))
FIG["body_twist"] = seq(2.6, SUPINE(thN=178, thF=178, shN=90, shF=90, **ARMS_FLOOR),
                        SUPINE(thN=140, thF=145, shN=65, shF=70, **ARMS_FLOOR),
                        SUPINE(thN=178, thF=178, shN=90, shF=90, **ARMS_FLOOR),
                        SUPINE(thN=145, thF=140, shN=110, shF=105, **ARMS_FLOOR),
                        SUPINE(thN=178, thF=178, shN=90, shF=90, **ARMS_FLOOR), times=[0, 0.25, 0.5, 0.75, 1])
FIG["tuck_twist"] = updown(SUPINE(t=-140, thN=100, shN=100, thF=100, shF=100, uaN=-25, faN=-10, uaF=-25, faF=-10),
                           SUPINE(t=-140, thN=155, shN=55, thF=155, shF=55, uaN=-25, faN=-10, uaF=-25, faF=-10), dur=2.2)

# --- Rug ---------------------------------------------------------------------
FIG["superman"] = updown(PRONE_FLAT(), PRONE_FLAT(t=97, uaN=102, faN=102, uaF=102, faF=102, thN=-98, shN=-98, thF=-98, shF=-98))
FIG["prone_row"] = updown(PRONE_FLAT(t=94, uaN=100, faN=100, uaF=100, faF=100),
                          PRONE_FLAT(t=97, uaN=-80, faN=75, uaF=-80, faF=75))
FIG["swimmer"] = seq(1.4, PRONE_FLAT(t=95, uaN=105, faN=105, uaF=92, faF=92, thF=-100, shF=-100, thN=-90, shN=-90),
                     PRONE_FLAT(t=95, uaF=105, faF=105, uaN=92, faN=92, thN=-100, shN=-100, thF=-90, shF=-90),
                     PRONE_FLAT(t=95, uaN=105, faN=105, uaF=92, faF=92, thF=-100, shF=-100, thN=-90, shN=-90))
FIG["ytw"] = seq(3.6, PRONE_FLAT(t=96, uaN=125, faN=125, uaF=125, faF=125),
                 PRONE_FLAT(t=96, uaN=175, faN=175, uaF=175, faF=175),
                 PRONE_FLAT(t=96, uaN=-120, faN=150, uaF=-120, faF=150),
                 PRONE_FLAT(t=96, uaN=125, faN=125, uaF=125, faF=125), times=[0, 0.33, 0.66, 1])
FIG["snow_angel"] = updown(PRONE_FLAT(t=95, uaN=-92, faN=-92, uaF=-92, faF=-92),
                           PRONE_FLAT(t=95, uaN=100, faN=100, uaF=100, faF=100), dur=3.0)

# --- Conditie ---------------------------------------------------------------
FRONT_STAND = dict(ftN=90, ftF=-90)
FIG["jumping_jacks"] = seq(1.2, STAND(**FRONT_STAND, uaN=10, faN=10, uaF=-10, faF=-10, pin=("toeN", 132, GROUND)),
                           P(**FRONT_STAND, thN=20, shN=20, thF=-20, shF=-20, uaN=165, faN=165, uaF=-165, faF=-165, pin=("toeN", 146, GROUND)),
                           STAND(**FRONT_STAND, uaN=10, faN=10, uaF=-10, faF=-10, pin=("toeN", 132, GROUND)))
FIG["half_jacks"] = seq(1.2, STAND(**FRONT_STAND, uaN=10, faN=10, uaF=-10, faF=-10, pin=("toeN", 132, GROUND)),
                        P(**FRONT_STAND, thN=18, shN=18, thF=-18, shF=-18, uaN=90, faN=90, uaF=-90, faF=-90, pin=("toeN", 144, GROUND)),
                        STAND(**FRONT_STAND, uaN=10, faN=10, uaF=-10, faF=-10, pin=("toeN", 132, GROUND)))
HK_N = STAND(thN=95, shN=0, ftN=60, uaN=-40, faN=40, uaF=40, faF=110, pin=("toeF", 132, GROUND))
HK_F = STAND(thF=95, shF=0, ftF=60, uaF=-40, faF=40, uaN=40, faN=110, pin=("toeN", 132, GROUND))
FIG["high_knees"] = seq(0.8, HK_N, HK_F, HK_N)
FIG["straddle_run"] = seq(1.0, P(thN=30, shN=20, thF=-30, shF=-45, ftF=40, uaN=-40, faN=-10, uaF=40, faF=90, pin=("toeN", 140, GROUND)),
                          P(thF=30, shF=20, thN=-30, shN=-45, ftN=40, uaF=-40, faF=-10, uaN=40, faN=90, pin=("toeF", 140, GROUND)),
                          P(thN=30, shN=20, thF=-30, shF=-45, ftF=40, uaN=-40, faN=-10, uaF=40, faF=90, pin=("toeN", 140, GROUND)))
FIG["half_squat_laterals"] = seq(2.0, P(t=165, thN=40, shN=-10, thF=-25, shF=-35, **FRONT_STAND, uaN=80, faN=80, uaF=-80, faF=-80, pin=("toeF", 95, GROUND)),
                                 P(t=165, thN=25, shN=-15, thF=-25, shF=-20, **FRONT_STAND, uaN=80, faN=80, uaF=-80, faF=-80, pin=("toeF", 120, GROUND)),
                                 P(t=165, thN=40, shN=-10, thF=-25, shF=-35, **FRONT_STAND, uaN=80, faN=80, uaF=-80, faF=-80, pin=("toeF", 95, GROUND)))
FIG["speed_skaters"] = seq(1.6, P(t=160, thN=60, shN=-10, thF=-20, shF=-80, ftF=-140, ftN=90, uaN=-30, faN=-30, uaF=70, faF=70, pin=("toeN", 118, GROUND)),
                           P(t=200, thF=-60, shF=10, thN=20, shN=80, ftN=140, ftF=-90, uaF=30, faF=30, uaN=-70, faN=-70, pin=("toeF", 170, GROUND)),
                           P(t=160, thN=60, shN=-10, thF=-20, shF=-80, ftF=-140, ftN=90, uaN=-30, faN=-30, uaF=70, faF=70, pin=("toeN", 118, GROUND)))
CRAB = dict(t=-75, uaN=-15, faN=-15, uaF=-15, faF=-15, thN=75, thF=75, shN=5, shF=5, ftN=90, ftF=90)
FIG["crab_walk"] = seq(1.6, P(**CRAB, pin=("handN", 80, GROUND)),
                       P(**dict(CRAB, thN=95, shN=20), pin=("handN", 80, GROUND)),
                       P(**CRAB, pin=("handN", 80, GROUND)),
                       P(**dict(CRAB, thF=95, shF=20, uaN=-5, faN=-5), pin=("handN", 80, GROUND)),
                       P(**CRAB, pin=("handN", 80, GROUND)), times=[0, 0.25, 0.5, 0.75, 1])
BEAR = dict(t=95, uaN=0, faN=0, uaF=0, faF=0, thN=15, thF=15, shN=-82, shF=-82, ftN=10, ftF=10)
FIG["bear_crawl"] = seq(1.4, P(**BEAR, pin=("handN", 160, GROUND)),
                        P(**dict(BEAR, uaN=25, faN=25, thF=40, shF=-80), pin=("handF", 160, GROUND)),
                        P(**BEAR, pin=("handN", 160, GROUND)),
                        P(**dict(BEAR, uaF=25, faF=25, thN=40, shN=-80), pin=("handN", 160, GROUND)),
                        P(**BEAR, pin=("handN", 160, GROUND)), times=[0, 0.25, 0.5, 0.75, 1])
CROUCH_HANDS = P(t=120, thN=110, thF=110, shN=-25, shF=-25, uaN=10, faN=10, uaF=10, faF=10, pin=("handN", 150, GROUND))
JUMP_UP = STAND(uaN=150, faN=150, uaF=165, faF=165, ftN=20, ftF=20, pin=("toeN", 140, GROUND - 16))
FIG["burpees"] = seq(3.4, STAND(pin=("toeN", 140, GROUND)), CROUCH_HANDS,
                     PLANK_HIGH(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY)), CROUCH_HANDS,
                     STAND(pin=("toeN", 140, GROUND)), JUMP_UP, STAND(pin=("toeN", 140, GROUND)),
                     times=[0, 0.15, 0.35, 0.5, 0.65, 0.8, 1])
FIG["eight_count"] = seq(4.0, STAND(pin=("toeN", 140, GROUND)), CROUCH_HANDS,
                         PLANK_HIGH(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY)),
                         PUSH_DOWN(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY)),
                         PLANK_HIGH(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY)),
                         CROUCH_HANDS, STAND(pin=("toeN", 140, GROUND)),
                         times=[0, 0.14, 0.3, 0.45, 0.6, 0.8, 1])
FIG["tuck_jump"] = seq(1.8, SQUAT(0.7, uaN=-40, faN=-40, uaF=-40, faF=-40),
                       P(t=180, thN=120, thF=120, shN=10, shF=10, uaN=100, faN=60, uaF=100, faF=60, pin=("H", 132 - 10, 52)),
                       SQUAT(0.7, uaN=-40, faN=-40, uaF=-40, faF=-40))

# --- Stabiliteit --------------------------------------------------------------
SIDE = dict(t=-75, uaN=0, faN=90, uaF=0, faF=90, thN=90, thF=90, shN=90, shF=90, ftN=170, ftF=170)
FIG["lateral_leg_raise"] = updown(P(**SIDE, pin=("elbowF", 90, GROUND)),
                                  P(**dict(SIDE, thN=108, shN=108), pin=("elbowF", 90, GROUND)))
FIG["leg_over"] = seq(3.0, SUPINE(**ARMS_FLOOR), SUPINE(thN=175, shN=175, ftN=-90, **ARMS_FLOOR),
                      SUPINE(thN=125, shN=125, **ARMS_FLOOR), SUPINE(thN=175, shN=175, ftN=-90, **ARMS_FLOOR),
                      SUPINE(**ARMS_FLOOR), times=[0, 0.25, 0.5, 0.75, 1])
FIG["fire_hydrant"] = updown(ALL_FOURS(), ALL_FOURS(thN=-70, shN=-80, ftN=-60, pin=("kneeF", 100, GROUND), solve=("handN", GROUND, ["t"])))


# ---------------------------------------------------------------------------
def box_for(spec, frames, aspect=16 / 9, pad=16):
    """Kader rond alle houdingen (incl. hoofd en grond), verbreed naar de beeldverhouding van de kaart."""
    xs, ys = [], [GROUND + 4]
    for f in frames:
        for line in f["lines"]:
            for pt in line.split():
                x, y = (float(v) for v in pt.split(","))
                xs.append(x); ys.append(y)
        xs += [f["head"][0] - 9, f["head"][0] + 9]
        ys += [f["head"][1] - 9]
    for x1, y1, x2, y2 in spec.get("deco", []):
        xs += [x1, x2]; ys += [y1, y2]
    # Vaste schaal voor alle oefeningen (alleen groter als de beweging er niet in past),
    # met de grond steeds op dezelfde hoogte onderin.
    cw = max(xs) - min(xs) + 2 * pad
    ch = (GROUND + 10) - (min(ys) - pad)
    w = max(240.0, cw, ch * aspect)
    h = w / aspect
    x0 = (min(xs) + max(xs)) / 2 - w / 2
    y0 = GROUND + 10 - h
    return [round(x0, 1), round(y0, 1), round(w, 1), round(h, 1)]


def build():
    out, problems = {}, []
    for key, spec in FIG.items():
        frames = [frame(p) for p in spec["frames"]]
        for i, f in enumerate(frames):
            for name, (x, y) in f["_j"].items():
                if y > GROUND + 3:
                    problems.append("{} frame {}: {} onder de grond ({:.1f})".format(key, i, name, y))
                if y < -30 or x < 32 or x > 278:
                    problems.append("{} frame {}: {} buiten beeld ({:.1f},{:.1f})".format(key, i, name, x, y))
            del f["_j"]
        out[key] = {"dur": spec["dur"], "times": spec["times"], "frames": frames, "deco": spec.get("deco", []),
                    "box": box_for(spec, frames)}
    return out, problems


if __name__ == "__main__":
    data, problems = build()
    if "--check" in sys.argv:
        print("\n".join(problems) or "geen problemen")
        print(len(data), "figuren")
        sys.exit(0)
    target = os.path.join(os.path.dirname(__file__), "..", "fit", "app", "static", "figures-data.js")
    with open(target, "w") as f:
        f.write("/* Gegenereerd door tools/figures_gen.py – niet met de hand aanpassen. */\n")
        f.write("window.FIGURE_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
    print("geschreven:", os.path.normpath(target), len(data), "figuren", "|", len(problems), "waarschuwingen")
