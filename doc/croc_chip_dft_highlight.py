"""croc_chip_postdft.svg with only the DFT additions in colour; everything from the original design is
greyed out and faded behind them. Meant as the step between croc_chip_predft and croc_chip_postdft.

usage: python croc_chip_dft_highlight.py [--teal-jtag]   (writes croc_chip_dft_highlight[_teal].svg/.png next to
       this script; --teal-jtag draws the new jtag branch to the boundary-scan TAP in the DFT teal)
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "croc_chip_postdft.svg")
TEAL_JTAG = "--teal-jtag" in sys.argv[1:]
OUT = os.path.join(HERE, "croc_chip_dft_highlight" + ("_teal" if TEAL_JTAG else ""))

# 1-based line numbers in croc_chip_postdft.svg of the elements the DFT work added
DFT = set()
for a, b in [(108, 110),            # MBIST regs in SoC Regs
             (130, 131), (134, 135),  # MBIST on the SoC SRAM banks
             (159, 160),            # VAD Debug / Obs. regs
             (165, 166), (169, 170),  # MBIST on the VAD SRAM banks
             (178, 180),            # VAD register links to the debug/obs. regs
             (181, 199),            # both TAPs, JTAG chain, isolation cuts, scan chain
             (200, 279),            # boundary-scan cells
             (289, 290),            # jtag pins to the boundary-scan TAP
             (308, 311),            # MBIST control from SoC Regs
             (320, 10 ** 6)]:       # DFT legend row, chain TDI/TDO labels
    DFT.update(range(a, b + 1))

lines = open(SRC).read().splitlines()
head = lines[:7]                                     # xml header, <svg>, <defs>
assert lines[6] == "</defs>" and lines[-1] == "</svg>", "unexpected layout of croc_chip_postdft.svg"
body = [(i + 1, l) for i, l in enumerate(lines[7:-1], start=7)]
grey = [l for n, l in body if n not in DFT]
dft = [l.replace("#93005f", "#00897b") if TEAL_JTAG and n in (289, 290) else l for n, l in body if n in DFT]
assert any("Bndscan" in l for l in dft) and any("Obs. regs" in l for l in dft), "line numbers out of date"

filt = ('<filter id="grey"><feColorMatrix type="saturate" values="0"/>'
        '<feComponentTransfer><feFuncR type="linear" slope="0.45" intercept="0.55"/>'
        '<feFuncG type="linear" slope="0.45" intercept="0.55"/>'
        '<feFuncB type="linear" slope="0.45" intercept="0.55"/></feComponentTransfer></filter>')
head[-1] = filt + "\n</defs>"
svg = "\n".join(head + ['<g filter="url(#grey)">'] + grey + ["</g>"] + dft + ["</svg>"]) + "\n"
open(OUT + ".svg", "w").write(svg)
w = int(re.search(r'width="(\d+)"', lines[1]).group(1))
subprocess.run(["inkscape", OUT + ".svg", "--export-type=png", f"--export-filename={OUT}.png",
                f"--export-width={2 * w}"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("written", OUT + ".svg/.png")
