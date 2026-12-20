"""
Cape Verde Islands's OFFENSIVE ORGANIZATION across the group stage — not just where
they enter the final third, but how they behave with the ball from the
moment they have it: associative (short passing) vs direct (long-ball) play,
which corridor they build attacks through, and how they try to create
chances (crosses, passes into the box, key passes).

Aggregated across the 3 group games (vs Saudi Arabia, Spain, Uruguay).

Methodology:
- PASS LENGTH / DIRECTION: every Cape Verde Islands pass attempted, categorised by
  length (short <15m / medium 15-30m / long >30m, from events.json) and by
  direction (pass.angle-derived "forward/sideways/backward" fields already
  computed by StatsBomb in player_match_stats.json, summed across players).
- WIDTH OF THE ATTACKING PROCESS: every Cape Verde Islands Pass / Carry / Dribble /
  Shot that STARTS in the middle or attacking third (x >= 40) — i.e. the
  whole build-up and creation phase, not only the moment of entering the
  final third — classified by corridor (left/center/right thirds of pitch
  width) using the action's own start location.
- CHANCE CREATION: crosses (attempted/completed), passes into the box and
  key passes, summed per team from player_match_stats.json (official
  StatsBomb aggregates) for each match.
- Event location is already normalized per-event to the acting team's own
  attacking direction (x=120 = opponent's goal) — confirmed via corner-kick
  and shot locations in both periods across all 3 matches of this project.
"""

import json
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, Arc, Circle, FancyArrow
from matplotlib.lines import Line2D

# ======================================================================
# 1) DATA
# ======================================================================
CV = "Cape Verde Islands"
MATCHES = [
    ("Saudi Arabia", "Cabo Verde x Arábia Saudita/v20"),
    ("Spain", "Cabo Verde x Espanha/v11"),
    ("Uruguay", "Cabo Verde x Uruguai/v12"),
]

STAT_FIELDS = [
    "player_match_passes", "player_match_successful_passes",
    "player_match_crosses", "player_match_successful_crosses",
    "player_match_passes_into_box",
    "player_match_key_passes",
    "player_match_long_balls", "player_match_successful_long_balls",
    "player_match_forward_passes", "player_match_backward_passes", "player_match_sideways_passes",
]

def channel_of(y):
    # Attacking direction is +x (left to right on screen). A team's own
    # LEFT side, from its own perspective facing the opponent's goal, is
    # the far/top half of the pitch (high y) — its RIGHT is the near/bottom
    # half (low y). This matches the standard analytics-pitch convention.
    if y < 80 / 3:
        return "right"
    elif y < 2 * 80 / 3:
        return "center"
    return "left"

per_match_stats = {}
agg_stats = {f: 0 for f in STAT_FIELDS}
agg_lengths = []
corridor_totals = {"left": 0, "center": 0, "right": 0}
per_match_corridor = {}

for opp, folder in MATCHES:
    pstats = json.load(open(f"{folder}/player_match_stats.json", encoding="utf-8"))
    m = {f: sum(p.get(f, 0) or 0 for p in pstats if p["team_name"] == CV) for f in STAT_FIELDS}
    per_match_stats[opp] = m
    for f in STAT_FIELDS:
        agg_stats[f] += m[f]

    evs = json.load(open(f"{folder}/events.json", encoding="utf-8"))
    for e in evs:
        if e["type"]["name"] == "Pass" and e.get("team", {}).get("name") == CV:
            length = e["pass"].get("length")
            if length is not None:
                agg_lengths.append(length)

    ch_count = {"left": 0, "center": 0, "right": 0}
    for e in evs:
        if e.get("team", {}).get("name") != CV or "location" not in e:
            continue
        if e["type"]["name"] not in ("Pass", "Carry", "Shot", "Dribble"):
            continue
        x, y = e["location"][0], e["location"][1]
        if x < 40:
            continue
        ch = channel_of(y)
        ch_count[ch] += 1
        corridor_totals[ch] += 1
    per_match_corridor[opp] = ch_count

