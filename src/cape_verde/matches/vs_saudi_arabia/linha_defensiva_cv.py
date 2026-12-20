"""
Cape Verde's defensive line height throughout the match.

Data: 360_frames.json (freeze frames with positions of ~20 players,
available for 3215 of 3538 events — 91% of the match). For each frame
during a Saudi Arabia possession (i.e. a moment when Cape Verde is
defending), we identify the Cape Verde outfield players visible in that
frame and compute the average of the 4 deepest ones — an approximation of
the defensive line height (last 4 defenders).

Freeze-frame coordinates are normalized per-event to the ACTING event's own
team (x=120 = that team's own attacking direction), not to a fixed period-
based side — confirmed by checking Cape Verde's own goalkeeper position
within freeze frames: it sits at low x within Cape Verde's own events, and
at high x within Saudi Arabia's events, in BOTH halves. So which freeze-
frame entries are "Cape Verde" and whether x needs inverting both depend on
the event's own "team" field, not on the match period.

IMPORTANT NOTICE: StatsBomb 360 data only captures players visible to the
broadcast camera, it is not full-pitch tracking — on average 8.5 of Cape
Verde's 10 outfield players are visible per frame (the 4 deepest are not
always on screen). So this chart is an APPROXIMATION of the defensive line
height, not an exact measurement; frames with fewer than 3 visible players
were excluded.
"""

import json
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np

# ======================================================================
# 1) DATA
# ======================================================================
with open("events.json", encoding="utf-8") as f:
    events = json.load(f)
with open("360_frames.json", encoding="utf-8") as f:
    frames = json.load(f)

events_by_id = {e["id"]: e for e in events}
CV = "Cape Verde Islands"
SA = "Saudi Arabia"

period1_end_sec = max(e["minute"] * 60 + e["second"] for e in events if e["period"] == 1)
offset_sec = period1_end_sec - 45 * 60  # links the 2nd-half clock right after the 1st, with no jumps

data = []  # (continuous minute, line height in % of pitch)
for fr in frames:
    ev = events_by_id.get(fr["event_uuid"])
    # Filter by possession_team (who actually has the run of play), not by
    # the event's own team. An event with team == Saudi Arabia can still
    # happen WHILE Cape Verde is attacking (e.g. a Saudi "Pressure" or
    # "Clearance" event during a Cape Verde possession) — using the raw
    # "team" field wrongly counted those as Cape Verde defending.
    if not ev or ev.get("possession_team", {}).get("name") != SA:
        continue

    # Which freeze-frame entries are Cape Verde, and whether x needs
    # inverting, depend on the EVENT's own team (frame orientation is
    # relative to whoever performed this specific action) — not on period.
    event_team = ev.get("team", {}).get("name")
    if event_team == CV:
        cv_players = [p for p in fr["freeze_frame"] if p["teammate"] and not p.get("keeper")]
        flip = False   # x already relative to Cape Verde's own attack (x=120 = opponent goal)
    elif event_team == SA:
        cv_players = [p for p in fr["freeze_frame"] if not p["teammate"] and not p.get("keeper")]
        flip = True    # frame relative to Saudi Arabia: x=120 = Cape Verde's own goal
    else:
        continue

    period = ev["period"]
    t_sec = ev["minute"] * 60 + ev["second"]
    if period == 2:
        t_sec += offset_sec
    cont_min = t_sec / 60

    if len(cv_players) < 3:
        continue
    nxs = []
    for p in cv_players:
        x = p["location"][0]
        nx = (120 - x) if flip else x
        nxs.append(nx)
    nxs.sort()
    backline = nxs[: min(4, len(nxs))]
    avg_line_pct = 100 * (sum(backline) / len(backline)) / 120
    data.append((cont_min, avg_line_pct))

data.sort(key=lambda d: d[0])
mins_ = np.array([d[0] for d in data])
vals_ = np.array([d[1] for d in data])
print(f"Valid frames: {len(data)}  |  overall average height: {vals_.mean():.1f}%")

