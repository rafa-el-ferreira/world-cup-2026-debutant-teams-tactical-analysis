"""
Cape Verde's typical behaviour in the 5 seconds after regaining possession.

Methodology:
- Recovery phases: a Saudi Arabia phase (merging consecutive spells by the
  same team, since restarts generate a new "possession id" but can keep
  the same team) followed by a Cape Verde phase.
- EXCLUDED: recoveries that are just dead-ball restarts: throw-ins ("From
  Throw In"), goal kicks ("From Goal Kick"), corners ("From Corner") and
  free kicks ("From Free Kick") for Cape Verde. Only recoveries in open
  play / counter-attack count (Regular Play, From Counter).
- For each valid recovery, ALL relevant actions (pass, clearance, shot,
  loss, dribble, foul) that happen in the first 5 seconds after the
  recovery moment are counted — not just the first one. This ensures a
  sequence "short pass -> immediately followed by a team-mate's long pass"
  counts both actions, not just the first.
  "Carry" events keep being excluded as their own action, since they don't
  represent a decision.
"""

import json
from collections import Counter, defaultdict
import matplotlib.pyplot as plt

# ======================================================================
# 1) DATA
# ======================================================================
with open("events.json", encoding="utf-8") as f:
    events = json.load(f)
events.sort(key=lambda e: e["index"])

CV = "Cape Verde Islands"
SA = "Saudi Arabia"
OUT_OF_PLAY_RESTARTS = {"From Throw In", "From Goal Kick", "From Corner", "From Free Kick"}
RESOLVE_TYPES = {"Pass", "Clearance", "Shot", "Miscontrol", "Dispossessed", "Dribble", "Foul Won", "Foul Committed"}
WINDOW_S = 5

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

recs = []
excluded = 0
for period in (1, 2):
    pevs = [e for e in events if e["period"] == period]
    phases = build_phases(pevs)
    for i, (team, evs) in enumerate(phases):
        if team != SA or i + 1 >= len(phases):
            continue
        next_evs = phases[i + 1][1]
        pp = next_evs[0].get("play_pattern", {}).get("name")
        if pp in OUT_OF_PLAY_RESTARTS:
            excluded += 1
            continue
        recs.append(next_evs)

# ----------------------------------------------------------------
# all actions within the 5s window after each recovery
# ----------------------------------------------------------------
counts = Counter()
n_actions_per_recovery = []
for evs in recs:
    t0 = evs[0]["minute"] * 60 + evs[0]["second"]
    found = [e for e in evs if e["type"]["name"] in RESOLVE_TYPES
             and (e["minute"] * 60 + e["second"] - t0) <= WINDOW_S]
    n_actions_per_recovery.append(len(found))
    for action in found:
        t = action["type"]["name"]
        if t == "Pass":
            length = action["pass"].get("length")
            ok = action["pass"].get("outcome") is None
            if length is None:
                cat = "Pass (no data)"
            elif length < 15:
                cat = "Short pass"
            elif length <= 30:
                cat = "Medium pass"
            else:
                cat = "Long pass"
            counts[(cat, ok)] += 1
        elif t == "Clearance":
            counts[("Clearance", None)] += 1
        elif t == "Shot":
            counts[("Shot", None)] += 1
        elif t in ("Miscontrol", "Dispossessed"):
            counts[("Immediate loss", None)] += 1
        elif t == "Dribble":
            counts[("Dribble", None)] += 1
        elif t == "Foul Won":
            counts[("Won a foul", None)] += 1
        elif t == "Foul Committed":
            counts[("Committed a foul", None)] += 1

categories = defaultdict(lambda: {"ok": 0, "fail": 0, "na": 0})
for (cat, ok), n in counts.items():
    if ok is True:
        categories[cat]["ok"] += n
    elif ok is False:
        categories[cat]["fail"] += n
    else:
        categories[cat]["na"] += n

total_actions = sum(sum(v.values()) for v in categories.values())
avg_actions = sum(n_actions_per_recovery) / len(n_actions_per_recovery)
order = sorted(categories.items(), key=lambda kv: -sum(kv[1].values()))

