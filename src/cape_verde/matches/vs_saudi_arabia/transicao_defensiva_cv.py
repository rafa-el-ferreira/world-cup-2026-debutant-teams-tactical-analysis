"""
Cape Verde's defensive transition — zone of the ball loss + reaction to the loss.

Methodology:
- Ball loss: a Cape Verde phase followed by a Saudi Arabia phase
  (consecutive spells by the same team merged). EXCLUDED are losses that
  are just dead-ball restarts for Saudi Arabia (throw-in, corner, goal
  kick, free kick) — only losses in open play count.
- Loss zone: location of Cape Verde's last touch before losing the ball,
  normalized by Cape Verde's own attacking direction (same convention as
  the previous charts).
- Reaction to the loss: percentage of losses in which Cape Verde has a
  "Pressure" event in the 5 seconds that follow (immediate reaction /
  gegenpressing), and the average time until that first pressure event.
- Context note (not the focus of the chart): how many of these losses
  result in a Saudi Arabia shot in the 15 seconds that follow — small
  sample (Saudi Arabia only had 7 shots in the whole match), so it is kept
  as a reference only.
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

CV = "Cape Verde Islands"
SA = "Saudi Arabia"
DEAD_BALL = {"From Throw In", "From Goal Kick", "From Corner", "From Free Kick"}
PRESS_WINDOW = 5
SHOT_WINDOW = 15

def build_phases(evs):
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

def zone_of(loc_ev):
    if not loc_ev:
        return None
    # loc_ev belongs to Cape Verde (the team losing the ball), and event
    # location is already normalized to that team's own attacking direction
    # (x=120 = opponent's goal, confirmed via corner-kick and shot
    # locations in both periods) — no flip needed here.
    nx = loc_ev["location"][0]
    return "def" if nx < 40 else ("mid" if nx < 80 else "att")

losses = []
excluded = 0
for period in (1, 2):
    pevs = [e for e in events if e["period"] == period]
    phases = build_phases(pevs)
    for i, (team, evs) in enumerate(phases):
        if team != CV or i + 1 >= len(phases):
            continue
        next_evs = phases[i + 1][1]
        pp = next_evs[0].get("play_pattern", {}).get("name")
        if pp in DEAD_BALL:
            excluded += 1
            continue
        loc_ev = next((e for e in reversed(evs) if "location" in e), None)
        loss_t = next_evs[0]["minute"] * 60 + next_evs[0]["second"]
        losses.append({"period": period, "loss_t": loss_t, "zone": zone_of(loc_ev)})

n_pressed = 0
press_times = []
n_shot_conceded = 0
zone_total = Counter()
zone_pressed = Counter()

for L in losses:
    period, t0, zone = L["period"], L["loss_t"], L["zone"]
    zone_total[zone] += 1
    pevs = [e for e in events if e["period"] == period]
    press_evt = None
    for e in pevs:
        t = e["minute"] * 60 + e["second"]
        if t < t0:
            continue
        if t - t0 > PRESS_WINDOW:
            break
        if e.get("team", {}).get("name") == CV and e["type"]["name"] == "Pressure":
            press_evt = e
            break
    if press_evt:
        n_pressed += 1
        press_times.append(press_evt["minute"] * 60 + press_evt["second"] - t0)
        zone_pressed[zone] += 1
    for e in pevs:
        t = e["minute"] * 60 + e["second"]
        if t < t0:
            continue
        if t - t0 > SHOT_WINDOW:
            break
        if e.get("team", {}).get("name") == SA and e["type"]["name"] == "Shot":
            n_shot_conceded += 1
            break

total = len(losses)
pct_pressed = 100 * n_pressed / total
avg_press_t = sum(press_times) / len(press_times)
median_press_t = statistics.median(press_times)

print(f"Valid losses (open play): {total}  |  excluded (dead ball): {excluded}")
print(f"Reaction to the loss in 5s: {n_pressed} ({pct_pressed:.1f}%)  |  average time: {avg_press_t:.1f}s (median {median_press_t:.0f}s)")
print(f"Saudi Arabia shots within {SHOT_WINDOW}s of the loss: {n_shot_conceded} ({100*n_shot_conceded/total:.1f}%)")
for z in ["def", "mid", "att"]:
    zt, zp = zone_total.get(z, 0), zone_pressed.get(z, 0)
    print(f"  {z}: {zt} losses ({100*zt/total:.1f}%)  |  reaction in 5s: {zp} ({100*zp/zt:.0f}%)" if zt else f"  {z}: 0")

# ======================================================================
# 2) HORIZONTAL PITCH
# ======================================================================
PITCH_LEN, PITCH_WID = 120, 80

BG = "#262626"
LINE = "#f2f2f2"
DIVIDER = "#e34948"
TEAM_COLOR = "#2a78d6"
PRESS_COLOR = "#eb6834"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

fig, ax = plt.subplots(figsize=(11.5, 9.3), facecolor=BG)
ax.set_facecolor(BG)
ax.set_xlim(-6, PITCH_LEN + 6)
ax.set_ylim(-22, PITCH_WID + 14)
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
# stats per zone
# ----------------------------------------------------------------
halo = [pe.withStroke(linewidth=4, foreground=BG)]
zone_centers = [PITCH_LEN / 6, PITCH_LEN / 2, 5 * PITCH_LEN / 6]
zone_names = ["DEFENSIVE THIRD", "MIDDLE THIRD", "ATTACKING THIRD"]
zone_keys = ["def", "mid", "att"]

for cx, name, zk in zip(zone_centers, zone_names, zone_keys):
    zt, zp = zone_total.get(zk, 0), zone_pressed.get(zk, 0)
    pct = 100 * zt / total
    ax.text(cx, PITCH_WID / 2 + 5, f"{pct:.0f}%", ha="center", va="center",
            fontsize=30, fontweight="bold", color="white", zorder=5, path_effects=halo)
    ax.text(cx, PITCH_WID / 2 - 6, f"{zt} losses", ha="center", va="center",
            fontsize=10, color=TEXT_MUTED, zorder=5, path_effects=halo)
    ax.text(cx, PITCH_WID / 2 - 10.5, f"reaction to loss 5s: {100*zp/zt:.0f}%" if zt else "-",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color=PRESS_COLOR,
            zorder=5, path_effects=halo)
    ax.text(cx, PITCH_WID + 7.5, name, ha="center", va="center",
            fontsize=11, fontweight="bold", color=TEXT_MUTED, zorder=5)

# ----------------------------------------------------------------
# title + summary
# ----------------------------------------------------------------
fig.suptitle("CAPE VERDE — DEFENSIVE TRANSITION: LOSS ZONE AND REACTION TO THE LOSS",
             color=TEXT_WHITE, fontsize=14, fontweight="bold", y=0.975)
ax.text(PITCH_LEN / 2, PITCH_WID + 12.5,
        f"{total} ball losses in open play   |   reaction to the loss (Pressure in {PRESS_WINDOW}s): "
        f"{n_pressed} ({pct_pressed:.0f}%)  —  average reaction time: {avg_press_t:.1f}s",
        ha="center", va="center", fontsize=11, color=TEXT_WHITE)

# ----------------------------------------------------------------
# direction
# ----------------------------------------------------------------
ax.add_patch(FancyArrow(PITCH_LEN / 2 - 14, -5.5, 28, 0, width=0.25, head_width=1.6, head_length=3,
                         length_includes_head=True, color=TEAM_COLOR))
ax.text(PITCH_LEN / 2, -8.8, "Attacking direction — Cape Verde  (zone where CV lost the ball)",
        ha="center", va="center", fontsize=9.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# context note — danger conceded
# ----------------------------------------------------------------
ax.plot([6, PITCH_LEN - 6], [-13, -13], color="#3a3a3a", linewidth=1)
ax.text(PITCH_LEN / 2, -17,
        f"Note: only {n_shot_conceded} of these {total} losses ({100*n_shot_conceded/total:.1f}%) resulted in a Saudi Arabia "
        f"shot in the following {SHOT_WINDOW}s — small sample (Saudi Arabia only had 7 shots in the whole match),\n"
        "shown as a reference only, not a robust statistical read.",
        ha="center", va="center", fontsize=8.8, color=TEXT_MUTED, style="italic")

plt.tight_layout()
plt.savefig("transicao_defensiva_cv.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
