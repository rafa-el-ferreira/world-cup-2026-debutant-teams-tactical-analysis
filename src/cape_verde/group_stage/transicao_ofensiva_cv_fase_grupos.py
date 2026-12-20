"""
Cape Verde Islands's OFFENSIVE TRANSITION across the group stage — the seconds right
after WINNING the ball back: what the team actually does with it, and
whether that quick spell turns into a real attacking opportunity (a shot)
before the opponent can regroup. Distinct from defensive organization
(recovery zone/time, i.e. how the ball comes back) — this is only about
what happens AFTER the recovery.

Aggregated across the 3 group games (vs Saudi Arabia, Spain, Uruguay).

Methodology:
- Recovery phases: an opponent possession phase (consecutive spells by the
  same team merged, since a restart generates a new "possession id" but can
  keep the same team) followed by a Cape Verde Islands phase. EXCLUDED are
  recoveries that are just dead-ball restarts for Cape Verde Islands (throw-in,
  goal kick, corner, free kick) — only recoveries in open play / from a
  counter count, same methodology as the per-match
  "comportamento_pos_recuperacao" charts.
- Actions in the first 5s: ALL relevant actions (pass, clearance, shot,
  loss, dribble, foul) in the 5 seconds after the recovery moment — not
  just the first one, so a "short pass -> long pass" sequence counts both.
- Fast break (NEW): whether Cape Verde Islands has a SHOT within 10 seconds of the
  recovery moment — the actual test of whether winning the ball back turns
  into a real chance before the opponent recovers its own shape. Cross-
  tabulated against the zone where the recovery happened (relative to
  Cape Verde Islands's own attacking direction, x=120 = opponent's goal — confirmed
  via corner-kick and shot locations in both periods across all 3 matches
  of this project).
"""

import json
import statistics
from collections import Counter, defaultdict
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

OUT_OF_PLAY_RESTARTS = {"From Throw In", "From Goal Kick", "From Corner", "From Free Kick"}
RESOLVE_TYPES = {"Pass", "Clearance", "Shot", "Miscontrol", "Dispossessed", "Dribble", "Foul Won", "Foul Committed"}
WINDOW_S = 5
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

action_counts = Counter()
pass_lengths = []
per_match = {}
zone_total = Counter()
zone_shot = Counter()

for opp, folder in MATCHES:
    evs = json.load(open(f"{folder}/events.json", encoding="utf-8"))
    evs.sort(key=lambda e: e["index"])

    recs = []
    excluded = 0
    for period in (1, 2):
        pevs = [e for e in evs if e["period"] == period]
        phases = build_phases(pevs)
        for i, (team, pevs2) in enumerate(phases):
            if team != opp or i + 1 >= len(phases):
                continue
            next_evs = phases[i + 1][1]
            pp = next_evs[0].get("play_pattern", {}).get("name")
            if pp in OUT_OF_PLAY_RESTARTS:
                excluded += 1
                continue
            recs.append((period, next_evs))

    n_shot_fast = 0
    shot_times = []
    m_zone_total = Counter()
    m_zone_shot = Counter()

    for period, rec_evs in recs:
        t0 = rec_evs[0]["minute"] * 60 + rec_evs[0]["second"]

        # ---- actions in the first 5s (aggregate mix) ----
        found = [e for e in rec_evs if e["type"]["name"] in RESOLVE_TYPES
                 and (e["minute"] * 60 + e["second"] - t0) <= WINDOW_S]
        for action in found:
            t = action["type"]["name"]
            if t == "Pass":
                length = action["pass"].get("length")
                ok = action["pass"].get("outcome") is None
                if length is not None:
                    pass_lengths.append(length)
                if length is None:
                    cat = "Pass (no data)"
                elif length < 15:
                    cat = "Short pass"
                elif length <= 30:
                    cat = "Medium pass"
                else:
                    cat = "Long pass"
                action_counts[(cat, ok)] += 1
            elif t == "Clearance":
                action_counts[("Clearance", None)] += 1
            elif t == "Shot":
                action_counts[("Shot", None)] += 1
            elif t in ("Miscontrol", "Dispossessed"):
                action_counts[("Immediate loss", None)] += 1
            elif t == "Dribble":
                action_counts[("Dribble", None)] += 1
            elif t == "Foul Won":
                action_counts[("Won a foul", None)] += 1
            elif t == "Foul Committed":
                action_counts[("Committed a foul", None)] += 1

        # ---- fast break: shot within 15s, by recovery zone ----
        loc_ev = next((e for e in rec_evs if "location" in e), None)
        zone = zone_of(loc_ev)
        if zone:
            m_zone_total[zone] += 1
            zone_total[zone] += 1

        pevs_period = [e for e in evs if e["period"] == period]
        shot_evt = None
        for e in pevs_period:
            t = e["minute"] * 60 + e["second"]
            if t < t0:
                continue
            if t - t0 > SHOT_WINDOW:
                break
            if e.get("team", {}).get("name") == CV and e["type"]["name"] == "Shot":
                shot_evt = e
                break
        if shot_evt:
            n_shot_fast += 1
            shot_times.append(shot_evt["minute"] * 60 + shot_evt["second"] - t0)
            if zone:
                m_zone_shot[zone] += 1
                zone_shot[zone] += 1

    per_match[opp] = dict(total=len(recs), excluded=excluded, n_shot_fast=n_shot_fast, shot_times=shot_times)

