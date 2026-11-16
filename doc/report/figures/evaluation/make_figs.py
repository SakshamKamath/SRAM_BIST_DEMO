"""Evaluation-chapter figures (SVG), drawn with the helpers of ../background/make_figs.py.

Data sources (nothing is typed in by hand):
  area      doc/area_data.py (Yosys area reports of NORMAL and croc_dft_sub)
  timing    sta/normal.res, sta/dft.res (OpenROAD STA, script sta/sta.tcl)
  coverage  tetramax/reports/{vad_normal_scan1,vad_demo_scan1_final}/2_hier.rpt
Run: python3 make_figs.py
"""
import gzip
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
exec(open(os.path.join(HERE, "..", "background", "make_figs.py")).read().split("\nL = [")[0])
sys.path.insert(0, os.path.join(ROOT, "doc"))
from area_data import NAND2_UM2, normal_tot, dft_tot   # noqa: E402

F = {}
EXT = "#5B6875"
AXIS = "#C9D1D8"


def kge(um2):
    return um2 / NAND2_UM2 / 1e3


def axis(x0, y0, y1, scale, ticks, unit, fmt="{:g}"):
    """Vertical grid lines at ticks, labels below y1."""
    o = ""
    for t in ticks:
        x = x0 + t * scale
        o += f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y1}" stroke="{AXIS}" stroke-width="1"/>'
        o += text(x, y1 + 20, fmt.format(t), fs=13, color=EXT)
    o += text(x0 + ticks[-1] * scale / 2, y1 + 44, unit, fs=14, color=EXT)
    return o


def bar(x0, y, w, h, c):
    return f'<rect x="{x0}" y="{y}" width="{max(w, 1.5)}" height="{h}" rx="3" fill="{c}"/>'


def key(x, y, c, lab, color=INK):
    return f'<rect x="{x}" y="{y-12}" width="22" height="14" rx="3" fill="{c}"/>' + \
        text(x + 30, y, lab, fs=14, anchor="start", color=color)


# ================================================================ area
delta = {k: dft_tot[k] - normal_tot[k] for k in dft_tot}
total_add = sum(delta.values())
PARTS = [("Block isolation", AMBER, delta["OBI cuts / JTAG isolation"]),
         ("Memory BIST controllers", PURPLE, delta["March MBIST"]),
         ("VAD debug registers", GREEN, delta["User domain (VAD)"]),
         ("Boundary scan", TEAL, delta["Boundary scan"])]
PARTS.append(("Other (wrappers, MBIST registers, synthesis)", GREY, total_add - sum(p[2] for p in PARTS)))
base = sum(normal_tot.values())

b = text(470, 30, f"Original Croc {kge(base):.1f} kGE  →  with DFT {kge(base + total_add):.1f} kGE"
         f"  (+{kge(total_add):.1f} kGE, +{100 * total_add / base:.1f} %)", fs=16, bold=True)
X0, SC = 330, 70                                      # px per kGE
b += axis(X0, 55, 330, SC, [0, 2, 4, 6, 8], "Added area (kGE)")
for i, (lab, c, a) in enumerate(PARTS):
    y = 70 + 52 * i
    b += text(X0 - 14, y + 22, lab, fs=14.5, anchor="end")
    b += bar(X0, y, kge(a) * SC, 30, c)
    b += text(X0 + kge(a) * SC + 10, y + 21, f"{kge(a):.1f} kGE  ({100 * a / base:.1f} %)", fs=14, anchor="start")
F["eval_area"] = svg(940, 390, b)

# ================================================================ timing
def res(name):
    out = {}
    for ln in open(os.path.join(HERE, "sta", name)):
        p = ln.split()
        out[p[1]] = float(p[2])
    return out


N, D = res("normal.res"), res("dft.res")
# Only path groups whose worst path passes through added DFT logic (core and TDO do not).
# (label, key, path measured, start in the original, start with DFT); a start is shown next to the bar
# only where the two designs differ
ROWS = [("VAD datapath", "vad", "slowest path inside the VAD", "", ""),
        ("Crossbar", "xbar", "slowest path into a crossbar cut", "", ""),
        ("GPIO input", "gpio_in", "from the GPIO pins into the core", "", ""),
        ("GPIO output", "gpio_out", "from the core out to the GPIO pins", "", ""),
        ("UART TX", "uart_tx", "from the UART out to its TX pin", "", ""),
        ("UART RX", "uart_rx", "from the RX pin into the UART", "", "")]
