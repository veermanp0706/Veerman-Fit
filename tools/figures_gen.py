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
    sc = p.get("scale", {})
    ln = lambda seg, s: L[seg] * sc.get(seg + s, 1)
    for s in "NF":
        e = add(S, d(p["ua" + s], ln("ua", s)))
        j["elbow" + s] = e
        j["hand" + s] = add(e, d(p["fa" + s], ln("fa", s)))
        k = add(H, d(p["th" + s], ln("th", s)))
        j["knee" + s] = k
        a = add(k, d(p["sh" + s], ln("sh", s)))
        j["ankle" + s] = a
        j["toe" + s] = add(a, d(p["ft" + s], ln("ft", s)))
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


def ang(v):
    """Hoek (0 = omlaag, 90 = vooruit) van vector v."""
    return math.degrees(math.atan2(v[0], v[1]))


def ik(p):
    """Leg een arm of been zo dat hand/voet op een vast punt komt (twee-segment-IK).
    p["ik"] = [(zijde, "arm"|"leg", (x, y), buiging)], buiging: "up", "down", "back" of "fwd"
    bepaalt aan welke kant de elleboog of knie uitsteekt."""
    if "ik" not in p:
        return p
    q = dict(p)
    for side, limb, target, bend in p["ik"]:
        j = place(q)
        root = j["S"] if limb == "arm" else j["H"]
        a, b = (L["ua"], L["fa"]) if limb == "arm" else (L["th"], L["sh"])
        v = (target[0] - root[0], target[1] - root[1])
        dist = max(1e-6, min(math.hypot(*v), a + b - 0.01))
        base = ang(v)
        cos_al = max(-1.0, min(1.0, (a * a + dist * dist - b * b) / (2 * a * dist)))
        al = math.degrees(math.acos(cos_al))
        best = None
        for cand in (base + al, base - al):
            mid = add(root, d(cand, a))
            key = {"up": mid[1], "down": -mid[1], "back": mid[0], "fwd": -mid[0]}[bend]
            # een elleboog buigt alleen naar voren, een knie alleen naar achteren: de andere oplossing valt af
            second_c = ang((target[0] - mid[0], target[1] - mid[1]))
            r = (second_c - cand + 180) % 360 - 180
            if (r < -8) if limb == "arm" else (r > 6):
                key += 1000
            if best is None or key < best[0]:
                best = (key, cand, mid)
        _, first, mid = best
        second = ang((target[0] - mid[0], target[1] - mid[1]))
        k1, k2 = ("ua", "fa") if limb == "arm" else ("th", "sh")
        q[k1 + side], q[k2 + side] = first, second
    return q


def P(**kw):
    p = dict(BASE)
    p.update(kw)
    return p


SEGS = [("H", "S"), ("S", "neck"), ("neck", "head")] + [
    (a + s, b + s) if a != "S" and a != "H" else (a, b + s)
    for s in "NF" for a, b in (("S", "elbow"), ("elbow", "hand"), ("H", "knee"), ("knee", "ankle"), ("ankle", "toe"))]


def tween(ja, jb, u):
    """Tussenhouding: hoeken per segment worden geïnterpoleerd (kortste draairichting), zodat ledematen
    in een boog bewegen in plaats van recht door het lichaam te schuiven."""
    out = {"H": (ja["H"][0] + (jb["H"][0] - ja["H"][0]) * u, ja["H"][1] + (jb["H"][1] - ja["H"][1]) * u)}
    for a, b in SEGS:
        va = (ja[b][0] - ja[a][0], ja[b][1] - ja[a][1])
        vb = (jb[b][0] - jb[a][0], jb[b][1] - jb[a][1])
        la, lb = math.hypot(*va), math.hypot(*vb)
        aa, ab = ang(va), ang(vb)
        delta = (ab - aa + 180) % 360 - 180
        out[b] = add(out[a], d(aa + delta * u, la + (lb - la) * u))
    # verankeren aan het punt dat tussen de twee houdingen het minst beweegt (meestal een voet of hand op de grond)
    anchor = min(ja, key=lambda k: math.hypot(ja[k][0] - jb[k][0], ja[k][1] - jb[k][1]))
    tx = ja[anchor][0] + (jb[anchor][0] - ja[anchor][0]) * u
    ty = ja[anchor][1] + (jb[anchor][1] - ja[anchor][1]) * u
    dx, dy = tx - out[anchor][0], ty - out[anchor][1]
    # niets door de vloer: punten die eronder zakken komen op de grond te liggen
    return {k: (v[0] + dx, min(v[1] + dy, GROUND + 1)) for k, v in out.items()}