total_recs = sum(m["total"] for m in per_match.values())
total_excluded = sum(m["excluded"] for m in per_match.values())
total_shot_fast = sum(m["n_shot_fast"] for m in per_match.values())
all_shot_times = [t for m in per_match.values() for t in m["shot_times"]]

categories = defaultdict(lambda: {"ok": 0, "fail": 0, "na": 0})
for (cat, ok), n in action_counts.items():
    if ok is True:
        categories[cat]["ok"] += n
    elif ok is False:
        categories[cat]["fail"] += n
    else:
        categories[cat]["na"] += n
total_actions = sum(sum(v.values()) for v in categories.values())
order = sorted(categories.items(), key=lambda kv: -sum(kv[1].values()))

n_len = len(pass_lengths)
short_n = sum(1 for l in pass_lengths if l < 15)
medium_n = sum(1 for l in pass_lengths if 15 <= l <= 30)
long_n = sum(1 for l in pass_lengths if l > 30)

print(f"TOTAL recoveries: {total_recs}  |  excluded (dead-ball): {total_excluded}")
print(f"Total actions in {WINDOW_S}s: {total_actions}")
for cat, v in order:
    print(f"  {cat}: {sum(v.values())}  ok={v['ok']} fail={v['fail']} n/a={v['na']}")
print(f"Fast break (shot <= {SHOT_WINDOW}s): {total_shot_fast} ({100*total_shot_fast/total_recs:.1f}%)  "
      f"avg time {sum(all_shot_times)/len(all_shot_times):.1f}s" if all_shot_times else "no fast-break shots")
for z in ["def", "mid", "att"]:
    zt, zs = zone_total.get(z, 0), zone_shot.get(z, 0)
    print(f"  {z}: {zt} recoveries  ->  shot<={SHOT_WINDOW}s: {zs} ({100*zs/zt:.0f}%)" if zt else f"  {z}: 0")
for opp, m in per_match.items():
    pct = 100 * m["n_shot_fast"] / m["total"] if m["total"] else 0
    print(f"  {opp}: {m['total']} recoveries  fast_break={pct:.0f}%")