# rolling average (~6 min time window, centred)
WINDOW_MIN = 6
smooth_x, smooth_y = [], []
for m in np.arange(mins_.min(), mins_.max(), 1.0):
    mask = (mins_ >= m - WINDOW_MIN / 2) & (mins_ <= m + WINDOW_MIN / 2)
    if mask.sum() >= 5:
        smooth_x.append(m)
        smooth_y.append(vals_[mask].mean())

# 30-minute block averages
blocks = [(0, 30), (30, 60), (60, 200)]
block_stats = []
for lo, hi in blocks:
    mask = (mins_ >= lo) & (mins_ < hi)
    if mask.sum() == 0:
        continue
    block_stats.append((max(lo, mins_.min()), min(hi, mins_.max()), vals_[mask].mean(), mask.sum()))
    print(f"  block {lo}-{hi}min: n={mask.sum()}  average={vals_[mask].mean():.1f}%")

# ======================================================================
# 2) CHART — scatter of individual frames + rolling average, plain dark
#    background (original style, no pitch markings)
# ======================================================================
BG = "#262626"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"
GRID = "#3a3a3a"
DOT_COLOR = "#5c9fee"
LINE_COLOR = "#2a78d6"
BLOCK_COLOR = "#eb6834"

fig, ax = plt.subplots(figsize=(13, 7.5), facecolor=BG)
ax.set_facecolor(BG)

ax.scatter(mins_, vals_, s=14, color=DOT_COLOR, alpha=0.25, zorder=2, linewidths=0)
ax.plot(smooth_x, smooth_y, color=LINE_COLOR, linewidth=3, zorder=4, label="Rolling average (~6 min)")

for lo, hi, avg, n in block_stats:
    ax.plot([lo, hi], [avg, avg], color=BLOCK_COLOR, linewidth=4, zorder=5, solid_capstyle="butt")
    ax.text((lo + hi) / 2, avg + 2.8, f"{avg:.0f}%", ha="center", va="bottom",
            fontsize=12, fontweight="bold", color=BLOCK_COLOR, zorder=6)

# reference lines for the pitch thirds
for y, label in [(33.3, "defensive third line"), (66.6, "attacking third line")]:
    ax.axhline(y, color=GRID, linewidth=1, linestyle=(0, (4, 3)), zorder=1)

# 30-minute block markers
for x in (30, 60):
    ax.axvline(x, color=GRID, linewidth=1, zorder=1)
half_min = period1_end_sec / 60
ax.axvline(half_min, color=TEXT_MUTED, linewidth=1, linestyle=(0, (1, 2)), zorder=1)
ax.text(half_min, 97, "half-time", ha="center", va="top", fontsize=8.5, color=TEXT_MUTED, style="italic",
        rotation=90)

ax.set_xlim(0, mins_.max() + 1)
ax.set_ylim(0, 100)
ax.set_xlabel("Match minute (continuous clock)", color=TEXT_MUTED, fontsize=10.5)
ax.set_ylabel("Defensive line height  (% of pitch — 0% = own goal)", color=TEXT_MUTED, fontsize=10.5)
ax.tick_params(colors=TEXT_MUTED, labelsize=9.5)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
for spine in ["left", "bottom"]:
    ax.spines[spine].set_color(GRID)

fig.suptitle("CAPE VERDE — DEFENSIVE LINE HEIGHT THROUGHOUT THE MATCH",
             color=TEXT_WHITE, fontsize=16, fontweight="bold", y=0.985, x=0.395)
ax.set_title(
    "Approximation from 360 data (broadcast camera, not full tracking) — average of the 4 deepest Cape Verde outfield "
    "players\nat each moment Saudi Arabia has the ball   |   dots = individual frames, "
    "blue line = rolling average, orange = 30-minute block average",
    fontsize=9, color=TEXT_MUTED, loc="left", pad=12,
)

ax.legend(loc="upper right", frameon=False, fontsize=9.5, labelcolor=TEXT_MUTED)

plt.tight_layout()
plt.savefig("linha_defensiva_cv.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