def lines_of(j):
    f = lambda *names: " ".join("{:.1f},{:.1f}".format(*j[n]) for n in names)
    return {"lines": [f("H", "kneeF", "ankleF", "toeF"), f("S", "elbowF", "handF"), f("H", "S", "neck"),
                      f("H", "kneeN", "ankleN", "toeN"), f("S", "elbowN", "handN")],
            "head": [round(j["head"][0], 1), round(j["head"][1], 1)], "_j": j}


def frame(p):
    p = ik(solve(p))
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
    p = P(t=90, thN=-90, thF=-90, shN=-90, shF=-90, ftN=-96, ftF=-96, uaN=95, faN=95, uaF=95, faF=95,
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
def hands_of(pose):
    j = place(ik(solve(pose)))
    return j["handN"], j["handF"]


def down_from(plank, depth=12, body=BODY, pin="toeN", hands=None, bend="up"):
    """Onderste stand van een push-up: voeten (of knieën) en handen blijven op hun plek,
    het lichaam zakt tot de schouders `depth` boven de grond zijn en de ellebogen buigen naar achteren-boven."""
    j = place(ik(solve(plank)))
    hN, hF = hands or (j["handN"], j["handF"])
    q = dict(plank)
    q["pin"] = (pin, j[pin][0], j[pin][1])
    q["solve"] = ("S", GROUND - depth, body)
    q["ik"] = [("N", "arm", hN, bend), ("F", "arm", hF, bend)]
    return q


def fixed(plank, pin="toeN"):
    """Zelfde houding, maar met de pin op de huidige plek van `pin` (zodat de handen gelijk blijven)."""
    j = place(ik(solve(plank)))
    q = dict(plank)
    q["pin"] = (pin, j[pin][0], j[pin][1])
    return q


PU = PLANK_HIGH(uaN=4, faN=4, uaF=4, faF=4)  # handen een fractie voor de schouders
FIG["pushups"] = updown(PU, down_from(PU))
KNEE_UP = PLANK_HIGH(thN=-30, thF=-30, shN=-100, shF=-100, ftN=-100, ftF=-100, pin=("kneeN", 95, GROUND),
                     solve=("handN", GROUND, ["t", "thN", "thF"]))
FIG["knee_pushup"] = updown(KNEE_UP, down_from(KNEE_UP, depth=11, body=["t", "thN", "thF"], pin="kneeN"))
WIDE = PLANK_HIGH(uaN=10, faN=10, uaF=10, faF=10)
FIG["wide_pushup"] = updown(WIDE, down_from(WIDE, depth=13))
DIA = PLANK_HIGH(uaN=-8, faN=-8, uaF=-8, faF=-8)  # handen onder de borst
FIG["diamond_pushup"] = updown(DIA, down_from(DIA, depth=14))
BODY_N = ["t", "thN", "shN"]   # lichaam draait, alleen het steunbeen (nabij) draait mee
BODY_F = ["t", "thF", "shF"]
SLP = PLANK_HIGH(uaN=4, faN=4, uaF=4, faF=4, thF=-100, shF=-100, ftF=-12, solve=("handN", GROUND, BODY_N))
FIG["single_leg_pushup"] = updown(SLP, down_from(SLP, body=BODY_N))
HR_DOWN = down_from(PU, depth=6)
HR_LIFT = dict(HR_DOWN)
_hn, _hf = hands_of(PU)
HR_LIFT["ik"] = [("N", "arm", (_hn[0] + 3, GROUND - 9), "up"), ("F", "arm", (_hf[0] + 3, GROUND - 9), "up")]
FIG["hand_release"] = seq(3.2, PU, HR_DOWN, HR_LIFT, HR_DOWN, PU, times=[0, 0.3, 0.5, 0.7, 1])
PIKE = P(t=40, uaN=40, faN=40, uaF=40, faF=40, thN=-35, thF=-35, shN=-35, shF=-35, ftN=5, ftF=5,
         pin=PRONE_PIN, solve=("handN", GROUND, ["t", "uaN", "faN", "uaF", "faF"]))
FIG["plank_pike"] = updown(fixed(PU), fixed(dict(PIKE, pin=("toeN", place(ik(solve(PU)))["toeN"][0] + 10, GROUND)),
                                             pin="toeN"), dur=3.0)
# plank → pike: de handen blijven staan, de voeten lopen iets in
_pu_hand = hands_of(PU)[0]
_pk = place(ik(solve(PIKE)))
PIKE_AT = dict(PIKE, pin=("toeN", PRONE_PIN[1] + (_pu_hand[0] - _pk["handN"][0]), GROUND))
FIG["plank_pike"] = updown(PU, PIKE_AT, dur=3.0)
PIKE_HI = dict(PIKE, thN=-14, thF=-14, shN=-14, shF=-14)
_pkh2 = place(ik(solve(PIKE_HI)))
PIKE_DOWN = dict(PIKE_HI)
PIKE_DOWN["solve"] = ("head", GROUND - 10, ["t"])
PIKE_DOWN["ik"] = [("N", "arm", _pkh2["handN"], "up"), ("F", "arm", _pkh2["handF"], "up")]
FIG["pike_pushup"] = updown(PIKE_HI, PIKE_DOWN)
_s = place(ik(solve(PU)))["S"]
TAP_N = dict(PU, solve=("handF", GROUND, BODY), ik=[("N", "arm", (_s[0] - 3, _s[1] + 4), "down")])
TAP_F = dict(PU, ik=[("F", "arm", (_s[0] - 3, _s[1] + 4), "down")])
FIG["shoulder_taps"] = seq(2.0, PU, TAP_N, PU, TAP_F, PU, times=[0, 0.25, 0.5, 0.75, 1])
FIG["t_pushup"] = seq(3.4, PU, down_from(PU), PU,
                      PLANK_HIGH(uaN=180, faN=180, nk=40, solve=("handF", GROUND, BODY)),
                      PU, times=[0, 0.25, 0.5, 0.75, 1])
SPN = down_from(PU)
SPN.update(thN=62, shN=-95, ftN=-100)
SPN["pin"] = ("toeF",) + tuple(place(ik(solve(PU)))["toeF"])
SPN["solve"] = ("S", GROUND - 12, BODY_F)
SPF = down_from(PU, body=BODY_N)
SPF.update(thF=62, shF=-95, ftF=-100)
FIG["spiderman_pushup"] = seq(2.8, PU, SPN, PU, SPF, PU, times=[0, 0.25, 0.5, 0.75, 1])
FIG["plyo_pushup"] = seq(1.8, PU, down_from(PU),
                         PLANK_HIGH(uaN=-6, faN=-6, uaF=-6, faF=-6, solve=("handN", GROUND - 14, BODY)),
                         PU, times=[0, 0.4, 0.65, 1])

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
                       P(pin=("toeF", 100, GROUND), **LUNGE, uaN=10, faN=16, uaF=-10, faF=-4), dur=2.6)
