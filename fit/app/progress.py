"""Vooruitgang en beloning: kalender, records, mijlpalen, rangen, maanduitdaging, testdag en jaaroverzicht."""
import calendar
import datetime as dt
import json

import program

RANKS = [("Rekruut", 0), ("Soldaat", 10), ("Korporaal", 25), ("Sergeant", 50), ("Sergeant-majoor", 100),
         ("Luitenant", 150), ("Kapitein", 250), ("Majoor", 365), ("Kolonel", 500)]
MILESTONES = {
    "trainings": [10, 25, 50, 100, 150, 200, 250, 365, 500, 750, 1000],
    "reps": [1000, 2500, 5000, 10000, 25000, 50000, 100000],
    "streak": [7, 14, 30, 60, 100, 200, 365],
}
TEST_EVERY = 28
TESTS = [("pushups", "Max push-ups", "Zoveel mogelijk in één keer", "reps"),
         ("plank", "Plank", "Zo lang mogelijk volhouden", "time"),
         ("squats", "Squats", "Zoveel mogelijk in 1 minuut", "reps")]
MONTHS_NL = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
             "november", "december"]


def _keys(pred):
    return [k for k, e in program.EXERCISES.items() if pred(e, k)]


# maanduitdaging: per maand een andere familie; alle varianten tellen mee
FAMILIES = [
    ("push", "push-ups", "reps", _keys(lambda e, k: e["group"] == "push" and e["kind"] == "reps"), 400),
    ("squat", "squats", "reps", _keys(lambda e, k: e["group"] == "legs" and e.get("pattern") == "squat" and e["kind"] == "reps"), 400),
    ("plank", "minuten plank", "time", _keys(lambda e, k: e["group"] == "core" and e["kind"] == "time"), 1200),
    ("burpee", "burpees", "reps", _keys(lambda e, k: "burpee" in k or k == "eight_count"), 60),
]


def today():
    return dt.date.today()


