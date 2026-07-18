from pathlib import Path
import sys
import json

from flask import Flask, redirect, send_from_directory


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server.api_calibration import bp as calibration_bp
from server.api_zones import bp as zones_bp
from server import scoreboard

DASHBOARD_DIR = REPO_ROOT / "dashboard"


app = Flask(__name__, static_folder=str(DASHBOARD_DIR), static_url_path="/dashboard")
app.register_blueprint(zones_bp)
app.register_blueprint(calibration_bp)


def broadcast_event(payload):
    # Placeholder broadcaster hook for future websocket integration.
    app.logger.debug("broadcast_event: %s", payload)


def _flatten_zone_ids(floorplan):
    zone_ids = []
    for floor in floorplan.get("floors", []):
        for zone in floor.get("zones", []):
            zone_id = zone.get("id")
            if zone_id:
                zone_ids.append(zone_id)
    for zone in floorplan.get("outside", []):
        zone_id = zone.get("id")
        if zone_id:
            zone_ids.append(zone_id)
    return zone_ids


def _init_scoreboard_from_floorplan():
    floorplan_path = REPO_ROOT / "calibration" / "floorplan.json"
    if not floorplan_path.exists():
        return
    try:
        floorplan = json.loads(floorplan_path.read_text(encoding="utf-8"))
    except Exception:
        return
    scoreboard.init_scores(_flatten_zone_ids(floorplan))


_init_scoreboard_from_floorplan()


@app.get("/")
def root():
    return redirect("/dashboard/index.html")


@app.get("/dashboard/")
def dashboard_root():
    return send_from_directory(DASHBOARD_DIR, "index.html")


@app.get("/dashboard/<path:asset>")
def dashboard_asset(asset):
    return send_from_directory(DASHBOARD_DIR, asset)


@app.get("/api/scoreboard")
def get_scoreboard():
    scoreboard.load_scores()
    return {"ok": True, "scores": scoreboard.scores}


@app.post("/api/scoreboard/reset")
def reset_scoreboard():
    scores = scoreboard.reset()
    return {"ok": True, "scores": scores}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)