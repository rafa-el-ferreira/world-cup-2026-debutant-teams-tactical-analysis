"""
Signal over Noise — comparação de equipas (Cabo Verde x Arábia Saudita)

Gráfico de barras proporcionais: cada linha mostra a PROPORÇÃO entre os dois
valores (não os valores absolutos), com os números reais escritos nas pontas
de cada barra.

Edite apenas o bloco DATA abaixo com os valores reais do jogo.
"""

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import matplotlib.font_manager as fm

# ======================================================================
# DATA — edite com os valores reais do jogo
# ======================================================================
TEAM_A = "Cape Verde"
TEAM_B = "Saudi Arabia"
SCORE_A, SCORE_B = 0, 0
MATCH_DATE = "FIFA World Cup 2026"

# valores extraídos de team_match_stats.json / player_match_stats.json
# (rótulo, valor_equipa_A, valor_equipa_B, formato_de_exibição)
METRICS = [
    ("Goals",             0,       0,       "{:.0f}"),
    ("xG",                 1.55,    0.38,    "{:.2f}"),   # team_match_np_xg
    ("Shots",              16,      7,       "{:.0f}"),   # team_match_np_shots
    ("Ball Possession",    51,      49,      "{:.0f}%"),  # team_match_possession
    ("OBV",                 2.87,    3.41,   "{:+.2f}"),  # team_match_obv
    ("PPDA",                 14.1,    8.2,   "{:.1f}"),   # team_match_ppda
    ("xA",                    1.48,    0.37, "{:.2f}"),   # sum(player_match_xa)
]

# ======================================================================
# ESTILO — paleta validada (dataviz skill), modo claro
# ======================================================================
COLOR_A = "#2a78d6"   # categórico slot 1 — azul
COLOR_B = "#eb6834"   # categórico slot 2 — laranja
SURFACE = "#fcfcfb"
PAGE_PLANE = "#f9f9f7"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
BASELINE = "#c3c2b7"

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans", "sans-serif"]

# ======================================================================
# CÁLCULO DE PROPORÇÕES (lida com valores negativos, ex. OBV)
# ======================================================================
def proportion(value_a, value_b):
    lo = min(value_a, value_b, 0)
    if lo < 0:
        offset = -lo + 0.05 * (abs(value_a) + abs(value_b) + 1e-9)
    else:
        offset = 0
    a_shift = value_a + offset
    b_shift = value_b + offset
    total = a_shift + b_shift
    if total <= 0:
        return 0.5
    return a_shift / total


# ======================================================================
# FIGURA
# ======================================================================
fig, ax = plt.subplots(figsize=(9, 11.5), facecolor=PAGE_PLANE)
ax.set_facecolor(SURFACE)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")

# cartão de fundo (em coordenadas de dados, para não sobrepor os artistas do eixo)
ax.add_patch(
    plt.Rectangle(
        (1, 1), 98, 98,
        facecolor=SURFACE, edgecolor=BASELINE, linewidth=1.0, zorder=0,
    )
)

# ----------------------------------------------------------------
# Título + subtítulo (resultado do jogo)
# ----------------------------------------------------------------
ax.text(50, 91.5, f"{TEAM_A} {SCORE_A} — {SCORE_B} {TEAM_B}",
        ha="center", va="top", fontsize=24, fontweight="bold", color=INK_PRIMARY)
ax.text(50, 86.7, MATCH_DATE, ha="center", va="top",
        fontsize=11, color=INK_SECONDARY)

# ----------------------------------------------------------------
# Cabeçalho: as duas equipas lado a lado
# ----------------------------------------------------------------
header_y = 81.5
ax.plot([8, 8], [header_y - 2.2, header_y + 2.2], color=GRIDLINE, linewidth=1, zorder=1)
ax.scatter([12], [header_y], s=220, color=COLOR_A, zorder=3, edgecolor=SURFACE, linewidth=1.5)
ax.text(16, header_y, TEAM_A, ha="left", va="center",
        fontsize=15, fontweight="bold", color=INK_PRIMARY)

ax.text(50, header_y, "VS", ha="center", va="center",
        fontsize=12, fontweight="bold", color=INK_MUTED)

