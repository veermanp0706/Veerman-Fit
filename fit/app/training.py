"""Trainingen: plan van de dag, starten, sets vastleggen, afronden, streak en niveauvoorstel."""
import datetime as dt
import json
import random

import program

SUGGEST_AFTER = 5       # zoveel trainingen met alle doelen gehaald -> volgend niveau voorstellen
SNOOZE_DAYS = 3         # na "Nog niet" zo lang niet opnieuw vragen
RECENT_SESSIONS = 2     # oefeningen uit zoveel laatste trainingen worden overgeslagen
ANCHOR_EVERY = 6        # anker (push-up, squat, plank) minstens eens per zoveel trainingen


def today():
    return dt.date.today()


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


class Training:
    def __init__(self, store):
        self.s = store

    # --- instellingen ---------------------------------------------------
    def level(self):
        return int(self.s.get("level", 3))

    def rest(self):
        return int(self.s.get("rest_s", 30))

    def quiet_before(self):
        """Tijd (UU:MM) tot wanneer de training automatisch stil is; leeg = uit."""
        return self.s.get("quiet_before", "08:00")

    def quiet_today(self):
        override = self.s.get("quiet:" + today().isoformat())
        if override is not None:
            return bool(override)
        qb = self.quiet_before()
        return bool(qb) and dt.datetime.now().strftime("%H:%M") < qb

    def set_quiet_today(self, on):
        self.s.set("quiet:" + today().isoformat(), bool(on))
        return self.today_plan()

    def set_level(self, level):
        level = program.clamp_level(level)
        if level != self.level():
            self.s.set("level", level)
            self.s.set("level_since", now_iso())
            self._drop_today_plan()
        return level

    # --- plan van de dag --------------------------------------------------
    def _plan_key(self):
        return "plan:" + today().isoformat()

    def _drop_today_plan(self):
        if self.s.get(self._plan_key()) and not self.trained_today():
            self.s.execute("DELETE FROM settings WHERE key = ?", (self._plan_key(),))

    def _finished_plans(self, limit):
        out = []
        for r in self.s.query("SELECT plan FROM sessions WHERE finished IS NOT NULL AND plan IS NOT NULL "
                              "ORDER BY id DESC LIMIT ?", (limit,)):
            try:
                out.append(json.loads(r["plan"]))
            except ValueError:
                pass
        return out

    def _recent_keys(self):
        keys = set()
        for p in self._finished_plans(RECENT_SESSIONS):
            keys.update(e["key"] for e in p.get("exercises", []))
        return keys

    def _anchor_due(self, day_type):
        anchor = program.DAY_TYPES[day_type]["anchor"]
        if not anchor:
            return False
        recent = self._finished_plans(ANCHOR_EVERY)
        return not any(anchor in [e["key"] for e in p.get("exercises", [])] for p in recent)

    def today_plan(self, fresh=False):
        """Het plan voor vandaag; wordt één keer per dag samengesteld en bewaard."""
        plan = None if fresh else self.s.get(self._plan_key())
        started = self.s.one("SELECT 1 FROM sessions WHERE day = ?", (today().isoformat(),))
        quiet = self.quiet_today()
        if plan and not started and (plan.get("level") != self.level() or plan.get("v") != program.PLAN_VERSION
                                     or plan.get("rest") != self.rest()):
            plan = None
        if plan and not started and bool(plan.get("quiet")) != quiet:
            if quiet:   # alleen de springoefeningen vervangen, de rest blijft
                plan = dict(self._personalize(program.make_quiet(plan, self.level(), self._recent_keys(), rest_s=self.rest())),
                            level=plan.get("level"), rest=plan.get("rest"))
                self.s.set(self._plan_key(), plan)
            else:
                plan = None
        if not plan:
            day = self.day_type()
            plan = self._personalize(program.generate(self.level(), day, self._recent_keys(), self._anchor_due(day),
                                                      rest_s=self.rest(), quiet=quiet))
            plan["level"] = self.level()
            plan["rest"] = self.rest()
            self.s.set(self._plan_key(), plan)
        prev_values = self._previous_values()
        for e in plan["exercises"]:
            e["previous"] = prev_values.get(e["key"])
        return dict(plan, minutes=program.minutes(plan, self.rest()), rest_s=self.rest())

    def day_type(self, offset=0):
        rot = int(self.s.get("rotation", 0)) + offset
        return program.ROTATION[rot % len(program.ROTATION)]

    def alternatives(self, index, any_group=False):
        plan = self.s.get(self._plan_key()) or self.today_plan()
        index = int(index)
        if not 0 <= index < len(plan["exercises"]):
            raise ValueError("ongeldige oefening")
        return {"current": plan["exercises"][index], "quiet": self.quiet_today(),
                "options": program.alternatives(plan, index, self.level(), self.quiet_today(), any_group)}

    def swap(self, index, key=None):
        plan = self.s.get(self._plan_key()) or self.today_plan()
        index = int(index)
        if not 0 <= index < len(plan["exercises"]):
            raise ValueError("ongeldige oefening")
        plan = self._personalize(program.swap(plan, index, self.level(), self._recent_keys(), rest_s=self.rest(), key=key,
                                              quiet=bool(plan.get("quiet"))))
        plan.pop("minutes", None)
        plan.pop("rest_s", None)
        self.s.set(self._plan_key(), plan)
        sess = self.s.one("SELECT id FROM sessions WHERE day = ? AND finished IS NULL ORDER BY id DESC LIMIT 1",
                          (today().isoformat(),))
        if sess:
            self.s.execute("UPDATE sessions SET plan = ? WHERE id = ?", (json.dumps(self._bare(plan)), sess["id"]))
        return self.today_plan()

    @staticmethod
    def _bare(plan):
        return {"day": plan.get("day"), "day_name": plan.get("day_name"),
                "exercises": [{k: e[k] for k in ("key", "sets", "target", "kind", "name", "group")}
                              for e in plan["exercises"]]}

    def _previous_targets(self):
        """Het doel per oefening in de laatste afgeronde training waarin die oefening zat."""
        out = {}
        for r in self.s.query("SELECT plan FROM sessions WHERE finished IS NOT NULL AND plan IS NOT NULL "
                              "ORDER BY id DESC LIMIT 60"):
            try:
                for e in json.loads(r["plan"]).get("exercises", []):
                    out.setdefault(e["key"], e.get("target"))
            except (ValueError, TypeError):
                continue
        return out

    def _personalize(self, plan):
        """Past de doelen aan op wat je de vorige keer haalde, en daarna het aantal sets op de 12–15 minuten."""
        prev_t, prev_v, level = self._previous_targets(), self._previous_values(), self.level()
        for e in plan["exercises"]:
            base = program.target(e["key"], level)
            e["target"] = program.progress(e["kind"], base, prev_t.get(e["key"]), prev_v.get(e["key"]))
        return program.fit_duration(plan, self.rest())

    def _previous_values(self):
        """Laatste vastgelegde waarden per oefening (over alle trainingen heen)."""
        out = {}
        rows = self.s.query(
            "SELECT x.exercise, x.set_no, x.value, x.session_id FROM sets x JOIN sessions s ON s.id = x.session_id "
            "WHERE s.finished IS NOT NULL ORDER BY x.session_id DESC, x.set_no")
        seen_session = {}
        for r in rows:
            sid = seen_session.setdefault(r["exercise"], r["session_id"])
            if sid == r["session_id"]:
                out.setdefault(r["exercise"], []).append(r["value"])
        return out

    # --- sessies ----------------------------------------------------------
    def start(self):
        plan = self.today_plan()
        return self.s.execute(
            "INSERT INTO sessions(day, level, started, plan) VALUES(?, ?, ?, ?)",
            (today().isoformat(), self.level(), now_iso(), json.dumps(self._bare(plan))),
        ), plan

    def log_set(self, session_id, exercise, set_no, value):
        if exercise not in program.EXERCISES:
            raise ValueError("onbekende oefening")
        self.s.execute(
            "INSERT INTO sets(session_id, exercise, set_no, value) VALUES(?, ?, ?, ?) "
            "ON CONFLICT(session_id, exercise, set_no) DO UPDATE SET value = excluded.value",
            (int(session_id), exercise, int(set_no), max(0, int(value))),
        )

    def values(self, session_id):
        out = {}
        for r in self.s.query(
            "SELECT exercise, set_no, value FROM sets WHERE session_id = ? ORDER BY exercise, set_no",
            (session_id,),
        ):
            out.setdefault(r["exercise"], []).append(r["value"])
        return out

    def last_finished(self, before_id=None):
        if before_id is None:
            return self.s.one("SELECT * FROM sessions WHERE finished IS NOT NULL ORDER BY id DESC LIMIT 1")
        return self.s.one(
            "SELECT * FROM sessions WHERE finished IS NOT NULL AND id < ? ORDER BY id DESC LIMIT 1",
            (before_id,),
        )

    def session_plan(self, sess):
        if sess.get("plan"):
            try:
                return json.loads(sess["plan"]).get("exercises", [])
            except ValueError:
                pass
        return program.legacy_plan(sess["level"])

    def met(self, sess):
        return program.targets_met(self.session_plan(sess), self.values(sess["id"]))

    def finish(self, session_id):
        sess = self.s.one("SELECT * FROM sessions WHERE id = ?", (session_id,))
        if not sess:
            raise ValueError("onbekende training")
        if not sess["finished"]:
            started = dt.datetime.fromisoformat(sess["started"])
            duration = int((dt.datetime.now() - started).total_seconds())
            self.s.execute("UPDATE sessions SET finished = ?, duration_s = ? WHERE id = ?",
                           (now_iso(), duration, session_id))
            self.s.set("rotation", int(self.s.get("rotation", 0)) + 1)
            sess = self.s.one("SELECT * FROM sessions WHERE id = ?", (session_id,))
        return self.summary(sess)

    def summary(self, sess):
        cur = self.values(sess["id"])
        prev = self._previous_values_before(sess["id"])

        def reps_total(vals):
            return sum(sum(v) for k, v in vals.items()
                       if k in program.EXERCISES and program.EXERCISES[k]["kind"] == "reps")

        rows = []
        order = [e["key"] for e in self.session_plan(sess)] + [k for k in cur if k not in [e["key"] for e in self.session_plan(sess)]]
        for key in order:
            if key not in cur or key not in program.EXERCISES:
                continue
            ex = program.EXERCISES[key]
            before = prev.get(key)
            diff = None if before is None else sum(cur[key]) - sum(before)
            text = " · ".join("{} s".format(v) for v in cur[key]) if ex["kind"] == "time" else "·".join(str(v) for v in cur[key])
            rows.append({"key": key, "name": ex["name"], "kind": ex["kind"], "text": text, "diff": diff})

        last_before = self.last_finished(before_id=sess["id"])
        total = reps_total(cur)
        streak, longest = self.streaks()
        return {
            "id": sess["id"], "duration_s": sess["duration_s"] or 0, "reps": total,
            "reps_diff": (total - reps_total(self.values(last_before["id"]))) if last_before else None,
            "rows": rows, "streak": streak, "longest": longest, "suggestion": self.suggestion(),
        }

    def _previous_values_before(self, session_id):
        out, seen = {}, {}
        for r in self.s.query(
                "SELECT x.exercise, x.set_no, x.value, x.session_id FROM sets x JOIN sessions s ON s.id = x.session_id "
                "WHERE s.finished IS NOT NULL AND x.session_id < ? ORDER BY x.session_id DESC, x.set_no", (session_id,)):
            sid = seen.setdefault(r["exercise"], r["session_id"])
            if sid == r["session_id"]:
                out.setdefault(r["exercise"], []).append(r["value"])
        return out

    # --- streak -------------------------------------------------------------
    def trained_days(self):
        return {dt.date.fromisoformat(r["day"]) for r in
                self.s.query("SELECT DISTINCT day FROM sessions WHERE finished IS NOT NULL")}

    def streaks(self):
        days = self.trained_days()
        t = today()
        d = t if t in days else t - dt.timedelta(days=1)
        current = 0
        while d in days:
            current += 1
            d -= dt.timedelta(days=1)
        longest, run, last = 0, 0, None
        for d in sorted(days):
            run = run + 1 if last and d - last == dt.timedelta(days=1) else 1
            longest = max(longest, run)
            last = d
        return current, longest

    def week(self):
        days = self.trained_days()
        t = today()
        monday = t - dt.timedelta(days=t.weekday())
        week = [monday + dt.timedelta(days=i) in days for i in range(7)]
        return {"days": week, "count": sum(week), "today_index": t.weekday()}

    # --- niveau -------------------------------------------------------------
    def suggestion(self):
        level = self.level()
        if level >= program.MAX_LEVEL:
            return None
        snooze = self.s.get("suggest_snooze")
        if snooze and dt.date.fromisoformat(snooze) > today():
            return None
        since = self.s.get("level_since", "")
        recent = self.s.query(
            "SELECT * FROM sessions WHERE finished IS NOT NULL AND level = ? AND started >= ? "
            "ORDER BY id DESC LIMIT ?", (level, since, SUGGEST_AFTER))
        if len(recent) < SUGGEST_AFTER or not all(self.met(r) for r in recent):
            return None
        nxt = level + 1
        return {"level": nxt, "count": SUGGEST_AFTER, "describe": program.describe(nxt)}

    def snooze(self):
        self.s.set("suggest_snooze", (today() + dt.timedelta(days=SNOOZE_DAYS)).isoformat())

    # --- balans ----------------------------------------------------------------
    def balance(self, days=7):
        """Gedane sets per spiergroep in de laatste `days` dagen, met het doel per week."""
        since = (today() - dt.timedelta(days=days - 1)).isoformat()
        rows = self.s.query("SELECT st.exercise, COUNT(*) AS n FROM sets st JOIN sessions se ON se.id = st.session_id "
                            "WHERE se.day >= ? GROUP BY st.exercise", (since,))
        per = {g: 0 for g in program.WEEKLY_TARGET}
        for r in rows:
            g = program.EXERCISES.get(r["exercise"], {}).get("group")
            if g in per:
                per[g] += r["n"]
        return [{"group": g, "name": program.GROUPS[g], "sets": per[g], "target": t}
                for g, t in program.WEEKLY_TARGET.items()]

    def upcoming(self, n=7):
        """Welk dagtype de komende dagen aan de beurt is (vanaf vandaag)."""
        done = self.trained_today()
        out = []
        for i in range(n):
            d = today() + dt.timedelta(days=i)
            if i == 0 and done:
                plan = self.s.get(self._plan_key()) or {}
                out.append({"day": d.isoformat(), "type": plan.get("day"), "name": plan.get("day_name", ""), "done": True})
                continue
            t = self.day_type(i - (1 if done else 0))
            out.append({"day": d.isoformat(), "type": t, "name": program.DAY_TYPES[t]["name"], "done": False})
        return out

    # --- overzicht ------------------------------------------------------------
    def trained_today(self):
        return today() in self.trained_days()

    def recent(self, limit=10):
        rows = self.s.query("SELECT * FROM sessions WHERE finished IS NOT NULL ORDER BY id DESC LIMIT ?", (limit,))
        out = []
        for r in rows:
            vals = self.values(r["id"])
            plan = json.loads(r["plan"]) if r.get("plan") else {}
            out.append({"id": r["id"], "day": r["day"], "level": r["level"], "duration_s": r["duration_s"],
                        "day_name": plan.get("day_name", ""), "met": self.met(r),
                        "reps": sum(sum(v) for k, v in vals.items()
                                    if k in program.EXERCISES and program.EXERCISES[k]["kind"] == "reps")})
        return out
