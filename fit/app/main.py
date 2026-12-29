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
import insight
import progress
import notify
import program
from storage import Store
from training import Training

VERSION = "1.1.1"
DATA = os.environ.get("DATA_DIR", "/data")
PORT = int(os.environ.get("PORT", "8100"))
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
MAX_JSON = 5 * 1024 * 1024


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
        self.sensors = hasensors.SensorSync(self.store)
        self.progress = progress.Progress(self.store, self.training)
        if not self.store.get("dedupe_v1"):   # eenmalig dubbele sensormetingen opruimen (1.0.7)
            self.store.set("dedupe_v1", {"removed": self.sensors.cleanup_duplicates(),
                                         "at": dt.datetime.now().replace(microsecond=0).isoformat()})
        if not self.store.get("infer_weight_v1"):   # eenmalig gewicht aanvullen bij vetmetingen zonder gewicht (1.1.1)
            self.store.set("infer_weight_v1", {"added": self.sensors.infer_missing_weights(),
                                               "at": dt.datetime.now().replace(microsecond=0).isoformat()})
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
        streak, longest = t.streaks()
        return {
            "date": dt.date.today().isoformat(),
            "day_number": streak + (0 if t.trained_today() else 1),
            "streak": streak, "longest": longest,
            "trained_today": t.trained_today(),
            "week": t.week(),
            "plan": self.with_media(t.today_plan()),
            "quiet": t.quiet_today(), "quiet_before": t.quiet_before(),
            "cycle": [{"type": k, "name": program.DAY_TYPES[k]["name"]} for k in program.ROTATION],
            "body": self._body(q.get("gewicht", ["3m"])[0]),
            "suggestion": t.suggestion(),
            "rank": self.progress.rank(),
            "challenge": self.progress.challenge(),
            "test": self.progress.test_status(),
            "year_card": self.progress.year_card(),
        }

    WEIGHT_PERIODS = {"3m": 91, "1j": 365, "5j": 1826}

    def _body(self, period="3m"):
        """Laatste gewicht en vet, één punt per meetdag in de gekozen periode, en het verschil met de vorige meting."""
        days = self.WEIGHT_PERIODS.get(period, 91)
        since = dt.date.today() - dt.timedelta(days=days - 1)
        out = {"period": period if period in self.WEIGHT_PERIODS else "3m"}
        for kind in ("weight", "bodyfat"):
            last = insight.latest(self.store, kind)
            if not last:
                out[kind] = None
                continue
            line = [[d, round(v, 2)] for d, v in insight._daily(self.store, kind, since)]
            recent = insight._daily(self.store, kind)[-2:]
            out[kind] = {"value": round(last["value"], 1), "ts": last["ts"], "line": line,
                         "delta": round(line[-1][1] - line[0][1], 1) if len(line) > 1 else None,
                         "delta_prev": round(recent[1][1] - recent[0][1], 1) if len(recent) == 2 else None,
                         "prev_day": recent[0][0] if len(recent) == 2 else None}
        if out.get("weight"):
            allw = [[d, v] for d, v in insight._daily(self.store, "weight")]
            out["goal"] = progress.weight_goal_info(self.store, allw, self.store.get("weight_goal"))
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

    def api_settings(self, q):
        cands = hasensors.candidates()
        return {
            "level": self.training.level(),
            "rest_s": self.training.rest(),
            "quiet_before": self.training.quiet_before(),
            "minutes": self.training.today_plan()["minutes"],
            "reminder": self.store.get("reminder", {"enabled": False, "time": "19:30", "device": ""}),
            "devices": notify.devices(),
            "sensors": self.sensors.config(cands),
            "sensor_options": cands,
            "sensor_status": self.store.get("sensor_status"),
            "ha_error": notify.check(),
            "weight_goal": self.store.get("weight_goal"),
            "version": VERSION,
            "demo": self.demo,
        }

    def api_weighings(self, q):
        return insight.weighings(self.store, int(q.get("offset", ["0"])[0]), int(q.get("limit", ["6"])[0]))

    def api_measurements(self, q):
        kind = q.get("type", ["bodyfat"])[0]
        if kind not in ("weight", "bodyfat"):
            raise ValueError("onbekend type")
        return insight.raw_measurements(self.store, kind, int(q.get("dagen", ["14"])[0]))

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
        sid = int(body["session_id"])
        return dict(self.training.finish(sid), **self.progress.finish_extras(sid))

    def api_calendar(self, q):
        return self.progress.calendar(q.get("maand", [dt.date.today().strftime("%Y-%m")])[0])

    def api_calendar_day(self, q):
        return self.progress.day_detail(q["datum"][0])

    def api_year(self, q):
        year = int(q.get("jaar", [dt.date.today().year])[0])
        return self.progress.year_review(year) or {"year": year, "trainings": 0}

    def post_test(self, body):
        return self.progress.save_test(body)

    def post_test_later(self, body):
        return self.progress.postpone_test()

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
        if "quiet_before" in body:
            qb = str(body["quiet_before"] or "")
            if qb and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", qb):
                raise ValueError("ongeldige tijd")
            self.store.set("quiet_before", qb)
        if "weight_goal" in body:
            g = str(body["weight_goal"] or "").replace(",", ".").strip()
            if g:
                g = round(float(g), 1)
                if not 30 <= g <= 250:
                    raise ValueError("doelgewicht tussen 30 en 250 kg")
            self.store.set("weight_goal", g or None)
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
    "/api/instellingen": "api_settings",
    "/api/metingen": "api_measurements",
    "/api/wegingen": "api_weighings",
    "/api/training/alternatieven": "api_alternatives",
    "/api/kalender": "api_calendar",
    "/api/kalender/dag": "api_calendar_day",
    "/api/jaaroverzicht": "api_year",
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
    "/api/test": "post_test",
    "/api/test/later": "post_test_later",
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
