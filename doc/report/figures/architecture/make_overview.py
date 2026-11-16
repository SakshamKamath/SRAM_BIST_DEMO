"""dft_overview.svg: croc_chip_postdft.svg with the original design greyed out and each DFT
addition in the colour of its technique (as in the Background chapter). Run: python3 make_overview.py

Line numbers refer to doc/croc_chip_postdft.svg (one SVG element per line).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "croc_chip_postdft.svg")
OUT = os.path.join(HERE, "dft_overview.svg")

TEAL, TEAL_L = "#16968A", "#D9F1EE"      # boundary scan
AMBER = "#C97A12"                        # block isolation
PURPLE = "#7D4CB3"                       # MBIST
GREEN = "#3F8F2A"                        # software observability
INK = "#1F2D3A"                          # JTAG chain between the TAPs


def rng(*pairs):
    s = set()
    for a, b in pairs:
        s.update(range(a, b + 1))
    return s


GROUPS = [  # (lines, colour that replaces the original DFT teal)
    (rng((181, 183), (198, 279)), TEAL),                      # boundary-scan TAP, chain, 40 cells
    (rng((184, 186), (192, 197)), AMBER),                     # interconnect TAP, cuts, control
    (rng((108, 110), (130, 131), (134, 135), (165, 166), (169, 170), (308, 311)), PURPLE),  # MBIST
    (rng((159, 160), (178, 180)), GREEN),                     # VAD observability registers
    (rng((187, 191), (328, 331)), INK),                       # JTAG chain, TDI/TDO labels
    (rng((289, 290)), None),                                  # JTAG pins to the boundary-scan TAP (unchanged)
]
DROP = rng((125, 126), (153, 157), (312, 327))                # iDMA (disabled), old legend

lines = open(SRC).read().splitlines()
assert lines[6] == "</defs>" and lines[-1] == "</svg>", "unexpected layout of croc_chip_postdft.svg"
assert "Bndscan" in lines[182 - 1] and "isolation cuts" in lines[195 - 1], "line numbers out of date"

colour = {}
for ls, c in GROUPS:
    for n in ls:
        colour[n] = c

grey, dft = [], []
for n, l in enumerate(lines[7:-1], start=8):
    if n in DROP:
        continue
    if n in colour:
        c = colour[n]
        if c is not None:
            l = l.replace("#b2dfdb", TEAL_L).replace("#00897b", c)
        dft.append(l)
    else:
        grey.append(l)

FONT = 'font-family="DejaVu Sans Condensed, DejaVu Sans, Arial, sans-serif" font-size="26" fill="#000"'
legend, x = [], 40
for c, lab in [("#d0d0d0", "existing Croc"), (TEAL, "boundary scan"), (AMBER, "block isolation"),
               (PURPLE, "memory BIST"), (GREEN, "observability"), (INK, "JTAG chain")]:
    legend.append(f'<rect x="{x}" y="1440" width="38" height="30" fill="{c}"/>')
    legend.append(f'<text x="{x + 50}" y="1464" {FONT}>{lab}</text>')
    x += 330 if lab != "existing Croc" else 300

filt = ('<filter id="grey"><feColorMatrix type="saturate" values="0"/>'
        '<feComponentTransfer><feFuncR type="linear" slope="0.45" intercept="0.55"/>'
        '<feFuncG type="linear" slope="0.45" intercept="0.55"/>'
        '<feFuncB type="linear" slope="0.45" intercept="0.55"/></feComponentTransfer></filter>')
head = lines[:6] + [filt, "</defs>"]
head[1] = head[1].replace('height="1530"', 'height="1500"').replace("0 0 2000 1530", "0 0 2000 1500")
svg = head + ['<g filter="url(#grey)">'] + grey + ["</g>"] + dft + legend + ["</svg>"]
open(OUT, "w").write("\n".join(svg) + "\n")
print("written", OUT)
