import hashlib
import hmac
import time

import matplotlib

for backend_name in ("TkAgg", "QtAgg", "Qt5Agg"):
    try:
        matplotlib.use(backend_name)
        break
    except Exception:
        continue

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.widgets import Button, Slider


CONFIG = {
    "building_length_feet": 20.0,
    "building_depth_feet": 10.0,
    "ceiling_height_feet": 9.0,
    "total_height_feet": 18.0,
    "ping_sensitivity": 1.2,
    "secret_hmac_key": b"GadgetHideSeekSecure2026",
}


class IndoorFSSAE:
    def __init__(self):
        self.settings = CONFIG.copy()
        self.sensor_a = np.array([0.0, 5.0, self.settings["ceiling_height_feet"]])
        self.sensor_b = np.array([20.0, 5.0, self.settings["ceiling_height_feet"]])

    def generate_secure_signature(self, floor, room_name, coords):
        payload = f"{floor}:{room_name}:{coords}".encode()
        nonce = str(time.time_ns()).encode()
        return hmac.new(
            self.settings["secret_hmac_key"], payload + nonce, hashlib.sha256
        ).hexdigest()[:10]

    def locate_seeker(self, x, y, z):
        x = np.clip(x, 0, self.settings["building_length_feet"])
        y = np.clip(y, 0, self.settings["building_depth_feet"])
        z = np.clip(z, 0, self.settings["total_height_feet"])

        floor = "FIRST_FLOOR" if z <= self.settings["ceiling_height_feet"] else "SECOND_FLOOR"

        room_name = "OFFICE" if x < 10 else "OUTSIDE"
        if z > self.settings["ceiling_height_feet"]:
            room_name = f"UPSTAIRS_{room_name}"

        sig = self.generate_secure_signature(floor, room_name, (x, y, z))
        return floor, room_name, sig, (x, y, z)


def draw_wall(ax, x1, y1, x2, y2, **kwargs):
    ax.plot([x1, x2], [y1, y2], **kwargs)


