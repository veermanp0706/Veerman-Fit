"""Trainingen: starten, sets vastleggen, afronden, streak en niveauvoorstel."""
import datetime as dt

import program

SUGGEST_AFTER = 5       # zoveel trainingen met alle doelen gehaald -> volgend niveau voorstellen
SNOOZE_DAYS = 3         # na "Nog niet" zo lang niet opnieuw vragen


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

    def set_level(self, level):
        level = min(max(int(level), 1), program.MAX_LEVEL)
        if level != self.level():
            self.s.set("level", level)
            self.s.set("level_since", now_iso())
        return level

    # --- sessies ----------------------------------------------------------
    def start(self):
        return self.s.execute(
            "INSERT INTO sessions(day, level, started) VALUES(?, ?, ?)",
            (today().isoformat(), self.level(), now_iso()),
        )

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

    def finish(self, session_id):
        sess = self.s.one("SELECT * FROM sessions WHERE id = ?", (session_id,))
        if not sess:
            raise ValueError("onbekende training")
        if not sess["finished"]:
            started = dt.datetime.fromisoformat(sess["started"])
            duration = int((dt.datetime.now() - started).total_seconds())
            self.s.execute(
                "UPDATE sessions SET finished = ?, duration_s = ? WHERE id = ?",
                (now_iso(), duration, session_id),
            )
            sess = self.s.one("SELECT * FROM sessions WHERE id = ?", (session_id,))
        return self.summary(sess)

    def summary(self, sess):
        cur = self.values(sess["id"])
        prev_sess = self.last_finished(before_id=sess["id"])
        prev = self.values(prev_sess["id"]) if prev_sess else {}

        def reps_total(vals):
            return sum(sum(v) for k, v in vals.items() if program.EXERCISES[k]["kind"] == "reps")

        rows = []
        for key in program.ORDER:
            if key not in cur:
                continue
            ex = program.EXERCISES[key]
            now_sum, before = sum(cur[key]), prev.get(key)
            diff = None if before is None else now_sum - sum(before)
            if ex["kind"] == "time":
                text = " · ".join("{} s".format(v) for v in cur[key])
            else:
                text = "·".join(str(v) for v in cur[key])
            rows.append({"key": key, "name": ex["name"], "kind": ex["kind"], "text": text, "diff": diff})

        streak, longest = self.streaks()
        total = reps_total(cur)
        return {
            "id": sess["id"],
            "duration_s": sess["duration_s"] or 0,
            "reps": total,
            "reps_diff": (total - reps_total(prev)) if prev_sess else None,
            "rows": rows,
            "streak": streak,
            "longest": longest,
            "suggestion": self.suggestion(),
        }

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
            "SELECT id FROM sessions WHERE finished IS NOT NULL AND level = ? AND started >= ? "
            "ORDER BY id DESC LIMIT ?",
            (level, since, SUGGEST_AFTER),
        )
        if len(recent) < SUGGEST_AFTER:
            return None
        if not all(program.targets_met(level, self.values(r["id"])) for r in recent):
            return None
        nxt = level + 1
        return {"level": nxt, "count": SUGGEST_AFTER,
                "minutes": program.minutes(nxt, self.rest()), "describe": program.describe(nxt)}

    def snooze(self):
        self.s.set("suggest_snooze", (today() + dt.timedelta(days=SNOOZE_DAYS)).isoformat())

    # --- overzicht ------------------------------------------------------------
    def today_plan(self):
        level = self.level()
        last = self.last_finished()
        prev = self.values(last["id"]) if last else {}
        items = program.plan(level)
        for it in items:
            it["previous"] = prev.get(it["key"])
        return {"level": level, "minutes": program.minutes(level, self.rest()),
                "rest_s": self.rest(), "exercises": items}

    def trained_today(self):
        return today() in self.trained_days()

    def recent(self, limit=10):
        rows = self.s.query(
            "SELECT id, day, level, duration_s FROM sessions WHERE finished IS NOT NULL "
            "ORDER BY id DESC LIMIT ?", (limit,))
        for r in rows:
            vals = self.values(r["id"])
            r["met"] = program.targets_met(r["level"], vals)
            r["reps"] = sum(sum(v) for k, v in vals.items() if program.EXERCISES[k]["kind"] == "reps")
        return rows
