"""
viz.py
------
Shared Sampdoria-branded plotting utilities.

Import at the top of the notebook:
    from viz import apply_theme, styled_ax, dark_legend, samp_pitch,
                    xg_cmap, savefig, NAVY, SKY, RED, WHITE, GOLD, MID, RESULT_COLORS
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
from mplsoccer import Pitch, VerticalPitch

# ── Sampdoria Blucerchiato palette ─────────────────────────────────────────
NAVY  = "#002B5C"
SKY   = "#00AEEF"
RED   = "#E30613"
WHITE = "#FFFFFF"
GOLD  = "#F5A623"
MID   = "#0A1E3A"

RESULT_COLORS = {"W": "#27AE60", "D": GOLD, "L": RED}


def apply_theme():
    """Apply Sampdoria dark theme globally to all matplotlib figures."""
    plt.rcParams.update({
        "figure.facecolor":  NAVY,
        "axes.facecolor":    NAVY,
        "text.color":        WHITE,
        "axes.labelcolor":   WHITE,
        "xtick.color":       WHITE,
        "ytick.color":       WHITE,
        "axes.spines.top":   False,
        "axes.spines.right": False,
        "axes.edgecolor":    "#3A5070",
        "grid.color":        "#1A3454",
        "grid.alpha":        0.35,
        "font.family":       "DejaVu Sans",
        "figure.dpi":        130,
    })


def styled_ax(ax):
    """Apply consistent dark styling to an Axes object. Returns same ax."""
    ax.set_facecolor(NAVY)
    ax.spines["bottom"].set_color("#3A5070")
    ax.spines["left"].set_color("#3A5070")
    ax.tick_params(colors=WHITE, labelsize=9)
    ax.yaxis.grid(True, color="#1A3454", alpha=0.35, lw=0.6)
    return ax


def dark_legend(ax, **kwargs):
    """Styled legend matching the dark navy theme."""
    return ax.legend(facecolor=MID, edgecolor="none",
                     labelcolor=WHITE, fontsize=8, **kwargs)


def samp_pitch(half=False, vertical=False):
    """Return a configured mplsoccer pitch and (fig, ax)."""
    kw = dict(pitch_type="statsbomb", pitch_color=MID,
              line_color="#2A4060", linewidth=1.2)
    p = VerticalPitch(half=half, **kw) if vertical else Pitch(half=half, **kw)
    fig, ax = p.draw(figsize=(8, 9) if vertical else (13, 8))
    fig.set_facecolor(NAVY)
    return p, fig, ax


def xg_cmap():
    """xG colour ramp: deep-blue → sky → gold → red."""
    return LinearSegmentedColormap.from_list(
        "samp_xg", ["#1A3454", SKY, GOLD, RED]
    )


def savefig(fig, path, tight=True):
    """Save figure with consistent DPI and Sampdoria background."""
    kw = {"dpi": 150, "facecolor": NAVY}
    if tight:
        kw["bbox_inches"] = "tight"
    fig.savefig(path, **kw)
    print(f"  Saved → {path}")