def run_indoor_ui():
    engine = IndoorFSSAE()

    plt.style.use("dark_background")
    fig = plt.figure(figsize=(13.5, 7.5))
    fig.canvas.manager.set_window_title("FSSAE Indoor Blueprint - 20x10 Tactical Mode")
    gs = fig.add_gridspec(2, 2, width_ratios=[2.25, 1], height_ratios=[1, 0.7], wspace=0.15, hspace=0.25)

    ax_plan = fig.add_subplot(gs[:, 0])
    ax_section = fig.add_subplot(gs[0, 1])
    ax_height = fig.add_subplot(gs[1, 1])

    plt.subplots_adjust(left=0.05, bottom=0.22, right=0.88, top=0.95)

    manager = fig.canvas.manager
    window = getattr(manager, "window", None)
    if window is not None:
        try:
            window.lift()
            window.attributes("-topmost", True)
            window.after(600, lambda: window.attributes("-topmost", False))
            window.focus_force()
        except Exception:
            pass

    ax_ping = plt.axes([0.9, 0.62, 0.08, 0.03], facecolor="#111111")
    s_ping = Slider(ax_ping, "Ping", 0.1, 3.0, valinit=CONFIG["ping_sensitivity"], color="#00ff66")

    ax_btn_top = plt.axes([0.9, 0.47, 0.08, 0.04])
    ax_btn_side = plt.axes([0.9, 0.41, 0.08, 0.04])
    btn_plan = Button(ax_btn_top, "Plan", color="#222222", hovercolor="#00ff66")
    btn_section = Button(ax_btn_side, "Section", color="#222222", hovercolor="#00e1ff")

    hud = fig.text(
        0.69,
        0.07,
        "",
        color="#00e1ff",
        fontsize=10,
        fontfamily="monospace",
        bbox=dict(boxstyle="round,pad=0.8", facecolor="#080808", edgecolor="#00ff66"),
    )

    t = np.linspace(0, 2 * np.pi, 180)
    sim_x = 10 + 8.3 * np.cos(t)
    sim_y = 5 + 3.2 * np.sin(t * 2)
    sim_z = 9 + 7.0 * np.sin(t)
    frame = [0]

    def draw_blueprint(target_xy, floor, room_name, sig, coords):
        ax_plan.clear()
        ax_section.clear()
        ax_height.clear()

        x, y, z = coords
        accent = "#00ff66" if floor == "FIRST_FLOOR" else "#ffea00"
        upstairs_tint = "#00e1ff" if floor == "SECOND_FLOOR" else "#133d55"

        ax_plan.set_facecolor("#071018")
        ax_plan.set_xlim(0, 20)
        ax_plan.set_ylim(0, 10)
        ax_plan.set_aspect("equal", adjustable="box")
        ax_plan.set_title("Indoor Floorplan", color="#d8f3ff", pad=10)
        ax_plan.set_xlabel("Length (ft)", color="#8fd3ff")
        ax_plan.set_ylabel("Depth (ft)", color="#8fd3ff")

        # Outer shell
        draw_wall(ax_plan, 0, 0, 20, 0, color="#d8f3ff", linewidth=3)
        draw_wall(ax_plan, 20, 0, 20, 10, color="#d8f3ff", linewidth=3)
        draw_wall(ax_plan, 20, 10, 0, 10, color="#d8f3ff", linewidth=3)
        draw_wall(ax_plan, 0, 10, 0, 0, color="#d8f3ff", linewidth=3)

        # Central divider with doorway gap
        draw_wall(ax_plan, 10, 0, 10, 3.3, color="#8fd3ff", linewidth=3)
        draw_wall(ax_plan, 10, 6.7, 10, 10, color="#8fd3ff", linewidth=3)
        ax_plan.add_patch(patches.Rectangle((9.5, 3.3), 1.0, 3.4, fill=False, edgecolor="#00ff66", linestyle="--", linewidth=1.2))
        ax_plan.text(10.0, 5.0, "Door", color="#00ff66", ha="center", va="center", fontsize=9)

        # Interior hints
        draw_wall(ax_plan, 5.0, 0.0, 5.0, 3.8, color="#1d5168", linewidth=2)
        draw_wall(ax_plan, 15.0, 6.2, 15.0, 10.0, color="#1d5168", linewidth=2)
        draw_wall(ax_plan, 0.0, 5.0, 4.3, 5.0, color="#1d5168", linewidth=2)
        draw_wall(ax_plan, 15.7, 5.0, 20.0, 5.0, color="#1d5168", linewidth=2)

        # Stairs / upstairs marker
        stairs = patches.FancyBboxPatch((14.1, 1.0), 4.8, 2.1, boxstyle="round,pad=0.05", linewidth=1.2, edgecolor="#ffea00", facecolor="#18212a")
        ax_plan.add_patch(stairs)
        ax_plan.text(16.5, 2.05, "Stairs Up", color="#ffea00", ha="center", va="center", fontsize=9)

        # Room labels
        ax_plan.text(4.0, 8.5, "Office Zone", color="#00ff66", fontsize=12, ha="center")
        ax_plan.text(16.0, 8.5, "Outside Zone", color="#00e1ff", fontsize=12, ha="center")
        ax_plan.text(10.0, 9.65, "North Wall", color="#d8f3ff", fontsize=8, ha="center")
        ax_plan.text(10.0, 0.35, "South Wall", color="#d8f3ff", fontsize=8, ha="center")

        # Sensors mounted at 9 ft, shown as plan markers
        ax_plan.scatter(0.0, 5.0, s=140, marker="^", color="#00ff66", edgecolors="#ffffff", linewidths=0.4, zorder=5)
        ax_plan.scatter(20.0, 5.0, s=140, marker="^", color="#00e1ff", edgecolors="#ffffff", linewidths=0.4, zorder=5)
        ax_plan.text(0.3, 5.4, "S1", color="#00ff66", fontsize=9)
        ax_plan.text(19.2, 5.4, "S2", color="#00e1ff", fontsize=9)

        # Target
        ax_plan.scatter(x, y, s=180, marker="+", color=accent, linewidths=2.2, zorder=6)
        ax_plan.scatter(x, y, s=320, facecolors="none", edgecolors=accent, linewidths=1.2, zorder=5)
        ax_plan.plot([0.0, x], [5.0, y], color="#00ff66", linestyle=":", alpha=0.55)
        ax_plan.plot([20.0, x], [5.0, y], color="#00e1ff", linestyle=":", alpha=0.55)

        ax_plan.text(0.5, 0.6, f"Floor: {floor}", color=upstairs_tint, fontsize=10, ha="left")
        ax_plan.text(0.5, 1.0, f"Room: {room_name}", color=accent, fontsize=10, ha="left")

        # Section view: height profile along centerline
        ax_section.set_facecolor("#0a0d13")
        ax_section.set_title("Section / Elevation", color="#d8f3ff", pad=10)
        ax_section.set_xlim(0, 20)
        ax_section.set_ylim(0, 18)
        ax_section.set_xlabel("Length (ft)", color="#8fd3ff")
        ax_section.set_ylabel("Height (ft)", color="#8fd3ff")

        ax_section.axhspan(0, 9, color="#0d1f14", alpha=0.55)
        ax_section.axhspan(9, 18, color="#14253d", alpha=0.4)
        ax_section.axhline(9, color="#ffea00", linestyle="--", linewidth=1.2)
        ax_section.text(1.0, 9.4, "Floor Split", color="#ffea00", fontsize=8)
        ax_section.text(1.0, 1.0, "First Floor", color="#7bf2a0", fontsize=8)
        ax_section.text(1.0, 15.5, "Second Floor", color="#8fd3ff", fontsize=8)

        draw_wall(ax_section, 0, 0, 20, 0, color="#d8f3ff", linewidth=2.5)
        draw_wall(ax_section, 20, 0, 20, 18, color="#d8f3ff", linewidth=2.5)
        draw_wall(ax_section, 20, 18, 0, 18, color="#d8f3ff", linewidth=2.5)
        draw_wall(ax_section, 0, 18, 0, 0, color="#d8f3ff", linewidth=2.5)

        # target elevation marker
        ax_section.scatter(x, z, s=160, marker="o", color=accent, edgecolors="#ffffff", linewidths=0.3)
        ax_section.plot([x, x], [0, z], color=accent, linestyle=":", alpha=0.9)
        ax_section.text(x + 0.3, z + 0.4, room_name, color=accent, fontsize=8)

        # height gauge
        ax_height.set_facecolor("#091016")
        ax_height.set_title("Height Gauge", color="#d8f3ff", pad=10)
        ax_height.set_xlim(0, 1)
        ax_height.set_ylim(0, 18)
        ax_height.set_xticks([])
        ax_height.set_ylabel("Height (ft)", color="#8fd3ff")
        ax_height.axhspan(0, 9, color="#103019", alpha=0.85)
        ax_height.axhspan(9, 18, color="#132447", alpha=0.85)
        ax_height.axhline(9, color="#ffea00", linestyle="--", linewidth=1.1)
        ax_height.scatter([0.5], [z], s=260, color=accent, edgecolors="#ffffff", linewidths=0.4)
        ax_height.text(0.5, z + 0.5, f"{z:.1f} ft", color=accent, ha="center", fontsize=10)
        ax_height.text(0.5, 4.5, "1F", color="#8fd3ff", ha="center", fontsize=9)
        ax_height.text(0.5, 13.5, "2F", color="#8fd3ff", ha="center", fontsize=9)

        hud.set_text(
            f"=== INDOOR BLUEPRINT ===\n"
            f"FLOOR: {floor}\n"
            f"ZONE: {room_name}\n"
            f"X: {x:.1f}  Y: {y:.1f}  Z: {z:.1f} ft\n"
            f"PING: {s_ping.val:.2f}\n"
            f"HASH: [0x{sig}]"
        )
        hud.set_color(accent)

        for ax in (ax_plan, ax_section, ax_height):
            ax.tick_params(colors="#c7e7ff")
            ax.grid(False)

        fig.canvas.draw_idle()

    def draw_frame(_):
        idx = frame[0] % len(sim_x)
        frame[0] += 1
        floor, room_name, sig, coords = engine.locate_seeker(sim_x[idx], sim_y[idx], sim_z[idx])
        draw_blueprint((coords[0], coords[1]), floor, room_name, sig, coords)

    plan_button = btn_plan
    section_button = btn_section
    plan_button.on_clicked(lambda _: ax_plan.set_title("Indoor Floorplan", color="#d8f3ff", pad=10))
    section_button.on_clicked(lambda _: ax_section.set_title("Section / Elevation", color="#d8f3ff", pad=10))

    s_ping.on_changed(draw_frame)
    draw_frame(None)

    timer = fig.canvas.new_timer(interval=180)
    timer.add_callback(draw_frame, None)
    timer.start()

    plt.show()


if __name__ == "__main__":
    run_indoor_ui()