"""
Cape Verde Islands's DEFENSIVE ORGANIZATION across the group stage — how the team
behaves without the ball: which defensive tools it relies on (tackles,
interceptions, pressures, aerials) and how successful they are, where and
how fast it recovers the ball, how high its defensive line sits, and how
quickly it reacts right after losing the ball.

Aggregated across the 3 group games (vs Saudi Arabia, Spain, Uruguay).

Methodology:
- DEFENSIVE ACTIONS MIX: tackles / interceptions / pressures / aerial duels,
  summed per team from player_match_stats.json (official StatsBomb
  aggregates) across the 3 matches.
- DUEL SUCCESS: dribbles faced (stopped = faced - dribbled past) and aerial
  duels (won = successful_aerials) combined into a single win/loss split —
  the two duel types StatsBomb scores an explicit outcome for.
- RECOVERY ZONE & TIME: for each opponent possession phase (consecutive
  spells by the same team merged, since a restart generates a new
  "possession id" but can keep the same team) followed by a Cape Verde Islands
  phase, we measure how long it took to regain the ball and in which third
  (relative to Cape Verde Islands's own attacking direction) — same methodology as
  the per-match "organizacao_defensiva" charts, aggregated here across all
  3 games.
- DEFENSIVE LINE HEIGHT: average of the 4 deepest visible Cape Verde Islands
  outfield players (360 freeze frames) while the opponent has the ball —
  same methodology as the per-match "linha_defensiva" charts, one average
  per match.
- REACTION TO LOSS: % of open-play Cape Verde Islands ball losses followed by a
  Cape Verde Islands "Pressure" event within 5 seconds — same methodology as the
  per-match "transicao_defensiva" charts, one rate per match.
- Event location is already normalized per-event to the acting team's own
  attacking direction (x=120 = opponent's goal) — confirmed via corner-kick
  and shot locations in both periods across all 3 matches of this project.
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

STAT_FIELDS = [
    "player_match_tackles", "player_match_interceptions", "player_match_pressures",
    "player_match_aerials", "player_match_successful_aerials",
    "player_match_dribbles_faced", "player_match_dribbled_past",
]
PRESS_WINDOW = 5
DEAD_BALL = {"From Throw In", "From Goal Kick", "From Corner", "From Free Kick"}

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

agg_stats = {f: 0 for f in STAT_FIELDS}
per_match_ppda = {}
per_match_line = {}
per_match_reaction = {}
recoveries = []  # (duration_sec, zone) aggregated across all matches
zone_totals = {"def": 0, "mid": 0, "att": 0}
zone_time = {"def": [], "mid": [], "att": []}

for opp, folder in MATCHES:
    pstats = json.load(open(f"{folder}/player_match_stats.json", encoding="utf-8"))
    m = {f: sum(p.get(f, 0) or 0 for p in pstats if p["team_name"] == CV) for f in STAT_FIELDS}
    for f in STAT_FIELDS:
        agg_stats[f] += m[f]

    tstats = json.load(open(f"{folder}/team_match_stats.json", encoding="utf-8"))
    ppda_map = {t["team_name"]: t["team_match_ppda"] for t in tstats}
    per_match_ppda[opp] = ppda_map[CV]

    evs = json.load(open(f"{folder}/events.json", encoding="utf-8"))
    evs.sort(key=lambda e: e["index"])

    # ---- recovery zone & time (same method as the per-match organizacao_defensiva_cv.py) ----
    for period in (1, 2):
        pevs = [e for e in evs if e["period"] == period]
        phases = build_phases(pevs)
        for i, (team, pevs2) in enumerate(phases):
            if team != opp or i + 1 >= len(phases):
                continue
            start_t = pevs2[0]["minute"] * 60 + pevs2[0]["second"]
            next_evs = phases[i + 1][1]
            end_t = next_evs[0]["minute"] * 60 + next_evs[0]["second"]
            dur = end_t - start_t
            if dur < 0:
                continue
            loc_ev = next((e for e in next_evs if "location" in e), None)
            zone = None
            if loc_ev:
                nx = loc_ev["location"][0]
                zone = "def" if nx < 40 else ("mid" if nx < 80 else "att")
            recoveries.append((dur, zone))
            if zone:
                zone_totals[zone] += 1
                zone_time[zone].append(dur)

    # ---- reaction to loss within 5s (same method as the per-match transicao_defensiva_cv.py) ----
    n_losses, n_pressed = 0, 0
    for period in (1, 2):
        pevs = [e for e in evs if e["period"] == period]
        phases = build_phases(pevs)
        for i, (team, pevs2) in enumerate(phases):
            if team != CV or i + 1 >= len(phases):
                continue
            next_evs = phases[i + 1][1]
            pp = next_evs[0].get("play_pattern", {}).get("name")
            if pp in DEAD_BALL:
                continue
            n_losses += 1
            t0 = next_evs[0]["minute"] * 60 + next_evs[0]["second"]
            for e in pevs:
                t = e["minute"] * 60 + e["second"]
                if t < t0:
                    continue
                if t - t0 > PRESS_WINDOW:
                    break
                if e.get("team", {}).get("name") == CV and e["type"]["name"] == "Pressure":
                    n_pressed += 1
                    break
    per_match_reaction[opp] = 100 * n_pressed / n_losses if n_losses else 0.0

    # ---- defensive line height (same method as the per-match linha_defensiva_cv.py) ----
    frames = json.load(open(f"{folder}/360_frames.json", encoding="utf-8"))
    events_by_id = {e["id"]: e for e in evs}
    heights = []
    for fr in frames:
        ev = events_by_id.get(fr["event_uuid"])
        if not ev or ev.get("possession_team", {}).get("name") != opp:
            continue
        event_team = ev.get("team", {}).get("name")
        if event_team == CV:
            team_players = [p for p in fr["freeze_frame"] if p["teammate"] and not p.get("keeper")]
            flip = False
        elif event_team == opp:
            team_players = [p for p in fr["freeze_frame"] if not p["teammate"] and not p.get("keeper")]
            flip = True
        else:
            continue
        if len(team_players) < 3:
            continue
        nxs = []
        for p in team_players:
            x = p["location"][0]
            nxs.append((120 - x) if flip else x)
        nxs.sort()
        backline = nxs[: min(4, len(nxs))]
        heights.append(100 * (sum(backline) / len(backline)) / 120)
    per_match_line[opp] = sum(heights) / len(heights)

total_recoveries = len(recoveries)
avg_dur = sum(d for d, _ in recoveries) / total_recoveries
zone_avg_time = {z: (statistics.mean(v) if v else 0) for z, v in zone_time.items()}

duel_win = agg_stats["player_match_dribbles_faced"] - agg_stats["player_match_dribbled_past"] + agg_stats["player_match_successful_aerials"]
duel_loss = agg_stats["player_match_dribbled_past"] + (agg_stats["player_match_aerials"] - agg_stats["player_match_successful_aerials"])

print(f"Defensive actions: {agg_stats}")
print(f"Duel win/loss: {duel_win}/{duel_win+duel_loss}")
print(f"Recoveries: n={total_recoveries} avg={avg_dur:.1f}s")
for z in ["def", "mid", "att"]:
    print(f"  {z}: {zone_totals[z]} ({100*zone_totals[z]/total_recoveries:.0f}%) avg_time={zone_avg_time[z]:.1f}s")
print("PPDA per match:", per_match_ppda)
print("Line height per match:", per_match_line)
print("Reaction to loss <=5s per match:", per_match_reaction)

# ======================================================================
# 2) STYLE
# ======================================================================
BG = "#262626"
LINE = "#f2f2f2"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_TACKLE, COLOR_INTERCEPT, COLOR_PRESSURE, COLOR_AERIAL = "#2a78d6", "#1baf7a", "#eb6834", "#184f95"
COLOR_WIN, COLOR_LOSS = "#1baf7a", "#e34948"
COLOR_DEF, COLOR_MID, COLOR_ATT = "#1baf7a", "#2a78d6", "#eb6834"
COLOR_MATCH1, COLOR_MATCH2, COLOR_MATCH3 = "#2a78d6", "#1baf7a", "#eb6834"
MATCH_COLOR = {"Saudi Arabia": COLOR_MATCH1, "Spain": COLOR_MATCH2, "Uruguay": COLOR_MATCH3}

fig = plt.figure(figsize=(12, 15.5), facecolor=BG)
gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.85, 1.3], hspace=0.28,
                       top=0.94, bottom=0.035, left=0.09, right=0.97)
ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1])
ax3 = fig.add_subplot(gs[2])

fig.suptitle("CAPE VERDE — DEFENSIVE ORGANIZATION: GROUP STAGE SUMMARY",
             color=TEXT_WHITE, fontsize=18, fontweight="bold", y=0.985)
fig.text(0.5, 0.965, "How the team behaves without the ball, from defensive tools to recovering possession — aggregated across the 3 group games",
          ha="center", va="center", fontsize=10.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# PANEL 1 — defensive style: actions mix + duel success (100% stacked bars)
# ----------------------------------------------------------------
ax1.set_facecolor(BG)
ax1.set_xlim(0, 100)
ax1.set_ylim(0, 2)
ax1.axis("off")
ax1.text(0, 1.85, "DEFENSIVE STYLE", fontsize=13, fontweight="bold", color=TEXT_WHITE)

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

stacked_bar(1.35, [
    ("TACKLES", agg_stats["player_match_tackles"], COLOR_TACKLE),
    ("INTERCEPTIONS", agg_stats["player_match_interceptions"], COLOR_INTERCEPT),
    ("PRESSURES", agg_stats["player_match_pressures"], COLOR_PRESSURE),
    ("AERIAL DUELS", agg_stats["player_match_aerials"], COLOR_AERIAL),
], "ACTIONS MIX")
stacked_bar(0.55, [("WON", duel_win, COLOR_WIN), ("LOST", duel_loss, COLOR_LOSS)], "DUEL SUCCESS")

ax1.text(50, -0.15,
          f"{agg_stats['player_match_tackles']} tackles, {agg_stats['player_match_interceptions']} interceptions, "
          f"{agg_stats['player_match_pressures']} pressures, {agg_stats['player_match_aerials']} aerial duels   |   "
          f"dribble + aerial duels won: {duel_win}/{duel_win+duel_loss} ({100*duel_win/(duel_win+duel_loss):.0f}%)",
          ha="center", va="center", fontsize=9.5, color=TEXT_MUTED)

# ----------------------------------------------------------------
# PANEL 2 — recovery zone & time (horizontal pitch, thirds)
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
    v = zone_totals[zk]
    pct = 100 * v / total_recoveries
    ax2.text(cx, PITCH_WID / 2 + 5, f"{pct:.0f}%", ha="center", va="center",
              fontsize=28, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID / 2 - 6, f"{v} recoveries", ha="center", va="center",
              fontsize=10.5, color=TEXT_WHITE, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID / 2 - 11, f"avg time: {zone_avg_time[zk]:.0f}s", ha="center", va="center",
              fontsize=10.5, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID + 7.5, label, ha="center", va="center", fontsize=11, fontweight="bold", color=TEXT_MUTED, zorder=5)

ax2.text(PITCH_LEN / 2, PITCH_WID + 12.5, "WHERE AND HOW FAST CAPE VERDE RECOVERS THE BALL",
          ha="center", va="center", fontsize=13, fontweight="bold", color=TEXT_WHITE)
ax2.text(PITCH_LEN / 2, -6,
          f"{total_recoveries} recoveries across the group stage   |   average time out of possession: {avg_dur:.1f}s",
          ha="center", va="center", fontsize=10, color=TEXT_MUTED, style="italic")
ax2.add_patch(FancyArrow(PITCH_LEN / 2 - 14, PITCH_WID + 3, 28, 0, width=0.2, head_width=1.3, head_length=2.6,
                          length_includes_head=True, color=TEXT_MUTED))

# ----------------------------------------------------------------
# PANEL 3 — pressing intensity per match: PPDA, line height, reaction to loss
# ----------------------------------------------------------------
ax3.set_facecolor(BG)
categories = [
    ("PPDA (own)\nlower = more intense press", lambda o: per_match_ppda[o], None, ""),
    ("Defensive line height\n(% of pitch)", lambda o: per_match_line[o], None, "%"),
    ("Reaction to loss ≤5s\n(% of open-play losses)", lambda o: per_match_reaction[o], None, "%"),
]
opponents = [o for o, _ in MATCHES]
n_cat = len(categories)
n_opp = len(opponents)
bar_h = 0.62
group_gap = 2.6

max_val = max(f(o) for o in opponents for _, f, _, _ in categories)

y_ticks, y_labels = [], []
for i, (label, f, _, unit) in enumerate(categories):
    base_y = (n_cat - 1 - i) * group_gap
    y_ticks.append(base_y)
    y_labels.append(label)
    for j, opp in enumerate(opponents):
        y = base_y + (n_opp - 1) / 2 * bar_h * 1.15 - j * bar_h * 1.15
        v = f(opp)
        ax3.barh(y, v, height=bar_h, color=MATCH_COLOR[opp], zorder=3)
        ax3.text(v + max_val * 0.015, y, f"{v:.1f}{unit}", va="center", ha="left", fontsize=9.5, color=TEXT_WHITE)

ax3.set_yticks(y_ticks)
ax3.set_yticklabels(y_labels, fontsize=10.5, color=TEXT_WHITE, fontweight="bold")
ax3.set_ylim(-group_gap * 0.75, (n_cat - 1) * group_gap + group_gap * 0.75)
ax3.set_xlim(0, max_val * 1.28)
ax3.set_xticks([])
for spine in ax3.spines.values():
    spine.set_visible(False)
ax3.tick_params(left=False)
ax3.set_title(
    "PRESSING INTENSITY PER MATCH   —   high PPDA + low line height + low reaction-to-loss rate together describe a team defending deep and passively, not pressing high",
    fontsize=10, color=TEXT_MUTED, loc="left", pad=16,
)

handles = [Line2D([0], [0], marker="s", linestyle="", color=MATCH_COLOR[o], markersize=10, label=f"vs {o}") for o in opponents]
ax3.legend(handles=handles, loc="upper right", frameon=False, fontsize=9.5, labelcolor=TEXT_MUTED)

plt.savefig("organizacao_defensiva_cv_fase_grupos.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
