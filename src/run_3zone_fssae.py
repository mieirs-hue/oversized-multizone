import hmac
import hashlib
import time

import matplotlib

for backend_name in ("TkAgg", "QtAgg", "Qt5Agg"):
    try:
        matplotlib.use(backend_name)
        break
    except Exception:
        continue

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


# --- 3-ZONE BUILDING ARCHITECTURE (IN FEET) ---
CONFIG = {
    "zone_length_feet": 20.0,
    "zone_depth_feet": 10.0,
    "ceiling_height_feet": 9.0,
    "total_height_feet": 18.0,
    "ping_sensitivity": 1.2,
    "secret_hmac_key": b"Gadget3ZoneSecure2026",
}


class ThreeZoneFSSAE:
    def __init__(self):
        self.settings = CONFIG.copy()

        # Sensors are mounted 9ft up on the dividing wall (Y = 0 is the wall line).
        self.sensor_a = np.array([0.0, 0.0, self.settings["ceiling_height_feet"]])
        self.sensor_b = np.array(
            [self.settings["zone_length_feet"], 0.0, self.settings["ceiling_height_feet"]]
        )

    def generate_secure_signature(self, zone_name, coords):
        payload = f"{zone_name}:{coords}".encode()
        nonce = str(time.time_ns()).encode()
        return hmac.new(
            self.settings["secret_hmac_key"], payload + nonce, hashlib.sha256
        ).hexdigest()[:10]

    def locate_seeker(self, x, y, z):
        x = np.clip(x, 0, self.settings["zone_length_feet"])
        z = np.clip(z, 0, self.settings["total_height_feet"])
        y = np.clip(y, -self.settings["zone_depth_feet"], self.settings["zone_depth_feet"])

        if z > self.settings["ceiling_height_feet"]:
            zone_name = "ZONE_3_UPSTAIRS"
        else:
            zone_name = "OFFICE_ZONE" if y < 0 else "OUTSIDE_ZONE"

        sig = self.generate_secure_signature(zone_name, (x, y, z))
        return zone_name, sig, (x, y, z)