FIG["rear_lunge"] = updown(STAND(), P(pin=FOOT, **LUNGE, uaN=10, faN=16, uaF=-10, faF=-4), dur=2.6)
FIG["turn_lunge"] = seq(3.2, STAND(), P(pin=FOOT, **LUNGE, uaN=90, faN=90, uaF=-90, faF=-90),
                        P(pin=FOOT, **LUNGE, uaN=-80, faN=-80, uaF=80, faF=80), STAND(), times=[0, 0.35, 0.65, 1])
FIG["sl_deadlift"] = updown(STAND(), STAND(t=95, thF=-95, shF=-95, ftF=-8, uaN=-5, faN=-5, uaF=-5, faF=-5), dur=3.0)
PJ_LOAD = SQUAT(0.8, uaN=-45, faN=-45, uaF=-45, faF=-45)
PJ_PUSH = STAND(uaN=95, faN=95, uaF=95, faF=95, ftN=35, ftF=35)            # afzet: op de tenen, armen naar voren
PJ_AIR = STAND(uaN=150, faN=150, uaF=150, faF=150, ftN=25, ftF=25, pin=("toeN", 132, GROUND - 16))
PJ_LAND = SQUAT(0.7, uaN=55, faN=55, uaF=55, faF=55)                        # landen: armen voor je
FIG["power_jump"] = seq(2.6, STAND(), PJ_LOAD, PJ_PUSH, PJ_AIR, PJ_LAND, STAND(),
                        times=[0, 0.3, 0.42, 0.52, 0.72, 1])
STAG = dict(t=165, thN=70, shN=-15, thF=-10, shF=-60, ftF=30, faN=-30, faF=55)
STAG2 = dict(t=165, thF=70, shF=-15, thN=-10, shN=-60, ftN=30, faN=55, faF=-30)
FIG["staggered_jump"] = seq(2.6, P(pin=("toeF", 120, GROUND), **STAG, uaN=-40, uaF=40),
                            P(pin=("toeF", 120, GROUND - 16), t=180, thN=20, shN=10, thF=-15, shF=-20, ftF=60, uaN=110, uaF=110, faN=110, faF=110),
                            P(pin=("toeN", 120, GROUND), **STAG2, uaN=40, uaF=-40),
                            P(pin=("toeN", 120, GROUND - 16), t=180, thF=20, shF=10, thN=-15, shN=-20, ftN=60, uaN=110, uaF=110, faN=110, faF=110),
                            P(pin=("toeF", 120, GROUND), **STAG, uaN=-40, uaF=40), times=[0, 0.25, 0.5, 0.75, 1])
