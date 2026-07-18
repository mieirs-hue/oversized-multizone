# server/api_zones.py
from flask import Blueprint, jsonify, request, current_app
import os, json, time

bp = Blueprint('zones', __name__, url_prefix='/api')

FLOORPLAN_PATH = 'calibration/floorplan.json'

@bp.route('/floorplan', methods=['GET'])
def get_floorplan():
    if not os.path.exists(FLOORPLAN_PATH):
        return jsonify(ok=False, error='floorplan not found'), 404
    with open(FLOORPLAN_PATH) as f:
        fp = json.load(f)
    if isinstance(fp, dict):
        payload = {'ok': True, 'floorplan': fp, **fp}
    else:
        payload = {'ok': True, 'floorplan': fp}
    return jsonify(payload)

@bp.route('/floorplan/save', methods=['POST'])
def save_floorplan():
    payload = request.get_json()
    if not payload:
        return jsonify(ok=False, error='invalid payload'), 400
    os.makedirs('calibration', exist_ok=True)
    with open(FLOORPLAN_PATH, 'w') as f:
        json.dump(payload, f, indent=2)
    current_app.logger.info('Floorplan saved')
    # broadcast event to websocket clients if you have broadcaster
    try:
        from server.dashboard_server import broadcast_event
        broadcast_event({'event': 'floorplan.updated', 'ts': int(time.time()*1000)})
    except Exception:
        pass
    return jsonify(ok=True)

@bp.route('/zones', methods=['GET'])
def list_zones():
    if not os.path.exists(FLOORPLAN_PATH):
        return jsonify(ok=False, error='floorplan not found'), 404
    with open(FLOORPLAN_PATH) as f:
        fp = json.load(f)
    zones = []
    for floor in fp.get('floors', []):
        for z in floor.get('zones', []):
            zones.append({'id': z['id'], 'name': z.get('name'), 'floor': floor['id'], 'color': z.get('color')})
    for z in fp.get('outside', []):
        zones.append({'id': z['id'], 'name': z.get('name'), 'floor': 'outside', 'color': z.get('color')})
    return jsonify(ok=True, zones=zones)