def run_3zone_ui():
    engine = ThreeZoneFSSAE()

    plt.style.use("dark_background")
    fig = plt.figure(figsize=(13, 8))
    fig.canvas.manager.set_window_title("FSSAE 3-Zone Target Tracking Matrix")
    ax = fig.add_subplot(111, projection="3d")
    plt.subplots_adjust(left=0.05, bottom=0.25, right=0.75, top=0.95)

    ax_ping = plt.axes([0.8, 0.6, 0.15, 0.03], facecolor="#111111")
    s_ping = Slider(
        ax_ping,
        "RSSI Ping Sens",
        0.1,
        3.0,
        valinit=CONFIG["ping_sensitivity"],
        color="#00ff66",
    )

    ax_btn_top = plt.axes([0.8, 0.45, 0.07, 0.04])
    ax_btn_side = plt.axes([0.88, 0.45, 0.07, 0.04])
    btn_top = Button(ax_btn_top, "Top View", color="#222222", hovercolor="#00ff66")
    btn_side = Button(ax_btn_side, "Side View", color="#222222", hovercolor="#00e1ff")

    btn_top.on_clicked(lambda e: ax.view_init(elev=90, azim=-90))
    btn_side.on_clicked(lambda e: ax.view_init(elev=15, azim=-120))

    hud_panel = fig.text(
        0.77,
        0.12,
        "",
        color="#00ff66",
        fontsize=10,
        fontfamily="monospace",
        verticalalignment="bottom",
        bbox=dict(boxstyle="round,pad=1", facecolor="#080808", edgecolor="#333333"),
    )

    t = np.linspace(0, 2 * np.pi, 150)
    sim_x = 10 + 9 * np.cos(t)
    sim_y = 8 * np.sin(t)
    sim_z = 9 + 8 * np.sin(t * 2)

    frame = [0]

    def draw_frame(val):
        ax.clear()
        ax.set_facecolor("#000000")

        ax.set_xlim(0, engine.settings["zone_length_feet"])
        ax.set_ylim(-engine.settings["zone_depth_feet"], engine.settings["zone_depth_feet"])
        ax.set_zlim(0, engine.settings["total_height_feet"])

        ax.set_xlabel("Length (Feet)", color="#00ff66")
        ax.set_ylabel("Depth (<- Office | Outside ->)", color="#00ff66")
        ax.set_zlabel("Height (Feet)", color="#00e1ff")

        for x in np.arange(0, engine.settings["zone_length_feet"] + 1, 2):
            ax.plot(
                [x, x],
                [-engine.settings["zone_depth_feet"], engine.settings["zone_depth_feet"]],
                [0, 0],
                color="#002211",
                linewidth=0.5,
            )
        for y in np.arange(-engine.settings["zone_depth_feet"], engine.settings["zone_depth_feet"] + 1, 2):
            ax.plot(
                [0, engine.settings["zone_length_feet"]],
                [y, y],
                [0, 0],
                color="#002211",
                linewidth=0.5,
            )

        wx, wz = np.meshgrid([0, engine.settings["zone_length_feet"]], [0, engine.settings["ceiling_height_feet"]])
        wy = np.zeros_like(wx)
        ax.plot_surface(wx, wy, wz, color="#00ff66", alpha=0.08)
        ax.plot(
            [0, engine.settings["zone_length_feet"]],
            [0, 0],
            [9, 9],
            color="#00ff66",
            linewidth=2,
            linestyle="--",
        )

        sz = engine.settings["ceiling_height_feet"]
        for x in np.arange(0, engine.settings["zone_length_feet"] + 1, 4):
            ax.plot(
                [x, x],
                [-engine.settings["zone_depth_feet"], engine.settings["zone_depth_feet"]],
                [sz, sz],
                color="#002244",
                linewidth=0.6,
            )
        for y in np.arange(-engine.settings["zone_depth_feet"], engine.settings["zone_depth_feet"] + 1, 4):
            ax.plot(
                [0, engine.settings["zone_length_feet"]],
                [y, y],
                [sz, sz],
                color="#002244",
                linewidth=0.6,
            )

        ax.scatter(engine.sensor_a[0], engine.sensor_a[1], engine.sensor_a[2], color="#00ff66", s=120, marker="^")
        ax.text(engine.sensor_a[0], engine.sensor_a[1], engine.sensor_a[2] + 0.5, " SENTRY A", color="#00ff66", fontsize=8)

        ax.scatter(engine.sensor_b[0], engine.sensor_b[1], engine.sensor_b[2], color="#00e1ff", s=120, marker="^")
        ax.text(engine.sensor_b[0], engine.sensor_b[1], engine.sensor_b[2] + 0.5, " SENTRY B", color="#00e1ff", fontsize=8)

        idx = frame[0] % len(sim_x)
        frame[0] += 1

        zone_name, sig, coords = engine.locate_seeker(sim_x[idx], sim_y[idx], sim_z[idx])
        cx, cy, cz = coords

        if zone_name == "OFFICE_ZONE":
            color_theme = "#00ff66"
        elif zone_name == "OUTSIDE_ZONE":
            color_theme = "#00e1ff"
        else:
            color_theme = "#ffea00"

        ax.scatter(cx, cy, cz, color=color_theme, s=120, marker="+")
        ax.scatter(cx, cy, cz, edgecolors=color_theme, facecolors="none", s=220, marker="o")

        ax.plot(
            [engine.sensor_a[0], cx],
            [engine.sensor_a[1], cy],
            [engine.sensor_a[2], cz],
            color="#00ff66",
            linestyle=":",
            alpha=0.6,
        )
        ax.plot(
            [engine.sensor_b[0], cx],
            [engine.sensor_b[1], cy],
            [engine.sensor_b[2], cz],
            color="#00e1ff",
            linestyle=":",
            alpha=0.6,
        )

        text_data = (
            f"=== FSSAE 3-ZONE SENTRY ===\n"
            f"TARGET ZONE: {zone_name}\n"
            f"---------------------------\n"
            f"X (LENGTH): {cx:.1f} ft\n"
            f"Y (DEPTH) : {cy:.1f} ft\n"
            f"Z (HEIGHT): {cz:.1f} ft\n"
            f"---------------------------\n"
            f"SENSITIVITY RATIO: {s_ping.val:.1f}\n"
            f"CRYPTO HASH: [0x{sig}]"
        )
        hud_panel.set_text(text_data)
        hud_panel.set_color(color_theme)
        fig.canvas.draw_idle()

    s_ping.on_changed(draw_frame)
    ax.view_init(elev=22, azim=-55)
    draw_frame(None)

    timer = fig.canvas.new_timer(interval=150)
    timer.add_callback(draw_frame, None)
    timer.start()

    plt.show()


if __name__ == "__main__":
    run_3zone_ui()