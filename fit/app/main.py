#!/usr/bin/env python3
"""Fit – web-app voor dagelijkse training. Serveert de frontend en een JSON-API op poort 8100."""
import datetime as dt
import json
import re
import mimetypes
import os
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import hasensors
import health
import insight
import meals
import food
import notify
import program
from storage import Store
from training import Training

VERSION = "0.7.0"
DATA = os.environ.get("DATA_DIR", "/data")
PORT = int(os.environ.get("PORT", "8100"))
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
MAX_JSON = 5 * 1024 * 1024
MAX_UPLOAD = 4 * 1024 * 1024 * 1024


def load_options():
    try:
        with open(os.path.join(DATA, "options.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


class App:
    def __init__(self):
        os.makedirs(DATA, exist_ok=True)
        opts = load_options()
        self.demo = bool(opts.get("demo")) or os.environ.get("DEMO") == "1"
        db = "demo.db" if self.demo else "fit.db"
        self.store = Store(os.path.join(DATA, db))
        self.training = Training(self.store)
        self.meals = meals.Meals(self.store)
        self.importer = health.Importer(self.store, DATA)
        self.sensors = hasensors.SensorSync(self.store)
        if self.demo:
            import demo
            demo.seed(self.store)

    @staticmethod
    def with_media(plan):
        """Voegt per oefening een video toe als static/media/<oefening>.mp4 bestaat."""
        for ex in plan["exercises"]:
            if os.path.isfile(os.path.join(STATIC, "media", ex["key"] + ".mp4")):
                ex["video"] = "media/" + ex["key"] + ".mp4"
        return plan

    # --- GET ---------------------------------------------------------------
    def api_today(self, q):
        t = self.training
        monday = dt.date.today() - dt.timedelta(days=dt.date.today().weekday())
        streak, longest = t.streaks()
        weight = insight.series(self.store, "weight", 30)
        fat = insight.series(self.store, "bodyfat", 30)
        return {
            "date": dt.date.today().isoformat(),
            "day_number": streak + (0 if t.trained_today() else 1),
            "streak": streak, "longest": longest,
            "trained_today": t.trained_today(),
            "week": t.week(),
            "plan": self.with_media(t.today_plan()),
            "quiet": t.quiet_today(), "quiet_before": t.quiet_before(),
            "cycle": [{"type": k, "name": program.DAY_TYPES[k]["name"]} for k in program.ROTATION],
            "weight": weight, "bodyfat": fat,
            "body": self._body(),
            "food_today": food.day_view(self.store, dt.date.today(), self.kcal_goal()) if food.has_data(self.store) else None,
            "week_food": food.week_status(self.store, monday, monday + dt.timedelta(days=6), self.kcal_goal()),
            "suggestion": t.suggestion(),
        }

    def _body(self):
        """Laatste gewicht en vet met het verschil t.o.v. een week eerder."""
        out = {}
        for kind in ("weight", "bodyfat"):
            last = insight.latest(self.store, kind)
            if not last:
                out[kind] = None
                continue
            ref_day = (dt.date.fromisoformat(last["day"]) - dt.timedelta(days=7)).isoformat()
            prev = self.store.one("SELECT AVG(value) AS v FROM measurements WHERE type = ? AND status = 'ok' AND day BETWEEN ? AND ?",
                                  (kind, (dt.date.fromisoformat(ref_day) - dt.timedelta(days=2)).isoformat(), ref_day))
            out[kind] = {"value": round(last["value"], 1), "ts": last["ts"],
                         "delta7": round(last["value"] - prev["v"], 1) if prev and prev["v"] is not None else None}
        return out

    def api_training(self, q):
        t = self.training
        return {"plan": self.with_media(t.today_plan()), "recent": t.recent(14),
                "balance": t.balance(), "upcoming": t.upcoming(),
                "quiet": t.quiet_today(),
                "levels": [{"level": n, "describe": program.describe(n)} for n in range(1, program.MAX_LEVEL + 1)],
                "library": {g: [{"key": k, "name": e["name"], "level": e["level"], "kind": e["kind"], "tip": e["tip"], "jump": e["jump"],
                                 "per_side": e["per_side"], "target": program.target(k, t.level())}
                                for k, e in program.EXERCISES.items() if e["group"] == g] for g in program.GROUPS},
                "groups": program.GROUPS}

    def api_insight(self, q):
        period = q.get("periode", ["jaar"])[0]
        if period not in insight.PERIODS:
            period = "jaar"
        days = insight.PERIODS[period]
        since = insight.ALL_SINCE if period == "alles" else None
        window = insight.WINDOW[period]
        return {
            "period": period,
            "window": window,
            "weight": insight.series(self.store, "weight", days, since, window),
            "bodyfat": insight.series(self.store, "bodyfat", days, since, window),
            **self._energy(since or (dt.date.today() - dt.timedelta(days=days - 1) if days else None)),
            "consistency": insight.consistency(self.training),
            "exercises": insight.exercise_progress(self.store),
        }

    def api_settings(self, q):
        cands = hasensors.candidates()
        return {
            "level": self.training.level(),
            "rest_s": self.training.rest(),
            "quiet_before": self.training.quiet_before(),
            "kcal_goal": self.kcal_goal(),
            "minutes": self.training.today_plan()["minutes"],
            "reminder": self.store.get("reminder", {"enabled": False, "time": "19:30", "device": ""}),
            "devices": notify.devices(),
            "sensors": self.sensors.config(cands),
            "sensor_options": cands,
            "sensor_status": self.store.get("sensor_status"),
            "last_import": self.store.get("last_import"),
            "import": self.importer.status,
            "ha_error": notify.check(),
            "version": VERSION,
            "demo": self.demo,
        }

    def api_measurements(self, q):
        kind = q.get("type", ["bodyfat"])[0]
        if kind not in ("weight", "bodyfat", "energy", "protein", "carbs", "fat"):
            raise ValueError("onbekend type")
        return insight.raw_measurements(self.store, kind, int(q.get("dagen", ["14"])[0]))

    def kcal_goal(self):
        g = self.store.get("kcal_goal")
        return int(g) if g else None

    def api_food(self, q):
        wk = self.meals.week(q.get("week", [None])[0])
        today = next((d for d in wk["days"] if d["today"]), None)
        out = {"meals": self.meals.all(), "week": wk, "tonight": today["meal"] if today else None,
               "last_import": self.store.get("last_import"), "has_items": food.has_data(self.store)}
        if out["has_items"]:
            out["today"] = food.day_view(self.store, dt.date.today(), self.kcal_goal())
            out["nutrition"] = food.nutrition_7d(self.store)
        else:
            out["nutrition"] = meals.nutrition(self.store)
        return out

    def _energy(self, since):
        if food.has_data(self.store):
            series, low = food.energy_weekly(self.store, since)
            return {"energy": series, "energy_low": low}
        return {"energy": meals.energy_weekly(self.store, since), "energy_low": 0}

    def api_food_period(self, q):
        kind = q.get("soort", ["dag"])[0]
        ref = q.get("datum", [dt.date.today().isoformat()])[0]
        if kind == "dag":
            return food.day_view(self.store, ref, self.kcal_goal())
        if kind not in ("week", "maand"):
            raise ValueError("onbekende periode")
        return food.period_view(self.store, kind, ref)

    def api_food_meal(self, q):
        return food.meal_items(self.store, q["datum"][0], q["maaltijd"][0])

    def api_shopping(self, q):
        return self.meals.shopping(q.get("week", [None])[0])

    def post_menu(self, body):
        return self.meals.set_day(body)

    def post_menu_fill(self, body):
        return self.meals.fill(body)

    def post_shopping_check(self, body):
        return self.meals.check(body)

    def post_meal_save(self, body):
        return self.meals.save(body)

    def post_meal_delete(self, body):
        return self.meals.delete(body)

    def api_import_status(self, q):
        return self.importer.status

    # --- POST --------------------------------------------------------------
    def post_session_start(self, body):
        sid, plan = self.training.start()
        return {"id": sid, "plan": self.with_media(plan)}

    def post_swap(self, body):
        return self.with_media(self.training.swap(body["index"], body.get("key")))

    def api_alternatives(self, q):
        return self.training.alternatives(q.get("index", [0])[0], q.get("alle", ["0"])[0] == "1")

    def post_quiet(self, body):
        return self.with_media(self.training.set_quiet_today(body.get("on")))

    def post_measurement_status(self, body):
        status = body.get("status")
        if status not in ("ok", "verborgen"):
            raise ValueError("ongeldige status")
        n = self.store.execute("UPDATE measurements SET status = ? WHERE type = ? AND ts = ? AND ABS(value - ?) < 0.001",
                               (status, body["type"], body["ts"], float(body["value"])))
        return {"ok": True}

    def post_session_set(self, body):
        self.training.log_set(body["session_id"], body["exercise"], body["set_no"], body["value"])
        return {"ok": True}

    def post_session_finish(self, body):
        return self.training.finish(int(body["session_id"]))

    def post_level(self, body):
        if body.get("snooze"):
            self.training.snooze()
            return {"ok": True}
        return {"level": self.training.set_level(body["level"])}

    def post_settings(self, body):
        if "level" in body:
            self.training.set_level(body["level"])
        if "rest_s" in body:
            self.store.set("rest_s", max(10, min(180, int(body["rest_s"]))))
        if "kcal_goal" in body:
            g = str(body["kcal_goal"] or "").strip()
            if g and not (g.isdigit() and 800 <= int(g) <= 6000):
                raise ValueError("dagdoel tussen 800 en 6000 kcal")
            self.store.set("kcal_goal", int(g) if g else None)
        if "quiet_before" in body:
            qb = str(body["quiet_before"] or "")
            if qb and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", qb):
                raise ValueError("ongeldige tijd")
            self.store.set("quiet_before", qb)
        if "reminder" in body:
            r = body["reminder"]
            cur = self.store.get("reminder", {"enabled": False, "time": "19:30", "device": ""})
            for k in ("enabled", "time", "device"):
                if k in r:
                    cur[k] = r[k]
            dt.datetime.strptime(cur["time"], "%H:%M")  # valideert
            self.store.set("reminder", cur)
        if "sensors" in body:
            cur = self.sensors.config()
            for k in hasensors.KINDS:
                if k in body["sensors"]:
                    cur[k] = str(body["sensors"][k] or "")
            self.store.set("sensors", cur)
            self.store.set("sensors_manual", True)
            try:
                self.sensors.sync(backfill=True)
            except Exception as e:  # noqa: BLE001
                print("sensoren:", e)
        return self.api_settings({})

    def post_sensors_sync(self, body):
        return self.sensors.sync(backfill=bool(body.get("backfill", True)))

    def post_notify_test(self, body):
        cfg = self.store.get("reminder", {})
        notify.send(body.get("device") or cfg.get("device"), "Fit", "Testmelding: meldingen werken.")
        return {"ok": True}


APP = None

GET_ROUTES = {
    "/api/vandaag": "api_today",
    "/api/training": "api_training",
    "/api/inzicht": "api_insight",
    "/api/instellingen": "api_settings",
    "/api/import/status": "api_import_status",
    "/api/metingen": "api_measurements",
    "/api/training/alternatieven": "api_alternatives",
    "/api/voeding/periode": "api_food_period",
    "/api/voeding/maaltijd": "api_food_meal",
}
POST_ROUTES = {
    "/api/training/start": "post_session_start",
    "/api/training/set": "post_session_set",
    "/api/training/klaar": "post_session_finish",
    "/api/training/wissel": "post_swap",
    "/api/training/stil": "post_quiet",
    "/api/metingen/status": "post_measurement_status",
    "/api/niveau": "post_level",
    "/api/instellingen": "post_settings",
    "/api/sensoren/bijwerken": "post_sensors_sync",
    "/api/meldingen/test": "post_notify_test",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "Fit/" + VERSION
    protocol_version = "HTTP/1.1"

    def handle(self):
        # De ingress-proxy van Home Assistant sluit open verbindingen soms af; dat is geen fout.
        try:
            super().handle()
        except (ConnectionResetError, BrokenPipeError, TimeoutError):
            pass

    def log_message(self, fmt, *args):
        if os.environ.get("FIT_LOG"):
            super().log_message(fmt, *args)

    # --- helpers ---------------------------------------------------------
    def send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def error(self, status, message):
        self.send_json({"fout": message}, status)

    def read_body(self, limit=MAX_JSON):
        length = int(self.headers.get("Content-Length") or 0)
        if length > limit:
            raise ValueError("verzoek te groot")
        return self.rfile.read(length) if length else b""

    def path_only(self):
        # Ingress zet de app onder een prefix; alles vanaf /api of het bestand telt.
        p = urlparse(self.path)
        return p.path, parse_qs(p.query)

    # --- GET ---------------------------------------------------------------
    def do_GET(self):
        path, q = self.path_only()
        try:
            if path in GET_ROUTES:
                return self.send_json(getattr(APP, GET_ROUTES[path])(q))
            return self.static(path)
        except ValueError as e:
            return self.error(400, str(e))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self.error(500, str(e))

    def static(self, path):
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        full = os.path.normpath(os.path.join(STATIC, rel))
        if not full.startswith(STATIC + os.sep) or not os.path.isfile(full):
            return self.error(404, "niet gevonden")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if full.endswith(".webmanifest"):
            ctype = "application/manifest+json"
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text/") or "javascript" in ctype else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    # --- POST --------------------------------------------------------------
    def do_POST(self):
        path, q = self.path_only()
        try:
            if path == "/api/import":
                return self.health_import()
            raw = self.read_body()
            if path not in POST_ROUTES:
                return self.error(404, "niet gevonden")
            body = json.loads(raw or b"{}")
            return self.send_json(getattr(APP, POST_ROUTES[path])(body))
        except (KeyError, ValueError, TypeError) as e:
            return self.error(400, str(e))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self.error(500, str(e))

    def health_import(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return self.error(400, "geen bestand ontvangen")
        if length > MAX_UPLOAD:
            return self.error(413, "bestand te groot")
        try:
            APP.importer.receive(self.rfile, length)
        except RuntimeError as e:
            self.close_connection = True
            return self.error(409, str(e))
        return self.send_json(APP.importer.status)


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        import sys
        if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError, TimeoutError)):
            return
        super().handle_error(request, client_address)


def main():
    global APP
    APP = App()
    problem = notify.check()
    print("Home Assistant: " + ("verbonden" if not problem else problem))
    notify.Reminder(APP.store, APP.training).start()
    APP.sensors.start()
    server = QuietServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    print("Fit {} luistert op poort {}{}".format(VERSION, PORT, " (demo)" if APP.demo else ""))
    server.serve_forever()


if __name__ == "__main__":
    main()