FROG = dict(uaN=20, faN=20, uaF=20, faF=20)
FIG["frog_jump"] = seq(2.8, SQUAT(1.1, **FROG, pin=("toeN", 105, GROUND)),
                       STAND(uaN=150, faN=150, uaF=150, faF=150, ftN=30, ftF=30, pin=("toeN", 130, GROUND - 16)),
                       SQUAT(1.1, **FROG, pin=("toeN", 150, GROUND)),
                       STAND(uaN=150, faN=150, uaF=150, faF=150, ftN=30, ftF=30, pin=("toeN", 130, GROUND - 16)),
                       SQUAT(1.1, **FROG, pin=("toeN", 105, GROUND)), times=[0, 0.25, 0.5, 0.75, 1])
FIG["lateral_lunge"] = updown(  # vooraanzicht
    P(thN=12, thF=-12, shN=12, shF=-12, ftN=90, ftF=-90, uaN=18, faN=-40, uaF=-18, faF=40, pin=("toeF", 92, GROUND)),
    P(t=172, thF=-58, shF=-58, ftN=90, ftF=-90, uaN=22, faN=-45, uaF=-14, faF=50, pin=("toeF", 92, GROUND),
      ik=[("N", "leg", (160, GROUND), "fwd")]), dur=2.8)
FIG["lateral_lunge"]["view"] = "front"
BR_DOWN = SUPINE(thN=125, thF=125, shN=28, shF=28, ftN=90, ftF=90, uaN=95, faN=95, uaF=95, faF=95)
BR_UP = P(t=-70, thN=100, thF=100, shN=5, shF=5, ftN=90, ftF=90, uaN=95, faN=95, uaF=95, faF=95,
          pin=("S", 125 - 38, GROUND - 5))
BR_DOWN["pin"] = ("S", 125 - 38, GROUND - 5)
FIG["bridge"] = updown(BR_DOWN, BR_UP, dur=2.6)
FIG["sl_bridge"] = updown(dict(BR_DOWN, thF=150, shF=150, ftF=-125), dict(BR_UP, thF=125, shF=125, ftF=-150), dur=2.6)

# --- Core ------------------------------------------------------------------
FIG["plank"] = seq(3.2, PLANK_ELBOW(), PLANK_ELBOW(t=101, solve=("elbowN", GROUND, BODY)), PLANK_ELBOW())
SB_FT = dict(ftN=-95, ftF=-95, scale={"ftN": 0.6, "ftF": 0.6})
FIG["side_bridge"] = seq(3.2, PLANK_ELBOW(uaF=170, faF=170, **SB_FT),
                         PLANK_ELBOW(uaF=175, faF=175, thN=-75, thF=-75, **SB_FT), PLANK_ELBOW(uaF=170, faF=170, **SB_FT))
CL_N = PLANK_HIGH(thN=45, shN=-85, ftN=-20, pin=("toeF", 52, GROUND), solve=("handN", GROUND, ["t", "thF", "shF"]))
CL_F = PLANK_HIGH(thF=45, shF=-85, ftF=-20, solve=("handN", GROUND, ["t", "thN", "shN"]))
FIG["climbers"] = seq(0.9, CL_N, CL_F, CL_N)
FIG["quadraplex"] = seq(3.0, ALL_FOURS(),
                        ALL_FOURS(uaN=92, faN=92, thF=-88, shF=-88, ftF=-2, solve=("handF", GROUND, ["t"])),
                        ALL_FOURS(),
                        ALL_FOURS(uaF=92, faF=92, thN=-88, shN=-88, ftN=-2, pin=("kneeF", 100, GROUND)), ALL_FOURS(),
                        times=[0, 0.25, 0.5, 0.75, 1])
FIG["bent_leg_raise"] = updown(SUPINE(thN=115, thF=115, shN=60, shF=60, ftN=90, ftF=90, uaN=92, faN=94, uaF=92, faF=94),
                               SUPINE(thN=178, thF=178, shN=90, shF=90, uaN=92, faN=94, uaF=92, faF=94))
