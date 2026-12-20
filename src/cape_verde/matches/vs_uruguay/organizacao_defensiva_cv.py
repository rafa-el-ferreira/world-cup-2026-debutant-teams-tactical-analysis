"""
Cape Verde's defensive organization — time and zone of ball recovery.

For each phase in which Uruguay has the ball (consecutive spells by the
same team are merged, because a restart - throw-in, corner, free kick -
generates a new "possession id" but can keep the same team), we measure how
long it takes until Cape Verde regains the ball, and record the pitch zone
(relative to Cape Verde's own attacking direction) where that recovery
happened. Phases cut short by the end of a half are not counted (not a real
recovery).

Each team's PPDA is shown as a reference to help interpret pressing
intensity.
"""

import json
import statistics
from collections import Counter
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, Arc, Circle, FancyArrow

# ======================================================================
# 1) DATA
# ======================================================================
with open("events.json", encoding="utf-8") as f:
    events = json.load(f)
events.sort(key=lambda e: e["index"])

with open("team_match_stats.json", encoding="utf-8") as f:
    team_stats = json.load(f)
ppda = {d["team_name"]: d["team_match_ppda"] for d in team_stats}

CV = "Cape Verde Islands"
UR = "Uruguay"

def build_phases(evs):
    """Merges consecutive possession spells belonging to the same team."""
    spells = []
    cur_poss, cur_team, cur_evs = None, None, []
    for e in evs:
        poss = e.get("possession")
        team = e.get("possession_team", {}).get("name")
        if poss != cur_poss:
            if cur_evs:
                spells.append((cur_team, cur_evs))
            cur_poss, cur_team, cur_evs = poss, team, [e]
        else:
            cur_evs.append(e)
    if cur_evs:
        spells.append((cur_team, cur_evs))
    phases = []
    for team, evs2 in spells:
        if phases and phases[-1][0] == team:
            phases[-1][1].extend(evs2)
        else:
            phases.append([team, list(evs2)])
    return phases

recoveries = []  # (duration_sec, zone)
for period in (1, 2):
    pevs = [e for e in events if e["period"] == period]
    phases = build_phases(pevs)
    for i, (team, evs) in enumerate(phases):
        if team != UR or i + 1 >= len(phases):
            continue   # only interested in Uruguay phases followed by another phase (a real recovery)
        start_t = evs[0]["minute"] * 60 + evs[0]["second"]
        next_evs = phases[i + 1][1]
        end_t = next_evs[0]["minute"] * 60 + next_evs[0]["second"]
        dur = end_t - start_t
        if dur < 0:
            continue
        loc_ev = next((e for e in next_evs if "location" in e), None)
        zone = None
        if loc_ev:
            # loc_ev belongs to Cape Verde (the recovering team), and event
            # location is already normalized to that team's own attacking
            # direction (x=120 = opponent's goal, confirmed via corner-kick
            # and shot locations in both periods) — no flip needed here.
            nx = loc_ev["location"][0]
            zone = "def" if nx < 40 else ("mid" if nx < 80 else "att")
        recoveries.append((dur, zone))

durs = [d for d, _ in recoveries]
avg_dur = sum(durs) / len(durs)
median_dur = statistics.median(durs)
zone_count = Counter(z for _, z in recoveries)
total_z = sum(zone_count.values())
zone_avg = {}
for z in ["def", "mid", "att"]:
    zvals = [d for d, zz in recoveries if zz == z]
    zone_avg[z] = statistics.mean(zvals) if zvals else 0.0

print(f"Valid recoveries: {len(recoveries)}  |  mean: {avg_dur:.1f}s  |  median: {median_dur:.0f}s")
for z in ["def", "mid", "att"]:
    print(f"  {z}: {zone_count[z]} ({100*zone_count[z]/total_z:.1f}%)  average time: {zone_avg[z]:.1f}s")
print("PPDA:", ppda)

# ======================================================================
# 2) HORIZONTAL PITCH
# ======================================================================
PITCH_LEN, PITCH_WID = 120, 80

BG = "#262626"
LINE = "#f2f2f2"
DIVIDER = "#e34948"
TEAM_COLOR = "#2a78d6"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

fig, ax = plt.subplots(figsize=(11.5, 9), facecolor=BG)
ax.set_facecolor(BG)
ax.set_xlim(-6, PITCH_LEN + 6)
ax.set_ylim(-24, PITCH_WID + 14)
ax.set_aspect("equal")
ax.axis("off")

lw = 2.2
ax.add_patch(Rectangle((0, 0), PITCH_LEN, PITCH_WID, fill=False, edgecolor=LINE, linewidth=lw))
ax.plot([PITCH_LEN / 2, PITCH_LEN / 2], [0, PITCH_WID], color=LINE, linewidth=lw)
ax.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 9.15, fill=False, edgecolor=LINE, linewidth=lw))
ax.add_patch(Circle((PITCH_LEN / 2, PITCH_WID / 2), 0.4, color=LINE))