class Progress:
    def __init__(self, store, training):
        self.s = store
        self.t = training

    # --- basis ------------------------------------------------------------------
    def _sessions(self, until_id=None):
        sql = "SELECT * FROM sessions WHERE finished IS NOT NULL"
        args = []
        if until_id is not None:
            sql += " AND id <= ?"
            args.append(until_id)
        return self.s.query(sql + " ORDER BY id", args)

    @staticmethod
    def _plan(sess):
        try:
            return json.loads(sess.get("plan") or "{}")
        except ValueError:
            return {}

    def _is_test(self, sess):
        return self._plan(sess).get("day") == "T"

    def _sets(self, where="", args=()):
        return self.s.query("SELECT x.session_id, x.exercise, x.set_no, x.value, s.day FROM sets x "
                            "JOIN sessions s ON s.id = x.session_id WHERE s.finished IS NOT NULL " + where +
                            " ORDER BY x.session_id, x.set_no", args)

    @staticmethod
    def _reps(rows):
        return sum(r["value"] for r in rows if r["exercise"] in program.EXERCISES
                   and program.EXERCISES[r["exercise"]]["kind"] == "reps")

    # --- rangen -------------------------------------------------------------------
    def points(self, until_id=None):
        sess = self._sessions(until_id)
        return len(sess) + sum(1 for x in sess if self._is_test(x))   # een testdag telt dubbel

    def rank(self, until_id=None):
        pts = self.points(until_id)
        idx = max(i for i, (_, need) in enumerate(RANKS) if pts >= need)
        nxt = RANKS[idx + 1] if idx + 1 < len(RANKS) else None
        return {"index": idx, "name": RANKS[idx][0], "points": pts,
                "next": {"name": nxt[0], "need": nxt[1], "left": nxt[1] - pts} if nxt else None,
                "all": [{"name": n, "need": need} for n, need in RANKS]}

    # --- records & mijlpalen ----------------------------------------------------
    def records_in(self, session_id):
        """Oefeningen waarin deze training je beste set ooit had (beter dan alles ervoor)."""
        out = []
        cur = {}
        for r in self._sets("AND x.session_id = ?", (session_id,)):
            cur.setdefault(r["exercise"], []).append(r["value"])
        for key, vals in cur.items():
            if key not in program.EXERCISES:
                continue
            prev = self.s.one("SELECT MAX(x.value) AS m FROM sets x JOIN sessions s ON s.id = x.session_id "
                              "WHERE s.finished IS NOT NULL AND x.exercise = ? AND x.session_id < ?", (key, session_id))
            if prev and prev["m"] is not None and max(vals) > prev["m"]:
                ex = program.EXERCISES[key]
                out.append({"key": key, "name": ex["name"], "kind": ex["kind"], "value": max(vals), "was": prev["m"]})
        return out

    def _totals(self, until_id):
        sess = self._sessions(until_id)
        reps = self._reps(self._sets("AND x.session_id <= ?", (until_id,)))
        days = sorted({dt.date.fromisoformat(x["day"]) for x in sess})
        streak = 0
        if days:
            d = days[-1]
            while d in set(days):
                streak += 1
                d -= dt.timedelta(days=1)
        return {"trainings": len(sess), "reps": reps, "streak": streak}

    def milestones_in(self, session_id):
        prev = self.s.one("SELECT MAX(id) AS id FROM sessions WHERE finished IS NOT NULL AND id < ?", (session_id,))
        before = self._totals(prev["id"]) if prev and prev["id"] else {"trainings": 0, "reps": 0, "streak": 0}
        after = self._totals(session_id)
        out = []
        for kind, steps in MILESTONES.items():
            for m in steps:
                if before[kind] < m <= after[kind]:
                    out.append({"kind": kind, "value": m})
        return out

    def finish_extras(self, session_id):
        """Alles voor het afrondingsscherm: bevordering, records, mijlpalen, bijdrage aan de uitdaging."""
        prev = self.s.one("SELECT MAX(id) AS id FROM sessions WHERE finished IS NOT NULL AND id < ?", (session_id,))
        before = self.rank(prev["id"]) if prev and prev["id"] else self.rank(0)
        after = self.rank(session_id)
        ch = self.challenge()
        fam = next(f for f in FAMILIES if f[0] == ch["family"])
        added = sum(r["value"] for r in self._sets("AND x.session_id = ?", (session_id,)) if r["exercise"] in fam[3])
        return {"promoted": after if after["index"] > before["index"] else None, "rank": after,
                "records": self.records_in(session_id), "milestones": self.milestones_in(session_id),
                "challenge": dict(ch, added=self._unit(ch, added))}

    # --- maanduitdaging ---------------------------------------------------------
    @staticmethod
    def _unit(ch, raw):
        return round(raw / 60) if ch["kind"] == "time" else raw

    def _family_total(self, keys, start, end):
        rows = self._sets("AND s.day BETWEEN ? AND ?", (start.isoformat(), end.isoformat()))
        return sum(r["value"] for r in rows if r["exercise"] in keys)

    def challenge(self, day=None):
        day = day or today()
        start = day.replace(day=1)
        end = day.replace(day=calendar.monthrange(day.year, day.month)[1])
        key = "challenge:" + start.strftime("%Y-%m")
        saved = self.s.get(key)
        fam = FAMILIES[(day.year * 12 + day.month) % len(FAMILIES)]
        if not saved or saved.get("family") != fam[0]:
            prev_end = start - dt.timedelta(days=1)
            prev = self._family_total(fam[3], prev_end.replace(day=1), prev_end)
            if fam[2] == "time":
                prev /= 60
            level_min = fam[4] * self.t.level() / (60 if fam[2] == "time" else 1)
            goal = max(prev * 1.1, level_min)
            step = 10 if fam[2] == "time" else (10 if fam[0] == "burpee" else 50)
            saved = {"family": fam[0], "target": int(round(goal / step) * step) or step}
            self.s.set(key, saved)
        done = self._family_total(fam[3], start, end)
        done = round(done / 60) if fam[2] == "time" else done
        days = end.day
        left_days = (end - day).days + 1
        expected = saved["target"] * day.day / days
        return {"family": fam[0], "label": fam[1], "kind": fam[2], "month": MONTHS_NL[day.month - 1],
                "target": saved["target"], "done": done, "left": max(0, saved["target"] - done),
                "days_left": left_days, "on_track": done >= expected * 0.95, "reached": done >= saved["target"]}

    # --- testdag -----------------------------------------------------------------
    def _tests(self):
        return [x for x in self._sessions() if self._is_test(x)]

    def test_status(self):
        start = self.s.get("test_start")
        if not start:
            start = today().isoformat()
            self.s.set("test_start", start)
        tests = self._tests()
        last = dt.date.fromisoformat(tests[-1]["day"]) if tests else None
        due_on = (last or dt.date.fromisoformat(start)) + dt.timedelta(days=TEST_EVERY)
        post = self.s.get("test_postpone")
        if post and dt.date.fromisoformat(post) > due_on:
            due_on = dt.date.fromisoformat(post)
        done_today = bool(last and last == today())
        history = self.test_history()
        return {"due": today() >= due_on and not done_today and not self.t.trained_today(), "due_on": due_on.isoformat(),
                "tests": [{"key": k, "name": n, "desc": d, "kind": kind,
                           "last": history[-1]["values"].get(k) if history else None} for k, n, d, kind in TESTS],
                "history": history}

    def postpone_test(self):
        self.s.set("test_postpone", (today() + dt.timedelta(days=1)).isoformat())
        return self.test_status()

    def test_history(self):
        out = []
        for sess in self._tests():
            vals = {r["exercise"]: r["value"] for r in self._sets("AND x.session_id = ?", (sess["id"],))}
            out.append({"day": sess["day"], "values": vals})
        return out

    def save_test(self, values):
        """Slaat een testdag op als afgeronde training (telt mee voor reeks, kalender en records), zonder de cyclus
        te laten doorschuiven."""
        vals = {k: max(0, int(values.get(k) or 0)) for k, _, _, _ in TESTS}
        now = dt.datetime.now().replace(microsecond=0)
        plan = {"day": "T", "day_name": "Testdag",
                "exercises": [{"key": k, "sets": 1, "target": 0, "kind": kind, "name": n,
                               "group": program.EXERCISES[k]["group"]} for k, n, _, kind in TESTS]}
        sid = self.s.execute("INSERT INTO sessions(day, level, started, finished, duration_s, plan) VALUES(?, ?, ?, ?, ?, ?)",
                             (today().isoformat(), self.t.level(), now.isoformat(), now.isoformat(),
                              int(values.get("duration_s") or 0), json.dumps(plan)))
        for k, v in vals.items():
            if v:
                self.s.execute("INSERT INTO sets(session_id, exercise, set_no, value) VALUES(?, ?, 1, ?)", (sid, k, v))
        self.s.set("test_postpone", None)
        hist = self.test_history()
        prev = hist[-2]["values"] if len(hist) > 1 else {}
        return {"values": vals, "previous": prev, "previous_day": hist[-2]["day"] if len(hist) > 1 else None,
                "history": hist, "next": (today() + dt.timedelta(days=TEST_EVERY)).isoformat(),
                **self.finish_extras(sid)}

    # --- kalender ----------------------------------------------------------------
    def calendar(self, month):
        y, m = (int(x) for x in month.split("-"))
        start = dt.date(y, m, 1)
        end = dt.date(y, m, calendar.monthrange(y, m)[1])
        days = {}
        reps_by = {}
        for r in self._sets("AND s.day BETWEEN ? AND ?", (start.isoformat(), end.isoformat())):
            if r["exercise"] in program.EXERCISES and program.EXERCISES[r["exercise"]]["kind"] == "reps":
                reps_by[r["session_id"]] = reps_by.get(r["session_id"], 0) + r["value"]
        secs = 0
        for sess in self.s.query("SELECT * FROM sessions WHERE finished IS NOT NULL AND day BETWEEN ? AND ? ORDER BY id",
                                 (start.isoformat(), end.isoformat())):
            p = self._plan(sess)
            days[sess["day"]] = {"type": p.get("day"), "name": p.get("day_name"), "session_id": sess["id"],
                                 "reps": reps_by.get(sess["id"], 0), "duration_s": sess["duration_s"] or 0}
            secs += sess["duration_s"] or 0
        planned = {}
        t = today()
        offset = 0 if not self.t.trained_today() else 1
        d = t if offset == 0 else t + dt.timedelta(days=1)
        i = 0
        while d <= end:
            if d >= start:
                k = self.t.day_type(i)
                planned[d.isoformat()] = {"type": k, "name": program.DAY_TYPES[k]["name"]}
            d += dt.timedelta(days=1)
            i += 1
        return {"month": month, "label": MONTHS_NL[m - 1] + " " + str(y), "today": t.isoformat(),
                "days": days, "planned": planned,
                "totals": {"trainings": len(days), "reps": sum(v["reps"] for v in days.values()), "seconds": secs},
                "first": self.s.one("SELECT MIN(day) AS d FROM sessions WHERE finished IS NOT NULL")["d"]}

    def day_detail(self, day):
        sess = self.s.query("SELECT * FROM sessions WHERE finished IS NOT NULL AND day = ? ORDER BY id", (day,))
        out = []
        for x in sess:
            p = self._plan(x)
            rec = {r["key"] for r in self.records_in(x["id"])}
            per = {}
            for r in self._sets("AND x.session_id = ?", (x["id"],)):
                per.setdefault(r["exercise"], []).append(r["value"])
            order = [e["key"] for e in p.get("exercises", [])] + [k for k in per if k not in [e["key"] for e in p.get("exercises", [])]]
            rows = []
            for k in order:
                if k not in per or k not in program.EXERCISES:
                    continue
                ex = program.EXERCISES[k]
                rows.append({"key": k, "name": ex["name"], "kind": ex["kind"], "values": per[k], "record": k in rec})
            out.append({"type": p.get("day"), "name": p.get("day_name") or "Training", "started": x["started"],
                        "duration_s": x["duration_s"] or 0, "level": x["level"], "rows": rows,
                        "reps": sum(sum(r["values"]) for r in rows if r["kind"] == "reps"), "records": len(rec)})
        return {"day": day, "sessions": out}

    # --- jaaroverzicht -------------------------------------------------------------
    def year_review(self, year):
        start, end = dt.date(year, 1, 1), dt.date(year, 12, 31)
        sess = self.s.query("SELECT * FROM sessions WHERE finished IS NOT NULL AND day BETWEEN ? AND ? ORDER BY id",
                            (start.isoformat(), end.isoformat()))
        if not sess:
            return None
        sets = self._sets("AND s.day BETWEEN ? AND ?", (start.isoformat(), end.isoformat()))
        days = sorted({dt.date.fromisoformat(x["day"]) for x in sess})
        longest, run, last = 0, 0, None
        for d in days:
            run = run + 1 if last and d - last == dt.timedelta(days=1) else 1
            longest = max(longest, run)
            last = d
        fav = {}
        for r in sets:
            if r["exercise"] in program.EXERCISES and program.EXERCISES[r["exercise"]]["kind"] == "reps":
                fav[r["exercise"]] = fav.get(r["exercise"], 0) + r["value"]
        fav_key = max(fav, key=fav.get) if fav else None
        records = sum(len(self.records_in(x["id"])) for x in sess)
        first_day = days[0]
        weeks = max(1, ((min(end, today()) - first_day).days + 1) / 7)
        w = self.s.query("SELECT value FROM measurements WHERE type = 'weight' AND status = 'ok' AND day BETWEEN ? AND ? "
                         "ORDER BY ts", (start.isoformat(), end.isoformat()))
        return {"year": year, "trainings": len(sess), "reps": self._reps(sets),
                "seconds": sum(x["duration_s"] or 0 for x in sess), "per_week": round(len(sess) / weeks, 1),
                "first_day": first_day.isoformat(), "longest": longest,
                "favorite": {"name": program.EXERCISES[fav_key]["name"], "reps": fav[fav_key]} if fav_key else None,
                "records": records, "weight_delta": round(w[-1]["value"] - w[0]["value"], 1) if len(w) > 1 else None,
                "rank": self.rank(sess[-1]["id"])}

    def year_card(self):
        """Van 28 december tot en met 7 januari: welk jaar het overzicht toont, anders None."""
        t = today()
        if (t.month == 12 and t.day >= 28) or (t.month == 1 and t.day <= 7):
            year = t.year if t.month == 12 else t.year - 1
            r = self.year_review(year)
            return {"year": year, "trainings": r["trainings"]} if r else None
        return None


def weight_goal_info(store, points, goal):
    """Verwachte datum om je doelgewicht te halen, op basis van de metingen van de laatste 8 weken."""
    if not goal or not points:
        return None
    last = points[-1][1]
    if last <= goal:
        return {"goal": goal, "left": 0, "reached": True, "eta": None}
    since = today() - dt.timedelta(days=56)
    recent = [(dt.date.fromisoformat(d), v) for d, v in points if dt.date.fromisoformat(d) >= since]
    eta = None
    if len(recent) >= 3:
        xs = [(d - recent[0][0]).days for d, _ in recent]
        ys = [v for _, v in recent]
        n = len(xs)
        mx, my = sum(xs) / n, sum(ys) / n
        den = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else 0
        if slope < -0.005:   # minstens ~35 gram per week omlaag
            days = (last - goal) / -slope
            if days < 730:
                eta = (dt.date.fromisoformat(points[-1][0]) + dt.timedelta(days=round(days))).isoformat()
    return {"goal": goal, "left": round(last - goal, 1), "reached": False, "eta": eta}
