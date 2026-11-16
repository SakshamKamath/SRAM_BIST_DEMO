"""Area plots: Original Croc (NORMAL) vs our design (DFT).

  area_composition.png  stacked bar per design; each memory's BIST is counted in that memory
  area_overhead.png     what each test feature adds to the block it is part of
usage: python area_plot.py <out_dir>
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from area_data import NAND2_UM2, VAD_MACRO_UM2, normal_tot, normal_parts, dft_tot, dft_parts

OUT = sys.argv[1] if len(sys.argv) > 1 else "."

SURFACE, INK, INK2, GRID, NEUTRAL = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df", "#8a8984"
# Validated categorical order (light mode), one slot per block, never cycled
BLOCKS = ["SRAM bank 0", "SRAM bank 1", "CVE2 core", "Peripherals & others",
          "User domain (VAD)", "OBI cuts (+ JTAG isolation & access)", "Boundary scan"]
COLORS = dict(zip(BLOCKS, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6"]))
WHITE_TEXT = {"#2a78d6", "#008300", "#6250d6"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 13,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})


def kge(um2):
    return um2 / NAND2_UM2 / 1e3


def part(parts, cat, key):
    return sum(a for m, a in parts[cat] if key in m)


bist = {k: part(dft_parts, "March MBIST", key) for k, key in
        (("bank0", "gen_sram_bank[0]"), ("bank1", "gen_sram_bank[1]"),
         ("vad0", "u_bank_0"), ("vad1", "u_bank_1"))}


def blocks(tot, with_bist):
    """Block totals; the BIST controllers are counted in the memory they test."""
    return {
        "SRAM bank 0": tot["SRAM Bank 1"] + (bist["bank0"] if with_bist else 0),
        "SRAM bank 1": tot["SRAM Bank 2"] + (bist["bank1"] if with_bist else 0),
        "CVE2 core": tot["CVE2 Core"],
        "Peripherals & others": tot["Peripherals & Others"],
        "User domain (VAD)": tot["User domain (VAD)"] + (bist["vad0"] + bist["vad1"] if with_bist else 0),
        "OBI cuts (+ JTAG isolation & access)": tot["OBI cuts / JTAG isolation"],
        "Boundary scan": tot["Boundary scan"],
    }


orig = blocks(normal_tot, False)
ours = blocks(dft_tot, True)
ORIG_TOTAL, OURS_TOTAL = sum(orig.values()), sum(ours.values())
assert abs(OURS_TOTAL - sum(dft_tot.values())) < 1


def style_axis(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---------------------------------------------------------------- Figure 1
def composition():
    rows = [("Original Croc", orig), ("Our design", ours)]
    fig, ax = plt.subplots(figsize=(15, 5.4))
    bar_h = 0.52
    for y, (_, b) in zip((1, 0), rows):
        left = 0.0
        for name in BLOCKS:
            w = b[name]
            if w <= 0:
                continue
            col = COLORS[name]
            ax.barh(y, w, left=left, height=bar_h, color=col, edgecolor=SURFACE, linewidth=2)
            if w >= 55e3:
                ax.text(left + w / 2, y, f"{kge(w):.1f}\nkGE", ha="center", va="center", fontsize=13,
                        fontweight="bold", linespacing=1.3, color="white" if col in WHITE_TEXT else INK)
            else:
                ax.annotate(f"{name}: {kge(w):.1f} kGE", xy=(left + w / 2, y - bar_h / 2),
                            xytext=(left + w / 2, y - bar_h / 2 - 0.15), ha="center", va="top",
                            fontsize=11, fontweight="bold", color=INK,
                            arrowprops=dict(arrowstyle="-", color=INK2, lw=1))
            left += w
        ax.text(left + 8e3, y, f"{kge(left):.1f} kGE", ha="left", va="center", fontsize=14,
                color=INK, fontweight="bold")
    ax.set_yticks([1, 0], [r[0] for r in rows], fontsize=15, fontweight="bold")
    ax.set_xlim(0, 1.05e6)
    ax.set_ylim(-0.62, 1.45)
    ticks = [i * 0.2e6 for i in range(6)]
    ax.set_xticks(ticks, [f"{t / 1e6:.1f}" for t in ticks])
    ax.set_xlabel("Area (×10⁶ µm²)", color=INK2)
    style_axis(ax)
    d = OURS_TOTAL - ORIG_TOTAL
    ax.set_title(f"Area composition:  +{kge(d):.1f} kGE  (+{d / ORIG_TOTAL * 100:.1f} %)",
                 fontsize=19, fontweight="bold", color=INK, pad=14)
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[n]) for n in BLOCKS]
    ax.legend(handles, BLOCKS, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=True,
              edgecolor=GRID, fontsize=12.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/area_composition.png", dpi=200)
    fig.savefig(f"{OUT}/area_composition.svg")


# ---------------------------------------------------------------- Figure 2
PAD_RING_UM2 = 921600.0          # 64 IO pads, own area of croc_chip in the full area report


def overhead():
    """What each test feature adds to the block it is part of (the block as it was = 100 %)."""
    xbar_orig = part(normal_parts, "Peripherals & Others", "obi_xbar$")
    interconnect_orig = normal_tot["OBI cuts / JTAG isolation"] + xbar_orig
    bank = [bist[k] + dft_tot[c] - normal_tot[c] for k, c in (("bank0", "SRAM Bank 1"), ("bank1", "SRAM Bank 2"))]
    bank_pct = [100 * a / normal_tot[c] for a, c in zip(bank, ("SRAM Bank 1", "SRAM Bank 2"))]
    vad_pct = [100 * bist[k] / VAD_MACRO_UM2 for k in ("vad0", "vad1")]
    vad_regs = dft_tot["User domain (VAD)"] - normal_tot["User domain (VAD)"]
    xbar = dft_tot["OBI cuts / JTAG isolation"] - normal_tot["OBI cuts / JTAG isolation"]

    def pct_txt(ps):
        lo, hi = min(ps), max(ps)
        return f"+{lo:.1f} %" if round(lo, 1) == round(hi, 1) else f"+{lo:.1f} to {hi:.1f} %"

    # (feature, what it gives you, added % of its block, value label, block name, color)
    rows = [
        ("Boundary scan", "Test every pin and board connection over JTAG",
         100 * dft_tot["Boundary scan"] / PAD_RING_UM2,
         f"+{100 * dft_tot['Boundary scan'] / PAD_RING_UM2:.1f} %   ({kge(dft_tot['Boundary scan']):.1f} kGE)",
         "IO pad ring", COLORS["Boundary scan"]),
        ("March MBIST: main SRAM", "Full-speed self-test of each bank from one register write",
         max(bank_pct), f"{pct_txt(bank_pct)}   ({kge(bank[0]):.1f} kGE)", "Each SRAM bank", COLORS["SRAM bank 0"]),
        ("March MBIST: VAD frame SRAM", "The same self-test for the audio frame memories",
         max(vad_pct), f"{pct_txt(vad_pct)}   ({kge(bist['vad0']):.1f} kGE)", "Each VAD frame SRAM",
         COLORS["User domain (VAD)"]),
        ("VAD debug + observability registers", "See and drive the VAD internals: +11 points fault coverage",
         100 * vad_regs / normal_tot["User domain (VAD)"],
         f"+{100 * vad_regs / normal_tot['User domain (VAD)']:.1f} %   ({kge(vad_regs):.1f} kGE)",
         "VAD subsystem", COLORS["User domain (VAD)"]),
        ("Crossbar isolation", "Test the interconnect alone; reach any memory over JTAG",
         100 * xbar / interconnect_orig, f"+{100 * xbar / interconnect_orig:.1f} %   ({kge(xbar):.1f} kGE)",
         "Crossbar + cuts", COLORS["OBI cuts (+ JTAG isolation & access)"]),
    ]

    fig, ax = plt.subplots(figsize=(14, 5.6))
    ys = [-1.25 * k for k in range(len(rows))]
    h = 0.5
    for y, (name, gain, pct, val, block, col) in zip(ys, rows):
        ax.barh(y, 100, height=h, color=GRID, edgecolor=SURFACE, linewidth=2)
        ax.barh(y, pct, left=100, height=h, color=col, edgecolor=SURFACE, linewidth=2)
        ax.text(3, y, block, va="center", ha="left", fontsize=11.5, color=INK2)
        ax.text(100 + pct + 1.5, y, val, va="center", ha="left", fontsize=13, fontweight="bold", color=INK)
        ax.text(-3, y, name, va="center", ha="right", fontsize=13.5, fontweight="bold", color=INK)
    ax.set_xlim(0, 168)
    ax.set_ylim(ys[-1] - 0.8, 0.8)
    ax.axis("off")
    ax.set_title("What each test feature costs, relative to the block it is part of", fontsize=18,
                 fontweight="bold", color=INK, loc="left", x=-0.42, pad=14)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=GRID, label="Block as it was (100 %)"),
                       Patch(facecolor=NEUTRAL, label="Added by the feature")],
              loc="lower right", bbox_to_anchor=(1.0, -0.06), ncol=2, frameon=False, fontsize=11.5)
    fig.subplots_adjust(left=0.30, right=0.98, top=0.88, bottom=0.08)
    fig.savefig(f"{OUT}/area_overhead.png", dpi=200)
    fig.savefig(f"{OUT}/area_overhead.svg")


composition()
overhead()
print("written to", OUT)