b = ""
X0, SC, RH = 290, 75, 54                              # px per ns, row height
b += axis(X0, 15, 15 + RH * len(ROWS), SC, [0, 1, 2, 3, 4, 5, 6, 7], "Worst setup slack (ns), typical corner")
for i, (lab, k, sub, n_from, d_from) in enumerate(ROWS):
    y = 22 + RH * i
    b += text(X0 - 14, y + 15, lab, fs=14.5, anchor="end", bold=True)
    b += text(X0 - 14, y + 33, sub, fs=13, anchor="end", color=EXT)
    for j, (d, c, note) in enumerate(((N, GREY, n_from), (D, INK, d_from))):
        yy = y + 18 * j
        b += bar(X0, yy, d[k] * SC, 16, c)
        lab_ = f"{d[k]:.2f}" + (f"   {note}" if note else "")
        b += text(X0 + d[k] * SC + 8, yy + 13, lab_, fs=12.5, anchor="start", color=c if c == INK else EXT)
yl = 15 + RH * len(ROWS) + 75
b += key(X0, yl, GREY, "original Croc", EXT) + key(X0 + 170, yl, INK, "with DFT")
F["eval_timing"] = svg(960, yl + 15, b)

# ================================================================ DSP core with full scan: original vs final design
# Per-block counts from the TetraMAX hierarchy reports (synopsys/scripts/vad_atpg/vad_atpg_data.py).
sys.path.insert(0, os.path.join(ROOT, "synopsys", "scripts", "vad_atpg"))
from vad_atpg_data import parse, regions   # noqa: E402

TM = os.path.join(ROOT, "tetramax", "reports")
ORIG = regions(parse(os.path.join(TM, "vad_normal_scan1", "2_hier.rpt")))
FINAL = regions(parse(os.path.join(TM, "vad_demo_scan1_final", "2_hier.rpt")))
DSP = "DSP core (energy, ZCR, decision)"
o, f = ORIG[DSP], FINAL[DSP]
SEG = [("ATPG untestable", "au", RED), ("partially detected", "pt", "#F2A7A7")]   # faults ATPG cannot test
ROWS2 = [("Original", o), ("With DFT", f)]

b = ""
X0, SC = 170, 0.2                                     # px per fault
b += axis(X0, 15, 15 + 70 * len(ROWS2), SC, [0, 500, 1000, 1500, 2000, 2500, 3000, 3500], "Untestable DSP-core faults with full scan")
for i, (lab, r) in enumerate(ROWS2):
    y, x = 30 + 70 * i, X0
    b += text(X0 - 14, y + 25, lab, fs=15, anchor="end", bold=True)
    for _, k, c in SEG:
        if r[k]:
            b += f'<rect x="{x}" y="{y}" width="{max(r[k] * SC, 2)}" height="36" fill="{c}"/>'
            x += max(r[k] * SC, 2)
    n = r["au"] + r["pt"]
    b += text(x + 10, y + 24, f"{n:,} faults", fs=15, anchor="start", bold=True)
yl = 15 + 70 * len(ROWS2) + 80
kx = 30
for lab, k, c in SEG:
    b += key(kx, yl, c, lab)
    kx += 30 + 7.3 * len(lab) + 40
F["eval_dsp"] = svg(960, yl + 15, b)
DSP_NUMS = (o, f)

for k, v in F.items():
    open(os.path.join(HERE, f"{k}.svg"), "w").write(v)
print(f"area: +{kge(total_add):.2f} kGE (+{100 * total_add / base:.2f} %)")
print("DSP original", o, "\nDSP final", f)
print("whole VAD FC", round(100 * (ORIG["Whole VAD"]["dt"] + ORIG["Whole VAD"]["pt"] / 2) / ORIG["Whole VAD"]["all"], 2),
      "->", round(100 * (FINAL["Whole VAD"]["dt"] + FINAL["Whole VAD"]["pt"] / 2) / FINAL["Whole VAD"]["all"], 2))
