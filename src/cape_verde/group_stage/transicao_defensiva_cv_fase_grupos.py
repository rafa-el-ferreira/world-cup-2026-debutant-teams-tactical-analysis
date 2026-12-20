"""
Cape Verde Islands's DEFENSIVE TRANSITION across the group stage — the narrow window
right after LOSING the ball: where it happens, whether the team reacts
immediately (counter-press), and how dangerous the moment is for the
opponent. This is distinct from defensive organization (the settled block
behaviour across the whole time without the ball): transition is only the
few seconds right at the moment of the turnover.

Aggregated across the 3 group games (vs Saudi Arabia, Spain, Uruguay).

Methodology (same as the per-match "transicao_defensiva" charts):
- Ball loss: a Cape Verde Islands possession phase (consecutive spells by the same
  team merged, since a restart generates a new "possession id" but can keep
  the same team) followed by an opponent phase. EXCLUDED are losses that are
  just dead-ball restarts for the opponent (throw-in, corner, goal kick,
  free kick) — only losses in open play count.
- Loss zone: location of Cape Verde Islands's last touch before losing the ball,
  normalized to Cape Verde Islands's own attacking direction (x=120 = opponent's
  goal) — confirmed via corner-kick and shot locations in both periods
  across all 3 matches of this project.
- Reaction to the loss: whether Cape Verde Islands has a "Pressure" event in the 5
  seconds that follow (immediate counter-press), and how long that takes.
- Danger conceded: whether the opponent has a shot in the 10 seconds that
  follow the loss (context only, not a robust per-zone statistic given the
  small samples involved).
"""

import json
import statistics
from collections import Counter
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

DEAD_BALL = {"From Throw In", "From Goal Kick", "From Corner", "From Free Kick"}
PRESS_WINDOW = 5
SHOT_WINDOW = 10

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

def zone_of(loc_ev):
    if not loc_ev:
        return None
    nx = loc_ev["location"][0]
    return "def" if nx < 40 else ("mid" if nx < 80 else "att")

losses_all = []          # (period, loss_t, zone, opp) across all matches
per_match = {}

for opp, folder in MATCHES:
    evs = json.load(open(f"{folder}/events.json", encoding="utf-8"))
    evs.sort(key=lambda e: e["index"])

    losses = []
    excluded = 0
    for period in (1, 2):
        pevs = [e for e in evs if e["period"] == period]
        phases = build_phases(pevs)
        for i, (team, pevs2) in enumerate(phases):
            if team != CV or i + 1 >= len(phases):
                continue
            next_evs = phases[i + 1][1]
            pp = next_evs[0].get("play_pattern", {}).get("name")
            if pp in DEAD_BALL:
                excluded += 1
                continue
            loc_ev = next((e for e in reversed(pevs2) if "location" in e), None)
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
        pevs = [e for e in evs if e["period"] == period]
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
            if e.get("team", {}).get("name") == opp and e["type"]["name"] == "Shot":
                n_shot_conceded += 1
                break

    per_match[opp] = dict(
        total=len(losses), excluded=excluded, n_pressed=n_pressed,
        press_times=press_times, n_shot_conceded=n_shot_conceded,
        zone_total=zone_total, zone_pressed=zone_pressed,
    )
    for L in losses:
        losses_all.append((L["zone"], opp))

# ---- aggregate across the group stage ----
total = sum(m["total"] for m in per_match.values())
excluded_total = sum(m["excluded"] for m in per_match.values())
n_pressed_total = sum(m["n_pressed"] for m in per_match.values())
all_press_times = [t for m in per_match.values() for t in m["press_times"]]
n_shot_conceded_total = sum(m["n_shot_conceded"] for m in per_match.values())
zone_total_agg = Counter()
zone_pressed_agg = Counter()
for m in per_match.values():
    zone_total_agg.update(m["zone_total"])
    zone_pressed_agg.update(m["zone_pressed"])

pct_pressed = 100 * n_pressed_total / total
avg_press_t = sum(all_press_times) / len(all_press_times)
median_press_t = statistics.median(all_press_times)
pct_shot_conceded = 100 * n_shot_conceded_total / total

print(f"TOTAL open-play losses: {total}  |  excluded (dead ball): {excluded_total}")
print(f"Reaction to loss <=5s: {n_pressed_total} ({pct_pressed:.1f}%)  |  avg time {avg_press_t:.1f}s (median {median_press_t:.0f}s)")
print(f"Opponent shot within {SHOT_WINDOW}s of the loss: {n_shot_conceded_total} ({pct_shot_conceded:.1f}%)")
for z in ["def", "mid", "att"]:
    zt, zp = zone_total_agg.get(z, 0), zone_pressed_agg.get(z, 0)
    print(f"  {z}: {zt} ({100*zt/total:.0f}%)  reaction<=5s: {100*zp/zt:.0f}%" if zt else f"  {z}: 0")
