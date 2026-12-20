# Tactical Behaviour of Debutant National Teams at the 2026 FIFA World Cup

**Cape Verde, Curaçao, Jordan and Uzbekistan in the group stage**

MSc Data Analytics in Football (Sports Data Campus / UCAM) – Master's Final Project · August 2026

📄 [Full report (PDF)](report/MSc_Final_Project_Report.pdf) · 🎞️ [Presentation (PDF)](report/MSc_Final_Project_Presentation.pdf)

---

## The question

The expanded 48-team World Cup brought four teams that had never played in the tournament before, from three confederations (CAF, CONCACAF, AFC).

**Is there a common tactical pattern among debutant teams, or does each one play its own way?**

The project analyses the collective behaviour of the four teams across their three group-stage matches (12 matches in total), using the **four moments of the game**: offensive organization, defensive organization, offensive transition and defensive transition.

| Team | Opponent 1 | Opponent 2 | Opponent 3 |
|---|---|---|---|
| Cape Verde | Saudi Arabia | Spain | Uruguay |
| Curaçao | Germany | Ivory Coast | Ecuador |
| Jordan | Argentina | Algeria | Austria |
| Uzbekistan | Colombia | DR Congo | Portugal |

## Key findings

**1. All four teams adapt to the opponent, but not in the same way.**
- **Cape Verde** drops off against its strongest opponent: PPDA of **63.8 vs Spain** compared with 14.1 vs Saudi Arabia, and a defensive line at 19.7% of the pitch, the deepest in the study.
- **Uzbekistan** does the opposite: it presses hardest against its most accessible opponent (**PPDA 10.8 vs DR Congo**, the most intense match in the study).
- **Curaçao** and **Jordan** keep a more stable identity. Jordan did not drop off against Argentina (PPDA 22.5, close to its most intense match, 20.4 vs Algeria).

**2. A reactive, not possession-dominant, style.** All four teams play more sideways passes (60–64%) than forward passes (25–29%).

**3. Transitions are cautious.** Only 2–4% of open-play recoveries become a shot within 10 seconds. Jordan converts best (4%) because it recovers the ball higher up the pitch; Uzbekistan reacts fastest to losing the ball (54% counter-press within 5 seconds).

| Metric | Cape Verde | Curaçao | Jordan | Uzbekistan |
|---|---|---|---|---|
| Passing accuracy | 75% | 77% | 72% | 75% |
| PPDA range (min–max) | 14.1–63.8 | 22.1–25.3 | 20.4–29.8 | 10.8–23.6 |
| Recoveries in defensive third | 74% | 71% | 62% | 62% |
| Recoveries → shot ≤ 10s | 2% | 3% | 4% | 2% |
| Counter-press ≤ 5s after loss | 41% | 43% | 35% | 54% |
| Losses with no shot conceded ≤ 10s | 96% | 95% | 98% | 95% |

## Selected visuals

| Cape Verde – defensive organization | Uzbekistan – defensive transition |
|---|---|
| <img src="figures/cape_verde/defensive_organization.png" width="420"> | <img src="figures/uzbekistan/defensive_transition.png" width="420"> |
| **Jordan – offensive transition** | **Curaçao – offensive organization** |
| <img src="figures/jordan/offensive_transition.png" width="420"> | <img src="figures/curacao/offensive_organization.png" width="420"> |

All 16 group-stage summaries (4 teams × 4 moments) are in [`figures/`](figures/), and the 96 per-match charts are in the appendices of the report.

## Data and method

- **Data:** StatsBomb event data, 360 freeze frames and team/player match stats, provided through Sports Data Campus academic access.
- **Framework:** four moments of the game (Garganta, 1997; Castelo, 2009), organised with the CRISP-DM process.
- **Key indicators:**
  - **PPDA** (opponent passes allowed per defensive action; lower = more intense pressing), taken from StatsBomb team match stats
  - **Defensive line height**: average position of the 4 deepest visible outfield players in the 360 freeze frames while the opponent has the ball, as % of pitch length
  - **Transition conversion**: share of open-play recoveries followed by a shot within 10 seconds
  - **Counter-press rate**: share of open-play losses followed by a pressure within 5 seconds
- **Tools:** Python (standard library – `json`, `collections`, `statistics` – and `numpy`) and `matplotlib`, with the pitch drawn from matplotlib shapes.

## Limitations

- **Small sample:** four teams, three matches each. The patterns are indicative, not conclusive.
- **Defensive line from 360 data:** freeze frames only show players visible to the camera, so "the 4 deepest visible players" are not always the back four. The value is an estimate.
- **Duel success** combines dribbles faced and aerial duels, the two duel types with an explicit outcome in the data.

## Repository structure

```
├── report/
│   ├── MSc_Final_Project_Report.pdf
│   └── MSc_Final_Project_Presentation.pdf
├── figures/                      # group-stage summaries for the 4 teams (+ one pass map)
│   ├── cape_verde/  curacao/  jordan/  uzbekistan/
└── src/cape_verde/               # code for Cape Verde, as a worked example
    ├── group_stage/              # 4 summary charts (one per moment of the game)
    └── matches/                  # 8 per-match charts for each of the 3 matches
        ├── vs_saudi_arabia/  vs_spain/  vs_uruguay/
```

The same method and scripts were applied to Curaçao, Jordan and Uzbekistan; only Cape Verde's code is included to keep the repository readable.

### Running the code

The scripts read StatsBomb JSON files that are **not included** (see the data note below). With your own access to the data:
- **Per-match scripts** expect `events.json`, `360_frames.json`, `team_match_stats.json`, `player_match_stats.json` and `lineups.json` in the same folder.
- **Group-stage scripts** expect one folder per match next to them, with the paths set in the `MATCHES` list at the top of each script.

## Data note

The data are © StatsBomb (Hudl) and were used under Sports Data Campus academic access. To respect the licence, **no raw data are included in this repository**, only the code, the charts and the final report.

## Author

**Rafael Ferreira** – Data Analyst | MSc Data Analytics in Football (Sports Data Campus / UCAM) | UEFA B

📧 rafa_ferreira_8@hotmail.com · [LinkedIn](https://www.linkedin.com/in/rafael-aragao-ferreira/)
