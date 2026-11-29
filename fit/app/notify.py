"""Pushmeldingen via Home Assistant (notify.mobile_app_*) en de dagelijkse herinnering."""
import datetime as dt
import json
import os
import threading
import time
import urllib.error
import urllib.request

API = os.environ.get("HA_API", "http://supervisor/core/api")


_ENV_DIRS = ("/run/s6/container_environment", "/var/run/s6/container_environment")
LAST_ERROR = {"error": None}


def _token():
    """Token voor de Home Assistant-API. Staat normaal in de omgeving; s6-overlay kan die leegmaken,
    maar bewaart de oorspronkelijke waarden dan in /run/s6/container_environment."""
    for name in ("SUPERVISOR_TOKEN", "HASSIO_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
        for d in _ENV_DIRS:
            try:
                with open(os.path.join(d, name)) as f:
                    value = f.read().strip()
                if value:
                    return value
            except OSError:
                pass
    return None


def _call(method, path, body=None, timeout=10):
    token = _token()
    if not token:
        LAST_ERROR["error"] = "Geen toegangstoken voor Home Assistant gevonden (SUPERVISOR_TOKEN ontbreekt)"
        raise RuntimeError(LAST_ERROR["error"])
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            LAST_ERROR["error"] = None
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        LAST_ERROR["error"] = "Home Assistant gaf fout {} op {}".format(e.code, path.split("?")[0])
        raise RuntimeError(LAST_ERROR["error"])
    except (urllib.error.URLError, OSError) as e:
        LAST_ERROR["error"] = "Home Assistant niet bereikbaar: {}".format(getattr(e, "reason", e))
        raise RuntimeError(LAST_ERROR["error"])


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


def check():
    """Test de verbinding; geeft None terug als alles goed is, anders de reden."""
    try:
        _call("GET", "/")
        return None
    except Exception as e:  # noqa: BLE001
        return str(e)


def devices():
    """Lijst met mobile_app-meldingsdiensten, bv. ['mobile_app_iphone']."""
    try:
        for domain in _call("GET", "/services") or []:
            if domain.get("domain") == "notify":
                return sorted(s for s in domain.get("services", {}) if s.startswith("mobile_app_"))
    except Exception as e:  # noqa: BLE001 - geen HA = geen apparaten
        print("apparaten:", e)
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