for opp, m in per_match.items():
    pct = 100 * m["n_pressed"] / m["total"] if m["total"] else 0
    print(f"  {opp}: {m['total']} losses  reaction={pct:.0f}%  shots_conceded={m['n_shot_conceded']}")

# ======================================================================
# 2) STYLE
# ======================================================================
BG = "#262626"
LINE = "#f2f2f2"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_PRESSED, COLOR_NOT_PRESSED = "#1baf7a", "#7d7d7d"
COLOR_SAFE, COLOR_DANGER = "#2a78d6", "#e34948"
COLOR_DEF, COLOR_MID, COLOR_ATT = "#1baf7a", "#2a78d6", "#eb6834"
COLOR_MATCH1, COLOR_MATCH2, COLOR_MATCH3 = "#2a78d6", "#1baf7a", "#eb6834"
MATCH_COLOR = {"Saudi Arabia": COLOR_MATCH1, "Spain": COLOR_MATCH2, "Uruguay": COLOR_MATCH3}

fig = plt.figure(figsize=(12, 15.5), facecolor=BG)
gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.85, 1.3], hspace=0.28,
                       top=0.94, bottom=0.035, left=0.09, right=0.97)
ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1])
ax3 = fig.add_subplot(gs[2])

fig.suptitle("CAPE VERDE — DEFENSIVE TRANSITION: GROUP STAGE SUMMARY",
             color=TEXT_WHITE, fontsize=18, fontweight="bold", y=0.985)
