"""
Map of ALL Cape Verde passes — short (green), medium (blue), long (red).

Each arrow is an individual pass, from start to end location. Completed
passes as a solid line, failed passes dashed. Long arrows (fewer in number)
are drawn on top so they don't get hidden by the volume of short/medium
passes.

Event location is already normalized per-event to Cape Verde's own
attacking direction (x=120 = opponent's goal, in both halves) — confirmed
via corner-kick and shot locations sitting at the same x in both periods.
No rotation is applied; the "attacking_direction" field is descriptive
only and must not be used to flip coordinates.
"""

import json
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc, Circle, FancyArrow
from matplotlib.lines import Line2D

# ======================================================================
# 1) DATA
# ======================================================================
with open("events.json", encoding="utf-8") as f:
    events = json.load(f)

TEAM = "Cape Verde Islands"
passes = [e for e in events if e["type"]["name"] == "Pass" and e.get("team", {}).get("name") == TEAM]

def category(length):
    if length < 15:
        return "short"
    elif length <= 30:
        return "medium"
    return "long"

pass_data = []
for p in passes:
    ps = p["pass"]
    start = p.get("location")
    end = ps.get("end_location")
    length = ps.get("length")
    if not start or not end or length is None:
        continue
    sx, sy = start
    ex, ey = end
    completed = ps.get("outcome") is None
    pass_data.append((sx, sy, ex, ey, category(length), completed))

# counts for the legend
stats = {"short": [0, 0], "medium": [0, 0], "long": [0, 0]}
for *_, cat, completed in pass_data:
    stats[cat][0] += 1
    if completed:
        stats[cat][1] += 1

total_att = sum(v[0] for v in stats.values())
total_ok = sum(v[1] for v in stats.values())
print(f"TOTAL: {total_att} attempted, {total_ok} completed "
      f"(short {stats['short'][0]}/{stats['short'][1]}, "
      f"medium {stats['medium'][0]}/{stats['medium'][1]}, "
      f"long {stats['long'][0]}/{stats['long'][1]})")

# ======================================================================
# 2) STYLE — 3 categorical colours (validated palette, dataviz skill)
# ======================================================================
BG = "#262626"
LINE = "#f2f2f2"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_SHORT = "#1baf7a"   # green (categorical slot 3 — aqua/green)
COLOR_MEDIUM = "#2a78d6"  # blue (categorical slot 1)
COLOR_LONG = "#e34948"    # red (categorical slot 8)

COLORS = {"short": COLOR_SHORT, "medium": COLOR_MEDIUM, "long": COLOR_LONG}
LABELS = {"short": "Short (<15 m)", "medium": "Medium (15-30 m)", "long": "Long (>30 m)"}

# ======================================================================
# 3) HORIZONTAL PITCH
# ======================================================================
PITCH_LEN, PITCH_WID = 120, 80

fig, ax = plt.subplots(figsize=(13, 9.2), facecolor=BG)
ax.set_facecolor(BG)
ax.set_xlim(-6, PITCH_LEN + 6)
ax.set_ylim(-15, PITCH_WID + 15)
ax.set_aspect("equal")
ax.axis("off")

lw = 2.0
ax.add_patch(Rectangle((0, 0), PITCH_LEN, PITCH_WID, fill=False, edgecolor=LINE, linewidth=lw, zorder=2))
ax.plot([PITCH_LEN / 2, PITCH_LEN / 2], [0, PITCH_WID], color=LINE, linewidth=lw, zorder=2)
ax.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 9.15, fill=False, edgecolor=LINE, linewidth=lw, zorder=2))
ax.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 0.4, color=LINE, zorder=2))

for side in ("left", "right"):
    x0 = 0 if side == "left" else PITCH_LEN
    sign = 1 if side == "left" else -1
    ax.add_patch(Rectangle((x0, (PITCH_WID - 44) / 2), sign * 18, 44,
                            fill=False, edgecolor=LINE, linewidth=lw, zorder=2))
    ax.add_patch(Rectangle((x0, (PITCH_WID - 20) / 2), sign * 6, 20,
                            fill=False, edgecolor=LINE, linewidth=lw, zorder=2))
    pen_x = x0 + sign * 12
    ax.add_patch(Circle((pen_x, PITCH_WID / 2), 0.4, color=LINE, zorder=2))
    theta1, theta2 = (-53, 53) if side == "left" else (127, 233)
    ax.add_patch(Arc((pen_x, PITCH_WID / 2), 18.3, 18.3, angle=0,
                      theta1=theta1, theta2=theta2, color=LINE, linewidth=lw, zorder=2))
    goal_w = 7.32
    ax.add_patch(Rectangle((x0 - sign * 2, (PITCH_WID - goal_w) / 2), sign * 2, goal_w,
                            fill=False, edgecolor=LINE, linewidth=lw, zorder=2))

# ----------------------------------------------------------------
# 4) ALL ARROWS — short and medium first, long ones on top
# ----------------------------------------------------------------
draw_order = ["short", "medium", "long"]
z = {"short": 3, "medium": 4, "long": 5}
alpha = {"short": 0.35, "medium": 0.4, "long": 0.8}
width = {"short": 0.7, "medium": 0.8, "long": 1.4}

for cat in draw_order:
    for sx, sy, ex, ey, c, completed in pass_data:
        if c != cat:
            continue
        ax.annotate(
            "", xy=(ex, ey), xytext=(sx, sy),
            arrowprops=dict(arrowstyle="-|>", color=COLORS[c], alpha=alpha[c],
                             lw=width[c], mutation_scale=8,
                             linestyle="solid" if completed else (0, (2, 2))),
            zorder=z[c],
        )

# ----------------------------------------------------------------
# 5) TITLE
# ----------------------------------------------------------------
fig.suptitle("CAPE VERDE — MAP OF ALL PASSES", color=TEXT_WHITE,
             fontsize=17, fontweight="bold", y=0.975)
ax.text(PITCH_LEN / 2, PITCH_WID + 10.5,
        "green = short · blue = medium · red = long   |   solid = completed pass, dashed = failed pass",
        ha="center", va="center", fontsize=10.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# 6) LEGEND — attempted / completed totals per category
# ----------------------------------------------------------------
legend_y = -5.5
seg_w = PITCH_LEN / 3
for i, cat in enumerate(draw_order):
    cx = seg_w * i + seg_w / 2
    att, ok = stats[cat]
    ax.plot([cx - 9, cx - 2], [legend_y, legend_y], color=COLORS[cat], linewidth=3.2, solid_capstyle="round")
    ax.text(cx, legend_y - 3.4, LABELS[cat], ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=TEXT_WHITE)
    ax.text(cx, legend_y - 6.3, f"{ok} / {att} completed  ({100*ok/att:.0f}%)", ha="center", va="center",
            fontsize=9.5, color=TEXT_MUTED)

ax.text(PITCH_LEN / 2, legend_y + 3.2, f"TOTAL: {total_ok} / {total_att} passes completed ({100*total_ok/total_att:.0f}%)",
        ha="center", va="center", fontsize=12, fontweight="bold", color=TEXT_WHITE)

ax.add_patch(FancyArrow(PITCH_LEN / 2 - 14, PITCH_WID + 6.2, 28, 0,
                         width=0.18, head_width=1.1, head_length=2.4,
                         length_includes_head=True, color=TEXT_MUTED))
ax.text(PITCH_LEN / 2, PITCH_WID + 4.3, "Attacking direction — Cape Verde (normalized)",
        ha="center", va="center", fontsize=8.5, color=TEXT_MUTED, style="italic")

plt.tight_layout()
plt.savefig("mapa_passes_cv_todos.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