FIG["flutter_kicks"] = seq(0.9, SUPINE(thN=108, shN=108, thF=96, shF=96, uaN=92, faN=94, uaF=92, faF=94),
                           SUPINE(thN=96, shN=96, thF=108, shF=108, uaN=92, faN=94, uaF=92, faF=94),
                           SUPINE(thN=108, shN=108, thF=96, shF=96, uaN=92, faN=94, uaF=92, faF=94))
FIG["leg_levers"] = updown(SUPINE(thN=96, shN=96, thF=96, shF=96, uaN=92, faN=94, uaF=92, faF=94),
                           SUPINE(thN=172, shN=172, thF=172, shF=172, ftN=-100, ftF=-100, uaN=92, faN=94, uaF=92, faF=94))
FIG["hollow_hold"] = seq(3.0, SUPINE(t=-105, thN=103, shN=103, thF=103, shF=103, uaN=-105, faN=-105, uaF=-105, faF=-105),
                         SUPINE(t=-107, thN=105, shN=105, thF=105, shF=105, uaN=-107, faN=-107, uaF=-107, faF=-107),
                         SUPINE(t=-105, thN=103, shN=103, thF=103, shF=103, uaN=-105, faN=-105, uaF=-105, faF=-105))
FIG["v_up"] = updown(SUPINE(thN=92, shN=92, thF=92, shF=92, uaN=-92, faN=-92, uaF=-92, faF=-92),
                     SUPINE(t=-142, thN=142, shN=142, thF=142, shF=142, ftN=-120, ftF=-120, uaN=130, faN=130, uaF=130, faF=130))
BIKE_ARMS = dict(uaN=150, faN=-75, uaF=140, faF=-80, nk=-15)
BIKE_N = SUPINE(t=-112, thN=150, shN=60, ftN=150, thF=100, shF=100, ftF=170, **BIKE_ARMS)
BIKE_F = SUPINE(t=-112, thF=150, shF=60, ftF=150, thN=100, shN=100, ftN=170, **BIKE_ARMS)
FIG["bicycle"] = seq(1.6, BIKE_N, BIKE_F, BIKE_N)
FIG["body_twist"] = seq(2.6, SUPINE(thN=178, thF=178, shN=90, shF=90, **ARMS_FLOOR),
                        SUPINE(thN=140, thF=145, shN=65, shF=70, **ARMS_FLOOR),
                        SUPINE(thN=178, thF=178, shN=90, shF=90, **ARMS_FLOOR),
                        SUPINE(thN=145, thF=140, shN=110, shF=105, **ARMS_FLOOR),
                        SUPINE(thN=178, thF=178, shN=90, shF=90, **ARMS_FLOOR), times=[0, 0.25, 0.5, 0.75, 1])
FIG["tuck_twist"] = updown(SUPINE(t=-140, thN=100, shN=100, thF=100, shF=100, uaN=-25, faN=-10, uaF=-25, faF=-10),
                           SUPINE(t=-140, thN=155, shN=55, thF=155, shF=55, ftN=145, ftF=145, uaN=-25, faN=-10, uaF=-25, faF=-10), dur=2.2)

# --- Rug ---------------------------------------------------------------------
FIG["superman"] = updown(PRONE_FLAT(), PRONE_FLAT(t=97, uaN=102, faN=102, uaF=102, faF=102, thN=-98, shN=-98, thF=-98, shF=-98,
                                                 ftN=-104, ftF=-104))
ROW_A = PRONE_FLAT(t=94, uaN=100, faN=100, uaF=100, faF=100)
ROW_M = PRONE_FLAT(t=96, uaN=150, faN=175, uaF=150, faF=175)  # armen eerst omhoog, niet door de vloer
ROW_B = PRONE_FLAT(t=98, uaN=-150, faN=-60, uaF=-150, faF=-60)  # ellebogen achter, handen bij de ribben
FIG["prone_row"] = seq(2.6, ROW_A, ROW_M, ROW_B, ROW_B, ROW_M, ROW_A, ROW_A, times=[0, 0.2, 0.4, 0.5, 0.7, 0.9, 1])
SW_N = PRONE_FLAT(t=95, uaN=105, faN=105, uaF=92, faF=92, thF=-100, shF=-100, ftF=-106, thN=-90, shN=-90)
SW_F = PRONE_FLAT(t=95, uaF=105, faF=105, uaN=92, faN=92, thN=-100, shN=-100, ftN=-106, thF=-90, shF=-90)
FIG["swimmer"] = seq(1.4, SW_N, SW_F, SW_N)
def TOP(**kw):
    """Bovenaanzicht van iemand op de buik, hoofd rechts; 'nabij' = bovenkant van het beeld."""
    p = P(t=90, thN=-96, shN=-96, thF=-84, shF=-84, ftN=-96, ftF=-84, uaN=-96, faN=-96, uaF=-84, faF=-84,
          scale={"ftN": 0.35, "ftF": 0.35}, pin=("H", 120, 74))
    p.update(kw)
    return p


