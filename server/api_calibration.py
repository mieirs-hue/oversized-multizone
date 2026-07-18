import json
import time
from pathlib import Path

from flask import Blueprint, jsonify, request


REPO_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_DIR = REPO_ROOT / "calibration"
RUNTIME_DIR = REPO_ROOT / "runtime"
TOOLS_DIR = REPO_ROOT / "tools"

bp = Blueprint("calibration", __name__, url_prefix="/api")


class CalibrationApi:
    def __init__(self):
        CALIBRATION_DIR.mkdir(exist_ok=True)
        RUNTIME_DIR.mkdir(exist_ok=True)

    def _write_json(self, path, payload):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _ok(self, **extra):
        payload = {"ok": True, **extra}
        return payload

    def start(self):
        payload = {
            "started_at": time.time(),
            "state": "running",
            "capture_log": str(CALIBRATION_DIR / "capture.log"),
        }
        self._write_json(RUNTIME_DIR / "calibration_state.json", payload)
        return self._ok(**payload)

    def stop(self):
        payload = {
            "stopped_at": time.time(),
            "state": "stopped",
            "capture_log": str(CALIBRATION_DIR / "capture.log"),
        }
        self._write_json(RUNTIME_DIR / "calibration_state.json", payload)
        return self._ok(**payload)

    def solve(self):
        report_path = CALIBRATION_DIR / "report.json"
        command = ["python", str(TOOLS_DIR / "calibrate_fusion.py")]
        self._write_json(
            report_path,
            {
                "generated_at": time.time(),
                "command": command,
                "report": "Placeholder solver output. Wire tools/calibrate_fusion.py here.",
            },
        )
        return self._ok(report=str(report_path))

    def apply(self):
        runtime_path = RUNTIME_DIR / "applied_transform.json"
        payload = {
            "applied_at": time.time(),
            "report": str(CALIBRATION_DIR / "report.json"),
        }
        self._write_json(runtime_path, payload)
        return self._ok(runtime=str(runtime_path))

    def easy_run(self):
        self.start()
        self.stop()
        solve_result = self.solve()
        apply_result = self.apply()
        return self._ok(solve=solve_result, apply=apply_result)

    def save_floorplan(self, payload):
        floorplan_path = CALIBRATION_DIR / "floorplan.json"
        self._write_json(floorplan_path, payload)
        return self._ok(floorplan=str(floorplan_path))

    def status(self):
        return {
            "bridge_online": True,
            "camera_ok": "warn",
            "esp_a_online": False,
            "esp_b_online": False,
        }


api = CalibrationApi()


@bp.post("/calibration/start")
def start_capture():
    return jsonify(api.start())


@bp.post("/calibration/stop")
def stop_capture():
    return jsonify(api.stop())


@bp.post("/calibration/solve")
def run_solver():
    return jsonify(api.solve())


@bp.post("/calibration/apply")
def apply_transform():
    return jsonify(api.apply())


@bp.post("/calibration/easy_run")
def easy_run():
    return jsonify(api.easy_run())


@bp.post("/floorplan/save")
def save_floorplan():
    payload = request.get_json(silent=True) or {}
    return jsonify(api.save_floorplan(payload))


@bp.get("/status")
def status():
    return jsonify(api.status())


def main():
    print(json.dumps(api.start(), indent=2))
    print(json.dumps(api.stop(), indent=2))
    print(json.dumps(api.solve(), indent=2))
    print(json.dumps(api.apply(), indent=2))


if __name__ == "__main__":
    main()