ax.scatter([88], [header_y], s=220, color=COLOR_B, zorder=3, edgecolor=SURFACE, linewidth=1.5)
ax.text(84, header_y, TEAM_B, ha="right", va="center",
        fontsize=15, fontweight="bold", color=INK_PRIMARY)

ax.plot([6, 94], [header_y - 3.6, header_y - 3.6], color=GRIDLINE, linewidth=1, zorder=1)

# ----------------------------------------------------------------
# Secção: Overall Statistics
# ----------------------------------------------------------------
section_y = 74.5
ax.text(50, section_y, "OVERALL STATISTICS", ha="center", va="center",
        fontsize=12, fontweight="bold", color=INK_SECONDARY)

# ----------------------------------------------------------------
# Barras proporcionais
# ----------------------------------------------------------------
n = len(METRICS)
top = 68
bottom = 23
row_h = (top - bottom) / n
bar_x0, bar_x1 = 22, 78   # extensão útil da barra (deixa espaço p/ rótulos nas pontas)
bar_width_pts = 15
gap = 0.8                 # gap de 2px "surface" entre os dois segmentos

for i, (label, val_a, val_b, fmt) in enumerate(METRICS):
    row_y = top - row_h * i - row_h / 2 + 1.0
    bar_y = row_y - 2.2

    p = proportion(val_a, val_b)
    split_x = bar_x0 + (bar_x1 - bar_x0) * p
    a_start, a_end = bar_x0, max(bar_x0, split_x - gap / 2)
    b_start, b_end = min(bar_x1, split_x + gap / 2), bar_x1

    # rótulo da métrica, centrado
    ax.text(50, row_y, label.upper(), ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=INK_SECONDARY)

    # trilho neutro (referência 100%)
    ax.add_line(Line2D([bar_x0, bar_x1], [bar_y, bar_y],
                        color=GRIDLINE, linewidth=bar_width_pts,
                        solid_capstyle="round", zorder=1))

    # segmento equipa A
    if a_end > a_start:
        ax.add_line(Line2D([a_start, a_end], [bar_y, bar_y],
                            color=COLOR_A, linewidth=bar_width_pts,
                            solid_capstyle="round", zorder=2))
    # segmento equipa B
    if b_end > b_start:
        ax.add_line(Line2D([b_start, b_end], [bar_y, bar_y],
                            color=COLOR_B, linewidth=bar_width_pts,
                            solid_capstyle="round", zorder=2))

    # valores reais nas pontas
    ax.text(bar_x0 - 3, bar_y, fmt.format(val_a), ha="right", va="center",
            fontsize=12, fontweight="bold", color=COLOR_A)
    ax.text(bar_x1 + 3, bar_y, fmt.format(val_b), ha="left", va="center",
            fontsize=12, fontweight="bold", color=COLOR_B)

# ----------------------------------------------------------------
# Legenda no fundo — siglas
# ----------------------------------------------------------------
legend_top = bottom - 4
ax.plot([6, 94], [legend_top, legend_top], color=GRIDLINE, linewidth=1, zorder=1)

ax.text(50, legend_top - 2.3, "GLOSSARY", ha="center", va="center",
        fontsize=8, fontweight="bold", color=INK_MUTED)

glossary_terms = [
    ("xG", "Expected Goals — quality of finishing"),
    ("xA", "Expected Assists — quality of assists"),
    ("OBV", "On-Ball Value — value generated per on-ball action"),
    ("PPDA", "Passes per Defensive Action — pressing intensity"),
]

col_left_x, col_right_x = 6, 51
row_start_y = legend_top - 4.6
row_step = 2.3

for idx, (term, desc) in enumerate(glossary_terms):
    col = idx % 2
    row = idx // 2
    x = col_left_x if col == 0 else col_right_x
    y = row_start_y - row * row_step
    ax.text(x, y, f"{term} — ", ha="left", va="center",
            fontsize=7.6, fontweight="bold", color=INK_SECONDARY)
    term_width = len(term) * 0.85 + 3.2
    ax.text(x + term_width, y, desc, ha="left", va="center",
            fontsize=7.6, color=INK_MUTED)

# ----------------------------------------------------------------
plt.savefig("signal_over_noise_cv_ksa.png", dpi=200,
            facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.show()
