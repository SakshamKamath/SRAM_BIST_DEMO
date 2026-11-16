"""Architecture-chapter figures (SVG). Run: python3 make_figs.py

Reuses the drawing helpers and colours of ../background/make_figs.py. In every figure the existing
Croc design is grey and the additions of this thesis are in the colour of their technique:
boundary scan = teal, block isolation = amber, memory BIST = purple, observability = green.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "..", "background", "make_figs.py")).read()
exec(_src.split("\nL = [")[0])

F = {}
EXT = "#5B6875"                     # text of existing blocks (darker than GREY, for contrast)
BUS = "#DDE3E8"


def old(x, y, w, h, label="", fs=16, **kw):          # existing Croc block
    return box(x, y, w, h, label, fill=LIGHT, stroke=GREY, color=EXT, fs=fs, **kw)


def new(x, y, w, h, label, c, cl, fs=16, bold=True, **kw):   # block added in this thesis
    return box(x, y, w, h, label, fill=cl, stroke=c, color=c, fs=fs, bold=bold, sw=2, **kw)


def wire(pts, **kw):                                  # existing connection
    return line(pts, color=GREY, sw=2, **kw)


def scan(pts, c, arrow=True):                         # scan path, clocked by TCK
    return line(pts, color=c, sw=2.2, dash=True, arrow=arrow)


def legend(y, items, x=30):
    """items: (kind, colour, light colour, label) with kind 'old', 'new' or 'scan'."""
    o = ""
    for kind, c, cl, lab in items:
        if kind == "old":
            o += box(x, y - 13, 28, 18, "", fill=LIGHT, stroke=GREY, rx=3)
        elif kind == "new":
            o += box(x, y - 13, 28, 18, "", fill=cl, stroke=c, rx=3, sw=2)
        elif kind == "path":
            o += line([(x, y - 4), (x + 28, y - 4)], color=c, sw=3, arrow=False)
        else:
            o += line([(x, y - 4), (x + 28, y - 4)], color=c, sw=2.2, dash=True, arrow=False)
        o += text(x + 36, y + 1, lab, fs=14, anchor="start", color=EXT if kind == "old" else c)
        x += 85 + 7.4 * len(lab)
    return o


def panel(x, y, w, h, title):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#F7F9FA" stroke="#E3E8EC"/>'
            + text(x + 18, y + 30, title, fs=17, anchor="start", bold=True))


# ================================================================ test access: two paths
b = panel(20, 15, 900, 265, "Path 1:  JTAG data registers  (clocked by TCK)")
TAPS = [(100, TEAL, "Boundary-scan TAP", "IR 4 bit", "Boundary-scan reg.", "40 cells at the pins"),
        (370, AMBER, "Interconnect TAP", "IR 2 bit", "Isolation reg. + cuts", "at the crossbar ports"),
        (640, GREY, "Debug TAP", "existing, IR 5 bit", "DMI register", "to the debug module")]
for x, c, name, ir, reg, what in TAPS:
    b += box(x, 70, 210, 64, "", fill=c, stroke=c, rx=8)
    b += text(x + 105, 98, name, fs=17, color="#FFFFFF", bold=True)
    b += text(x + 105, 120, ir, fs=14, color="#FFFFFF")
    cl = {TEAL: TEAL_L, AMBER: AMBER_L, GREY: LIGHT}[c]
    b += box(x, 180, 210, 64, "", fill=cl, stroke=c, sw=2, rx=6)
    b += text(x + 105, 207, reg, fs=15.5, color=c if c != GREY else EXT, bold=True)
    b += text(x + 105, 229, what, fs=14, color=INK)
    b += line([(x + 105, 134), (x + 105, 180)], color=c, sw=2)
b += pad(40, 92) + text(50, 84, "TDI", fs=15, bold=True)
b += pad(880, 92) + text(890, 84, "TDO", fs=15, bold=True)
for x0, x1 in [(60, 100), (310, 370), (580, 640), (850, 880)]:
    b += line([(x0, 102), (x1, 102)], color=INK, sw=2.2)

b += '<g transform="translate(0 -35)">'
b += panel(20, 335, 900, 265, "Path 2:  memory-mapped registers  (clocked by the system clock)")
b += old(100, 390, 210, 50, "CVE2 core")
b += old(640, 390, 210, 50, "Debug module")
b += box(100, 470, 750, 28, "OBI system bus", fill=BUS, stroke=GREY, color=EXT, fs=15, rx=4)
b += wire([(205, 440), (205, 470)], start=True)
b += wire([(745, 440), (745, 470)], start=True)
b += text(755, 460, "system bus access", fs=13.5, anchor="start", color=EXT, italic=True)
b += wire([(335, 498), (335, 530)], start=True) + wire([(605, 498), (605, 530)], start=True)
b += new(230, 530, 210, 54, "", PURPLE, PURPLE_L)
b += text(335, 553, "MBIST registers", fs=15.5, color=PURPLE, bold=True) + text(335, 573, "in SoC control", fs=14)
b += new(500, 530, 210, 54, "", GREEN, GREEN_L)
b += text(605, 553, "VAD debug registers", fs=15.5, color=GREEN, bold=True) + text(605, 573, "in the VAD register file", fs=14)
b += "</g>" + line([(745, 244), (745, 355)], color=GREY, sw=2)
F["jtag_chain"] = svg(940, 580, b)

# ================================================================ boundary scan: the cell ring
b = ""
CX0, CY0, CX1, CY1 = 170, 60, 790, 560           # chip outline
b += f'<rect x="{CX0}" y="{CY0}" width="{CX1-CX0}" height="{CY1-CY0}" rx="10" fill="#FFFFFF" stroke="{INK}" stroke-width="2"/>'
b += text(CX1 - 14, CY0 + 24, "Croc chip", fs=15, anchor="end", color=EXT, bold=True)
b += old(300, 175, 360, 295, "")
b += text(480, 310, "Croc SoC", fs=20, color=EXT, bold=True)
b += text(480, 336, "core, bus, memories, VAD", fs=15, color=EXT)
CS = 24                                            # cell size


def cell(cx, cy):
    return box(cx - CS / 2, cy - CS / 2, CS, CS, "", fill=TEAL_L, stroke=TEAL, rx=3, sw=2)


def padc(cx, cy, s=26, c=GREY):
    return f'<rect x="{cx-s/2}" y="{cy-s/2}" width="{s}" height="{s}" rx="3" fill="{c}"/>'


LEFT = ["uart_rx", "testmode", "uart_tx", "status", "unused0", "unused1", "unused2", "unused3"]
ly = [194 + 38 * i for i in range(8)]
bx = [320, 360, 400, 440, 520, 560, 600, 640]       # bottom: gpio0..15 (8 drawn), all under the SoC
ry = [470, 425, 380, 335, 225, 180, 135, 90][::-1]  # right: gpio16..31 (8 drawn), top to bottom
ry = [196, 228, 260, 292, 364, 396, 428, 460]
chain_pts = [(220, 136)] + [(220, y) for y in ly] + [(220, 510)] + [(x, 510) for x in bx] + [(740, 510)] \
    + [(740, y) for y in reversed(ry)] + [(740, 118), (340, 118)]
b += scan(chain_pts, TEAL)
for y, lab in zip(ly, LEFT):                       # left side: UART, testmode, status, unused
    b += wire([(CX0, y), (300, y)], arrow=False) + padc(CX0, y) + cell(220, y)
    b += text(CX0 - 20, y + 5, lab, fs=14.5, anchor="end")
for x in bx:                                       # bottom side: gpio0..15
    b += wire([(x, CY1), (x, 470)], arrow=False) + padc(x, CY1) + cell(x, 510)
b += text(480, 540, "…", fs=22, color=INK, bold=True)
b += text(480, 598, "gpio0 – gpio15", fs=14.5)
for y in ry:                                       # right side: gpio16..31
    b += wire([(CX1, y), (660, y)], arrow=False) + padc(CX1, y) + cell(740, y)
b += text(765, 335, "⋮", fs=22, color=INK, bold=True)
b += f'<text x="{CX1+30}" y="325" {FONT} font-size="14.5" text-anchor="middle" fill="{INK}" transform="rotate(90 {CX1+30} 325)">gpio16 – gpio31</text>'
# top side: pins without cells
TOP = [450, 490, 530, 570, 610, 650]
for x in TOP:
    b += wire([(x, CY0), (x, 175)], arrow=False) + padc(x, CY0, c="#C9D1D8")
b += text(570, 34, "clk, rst_n, JTAG pins: no cells", fs=14.5, color=EXT)
# TAP, TDI, TDO
b += box(190, 100, 150, 36, "Boundary-scan TAP", fill=TEAL, stroke=TEAL, color="#FFFFFF", bold=True, fs=13.5, rx=6)
b += padc(265, CY0) + line([(265, CY0 + 13), (265, 100)], color=INK, sw=2) + text(265, 34, "TDI", fs=14.5, bold=True)
b += line([(315, 136), (315, 175)], color=INK, sw=2)
b += text(323, 161, "TDO", fs=14.5, anchor="start", color=INK, bold=True)
b += text(323, 197, "to TDI of the interconnect TAP", fs=13.5, anchor="start", color=INK, italic=True)
b += text(248, 158, "", fs=1)
b += legend(640, [("old", GREY, LIGHT, "existing Croc"), ("new", TEAL, TEAL_L, "added: TAP and 40 boundary-scan cells"),
                  ("scan", TEAL, TEAL_L, "shift path (TCK)")], x=40)
F["arch_bscan"] = svg(940, 660, b)

# ================================================================ block isolation around the crossbar
b = ""
b += f'<rect x="205" y="140" width="550" height="402" rx="14" fill="#FDF5EA" stroke="{AMBER}" stroke-width="1.6" stroke-dasharray="8 5"/>'
b += text(480, 536, "isolated region", fs=13.5, color=AMBER, italic=True)
b += old(380, 150, 200, 370, "")
b += text(480, 205, "OBI crossbar", fs=18, color=EXT, bold=True)
b += text(480, 228, "decode · arbitrate", fs=14.5, color=EXT)
MG = ["User domain\n(unused port)", "Debug module", "Core data", "Core instr."]
SB = ["Error", "Peripherals", "User domain", "SRAM bank 0", "SRAM bank 1"]
my = [170 + 90 * i for i in range(4)]
sy = [160 + 75 * i for i in range(5)]
b += text(100, 150, "Managers", fs=15.5, bold=True, color=EXT)
b += text(860, 140, "Subordinates", fs=15.5, bold=True, color=EXT)
# scan chain (drawn first, cuts on top)
b += scan([(560, 89), (275, 89), (275, my[0])], AMBER)
for y in my[:-1]:
    b += scan([(275, y + 46), (275, y + 90)], AMBER)
b += scan([(275, my[-1] + 46), (275, 568), (685, 568), (685, sy[-1] + 46)], AMBER)
for y in reversed(sy[1:]):
    b += scan([(685, y), (685, y - 29)], AMBER)
b += scan([(685, sy[0]), (685, 112), (896, 112)], AMBER)
for y, n in zip(my, MG):
    b += old(30, y, 140, 46, n, fs=15 if "\n" not in n else 13.5)
    b += wire([(170, y + 23), (240, y + 23)]) + wire([(310, y + 23), (380, y + 23)])
    b += new(240, y, 70, 46, "cut", AMBER, AMBER_L, fs=15)
for y, n in zip(sy, SB):
    b += wire([(580, y + 23), (650, y + 23)]) + wire([(720, y + 23), (790, y + 23)])
    b += new(650, y, 70, 46, "", AMBER, AMBER_L)
    b += text(685, y + 21, "cut", fs=15, color=AMBER, bold=True) + text(685, y + 38, "+ SA", fs=12, color=AMBER)
    b += old(790, y, 140, 46, n, fs=15)
# TAP, isolation register, clock mux
b += box(400, 12, 160, 42, "Interconnect TAP", fill=AMBER, stroke=AMBER, color="#FFFFFF", bold=True, fs=15, rx=6)
b += new(400, 72, 160, 34, "isolation register", AMBER, AMBER_L, fs=14.5)
b += line([(480, 54), (480, 72)], color=AMBER, sw=2, arrow=False)
b += line([(480, 106), (480, 150)], color=AMBER, sw=2)
b += text(472, 130, "address map", fs=13, anchor="end", color=AMBER)
b += text(910, 94, "TDI", fs=15, bold=True, anchor="start") + scan([(902, 89), (560, 89)], AMBER, arrow=True)
b += text(908, 117, "TDO", fs=15, bold=True, anchor="start")
b += mux(345, 590, 26, 44, fill=AMBER_L, stroke=AMBER)
b += text(337, 606, "clk", fs=13, anchor="end", color=EXT) + text(337, 627, "TCK", fs=13, anchor="end", color=AMBER)
b += line([(371, 612), (395, 612)], color=AMBER, sw=2, arrow=False)
b += text(401, 617, "clock of cuts and crossbar", fs=13.5, anchor="start", color=AMBER)
# example test: inject at core data, capture at SRAM bank 1
b += line([(310, my[2] + 23), (380, my[2] + 23), (580, sy[4] + 23), (650, sy[4] + 23)], color=RED, sw=3)
b += text(345, my[2] + 8, "①", fs=20, color=RED, bold=True)
b += text(615, sy[4] + 9, "②", fs=20, color=RED, bold=True)
b += legend(670, [("old", GREY, LIGHT, "existing Croc"), ("new", AMBER, AMBER_L, "added in this thesis"),
                  ("scan", AMBER, AMBER_L, "scan chain (TCK)"), ("path", RED, RED, "example test ①→②")], x=30)
F["arch_isol"] = svg(960, 690, b)

# ================================================================ memory BIST
b = ""
b += line([(150, 14), (150, 60)], color=GREY, sw=2) + text(160, 30, "OBI bus", fs=14, anchor="start", color=EXT)
b += old(30, 60, 240, 240, "")
b += text(150, 88, "SoC control", fs=16, color=EXT, bold=True)
b += new(50, 105, 200, 175, "", PURPLE, PURPLE_L)
b += text(150, 132, "MBIST registers", fs=16, color=PURPLE, bold=True)
for i, r in enumerate(["start · resume", "status", "error address"]):
    b += box(70, 148 + 40 * i, 160, 30, r, fill="#FFFFFF", stroke=PURPLE, color=INK, fs=14, rx=4, sw=1.2)
# SRAM wrapper, drawn as a stack of four (copies offset down-right, behind)
for d in (24, 12):
    b += f'<rect x="{340+d}" y="{60+d}" width="520" height="270" rx="10" fill="#FFFFFF" stroke="{GREY}" stroke-width="1.4"/>'
b += f'<rect x="340" y="60" width="520" height="270" rx="10" fill="#FFFFFF" stroke="{GREY}" stroke-width="1.8"/>'
b += text(358, 88, "SRAM wrapper  × 4", fs=16, anchor="start", color=EXT, bold=True)
b += new(365, 110, 230, 195, "", PURPLE, PURPLE_L)
b += text(480, 145, "March MSS", fs=17, color=PURPLE, bold=True) + text(480, 168, "controller", fs=17, color=PURPLE, bold=True)
b += text(480, 222, "error buffer", fs=14, color=PURPLE)
for i in range(4):
    b += box(390 + 45 * i, 232, 45, 34, "", fill="#FFFFFF", stroke=PURPLE, rx=0, sw=1.5)
b += old(660, 110, 175, 195, "")
b += text(747, 216, "SRAM macro", fs=17, color=EXT, bold=True)
b += old(660, 122, 95, 36, "functional", fs=14)
b += new(660, 255, 95, 36, "BIST", PURPLE, PURPLE_L, fs=14)
b += wire([(707, 14), (707, 122)])
b += text(717, 30, "OBI bus (unchanged)", fs=14, anchor="start", color=EXT)
b += line([(595, 266), (660, 266)], color=PURPLE, sw=2.4) + line([(660, 282), (595, 282)], color=PURPLE, sw=2.4)
b += line([(250, 172), (365, 172)], color=PURPLE, sw=2.4) + text(307, 163, "control", fs=14, color=PURPLE)
b += line([(365, 212), (250, 212)], color=PURPLE, sw=2.4) + text(307, 232, "results", fs=14, color=PURPLE)
b += legend(388, [("old", GREY, LIGHT, "existing Croc"), ("new", PURPLE, PURPLE_L, "added in this thesis")], x=30)
F["arch_mbist"] = svg(900, 405, b)

# ================================================================ VAD observability
b = ""
ST = [(20, 110, "I²S input"), (210, 200, None), (440, 200, None), (680, 120, "decision"), (840, 110, "IRQ")]
b += text(20, 28, "Audio path (existing)", fs=16, anchor="start", bold=True, color=EXT)
for x, w, n in ST:
    if n:
        b += old(x, 50, w, 60, n, fs=16)
b += old(440, 50, 200, 60, "") + text(540, 74, "DSP core", fs=16, color=EXT, bold=True) + text(540, 97, "energy, ZCR", fs=14, color=EXT)
b += mux(155, 50, 28, 60, fill=GREEN_L, stroke=GREEN)
b += old(210, 42, 200, 76, "")
b += text(310, 62, "ping-pong buffer", fs=15, color=EXT, bold=True)
b += box(222, 72, 84, 36, "frame 0", fill="#FFFFFF", stroke=GREY, color=EXT, fs=13.5)
b += box(314, 72, 84, 36, "frame 1", fill="#FFFFFF", stroke=GREY, color=EXT, fs=13.5)
for x0, x1 in [(130, 155), (183, 210), (410, 440), (640, 680), (800, 840)]:
    b += wire([(x0, 80), (x1, 80)])
b += wire([(950, 80), (975, 80)])
# register file
b += box(150, 300, 810, 28, "VAD register file: debug registers", fill=GREEN_L, stroke=GREEN, color=GREEN, fs=14.5, bold=True, rx=4, sw=2)
RG = [(150, 260, ["DBG_EN: CPU owns the frames", "WRITE · READ  any word"]),
      (440, 200, ["KICK", "LAST_ENERGY · LAST_ZCR"]),
      (680, 120, ["EVAL"]),
      (840, 120, ["IRQ_TRIG", "STATUS"])]
for x, w, ls in RG:
    b += box(x, 205, w, 72, "", fill=GREEN_L, stroke=GREEN, sw=2, rx=6)
    b += line([(x + w / 2, 277), (x + w / 2, 300)], color=GREEN, sw=2, arrow=False)
    for i, t_ in enumerate(ls):
        b += text(x + w / 2, 236 + 24 * i - (12 if len(ls) == 1 else 0) + (12 if len(ls) == 1 else 0),
                  t_, fs=14.5 if i == 0 else 13.5, bold=(i == 0 and len(ls) > 1 or len(ls) == 1), color=INK)
UP, DN = dict(color=GREEN, sw=2.4), dict(color=GREEN, sw=2.4, dash=True)
b += line([(169, 203), (169, 109)], **UP)                  # DBG_EN -> input select
b += line([(330, 202), (330, 121)], **UP, start=True)      # write / read a frame word
b += line([(500, 203), (500, 113)], **UP)                  # KICK
b += line([(580, 110), (580, 202)], **DN)                  # LAST_ENERGY / LAST_ZCR
b += line([(740, 203), (740, 113)], **UP)                  # EVAL
b += line([(870, 203), (870, 113)], **UP)                  # IRQ_TRIG
b += line([(930, 110), (930, 202)], **DN)                  # STATUS
b += wire([(20, 314), (150, 314)])
b += text(20, 304, "OBI bus", fs=14, anchor="start", color=EXT)
# legend
y = 370
b += box(30, y - 13, 28, 18, "", fill=LIGHT, stroke=GREY, rx=3) + text(66, y + 1, "existing Croc", fs=14, anchor="start", color=EXT)
b += box(200, y - 13, 28, 18, "", fill=GREEN_L, stroke=GREEN, rx=3, sw=2) + text(236, y + 1, "added in this thesis", fs=14, anchor="start", color=GREEN)
b += line([(430, y + 4), (430, y - 16)], **UP) + text(442, y + 1, "control (software drives the stage)", fs=14, anchor="start", color=GREEN)
b += line([(700, y - 16), (700, y + 4)], **DN) + text(712, y + 1, "observe (software reads the stage)", fs=14, anchor="start", color=GREEN)
F["arch_vad"] = svg(990, 395, b)

for k, v in F.items():
    open(os.path.join(HERE, f"{k}.svg"), "w").write(v)
