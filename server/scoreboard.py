# server/scoreboard.py
import json, os, time
SCORE_PATH = 'runtime/scoreboard.json'
scores = {}

def load_scores():
    global scores
    if os.path.exists(SCORE_PATH):
        try:
            with open(SCORE_PATH) as f:
                scores = json.load(f)
        except Exception:
            scores = {}
    else:
        scores = {}

def save_scores():
    os.makedirs('runtime', exist_ok=True)
    with open(SCORE_PATH, 'w') as f:
        json.dump(scores, f, indent=2)

def init_scores(zone_list):
    load_scores()
    for z in zone_list:
        if z not in scores:
            scores[z] = 0
    save_scores()

def increment(zone_id):
    load_scores()
    scores[zone_id] = scores.get(zone_id, 0) + 1
    save_scores()
    # broadcast via websocket if available
    try:
        from server.dashboard_server import broadcast_event
        broadcast_event({'event': 'score.update', 'scores': scores, 'ts': int(time.time()*1000)})
    except Exception:
        pass
    return scores

def reset():
    load_scores()
    for k in list(scores.keys()):
        scores[k] = 0
    save_scores()
    try:
        from server.dashboard_server import broadcast_event
        broadcast_event({'event': 'score.update', 'scores': scores, 'ts': int(time.time()*1000)})
    except Exception:
        pass
    return scores

# initialize on import
load_scores()
