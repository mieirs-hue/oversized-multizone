import asyncio
import json
import threading
import time

import serial
import serial.tools.list_ports
import websockets


# --- Configuration Matrix ---
BAUD_RATE = 115200
SMOOTHING_FACTOR = 0.25
STALE_SECONDS = 3.0
WS_HOST = "0.0.0.0"
WS_PORT = 8765
SERIAL_PORTS = ["/dev/ttyACM0", "/dev/ttyACM1"]


class MatrixStreamer:
    def __init__(self):
        self.telemetry = {
            1: {"raw": -100.0, "smoothed": -100.0, "last_seen": 0.0},
            2: {"raw": -100.0, "smoothed": -100.0, "last_seen": 0.0},
        }
        self.data_lock = threading.Lock()
        self.clients = set()
        self.running = True
        self.last_displayed_zone = ""
        self.node_alias = {"1": 1, "2": 2, "A": 1, "B": 2}
        self.ws_port = WS_PORT
        self.controls = {
            "CALIBRATION_MODE": False,
            "SENTRY_ALARM": False,
            "DENSEPOSE_STREAM": False,
        }

    def normalize_node_id(self, raw_node):
        if raw_node is None:
            return None
        return self.node_alias.get(str(raw_node).strip().upper())

    async def ws_handler(self, websocket):
        self.clients.add(websocket)
        try:
            async for message in websocket:
                try:
                    payload = json.loads(message)
                except json.JSONDecodeError:
                    continue

                action = payload.get("action")
                value = payload.get("value")
                if action in self.controls and isinstance(value, bool):
                    self.controls[action] = value
                    print(f"[CTRL] {action} -> {value}")
        finally:
            self.clients.discard(websocket)

    def serial_worker(self, port):
        try:
            ser = serial.Serial(port, BAUD_RATE, timeout=1)
            print(f"[COMMS] Tethered successfully to node interface: {port}")
            while self.running:
                if not ser.in_waiting:
                    continue

                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    node_id = self.normalize_node_id(data.get("node"))
                    raw_rssi = float(data.get("rssi"))
                    if node_id not in (1, 2):
                        continue

                    with self.data_lock:
                        self.telemetry[node_id]["raw"] = raw_rssi
                        prior = self.telemetry[node_id]["smoothed"]
                        if prior == -100.0:
                            self.telemetry[node_id]["smoothed"] = raw_rssi
                        else:
                            self.telemetry[node_id]["smoothed"] = (
                                SMOOTHING_FACTOR * raw_rssi
                                + (1.0 - SMOOTHING_FACTOR) * prior
                            )
                        self.telemetry[node_id]["last_seen"] = time.time()
                except (json.JSONDecodeError, KeyError, ValueError, TypeError):
                    continue
        except serial.SerialException as exc:
            print(f"[CRITICAL] Connection broken on {port}: {exc}")

    def resolve_zone(self, sig1, sig2):
        max_power = max(sig1, sig2)
        if max_power == -100.0:
            return "OFFLINE"
        if max_power >= -65.0:
            return "ZONE 1: MAIN JESSE"
        if max_power >= -76.0:
            return "ZONE 2: UPSTAIRS"
        if max_power >= -87.0:
            return "ZONE 3: OUTSIDE PERIMETER"
        return "ZONE 4: FAR OUTSIDE"

    async def broadcast_to_clients(self, message):
        if self.clients:
            websockets.broadcast(self.clients, message)

    def zone_resolving_matrix(self, loop):
        print("\n=======================================================")
        print(f"MATRIX STREAMER ACTIVE: ws://localhost:{self.ws_port}")
        print("=======================================================\n")

        while self.running:
            time.sleep(0.1)
            now = time.time()

            with self.data_lock:
                for node in (1, 2):
                    if now - self.telemetry[node]["last_seen"] > STALE_SECONDS:
                        self.telemetry[node]["raw"] = -100.0
                        self.telemetry[node]["smoothed"] = -100.0

                sig1_raw = self.telemetry[1]["raw"]
                sig2_raw = self.telemetry[2]["raw"]
                sig1_smooth = self.telemetry[1]["smoothed"]
                sig2_smooth = self.telemetry[2]["smoothed"]

            current_zone = self.resolve_zone(sig1_smooth, sig2_smooth)
            if current_zone != self.last_displayed_zone:
                print(f"[{time.strftime('%H:%M:%S')}] Grid Shift -> {current_zone}")
                self.last_displayed_zone = current_zone

            payload = {
                "timestamp": time.time(),
                "active_zone": current_zone,
                "ws_port": self.ws_port,
                "controls": self.controls.copy(),
                "nodes": {
                    "node_1": {"raw": sig1_raw, "smoothed": sig1_smooth},
                    "node_2": {"raw": sig2_raw, "smoothed": sig2_smooth},
                },
            }
            if self.clients:
                asyncio.run_coroutine_threadsafe(
                    self.broadcast_to_clients(json.dumps(payload)),
                    loop,
                )

    def simulation_worker(self):
        simulated = [
            (-54.0, -61.0),
            (-71.0, -74.0),
            (-83.0, -86.0),
            (-93.0, -96.0),
        ]
        idx = 0
        while self.running:
            s1, s2 = simulated[idx % len(simulated)]
            idx += 1
            with self.data_lock:
                for node_id, rssi in ((1, s1), (2, s2)):
                    self.telemetry[node_id]["raw"] = rssi
                    prior = self.telemetry[node_id]["smoothed"]
                    if prior == -100.0:
                        self.telemetry[node_id]["smoothed"] = rssi
                    else:
                        self.telemetry[node_id]["smoothed"] = (
                            SMOOTHING_FACTOR * rssi
                            + (1.0 - SMOOTHING_FACTOR) * prior
                        )
                    self.telemetry[node_id]["last_seen"] = time.time()
            time.sleep(2)

    def discover_ports(self):
        ports = {port.device for port in serial.tools.list_ports.comports()}
        configured = [p for p in SERIAL_PORTS if p in ports]
        if configured:
            return configured

        fallback = []
        for port in serial.tools.list_ports.comports():
            name = (port.device or "").lower()
            desc = (port.description or "").lower()
            if any(token in name for token in ("acm", "usb", "com")) or any(
                token in desc for token in ("usb", "serial", "cp210", "ch340")
            ):
                fallback.append(port.device)
        return fallback

    async def run(self):
        loop = asyncio.get_running_loop()
        ports = self.discover_ports()

        if len(ports) < 2:
            print(
                f"[WARN] Found {len(ports)} serial ports. Starting simulation mode."
            )
            threading.Thread(target=self.simulation_worker, daemon=True).start()
        else:
            for port in ports[:2]:
                threading.Thread(target=self.serial_worker, args=(port,), daemon=True).start()

        threading.Thread(target=self.zone_resolving_matrix, args=(loop,), daemon=True).start()

        server = None
        last_error = None
        for candidate_port in range(WS_PORT, WS_PORT + 10):
            try:
                server = await websockets.serve(self.ws_handler, WS_HOST, candidate_port)
                self.ws_port = candidate_port
                if candidate_port != WS_PORT:
                    print(f"[WARN] Port {WS_PORT} busy, switched to ws://localhost:{candidate_port}")
                break
            except OSError as exc:
                last_error = exc

        if server is None:
            raise last_error if last_error is not None else RuntimeError("WebSocket server failed to start")

        async with server:
            await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(MatrixStreamer().run())
    except KeyboardInterrupt:
        print("\n[SYSTEM] Matrix tracking array offline.")