n = len(agg_lengths)
short_n = sum(1 for l in agg_lengths if l < 15)
medium_n = sum(1 for l in agg_lengths if 15 <= l <= 30)
long_n = sum(1 for l in agg_lengths if l > 30)
mean_len = sum(agg_lengths) / n

fwd, bwd, sid = agg_stats["player_match_forward_passes"], agg_stats["player_match_backward_passes"], agg_stats["player_match_sideways_passes"]
dir_total = fwd + bwd + sid

tot_corr = sum(corridor_totals.values())

print(f"Pass length: n={n} short={short_n}({100*short_n/n:.0f}%) medium={medium_n}({100*medium_n/n:.0f}%) long={long_n}({100*long_n/n:.0f}%) mean={mean_len:.1f}m")
print(f"Direction: forward={fwd}({100*fwd/dir_total:.0f}%) sideways={sid}({100*sid/dir_total:.0f}%) backward={bwd}({100*bwd/dir_total:.0f}%)")
print("Corridor (attacking half, all actions):", corridor_totals, {k: f"{100*v/tot_corr:.0f}%" for k, v in corridor_totals.items()})
print("Aggregate stats:", agg_stats)
for opp, m in per_match_stats.items():
    print(" ", opp, m)

# ======================================================================
# 2) STYLE
# ======================================================================
BG = "#262626"
LINE = "#f2f2f2"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_SHORT, COLOR_MEDIUM, COLOR_LONG = "#86b6ef", "#3987e5", "#184f95"
COLOR_FWD, COLOR_SID, COLOR_BWD = "#1baf7a", "#7d7d7d", "#e34948"
COLOR_LEFT, COLOR_CENTER, COLOR_RIGHT = "#1baf7a", "#2a78d6", "#eb6834"
COLOR_MATCH1, COLOR_MATCH2, COLOR_MATCH3 = "#2a78d6", "#1baf7a", "#eb6834"
MATCH_COLOR = {"Saudi Arabia": COLOR_MATCH1, "Spain": COLOR_MATCH2, "Uruguay": COLOR_MATCH3}

fig = plt.figure(figsize=(12, 15.5), facecolor=BG)
gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.85, 1.3], hspace=0.28,
                       top=0.94, bottom=0.035, left=0.09, right=0.97)
ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1])
ax3 = fig.add_subplot(gs[2])

fig.suptitle("CAPE VERDE — OFFENSIVE ORGANIZATION: GROUP STAGE SUMMARY",
             color=TEXT_WHITE, fontsize=18, fontweight="bold", y=0.985)