# ======================================================================
# 2) STYLE
# ======================================================================
BG = "#262626"
LINE = "#f2f2f2"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_OK = "#2a78d6"
COLOR_FAIL = "#86b6ef"
COLOR_NEG = "#e34948"
COLOR_NEG2 = "#eb6834"
COLOR_POS = "#1baf7a"
COLOR_NEUTRAL = "#7d7d7d"
FIXED_COLOR = {
    "Immediate loss": COLOR_NEG, "Committed a foul": COLOR_NEG2, "Won a foul": COLOR_POS,
    "Clearance": COLOR_NEUTRAL, "Dribble": COLOR_NEUTRAL, "Shot": COLOR_POS,
}
COLOR_DEF, COLOR_MID, COLOR_ATT = "#1baf7a", "#2a78d6", "#eb6834"
COLOR_MATCH1, COLOR_MATCH2, COLOR_MATCH3 = "#2a78d6", "#1baf7a", "#eb6834"
MATCH_COLOR = {"Saudi Arabia": COLOR_MATCH1, "Spain": COLOR_MATCH2, "Uruguay": COLOR_MATCH3}

fig = plt.figure(figsize=(12, 17.5), facecolor=BG)
gs = fig.add_gridspec(4, 1, height_ratios=[1.55, 1.75, 0.62, 0.62], hspace=0.55,
                       top=0.91, bottom=0.035, left=0.1, right=0.97)
ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1])
ax3a = fig.add_subplot(gs[2])
ax3b = fig.add_subplot(gs[3])

fig.suptitle("CAPE VERDE — OFFENSIVE TRANSITION: GROUP STAGE SUMMARY",
             color=TEXT_WHITE, fontsize=18, fontweight="bold", y=0.975)
fig.text(0.5, 0.952, "The seconds right after winning the ball back — what the team does with it, and whether it turns into a shot — aggregated across the 3 group games",
          ha="center", va="center", fontsize=10.5, color=TEXT_MUTED, style="italic")

# ----------------------------------------------------------------
# PANEL 1 — actions in the first 5s after recovery (stacked horizontal bars)
# ----------------------------------------------------------------
ax1.set_facecolor(BG)
labels = [cat for cat, _ in order]
y_pos = range(len(labels))[::-1]

for y, (cat, v) in zip(y_pos, order):
    ok, fail, na = v["ok"], v["fail"], v["na"]
    if ok or fail:
        ax1.barh(y, ok, color=COLOR_OK, height=0.62, zorder=3)
        ax1.barh(y, fail, left=ok, color=COLOR_FAIL, height=0.62, zorder=3)
        total_cat = ok + fail
    else:
        ax1.barh(y, na, color=FIXED_COLOR.get(cat, COLOR_NEUTRAL), height=0.62, zorder=3)
        total_cat = na
    pct = 100 * total_cat / total_actions
    ax1.text(total_cat + total_actions * 0.012, y, f"{total_cat}  ({pct:.0f}%)", va="center", ha="left",
              fontsize=10.5, fontweight="bold", color=TEXT_WHITE)

max_cat_total = max(sum(v.values()) for _, v in order)

ax1.set_yticks(list(y_pos))
ax1.set_yticklabels(labels, fontsize=11, color=TEXT_WHITE)
ax1.set_xlim(0, max_cat_total * 1.18)
ax1.set_xticks([])
for spine in ax1.spines.values():
    spine.set_visible(False)
ax1.tick_params(left=False)
ax1.set_title(
    f"ACTIONS IN THE FIRST {WINDOW_S}s AFTER RECOVERY   —   {total_recs} recoveries in open play (excludes {total_excluded} dead-ball restarts) "
    f"-> {total_actions} actions counted\ndark blue = pass completed, light blue = pass failed",
    fontsize=10.5, color=TEXT_MUTED, loc="left", pad=14,
)
handles1 = [
    plt.Rectangle((0, 0), 1, 1, color=COLOR_OK, label="Pass completed"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_FAIL, label="Pass failed"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_NEG, label="Immediate loss"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_POS, label="Positive (shot / won foul)"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_NEUTRAL, label="Neutral (clearance / dribble)"),
]
ax1.legend(handles=handles1, loc="lower right", frameon=False, fontsize=8.5, labelcolor=TEXT_MUTED)