print(f"Valid recoveries: {len(recs)}  |  excluded (dead-ball restarts): {excluded}")
print(f"Total actions in the first {WINDOW_S}s: {total_actions}  |  average per recovery: {avg_actions:.2f}")
for cat, v in order:
    n = sum(v.values())
    print(f"  {cat}: {n} ({100*n/total_actions:.1f}%)  ok={v['ok']} fail={v['fail']} n/a={v['na']}")

# ======================================================================
# 2) CHART — stacked horizontal bars (completed/failed), dark theme
# ======================================================================
BG = "#262626"
TEXT_MUTED = "#c3c2b7"
TEXT_WHITE = "#ffffff"

COLOR_OK = "#2a78d6"      # blue — completed pass
COLOR_FAIL = "#86b6ef"    # light blue — failed pass
COLOR_NEG = "#e34948"     # red — immediate loss
COLOR_NEG2 = "#eb6834"    # orange — committed a foul (negative, but distinct)
COLOR_POS = "#1baf7a"     # green — won a foul (positive)
COLOR_NEUTRAL = "#7d7d7d"  # grey — neutral actions (clearance, dribble)

FIXED_COLOR = {
    "Immediate loss": COLOR_NEG,
    "Committed a foul": COLOR_NEG2,
    "Won a foul": COLOR_POS,
    "Clearance": COLOR_NEUTRAL,
    "Dribble": COLOR_NEUTRAL,
    "Shot": COLOR_POS,
}

fig, ax = plt.subplots(figsize=(11, 8), facecolor=BG)
ax.set_facecolor(BG)

labels = [cat for cat, _ in order]
y_pos = range(len(labels))[::-1]

for y, (cat, v) in zip(y_pos, order):
    ok, fail, na = v["ok"], v["fail"], v["na"]
    if ok or fail:
        ax.barh(y, ok, color=COLOR_OK, height=0.62, zorder=3)
        ax.barh(y, fail, left=ok, color=COLOR_FAIL, height=0.62, zorder=3)
        total_cat = ok + fail
    else:
        ax.barh(y, na, color=FIXED_COLOR.get(cat, COLOR_NEUTRAL), height=0.62, zorder=3)
        total_cat = na
    pct = 100 * total_cat / total_actions
    ax.text(total_cat + total_actions * 0.012, y, f"{total_cat}  ({pct:.0f}%)", va="center", ha="left",
            fontsize=11, fontweight="bold", color=TEXT_WHITE)

ax.set_yticks(list(y_pos))
ax.set_yticklabels(labels, fontsize=11.5, color=TEXT_WHITE)
ax.set_xlim(0, total_actions * 0.34)
ax.set_xticks([])
for spine in ax.spines.values():
    spine.set_visible(False)
ax.tick_params(left=False)

fig.suptitle("CAPE VERDE — ACTIONS IN THE 5s AFTER REGAINING POSSESSION",
             color=TEXT_WHITE, fontsize=15, fontweight="bold", y=0.985, x=0.4)
ax.set_title(
    f"{len(recs)} recoveries in open play (excludes {excluded} dead-ball restarts: throw-in/corner/goal kick/free kick)  ->  "
    f"{total_actions} actions counted in the first {WINDOW_S}s ({avg_actions:.1f} per recovery, on average)\n"
    "a single recovery can generate more than one action in the window (e.g. a short pass followed by a long pass)   |   "
    "dark blue = completed, light blue = failed",
    fontsize=9.5, color=TEXT_MUTED, loc="left", pad=14,
)

handles = [
    plt.Rectangle((0, 0), 1, 1, color=COLOR_OK, label="Pass completed"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_FAIL, label="Pass failed"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_NEG, label="Immediate loss"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_POS, label="Positive action (shot / won a foul)"),
    plt.Rectangle((0, 0), 1, 1, color=COLOR_NEUTRAL, label="Neutral action (clearance / dribble)"),
]
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=9, labelcolor=TEXT_MUTED)

plt.tight_layout()
plt.savefig("comportamento_pos_recuperacao_cv.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
