"""
Cape Verde pass map — short vs long.

Instead of drawing all 511 individual arrows (illegible due to overlap),
the pitch shows a "pass flow map": the pitch is split into a grid and, per
cell, ONE arrow is drawn with the direction and AVERAGE length of the
passes that started in that zone (colour = sequential blue ramp, light =
short, dark = long). Below, a histogram with the real distribution of all
passes shows the exact share of short/medium/long.

Event location is already normalized per-event to Cape Verde's own
attacking direction (x=120 = opponent's goal, in both halves) — confirmed
via corner-kick and shot locations sitting at the same x in both periods.
No rotation is applied; the "attacking_direction" field is descriptive
only and must not be used to flip coordinates.

Goal: understand whether the game was more direct (many long passes) or
calmer / build-up focused (mostly short and medium passes).
"""

import json
from collections import defaultdict
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc, Circle, FancyArrow

# ======================================================================
# 1) DATA
# ======================================================================
with open("events.json", encoding="utf-8") as f:
    events = json.load(f)

TEAM = "Cape Verde Islands"
passes = [e for e in events if e["type"]["name"] == "Pass" and e.get("team", {}).get("name") == TEAM]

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
    pass_data.append((sx, sy, ex, ey, length))

lengths = [d[4] for d in pass_data]
n = len(lengths)
short_n = sum(1 for l in lengths if l < 15)
medium_n = sum(1 for l in lengths if 15 <= l <= 30)
long_n = sum(1 for l in lengths if l > 30)
mean_len = sum(lengths) / n

print(f"n={n}  short={short_n} ({100*short_n/n:.0f}%)  medium={medium_n} ({100*medium_n/n:.0f}%)  "
      f"long={long_n} ({100*long_n/n:.0f}%)  mean={mean_len:.1f}m")

# ======================================================================
# 2) STYLE — sequential blue ramp (validated palette, dataviz skill)
# ======================================================================
BG = "#262626"
LINE = "#f2f2f2"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_SHORT = "#86b6ef"   # sequential blue, step 250 (light)
COLOR_MEDIUM = "#3987e5"  # sequential blue, step 400
COLOR_LONG = "#184f95"    # sequential blue, step 600 (dark)

def color_for_length(l):
    if l < 15:
        return COLOR_SHORT
    elif l <= 30:
        return COLOR_MEDIUM
    return COLOR_LONG

# ======================================================================
# 3) PASS FLOW MAP — grid with average vector per cell
# ======================================================================
PITCH_LEN, PITCH_WID = 120, 80
COLS, ROWS = 6, 4
cell_w, cell_h = PITCH_LEN / COLS, PITCH_WID / ROWS