# ----------------------------------------------------------------
# PANEL 2 — fast break: recovery zone -> shot within SHOT_WINDOW s (pitch, thirds)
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
    zt = zone_total.get(zk, 0)
    zs = zone_shot.get(zk, 0)
    pct = 100 * zt / total_recs
    ax2.text(cx, PITCH_WID / 2 + 5, f"{pct:.0f}%", ha="center", va="center",
              fontsize=26, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID / 2 - 6, f"{zt} recoveries", ha="center", va="center",
              fontsize=10.5, color=TEXT_WHITE, zorder=5, path_effects=halo)
    fb_label = f"shot ≤{SHOT_WINDOW}s: {100*zs/zt:.0f}%" if zt else "-"
    ax2.text(cx, PITCH_WID / 2 - 11, fb_label, ha="center", va="center",
              fontsize=10.5, fontweight="bold", color=color, zorder=5, path_effects=halo)
    ax2.text(cx, PITCH_WID + 7.5, label, ha="center", va="center", fontsize=11, fontweight="bold", color=TEXT_MUTED, zorder=5)

ax2.text(PITCH_LEN / 2, PITCH_WID + 12.5, "FAST BREAK: DOES THE RECOVERY ZONE TURN INTO A SHOT?",
          ha="center", va="center", fontsize=13, fontweight="bold", color=TEXT_WHITE)
avg_shot_t = sum(all_shot_times) / len(all_shot_times) if all_shot_times else 0
ax2.text(PITCH_LEN / 2, -6,
          f"{total_shot_fast} of {total_recs} recoveries ({100*total_shot_fast/total_recs:.0f}%) produced a Cape Verde Islands shot within {SHOT_WINDOW}s   |   "
          f"average time to that shot: {avg_shot_t:.1f}s",
          ha="center", va="center", fontsize=10, color=TEXT_MUTED, style="italic")
ax2.add_patch(FancyArrow(PITCH_LEN / 2 - 14, PITCH_WID + 3, 28, 0, width=0.2, head_width=1.3, head_length=2.6,
                          length_includes_head=True, color=TEXT_MUTED))

# ----------------------------------------------------------------
# PANEL 3 — per match: recoveries, fast break rate (two independent scales)
# ----------------------------------------------------------------
opponents = [o for o, _ in MATCHES]

def per_match_bars(ax, values, fmt, title):
    ax.set_facecolor(BG)
    max_val = max(values.values())
    y_pos = list(range(len(opponents)))[::-1]
    for y, opp in zip(y_pos, opponents):
        v = values[opp]
        ax.barh(y, v, height=0.6, color=MATCH_COLOR[opp], zorder=3)
        ax.text(v + max_val * 0.02, y, fmt.format(v), va="center", ha="left", fontsize=9.5, color=TEXT_WHITE)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([f"vs {o}" for o in opponents], fontsize=10, color=TEXT_WHITE)
    ax.set_xlim(0, max_val * 1.3 if max_val else 1)
    ax.set_xticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(left=False)
    ax.set_title(title, fontsize=10, color=TEXT_MUTED, loc="left", pad=10)

per_match_bars(
    ax3a,
    {o: per_match[o]["total"] for o in opponents},
    "{:.0f}",
    "RECOVERIES IN OPEN PLAY, PER MATCH",
)
per_match_bars(
    ax3b,
    {o: 100 * per_match[o]["n_shot_fast"] / per_match[o]["total"] for o in opponents},
    "{:.0f}%",
    f"FAST BREAK: SHOT ≤{SHOT_WINDOW}s OF RECOVERY, PER MATCH",
)

plt.savefig("transicao_ofensiva_cv_fase_grupos.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
