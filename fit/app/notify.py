"""Pushmeldingen via Home Assistant (notify.mobile_app_*) en de dagelijkse herinnering."""
import datetime as dt
import json
import os
import threading
import time
import urllib.request

API = os.environ.get("HA_API", "http://supervisor/core/api")


def _token():
    return os.environ.get("SUPERVISOR_TOKEN")


def _call(method, path, body=None, timeout=10):
    token = _token()
    if not token:
        raise RuntimeError("geen verbinding met Home Assistant (alleen beschikbaar als add-on)")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else None


def states():
    """Alle entiteiten met hun huidige toestand."""
    return _call("GET", "/states") or []


def state(entity_id):
    return _call("GET", "/states/" + entity_id)


def history(entity_id, start_iso):
    """Historie van één entiteit vanaf start_iso (lijst van toestanden)."""
    from urllib.parse import quote
    path = "/history/period/{}?filter_entity_id={}&minimal_response&no_attributes".format(
        quote(start_iso), quote(entity_id))
    data = _call("GET", path, timeout=30) or []
    return data[0] if data else []


def devices():
    """Lijst met mobile_app-meldingsdiensten, bv. ['mobile_app_iphone']."""
    try:
        for domain in _call("GET", "/services") or []:
            if domain.get("domain") == "notify":
                return sorted(s for s in domain.get("services", {}) if s.startswith("mobile_app_"))
    except Exception:  # noqa: BLE001 - geen HA = geen apparaten
        pass
    return []


def send(device, title, message):
    if not device:
        raise ValueError("kies eerst een apparaat")
    _call("POST", "/services/notify/" + device, {"title": title, "message": message})


class Reminder(threading.Thread):
    """Stuurt één keer per dag een melding op de ingestelde tijd, als er nog niet getraind is."""
    WINDOW_MIN = 120  # na een herstart niet meer dan 2 uur te laat herinneren

    def __init__(self, store, training):
        super().__init__(daemon=True)
        self.store, self.training = store, training

    def run(self):
        while True:
            try:
                self.tick()
            except Exception as e:  # noqa: BLE001
                print("herinnering:", e)
            time.sleep(20)

    def tick(self):
        cfg = self.store.get("reminder", {})
        if not cfg.get("enabled") or not cfg.get("device"):
            return
        now = dt.datetime.now()
        hh, mm = (int(x) for x in cfg.get("time", "19:30").split(":"))
        due = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        today = now.date().isoformat()
        if now < due or (now - due).total_seconds() > self.WINDOW_MIN * 60:
            return
        if self.store.get("reminder_last") == today:
            return
        self.store.set("reminder_last", today)
        if self.training.trained_today():
            return
        streak, _ = self.training.streaks()
        if streak:
            msg = "Je zit op {} dagen op rij. Houd je reeks vast: vandaag {} minuten.".format(
                streak, self.training.today_plan()["minutes"])
        else:
            msg = "Tijd voor je training van vandaag: {} minuten.".format(self.training.today_plan()["minutes"])
        send(cfg["device"], "Fit", msg)