FIG["ytw"] = seq(4.2, TOP(uaN=140, faN=140, uaF=40, faF=40),
                 TOP(uaN=140, faN=140, uaF=40, faF=40),
                 TOP(uaN=180, faN=180, uaF=0, faF=0),
                 TOP(uaN=180, faN=180, uaF=0, faF=0),
                 TOP(uaN=-145, faN=145, uaF=-35, faF=35),
                 TOP(uaN=-145, faN=145, uaF=-35, faF=35),
                 TOP(uaN=140, faN=140, uaF=40, faF=40), times=[0, 0.2, 0.3, 0.5, 0.6, 0.85, 1])
FIG["ytw"]["view"] = "top"
FIG["snow_angel"] = seq(4.0, TOP(), TOP(uaN=180, faN=180, uaF=0, faF=0), TOP(uaN=100, faN=100, uaF=80, faF=80),
                        TOP(uaN=180, faN=180, uaF=0, faF=0), TOP(), times=[0, 0.25, 0.5, 0.75, 1])
FIG["snow_angel"]["view"] = "top"

# --- Conditie ---------------------------------------------------------------
FRONT_STAND = dict(ftN=90, ftF=-90)
def JACK(spread, arm, lift):
    return P(**FRONT_STAND, thN=spread, shN=spread, thF=-spread, shF=-spread, uaN=arm, faN=arm, uaF=-arm, faF=-arm,
             pin=("toeN", 132 + spread * 0.7, GROUND - lift))
FIG["jumping_jacks"] = seq(1.4, JACK(2, 10, 0), JACK(11, 90, 9), JACK(20, 165, 0), JACK(11, 90, 9), JACK(2, 10, 0),
                           times=[0, 0.25, 0.5, 0.75, 1])
FIG["jumping_jacks"]["view"] = "front"
FIG["half_jacks"] = seq(1.4, JACK(2, 10, 0), JACK(10, 50, 8), JACK(18, 90, 0), JACK(10, 50, 8), JACK(2, 10, 0),
                        times=[0, 0.25, 0.5, 0.75, 1])
FIG["half_jacks"]["view"] = "front"
HK_N = STAND(thN=95, shN=0, ftN=60, uaN=-40, faN=40, uaF=40, faF=110, pin=("toeF", 132, GROUND))
HK_F = STAND(thF=95, shF=0, ftF=60, uaF=-40, faF=40, uaN=40, faN=110, pin=("toeN", 132, GROUND))
FIG["high_knees"] = seq(0.8, HK_N, HK_F, HK_N)
FIG["straddle_run"] = seq(1.0, P(thN=30, shN=20, thF=-30, shF=-45, ftF=40, uaN=-40, faN=-10, uaF=40, faF=90, pin=("toeN", 140, GROUND)),
                          P(thF=30, shF=20, thN=-30, shN=-45, ftN=40, uaF=-40, faF=-10, uaN=40, faN=90, pin=("toeF", 140, GROUND)),
                          P(thN=30, shN=20, thF=-30, shF=-45, ftF=40, uaN=-40, faN=-10, uaF=40, faF=90, pin=("toeN", 140, GROUND)))
HSQ_WIDE = dict(t=180, thN=34, shN=-6, thF=-34, shF=6, ftN=90, ftF=-90, uaN=22, faN=-45, uaF=-22, faF=45)
HSQ_NARROW = dict(HSQ_WIDE, thN=22, shN=-12, thF=-22, shF=12)
FIG["half_squat_laterals"] = seq(2.0, P(**HSQ_WIDE, pin=("toeF", 84, GROUND)),
                                 P(**HSQ_NARROW, pin=("toeF", 112, GROUND)),
                                 P(**HSQ_WIDE, pin=("toeF", 136, GROUND)),
                                 P(**HSQ_NARROW, pin=("toeF", 112, GROUND)),
                                 P(**HSQ_WIDE, pin=("toeF", 84, GROUND)), times=[0, 0.25, 0.5, 0.75, 1])
