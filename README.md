# 3-Zone FSSAE

This repository contains a 3-zone spatial tracking demo for a two-sensor layout.

## Visual Layout

Open this README in VS Code preview to see the zone map:

```mermaid
flowchart TB
	A[Sensor A\n(0, 0, 9)] --- W[Dividing Wall\nY = 0]
	W --- B[Sensor B\n(20, 0, 9)]
	A --> O[Office Zone\nY < 0\nZ <= 9]
	B --> X[Outside Zone\nY >= 0\nZ <= 9]
	O --> U[Zone 3 Upstairs\nZ > 9]
	X --> U
```

## Hide and Seek Game Loop

- Hide below 9 feet to stay in the ground-level zones.
- Cross `Y = 0` to switch between Office and Outside.
- Go above 9 feet to enter Zone 3 and trigger the upstairs state.
- Use the live plot as the seeker view and the zone switch as the game signal.

## Run

```bash
python src/run_3zone_fssae.py
```

## 4-Zone Matrix Stream

Run the Jetson-side streamer:

```bash
python src/sentry_daemon.py
```

The daemon serves WebSocket telemetry on `ws://0.0.0.0:8765` and emits JSON packets with:

- `active_zone` (`ZONE 1` to `ZONE 4`, or `OFFLINE`)
- `nodes.node_1.raw` and `nodes.node_1.smoothed`
- `nodes.node_2.raw` and `nodes.node_2.smoothed`

Quick browser console test:

```javascript
const ws = new WebSocket('ws://localhost:8765');
ws.onmessage = (event) => {
	const data = JSON.parse(event.data);
	console.log(data.active_zone, data.nodes.node_1.smoothed, data.nodes.node_2.smoothed);
};
```

## Dependencies

- numpy
- matplotlib
- pyserial
- websockets

## Notes

- The script selects a GUI-capable Matplotlib backend when available.
- If you are running on a Jetson Orin Nano, make sure the board has the GUI libraries needed by Matplotlib.