fig.text(0.5, 0.965, "How the team behaves with the ball, from build-up to chance creation — aggregated across the 3 group games",
          ha="center", va="center", fontsize=10.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# PANEL 1 — playing style: pass length + pass direction (100% stacked bars)
# ----------------------------------------------------------------
ax1.set_facecolor(BG)
ax1.set_xlim(0, 100)
ax1.set_ylim(0, 2)
ax1.axis("off")
ax1.text(0, 1.85, "PLAYING STYLE", fontsize=13, fontweight="bold", color=TEXT_WHITE)

bar_h = 0.34
def stacked_bar(y, segments, label_left):
    x0 = 0
    total = sum(v for _, v, _ in segments)
    ax1.text(-2, y, label_left, ha="right", va="center", fontsize=10, color=TEXT_MUTED, fontweight="bold")
    for name, v, color in segments:
        w = 100 * v / total
        ax1.add_patch(Rectangle((x0, y - bar_h / 2), w, bar_h, facecolor=color, edgecolor=BG, linewidth=1.5))
        if w > 6:
            ax1.text(x0 + w / 2, y, f"{name}\n{100*v/total:.0f}%", ha="center", va="center",
                      fontsize=9, color=TEXT_WHITE, fontweight="bold", linespacing=1.3)
        x0 += w

stacked_bar(1.35, [("SHORT (<15m)", short_n, COLOR_SHORT), ("MEDIUM (15-30m)", medium_n, COLOR_MEDIUM), ("LONG (>30m)", long_n, COLOR_LONG)], "PASS LENGTH")
stacked_bar(0.55, [("FORWARD", fwd, COLOR_FWD), ("SIDEWAYS", sid, COLOR_SID), ("BACKWARD", bwd, COLOR_BWD)], "PASS DIRECTION")

ax1.text(50, -0.15,
          f"{n} passes attempted  |  average length {mean_len:.1f} m  |  "
          f"{agg_stats['player_match_successful_passes']}/{agg_stats['player_match_passes']} completed "
          f"({100*agg_stats['player_match_successful_passes']/agg_stats['player_match_passes']:.0f}%)",
          ha="center", va="center", fontsize=9.5, color=TEXT_MUTED)

# ----------------------------------------------------------------
# PANEL 2 — width of the attacking process (pitch, middle+attacking third)
# ----------------------------------------------------------------
PITCH_LEN, PITCH_WID = 120, 80
ax2.set_facecolor(BG)
ax2.set_xlim(-6, PITCH_LEN + 6)
ax2.set_ylim(-6, PITCH_WID + 10)
ax2.set_aspect("equal")
ax2.axis("off")

lw = 2.0
ax2.add_patch(Rectangle((0, 0), PITCH_LEN, PITCH_WID, fill=False, edgecolor=LINE, linewidth=lw))
ax2.plot([PITCH_LEN / 2, PITCH_LEN / 2], [0, PITCH_WID], color=LINE, linewidth=lw)
ax2.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 9.15, fill=False, edgecolor=LINE, linewidth=lw))
ax2.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 0.4, color=LINE))
for side in ("left", "right"):
    x0 = 0 if side == "left" else PITCH_LEN
    sign = 1 if side == "left" else -1
    ax2.add_patch(Rectangle((x0, (PITCH_WID - 44) / 2), sign * 18, 44, fill=False, edgecolor=LINE, linewidth=lw))
    ax2.add_patch(Rectangle((x0, (PITCH_WID - 20) / 2), sign * 6, 20, fill=False, edgecolor=LINE, linewidth=lw))
    pen_x = x0 + sign * 12
    ax2.add_patch(Circle((pen_x, PITCH_WID / 2), 0.4, color=LINE))
    theta1, theta2 = (-53, 53) if side == "left" else (127, 233)
    ax2.add_patch(Arc((pen_x, PITCH_WID / 2), 18.3, 18.3, angle=0, theta1=theta1, theta2=theta2, color=LINE, linewidth=lw))
    goal_w = 7.32
    ax2.add_patch(Rectangle((x0 - sign * 2, (PITCH_WID - goal_w) / 2), sign * 2, goal_w, fill=False, edgecolor=LINE, linewidth=lw))

x_zone = 40
ax2.plot([x_zone, x_zone], [-1, PITCH_WID + 1], color="#e34948", linewidth=2, linestyle=(0, (7, 5)))
ax2.add_patch(Rectangle((x_zone, 0), PITCH_LEN - x_zone, PITCH_WID, facecolor=LINE, alpha=0.04, zorder=0))

y1, y2 = PITCH_WID / 3, 2 * PITCH_WID / 3
for y in (y1, y2):
    ax2.plot([x_zone, PITCH_LEN], [y, y], color=TEXT_MUTED, linewidth=1, linestyle=(0, (2, 3)), alpha=0.5)