for side in ("left", "right"):
    x0 = 0 if side == "left" else PITCH_LEN
    sign = 1 if side == "left" else -1
    ax.add_patch(Rectangle((x0, (PITCH_WID - 44) / 2), sign * 18, 44, fill=False, edgecolor=LINE, linewidth=lw))
    ax.add_patch(Rectangle((x0, (PITCH_WID - 20) / 2), sign * 6, 20, fill=False, edgecolor=LINE, linewidth=lw))
    pen_x = x0 + sign * 12
    ax.add_patch(Circle((pen_x, PITCH_WID / 2), 0.4, color=LINE))
    theta1, theta2 = (-53, 53) if side == "left" else (127, 233)
    ax.add_patch(Arc((pen_x, PITCH_WID / 2), 18.3, 18.3, angle=0, theta1=theta1, theta2=theta2, color=LINE, linewidth=lw))
    goal_w = 7.32
    ax.add_patch(Rectangle((x0 - sign * 2, (PITCH_WID - goal_w) / 2), sign * 2, goal_w, fill=False, edgecolor=LINE, linewidth=lw))

x1, x2 = PITCH_LEN / 3, 2 * PITCH_LEN / 3
ax.plot([x1, x1], [-2, PITCH_WID + 2], color=DIVIDER, linewidth=2, linestyle=(0, (7, 5)))
ax.plot([x2, x2], [-2, PITCH_WID + 2], color=DIVIDER, linewidth=2, linestyle=(0, (7, 5)))

# ----------------------------------------------------------------
# percentage + counts + average time, per zone
# ----------------------------------------------------------------
zone_centers = [PITCH_LEN / 6, PITCH_LEN / 2, 5 * PITCH_LEN / 6]
zone_names = ["DEFENSIVE THIRD", "MIDDLE THIRD", "ATTACKING THIRD"]
zone_keys = ["def", "mid", "att"]

halo = [pe.withStroke(linewidth=4, foreground=BG)]

for cx, name, zk in zip(zone_centers, zone_names, zone_keys):
    pct = 100 * zone_count[zk] / total_z
    ax.text(cx, PITCH_WID / 2 + 4, f"{pct:.0f}%", ha="center", va="center",
            fontsize=32, fontweight="bold", color="white", zorder=5, path_effects=halo)
    ax.text(cx, PITCH_WID / 2 - 7, f"{zone_count[zk]} recoveries", ha="center", va="center",
            fontsize=10.5, color=TEXT_MUTED, zorder=5, path_effects=halo)
    avg_label = f"average time: {zone_avg[zk]:.0f}s" if zone_count[zk] else "-"
    ax.text(cx, PITCH_WID / 2 - 11.5, avg_label, ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=TEAM_COLOR, zorder=5, path_effects=halo)
    ax.text(cx, PITCH_WID + 7.5, name, ha="center", va="center",
            fontsize=11, fontweight="bold", color=TEXT_MUTED, zorder=5)

# ----------------------------------------------------------------
# title + summary
# ----------------------------------------------------------------
fig.suptitle("CAPE VERDE — DEFENSIVE ORGANIZATION: RECOVERY TIME AND ZONE",
             color=TEXT_WHITE, fontsize=14.5, fontweight="bold", y=0.975)
ax.text(PITCH_LEN / 2, PITCH_WID + 12.5,
        f"Average time out of possession: {avg_dur:.1f}s  (median {median_dur:.0f}s)   |   {len(recoveries)} valid recoveries",
        ha="center", va="center", fontsize=11.5, color=TEXT_WHITE)

# ----------------------------------------------------------------
# attacking direction
# ----------------------------------------------------------------
ax.add_patch(FancyArrow(PITCH_LEN / 2 - 14, -5.5, 28, 0, width=0.25, head_width=1.6, head_length=3,
                         length_includes_head=True, color=TEAM_COLOR))
ax.text(PITCH_LEN / 2, -8.8, "Attacking direction — Cape Verde  (zone where CV recovered the ball)",
        ha="center", va="center", fontsize=9.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# PPDA panel
# ----------------------------------------------------------------
ppda_cv = ppda.get(CV)
ppda_ur = ppda.get(UR)
ax.plot([6, PITCH_LEN - 6], [-13, -13], color="#3a3a3a", linewidth=1)
ax.text(PITCH_LEN / 2, -16, "PPDA  (passes allowed to the opponent per defensive action — the lower, the more intense the press)",
        ha="center", va="center", fontsize=9, color=TEXT_MUTED, style="italic")
ax.text(PITCH_LEN / 2 - 20, -20, f"Cape Verde: {ppda_cv:.1f}", ha="center", va="center",
        fontsize=13, fontweight="bold", color=TEAM_COLOR)
ax.text(PITCH_LEN / 2 + 20, -20, f"Uruguay: {ppda_ur:.1f}", ha="center", va="center",
        fontsize=13, fontweight="bold", color="#e34948")

plt.tight_layout()
plt.savefig("organizacao_defensiva_cv.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