FIG["half_squat_laterals"]["view"] = "front"
# speed skaters (vooraanzicht): zijwaarts springen van been naar been. Landen op een gebogen been
# (verkort, want de knie buigt naar je toe), het andere been kruist schuin achter, bovenlijf leunt over
# het landingsbeen, armen zwaaien tegengesteld. Tussendoor een korte zweeffase.
SK_SC = {"thN": 0.72, "shN": 0.8, "thF": 0.72, "shF": 0.8, "ftN": 0.5, "ftF": 0.5}
def SK_LAND(side):
    if side == "N":   # landen op het rechterbeen (rechts in beeld)
        return P(t=158, thN=18, shN=-8, thF=-36, shF=-54, ftN=90, ftF=-90, uaN=105, faN=120, uaF=25, faF=45,
                 scale=dict(SK_SC, thF=0.95, shF=0.95), pin=("toeN", 166, GROUND))
    return P(t=202, thF=-18, shF=8, thN=36, shN=54, ftN=90, ftF=-90, uaF=-105, faF=-120, uaN=-25, faN=-45,
             scale=dict(SK_SC, thN=0.95, shN=0.95), pin=("toeF", 98, GROUND))
_sk = place(P(t=180, thN=16, shN=8, thF=-16, shF=-8, ftN=90, ftF=-90, scale=SK_SC, pin=("H", 0, 0)))
SK_AIR = P(t=180, thN=16, shN=8, thF=-16, shF=-8, ftN=90, ftF=-90, uaN=40, faN=50, uaF=-40, faF=-50, scale=SK_SC,
           pin=("H", 132, GROUND - 9 - max(_sk["ankleN"][1], _sk["ankleF"][1])))
FIG["speed_skaters"] = seq(1.8, SK_LAND("N"), SK_AIR, SK_LAND("F"), SK_AIR, SK_LAND("N"), times=[0, 0.25, 0.5, 0.75, 1])
FIG["speed_skaters"]["view"] = "front"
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
                         down_from(PLANK_HIGH(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY))),
                         PLANK_HIGH(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY)),
                         CROUCH_HANDS, STAND(pin=("toeN", 140, GROUND)),
                         times=[0, 0.14, 0.3, 0.45, 0.6, 0.8, 1])
TJ_LOAD = SQUAT(0.7, uaN=-40, faN=-40, uaF=-40, faF=-40)
TJ_PUSH = STAND(uaN=95, faN=95, uaF=95, faF=95, ftN=35, ftF=35)
_tj = place(dict(P(t=175, thN=115, thF=115, shN=5, shF=5, ftN=60, ftF=60, pin=("H", 0, 0))))
_tj_low = max(_tj["toeN"][1], _tj["ankleN"][1])
TJ_AIR = P(t=175, thN=115, thF=115, shN=5, shF=5, ftN=60, ftF=60, uaN=100, faN=105, uaF=100, faF=105,
           pin=("H", 128, GROUND - 24 - _tj_low))                          # voeten ca. 24 boven de grond
FIG["tuck_jump"] = seq(2.0, TJ_LOAD, TJ_PUSH, TJ_AIR, SQUAT(0.7, uaN=50, faN=50, uaF=50, faF=50), TJ_LOAD,
                       times=[0, 0.25, 0.45, 0.7, 1])

# --- Stabiliteit --------------------------------------------------------------
SIDE = dict(t=-75, uaN=105, faN=105, uaF=0, faF=90, thN=90, thF=90, shN=90, shF=90, ftN=100, ftF=100,
            scale={"ftN": 0.6, "ftF": 0.6})
FIG["lateral_leg_raise"] = updown(P(**SIDE, pin=("elbowF", 90, GROUND)),
                                  P(**dict(SIDE, thN=112, shN=112, ftN=122), pin=("elbowF", 90, GROUND)))
FIG["leg_over"] = seq(3.0, SUPINE(**ARMS_FLOOR), SUPINE(thN=175, shN=175, ftN=-90, **ARMS_FLOOR),
                      SUPINE(thN=125, shN=125, **ARMS_FLOOR), SUPINE(thN=175, shN=175, ftN=-90, **ARMS_FLOOR),
                      SUPINE(**ARMS_FLOOR), times=[0, 0.25, 0.5, 0.75, 1])
FIG["fire_hydrant"] = updown(ALL_FOURS(), ALL_FOURS(thN=-150, shN=-90, ftN=-90, scale={"thN": 0.32},
                                                    pin=("kneeF", 100, GROUND), solve=("handN", GROUND, ["t"])))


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


# --- Nieuw in 0.5.0 ---------------------------------------------------------
BW_DOWN = dict(BR_DOWN, pin=("H", 125, GROUND - 5), uaN=78, faN=180, uaF=78, faF=180)
BW_UP = dict(BW_DOWN, t=-104, uaN=55, faN=185, uaF=55, faF=185)
FIG["back_widow"] = updown(BW_DOWN, BW_UP, dur=2.8)
FIG["w_raise"] = updown(PRONE_FLAT(uaN=-84, faN=95, uaF=-84, faF=95),
                        PRONE_FLAT(t=97, uaN=-118, faN=118, uaF=-118, faF=118), dur=2.6)