halo = [pe.withStroke(linewidth=4, foreground=BG)]
corridor_specs = [("left", y2, PITCH_WID, "LEFT", COLOR_LEFT), ("center", y1, y2, "CENTER", COLOR_CENTER), ("right", 0, y1, "RIGHT", COLOR_RIGHT)]
for ch, ylo, yhi, label, color in corridor_specs:
    cy = (ylo + yhi) / 2
    v = corridor_totals[ch]
    pct = 100 * v / tot_corr
    ax2.text(x_zone + (PITCH_LEN - x_zone) / 2, cy + 4, f"{pct:.0f}%", ha="center", va="center",
              fontsize=28, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(x_zone + (PITCH_LEN - x_zone) / 2, cy - 6, f"{v} actions", ha="center", va="center",
              fontsize=10.5, color=TEXT_WHITE, zorder=5, path_effects=halo)
    ax2.text(8, cy, label, ha="left", va="center", fontsize=10.5, fontweight="bold", color=color, zorder=5)

ax2.text(PITCH_LEN / 2, PITCH_WID + 6.5, "WIDTH OF THE ATTACKING PROCESS", ha="center", va="center",
          fontsize=13, fontweight="bold", color=TEXT_WHITE)
ax2.text(PITCH_LEN / 2, PITCH_WID + 1.5,
          "corridor used by every pass / carry / dribble / shot starting in the middle or attacking third (x≥40) — the whole build-up, not just final-third entries",
          ha="center", va="center", fontsize=9, color=TEXT_MUTED, style="italic")
ax2.add_patch(FancyArrow(PITCH_LEN / 2 - 14, -3.2, 28, 0, width=0.2, head_width=1.3, head_length=2.6,
                          length_includes_head=True, color=TEXT_MUTED))
ax2.text(PITCH_LEN / 2, -5.2, "Attacking direction — Cape Verde", ha="center", va="center",
          fontsize=8.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# PANEL 3 — chance creation: crosses, box entries, key passes, long balls
# ----------------------------------------------------------------
ax3.set_facecolor(BG)
categories = [
    ("Crosses\ncompleted", "player_match_successful_crosses", "player_match_crosses"),
    ("Passes into\nthe box", "player_match_passes_into_box", None),
    ("Key\npasses", "player_match_key_passes", None),
    ("Long balls\ncompleted", "player_match_successful_long_balls", "player_match_long_balls"),
]
opponents = [o for o, _ in MATCHES]
n_cat = len(categories)
n_opp = len(opponents)
bar_h = 0.62
group_gap = 2.6

max_val = max(per_match_stats[o][den or num] for o in opponents for _, num, den in categories)

y_ticks, y_labels = [], []
for i, (label, num_f, den_f) in enumerate(categories):
    base_y = (n_cat - 1 - i) * group_gap
    y_ticks.append(base_y)
    y_labels.append(label)
    for j, opp in enumerate(opponents):
        y = base_y + (n_opp - 1) / 2 * bar_h * 1.15 - j * bar_h * 1.15
        v = per_match_stats[opp][num_f]
        ax3.barh(y, v, height=bar_h, color=MATCH_COLOR[opp], zorder=3)
        suffix = f"/{per_match_stats[opp][den_f]}" if den_f else ""
        ax3.text(v + max_val * 0.015, y, f"{v}{suffix}", va="center", ha="left", fontsize=9.5, color=TEXT_WHITE)

ax3.set_yticks(y_ticks)
ax3.set_yticklabels(y_labels, fontsize=10.5, color=TEXT_WHITE, fontweight="bold")
ax3.set_ylim(-group_gap * 0.75, (n_cat - 1) * group_gap + group_gap * 0.75)
ax3.set_xlim(0, max_val * 1.22)
ax3.set_xticks([])
for spine in ax3.spines.values():
    spine.set_visible(False)
ax3.tick_params(left=False)
ax3.set_title(
    f"CHANCE CREATION METHOD   —   {agg_stats['player_match_crosses']} crosses attempted in the whole group stage, only "
    f"{agg_stats['player_match_successful_crosses']} completed ({100*agg_stats['player_match_successful_crosses']/agg_stats['player_match_crosses']:.0f}%): "
    "crossing is NOT how this team looks to score",
    fontsize=10.5, color=TEXT_MUTED, loc="left", pad=16,
)

handles = [Line2D([0], [0], marker="s", linestyle="", color=MATCH_COLOR[o], markersize=10, label=f"vs {o}") for o in opponents]
ax3.legend(handles=handles, loc="upper right", frameon=False, fontsize=9.5, labelcolor=TEXT_MUTED)

plt.savefig("organizacao_ofensiva_cv_fase_grupos.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
