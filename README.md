# 3-Zone FSSAE

This repository contains a 3-zone spatial tracking demo for a two-sensor layout.

## Run

```bash
python src/run_3zone_fssae.py
```

## Dependencies

- numpy
- matplotlib

## Notes

- The script selects a GUI-capable Matplotlib backend when available.
- If you are running on a Jetson Orin Nano, make sure the board has the GUI libraries needed by Matplotlib.