fig.text(0.5, 0.965, "The seconds right after losing the ball — not the settled block, only the reaction to the turnover — aggregated across the 3 group games",
          ha="center", va="center", fontsize=10.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# PANEL 1 — transition style: reaction to loss + danger conceded
# ----------------------------------------------------------------
ax1.set_facecolor(BG)
ax1.set_xlim(0, 100)
ax1.set_ylim(0, 2)
ax1.axis("off")
ax1.text(0, 1.85, "REACTION TO THE LOSS", fontsize=13, fontweight="bold", color=TEXT_WHITE)

bar_h = 0.34
def stacked_bar(y, segments, label_left):
    x0 = 0
    tot = sum(v for _, v, _ in segments)
    ax1.text(-2, y, label_left, ha="right", va="center", fontsize=10, color=TEXT_MUTED, fontweight="bold")
    for name, v, color in segments:
        w = 100 * v / tot
        ax1.add_patch(Rectangle((x0, y - bar_h / 2), w, bar_h, facecolor=color, edgecolor=BG, linewidth=1.5))
        if w > 6:
            ax1.text(x0 + w / 2, y, f"{name}\n{100*v/tot:.0f}%", ha="center", va="center",
                      fontsize=9, color=TEXT_WHITE, fontweight="bold", linespacing=1.3)
        x0 += w

stacked_bar(1.35, [("PRESSED ≤5s", n_pressed_total, COLOR_PRESSED), ("NO REACTION", total - n_pressed_total, COLOR_NOT_PRESSED)], "COUNTER-PRESS")
stacked_bar(0.55, [("NO SHOT CONCEDED", total - n_shot_conceded_total, COLOR_SAFE), (f"OPPONENT SHOT ≤{SHOT_WINDOW}s", n_shot_conceded_total, COLOR_DANGER)], "DANGER CONCEDED")

ax1.text(50, -0.15,
          f"{total} open-play losses (excludes {excluded_total} dead-ball restarts)  |  "
          f"average reaction time when pressed: {avg_press_t:.1f}s (median {median_press_t:.0f}s)",
          ha="center", va="center", fontsize=9.5, color=TEXT_MUTED)

# ----------------------------------------------------------------
# PANEL 2 — loss zone + reaction rate (horizontal pitch, thirds)
# ----------------------------------------------------------------
PITCH_LEN, PITCH_WID = 120, 80
ax2.set_facecolor(BG)
ax2.set_xlim(-6, PITCH_LEN + 6)
ax2.set_ylim(-8, PITCH_WID + 12)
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

x1, x2 = PITCH_LEN / 3, 2 * PITCH_LEN / 3
ax2.plot([x1, x1], [-2, PITCH_WID + 2], color="#e34948", linewidth=2, linestyle=(0, (7, 5)))
ax2.plot([x2, x2], [-2, PITCH_WID + 2], color="#e34948", linewidth=2, linestyle=(0, (7, 5)))

halo = [pe.withStroke(linewidth=4, foreground=BG)]
zone_specs = [("def", PITCH_LEN / 6, "DEFENSIVE THIRD", COLOR_DEF), ("mid", PITCH_LEN / 2, "MIDDLE THIRD", COLOR_MID), ("att", 5 * PITCH_LEN / 6, "ATTACKING THIRD", COLOR_ATT)]
for zk, cx, label, color in zone_specs:
    zt = zone_total_agg.get(zk, 0)
    zp = zone_pressed_agg.get(zk, 0)
    pct = 100 * zt / total
    ax2.text(cx, PITCH_WID / 2 + 5, f"{pct:.0f}%", ha="center", va="center",
              fontsize=28, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID / 2 - 6, f"{zt} losses", ha="center", va="center",
              fontsize=10.5, color=TEXT_WHITE, zorder=5, path_effects=halo)
    reaction_label = f"reaction ≤5s: {100*zp/zt:.0f}%" if zt else "-"
    ax2.text(cx, PITCH_WID / 2 - 11, reaction_label, ha="center", va="center",
              fontsize=10.5, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID + 7.5, label, ha="center", va="center", fontsize=11, fontweight="bold", color=TEXT_MUTED, zorder=5)

ax2.text(PITCH_LEN / 2, PITCH_WID + 12.5, "WHERE CAPE VERDE LOSES THE BALL, AND HOW FAST IT REACTS",
          ha="center", va="center", fontsize=13, fontweight="bold", color=TEXT_WHITE)
ax2.text(PITCH_LEN / 2, -6,
          f"{total} open-play losses across the group stage   |   {pct_pressed:.0f}% pressed within {PRESS_WINDOW}s of losing it",
          ha="center", va="center", fontsize=10, color=TEXT_MUTED, style="italic")
ax2.add_patch(FancyArrow(PITCH_LEN / 2 - 14, PITCH_WID + 3, 28, 0, width=0.2, head_width=1.3, head_length=2.6,
                          length_includes_head=True, color=TEXT_MUTED))

# ----------------------------------------------------------------
# PANEL 3 — per match: losses, reaction rate, danger conceded
# ----------------------------------------------------------------
ax3.set_facecolor(BG)
categories = [
    ("Open-play losses", lambda o: per_match[o]["total"], ""),
    ("Reaction to loss ≤5s\n(%)", lambda o: 100 * per_match[o]["n_pressed"] / per_match[o]["total"], "%"),
    (f"Opponent shot ≤{SHOT_WINDOW}s\nof the loss (%)", lambda o: 100 * per_match[o]["n_shot_conceded"] / per_match[o]["total"], "%"),
]
opponents = [o for o, _ in MATCHES]
n_cat = len(categories)
n_opp = len(opponents)
bar_h = 0.62
group_gap = 2.6

max_val = max(f(o) for o in opponents for _, f, _ in categories)

y_ticks, y_labels = [], []
for i, (label, f, unit) in enumerate(categories):
    base_y = (n_cat - 1 - i) * group_gap
    y_ticks.append(base_y)
    y_labels.append(label)
    for j, opp in enumerate(opponents):
        y = base_y + (n_opp - 1) / 2 * bar_h * 1.15 - j * bar_h * 1.15
        v = f(opp)
        ax3.barh(y, v, height=bar_h, color=MATCH_COLOR[opp], zorder=3)
        ax3.text(v + max_val * 0.015, y, f"{v:.0f}{unit}", va="center", ha="left", fontsize=9.5, color=TEXT_WHITE)

ax3.set_yticks(y_ticks)
ax3.set_yticklabels(y_labels, fontsize=10.5, color=TEXT_WHITE, fontweight="bold")
ax3.set_ylim(-group_gap * 0.75, (n_cat - 1) * group_gap + group_gap * 0.75)
ax3.set_xlim(0, max_val * 1.25)
ax3.set_xticks([])
for spine in ax3.spines.values():
    spine.set_visible(False)
ax3.tick_params(left=False)
ax3.set_title(
    "TRANSITION RISK PER MATCH   —   fewer losses + higher reaction rate + fewer shots conceded describes a safer transition to defense",
    fontsize=10, color=TEXT_MUTED, loc="left", pad=16,
)

handles = [Line2D([0], [0], marker="s", linestyle="", color=MATCH_COLOR[o], markersize=10, label=f"vs {o}") for o in opponents]
ax3.legend(handles=handles, loc="upper right", frameon=False, fontsize=9.5, labelcolor=TEXT_MUTED)

plt.savefig("transicao_defensiva_cv_fase_grupos.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