cells = defaultdict(list)
for sx, sy, ex, ey, length in pass_data:
    col = min(int(sx // cell_w), COLS - 1)
    row = min(int(sy // cell_h), ROWS - 1)
    cells[(col, row)].append((ex - sx, ey - sy, length))

flow_vectors = []
for (col, row), vecs in cells.items():
    if len(vecs) < 3:   # cell with too few passes = noise, skip
        continue
    cx = col * cell_w + cell_w / 2
    cy = row * cell_h + cell_h / 2
    mean_dx = sum(v[0] for v in vecs) / len(vecs)
    mean_dy = sum(v[1] for v in vecs) / len(vecs)
    mean_l = sum(v[2] for v in vecs) / len(vecs)
    flow_vectors.append((cx, cy, mean_dx, mean_dy, mean_l, len(vecs)))

# ======================================================================
# 4) FIGURE — pitch (top) + histogram (bottom)
# ======================================================================
fig = plt.figure(figsize=(12, 11.5), facecolor=BG)
gs = fig.add_gridspec(2, 1, height_ratios=[3.1, 1], hspace=0.42)
ax = fig.add_subplot(gs[0])
axh = fig.add_subplot(gs[1])

# ---- pitch ----
ax.set_facecolor(BG)
ax.set_xlim(-6, PITCH_LEN + 6)
ax.set_ylim(-12, PITCH_WID + 16)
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

# grid lines (subtle, just to give context to the cells)
for c in range(1, COLS):
    ax.plot([c * cell_w, c * cell_w], [0, PITCH_WID], color=LINE, linewidth=0.5, alpha=0.15, zorder=1)
for r in range(1, ROWS):
    ax.plot([0, PITCH_LEN], [r * cell_h, r * cell_h], color=LINE, linewidth=0.5, alpha=0.15, zorder=1)

# ---- average flow arrows per cell ----
max_count = max(v[5] for v in flow_vectors)
for cx, cy, dx, dy, mean_l, count in flow_vectors:
    color = color_for_length(mean_l)
    width = 0.35 + 1.15 * (count / max_count)
    ax.annotate(
        "", xy=(cx + dx, cy + dy), xytext=(cx, cy),
        arrowprops=dict(arrowstyle="-|>", color=color, alpha=0.92,
                         lw=width * 3.2, mutation_scale=16 + 10 * (count / max_count)),
        zorder=3,
    )

ax.text(PITCH_LEN / 2, PITCH_WID + 10.5,
        "each arrow = direction and AVERAGE length of the passes starting in that zone "
        "(thicker = more passes; cells with <3 passes omitted)",
        ha="center", va="center", fontsize=9.5, color=TEXT_MUTED, style="italic")

ax.add_patch(FancyArrow(PITCH_LEN / 2 - 14, -8, 28, 0,
                         width=0.2, head_width=1.3, head_length=2.6,
                         length_includes_head=True, color=TEXT_MUTED))
ax.text(PITCH_LEN / 2, -10.3, "Attacking direction — Cape Verde (normalized)",
        ha="center", va="center", fontsize=9, color=TEXT_MUTED, style="italic")

fig.suptitle("CAPE VERDE — PASS MAP: SHORT vs LONG", color=TEXT_WHITE,
             fontsize=17, fontweight="bold", y=0.975)

verdict = "MORE BUILD-UP / PATIENT GAME" if (short_n + medium_n) / n >= 0.65 else "MORE DIRECT GAME"
subtitle = f"Average pass distance: {mean_len:.1f} m  |  {n} passes attempted"
ax.text(PITCH_LEN / 2, PITCH_WID + 6.5, subtitle, ha="center", va="center",
        fontsize=12, color=TEXT_WHITE)

# ---- histogram (real distribution of all passes) ----
axh.set_facecolor(BG)
bins = list(range(0, 95, 5))
bin_colors = [color_for_length((bins[i] + bins[i + 1]) / 2) for i in range(len(bins) - 1)]
counts, edges, patches_ = axh.hist(lengths, bins=bins, edgecolor=BG, linewidth=1.5)
for patch, c in zip(patches_, bin_colors):
    patch.set_facecolor(c)

axh.axvline(15, color=TEXT_MUTED, linewidth=1, linestyle=(0, (4, 3)))
axh.axvline(30, color=TEXT_MUTED, linewidth=1, linestyle=(0, (4, 3)))
axh.set_xlim(0, 90)
axh.spines[["top", "right", "left"]].set_visible(False)
axh.spines["bottom"].set_color(TEXT_MUTED)
axh.tick_params(colors=TEXT_MUTED, labelsize=9)
axh.set_yticks([])
axh.set_xlabel("Pass length (m)", color=TEXT_MUTED, fontsize=10)

axh.text(7.5, 1.1, f"SHORT {100*short_n/n:.0f}%", transform=axh.get_xaxis_transform(),
         ha="center", va="bottom", fontsize=10, fontweight="bold", color=COLOR_SHORT)
axh.text(22.5, 1.1, f"MEDIUM {100*medium_n/n:.0f}%", transform=axh.get_xaxis_transform(),
         ha="center", va="bottom", fontsize=10, fontweight="bold", color=COLOR_MEDIUM)
axh.text(60, 1.1, f"LONG {100*long_n/n:.0f}%", transform=axh.get_xaxis_transform(),
         ha="center", va="bottom", fontsize=10, fontweight="bold", color="#5c9fee")

axh.text(0.5, 1.32, verdict, transform=axh.transAxes, ha="center", va="bottom",
         fontsize=13, fontweight="bold", color=TEXT_WHITE)

plt.savefig("mapa_passes_cv.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
