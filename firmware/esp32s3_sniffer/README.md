# ESP32-S3 BLE Sniffer Firmware

This PlatformIO project scans for a target BLE MAC address and prints raw JSON over USB serial for the Jetson daemon.

## Build Targets

- `node_a` for the Office-side sensor
- `node_b` for the Outside-side sensor

## Flash

Open this folder in VS Code with the PlatformIO extension, then build and upload one environment at a time.

Examples:

```bash
pio run -e node_a -t upload
pio run -e node_b -t upload
```

## Serial Output

The Jetson daemon expects lines like:

```json
{"node":"A","rssi":-55}
```

## Notes

- USB CDC on boot is enabled in `platformio.ini` so the native USB-C port carries `Serial` output.
- Update `TARGET_MAC` in `platformio.ini` to match the actual seeker device you want to track.