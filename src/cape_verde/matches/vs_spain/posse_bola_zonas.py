"""
Cape Verde's ball possession by pitch third (defensive / middle / attacking),
horizontal pitch.

Percentages calculated from events.json: sum of event duration for Cape
Verde in each third. Event location is already normalized per-event to the
acting team's own attacking direction (x=120 = opponent's goal, in both
halves) — confirmed via corner-kick and shot locations sitting at the same
x in both periods. No further transformation is applied; the
"attacking_direction" field is descriptive only (real broadcast camera
orientation) and must not be used to flip coordinates.
"""

import json
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc, Circle, FancyArrow

# ======================================================================
# 1) COMPUTE THE PERCENTAGES FROM REAL DATA
# ======================================================================
with open("events.json", encoding="utf-8") as f:
    events = json.load(f)

TEAM = "Cape Verde Islands"

cv_events = [
    e for e in events
    if e.get("team", {}).get("name") == TEAM
    and "location" in e
    and e.get("duration") is not None
]

zone_duration = {"def": 0.0, "mid": 0.0, "att": 0.0}
for e in cv_events:
    # NOTE: event location is already normalized per-event to the acting
    # team's own attacking direction (x=120 = opponent's goal), confirmed
    # via corner-kick and shot locations sitting at the same x in both
    # periods. The "attacking_direction" field is descriptive only (real
    # broadcast camera orientation) and must NOT be used to flip x here.
    nx = e["location"][0]
    if nx < 40:
        zone = "def"
    elif nx < 80:
        zone = "mid"
    else:
        zone = "att"
    zone_duration[zone] += e["duration"]

total = sum(zone_duration.values())
pct_def = 100 * zone_duration["def"] / total
pct_mid = 100 * zone_duration["mid"] / total
pct_att = 100 * zone_duration["att"] / total

print(f"Defensive: {pct_def:.1f}%  |  Middle: {pct_mid:.1f}%  |  Attacking: {pct_att:.1f}%")

# ======================================================================
# 2) DRAW THE HORIZONTAL PITCH
# ======================================================================
PITCH_LEN, PITCH_WID = 120, 80   # StatsBomb coordinates

BG = "#262626"
LINE = "#f2f2f2"
DIVIDER = "#e34948"   # red dashed (status/critical palette)
TEAM_COLOR = "#2a78d6"  # blue — Cape Verde
TEXT_MUTED = "#c3c2b7"

fig, ax = plt.subplots(figsize=(11, 7.5), facecolor=BG)
ax.set_facecolor(BG)
ax.set_xlim(-6, PITCH_LEN + 6)
ax.set_ylim(-10, PITCH_WID + 14)
ax.set_aspect("equal")
ax.axis("off")

lw = 2.2

# pitch outline
ax.add_patch(Rectangle((0, 0), PITCH_LEN, PITCH_WID, fill=False, edgecolor=LINE, linewidth=lw))
# halfway line
ax.plot([PITCH_LEN / 2, PITCH_LEN / 2], [0, PITCH_WID], color=LINE, linewidth=lw)
# centre circle
ax.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 9.15, fill=False, edgecolor=LINE, linewidth=lw))
ax.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 0.4, color=LINE))

# penalty areas + six-yard boxes + penalty spot (left and right)
for side in ("left", "right"):
    x0 = 0 if side == "left" else PITCH_LEN
    sign = 1 if side == "left" else -1
    # penalty area (StatsBomb 18-yard box proportion)
    ax.add_patch(Rectangle((x0, (PITCH_WID - 44) / 2), sign * 18, 44,
                            fill=False, edgecolor=LINE, linewidth=lw))
    # six-yard box
    ax.add_patch(Rectangle((x0, (PITCH_WID - 20) / 2), sign * 6, 20,
                            fill=False, edgecolor=LINE, linewidth=lw))
    # penalty spot
    pen_x = x0 + sign * 12
    ax.add_patch(Circle((pen_x, PITCH_WID / 2), 0.4, color=LINE))
    # penalty arc
    theta1, theta2 = (-53, 53) if side == "left" else (127, 233)
    ax.add_patch(Arc((pen_x, PITCH_WID / 2), 18.3, 18.3, angle=0,
                      theta1=theta1, theta2=theta2, color=LINE, linewidth=lw))
    # goal
    goal_w = 7.32
    ax.add_patch(Rectangle((x0 - sign * 2, (PITCH_WID - goal_w) / 2), sign * 2, goal_w,
                            fill=False, edgecolor=LINE, linewidth=lw))

# ----------------------------------------------------------------
# third dividers (red dashed)
# ----------------------------------------------------------------
x1, x2 = PITCH_LEN / 3, 2 * PITCH_LEN / 3
ax.plot([x1, x1], [-2, PITCH_WID + 2], color=DIVIDER, linewidth=2, linestyle=(0, (7, 5)))
ax.plot([x2, x2], [-2, PITCH_WID + 2], color=DIVIDER, linewidth=2, linestyle=(0, (7, 5)))

# ----------------------------------------------------------------
# percentage per third
# ----------------------------------------------------------------
zone_centers = [(PITCH_LEN / 6, pct_def), (PITCH_LEN / 2, pct_mid), (5 * PITCH_LEN / 6, pct_att)]
zone_names = ["DEFENSIVE THIRD", "MIDDLE THIRD", "ATTACKING THIRD"]

for (cx, pct), name in zip(zone_centers, zone_names):
    ax.text(cx, PITCH_WID / 2, f"{pct:.0f}%", ha="center", va="center",
            fontsize=34, fontweight="bold", color="white", zorder=5)
    ax.text(cx, PITCH_WID + 7.5, name, ha="center", va="center",
            fontsize=11, fontweight="bold", color=TEXT_MUTED, zorder=5)

# ----------------------------------------------------------------
# title + attacking direction arrow
# ----------------------------------------------------------------
ax.text(PITCH_LEN / 2, -8.5, "Attacking direction — Cape Verde", ha="center", va="center",
        fontsize=10, color=TEXT_MUTED, style="italic")
ax.add_patch(FancyArrow(PITCH_LEN / 2 - 14, -5.2, 28, 0,
                         width=0.25, head_width=1.6, head_length=3,
                         length_includes_head=True, color=TEAM_COLOR))

fig.suptitle("CAPE VERDE — BALL POSSESSION BY PITCH ZONE", color="white",
             fontsize=15, fontweight="bold", y=0.97)

plt.tight_layout()
plt.savefig("posse_bola_zonas_cv.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