GM_UP = STAND(uaN=155, faN=-105, uaF=155, faF=-105)
GM_DOWN = STAND(t=100, thN=10, thF=10, shN=-6, shF=-6, uaN=75, faN=-185, uaF=75, faF=-185)
FIG["good_morning"] = updown(GM_UP, GM_DOWN, dur=3.0)
RP_SIT = P(t=-150, thN=90, thF=90, shN=90, shF=90, ftN=180, ftF=180, pin=("ankleN", 170, GROUND - 2),
           ik=[("N", "arm", (104, GROUND), "back"), ("F", "arm", (104, GROUND), "back")])
RP_UP = P(t=-118, thN=62, thF=62, shN=62, shF=62, ftN=180, ftF=180, pin=("ankleN", 170, GROUND - 2),
          ik=[("N", "arm", (104, GROUND), "back"), ("F", "arm", (104, GROUND), "back")])
FIG["reverse_plank"] = seq(3.4, RP_SIT, RP_UP, RP_UP, RP_SIT, times=[0, 0.3, 0.75, 1])
MA_N = STAND(thN=90, shN=0, ftN=70, uaN=-35, faN=30, uaF=35, faF=100, pin=("toeF", 132, GROUND))
MA_F = STAND(thF=90, shF=0, ftF=70, uaF=-35, faF=30, uaN=35, faN=100, pin=("toeN", 132, GROUND))
MA_MID = STAND(pin=("toeN", 132, GROUND))
FIG["march"] = seq(1.8, MA_MID, MA_N, MA_MID, MA_F, MA_MID, times=[0, 0.25, 0.5, 0.75, 1])
SB_HALF = P(t=112, thN=-58, shN=-58, ftN=5, thF=110, shF=-25, uaN=10, faN=10, uaF=10, faF=10,
            pin=("handN", 150, GROUND), solve=("toeN", GROUND, ["thN", "shN"]))
SB_PLANK = PLANK_HIGH(pin=("handN", 150, GROUND), solve=("toeN", GROUND, BODY))
SB_HALF2 = P(t=112, thF=-58, shF=-58, ftF=5, thN=110, shN=-25, uaN=10, faN=10, uaF=10, faF=10,
             pin=("handN", 150, GROUND), solve=("toeF", GROUND, ["thF", "shF"]))
FIG["stepback_burpee"] = seq(4.6, STAND(pin=("toeN", 140, GROUND)), CROUCH_HANDS, SB_HALF, SB_PLANK, SB_HALF2,
                             CROUCH_HANDS, STAND(pin=("toeN", 140, GROUND)),
                             times=[0, 0.15, 0.3, 0.45, 0.6, 0.75, 1])


SUB = 4  # tussenstappen per overgang


def build():
    out, problems = {}, []
    for key, spec in FIG.items():
        keyf = [frame(p) for p in spec["frames"]]
        frames, times = [keyf[0]], [spec["times"][0]]
        for i in range(1, len(keyf)):
            t0, t1 = spec["times"][i - 1], spec["times"][i]
            ja, jb = keyf[i - 1]["_j"], keyf[i]["_j"]
            same = all(abs(ja[k][0] - jb[k][0]) < 0.2 and abs(ja[k][1] - jb[k][1]) < 0.2 for k in ja)
            if not same:
                for k in range(1, SUB):
                    u = k / SUB
                    eased = u * u * (3 - 2 * u)
                    frames.append(lines_of(tween(ja, jb, eased)))
                    times.append(round(t0 + (t1 - t0) * u, 4))
            frames.append(keyf[i])
            times.append(t1)
        for i, f in enumerate(frames):
            for name, (x, y) in f["_j"].items():
                if y > GROUND + 3:
                    problems.append("{} frame {}: {} onder de grond ({:.1f})".format(key, i, name, y))
                if y < -30 or x < 32 or x > 278:
                    problems.append("{} frame {}: {} buiten beeld ({:.1f},{:.1f})".format(key, i, name, x, y))
            del f["_j"]
        out[key] = {"dur": spec["dur"], "times": times, "frames": frames, "key": [times.index(t) for t in spec["times"]], "deco": spec.get("deco", []),
                    "box": box_for(spec, frames)}
        if spec.get("view"):
            out[key]["view"] = spec["view"]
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
