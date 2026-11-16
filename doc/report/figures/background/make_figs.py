"""Background-chapter figures (SVG). Run: python3 make_figs.py

One colour per DFT technique, used consistently in every figure:
scan = blue, boundary scan = teal, block isolation = amber, memory BIST = purple,
software observability = green. Faults are red, everything else is ink/grey.
"""
INK = "#1F2D3A"; GREY = "#8A99A6"; LIGHT = "#F4F6F8"; RED = "#D64545"
BLUE, BLUE_L = "#2F6FB2", "#E3EEF9"
TEAL, TEAL_L = "#16968A", "#D9F1EE"
AMBER, AMBER_L = "#C97A12", "#FBEBD3"
PURPLE, PURPLE_L = "#7D4CB3", "#EFE7F8"
GREEN, GREEN_L = "#3F8F2A", "#E4F2DC"
COLORS = [INK, GREY, RED, BLUE, TEAL, AMBER, PURPLE, GREEN]
FONT = 'font-family="Liberation Sans, Arial, Helvetica, sans-serif"'
FS = 15


def svg(w, h, body):
    marks = "".join(
        f'<marker id="m{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in COLORS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<defs>{marks}</defs><rect width="{w}" height="{h}" fill="#FFFFFF"/>{body}</svg>')


def text(x, y, s, fs=FS, anchor="middle", color=INK, bold=False, italic=False):
    st = (' font-weight="bold"' if bold else "") + (' font-style="italic"' if italic else "")
    return f'<text x="{x}" y="{y}" {FONT} font-size="{fs}" text-anchor="{anchor}" fill="{color}"{st}>{s}</text>'


def box(x, y, w, h, label="", fill=LIGHT, stroke=INK, fs=FS, rx=6, dash=False, bold=False, sw=1.6, color=INK):
    d = ' stroke-dasharray="7 4"' if dash else ""
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    lines = label.split("\n") if label else []
    for i, ln in enumerate(lines):
        yy = y + h / 2 + (i - (len(lines) - 1) / 2) * fs * 1.2 + fs * 0.35
        s += text(x + w / 2, yy, ln, fs=fs, bold=bold, color=color)
    return s


def line(pts, color=INK, arrow=True, sw=1.6, dash=False, start=False):
    d = ' stroke-dasharray="6 4"' if dash else ""
    p = " ".join(f"{x},{y}" for x, y in pts)
    m = f'url(#m{color[1:]})'
    return (f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{sw}"{d} stroke-linejoin="round"'
            + (f' marker-end="{m}"' if arrow else "") + (f' marker-start="{m}"' if start else "") + "/>")


def mux(x, y, w, h, fill=LIGHT, stroke=INK):
    return f'<path d="M{x} {y} L{x+w} {y+h*0.18} L{x+w} {y+h*0.82} L{x} {y+h} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'


def ff(x, y, w, h, label="FF", clk=None, fill=LIGHT, stroke=INK, fs=14):
    s = box(x, y, w, h, label, fs=fs, fill=fill, stroke=stroke)
    s += f'<path d="M{x} {y+h-16} L{x+9} {y+h-10} L{x} {y+h-4}" fill="none" stroke="{stroke}" stroke-width="1.4"/>'
    if clk:
        s += line([(x + w / 2, y + h + 26), (x + w / 2, y + h)], sw=1.3) + text(x + w / 2, y + h + 42, clk, fs=13, italic=True)
    return s


def dot(x, y, c=INK): return f'<circle cx="{x}" cy="{y}" r="3.8" fill="{c}"/>'


def badge(x, y, n, c):
    return f'<circle cx="{x}" cy="{y}" r="14" fill="{c}"/>' + text(x, y + 5.5, str(n), fs=15, color="#FFFFFF", bold=True)


def pad(x, y, s=20): return f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{GREY}" rx="3"/>'


def andgate(x, y, h=80, fill=LIGHT):
    return f'<path d="M{x} {y} h{h/2} a{h/2} {h/2} 0 0 1 0 {h} h-{h/2} z" fill="{fill}" stroke="{INK}" stroke-width="1.8"/>'


def cross(x, y, s=10, c=RED):
    return f'<path d="M{x-s} {y-s} L{x+s} {y+s} M{x+s} {y-s} L{x-s} {y+s}" stroke="{c}" stroke-width="3.4" stroke-linecap="round"/>'


figs = {}

# ------------------------------------------------------------------------------------------------
# 0  Overview map: where each technique gives access
b = box(150, 50, 660, 460, "", fill="#FFFFFF", rx=18, sw=2.4)
# boundary-scan ring
b += f'<rect x="175" y="75" width="610" height="410" rx="12" fill="none" stroke="{TEAL}" stroke-width="2.4"/>'
for x in range(225, 760, 70):
    b += pad(x + 3, 20) + line([(x + 13, 40), (x + 13, 66)], color=GREY, arrow=False, sw=2)
    b += box(x, 66, 26, 18, "", fill=TEAL_L, stroke=TEAL, rx=3, sw=1.8)
for y in range(125, 460, 70):
    b += pad(120, y + 3) + line([(140, y + 13), (166, y + 13)], color=GREY, arrow=False, sw=2)
    b += box(166, y, 18, 26, "", fill=TEAL_L, stroke=TEAL, rx=3, sw=1.8)
    b += pad(820, y + 3) + line([(794, y + 13), (820, y + 13)], color=GREY, arrow=False, sw=2)
    b += box(776, y, 18, 26, "", fill=TEAL_L, stroke=TEAL, rx=3, sw=1.8)
# scan chain: n flip-flops of size sz, every 'step' px, starting at (x0, y)
def chain(x0, y, n, sz=26, step=48, sw=1.8):             # arrowheads scale with sw
    o = ""
    for i in range(n):
        x = x0 + i * step
        o += box(x, y, sz, sz, "", fill="#FFFFFF", stroke=BLUE, rx=3, sw=sw)
        if i < n - 1: o += line([(x + sz, y + sz / 2), (x + step, y + sz / 2)], color=BLUE, sw=sw)
    return o
# CPU with scan chain
b += box(215, 115, 190, 150, "", fill=BLUE_L, stroke=BLUE, rx=10, sw=1.8)
b += text(310, 145, "Processor", fs=16, bold=True)
b += chain(230, 195, 4)
# SRAM with BIST
b += box(215, 300, 190, 150, "", fill=PURPLE_L, stroke=PURPLE, rx=10, sw=1.8)
b += text(310, 330, "Memory", fs=16, bold=True)
for i in range(4):
    for j in range(4):
        b += f'<rect x="{230+j*20}" y="{350+i*20}" width="20" height="20" fill="#FFFFFF" stroke="{PURPLE}" stroke-width="1"/>'
b += box(330, 360, 60, 50, "BIST", fill=PURPLE, stroke=PURPLE, color="#FFFFFF", bold=True, fs=14)
# interconnect, with block isolation cells on every link around it
b += box(422, 100, 106, 365, "", fill="#FFFFFF", stroke=AMBER, rx=12, dash=True, sw=2)
b += box(440, 115, 70, 335, "", fill=LIGHT, stroke=INK, rx=8)
b += f'<text x="475" y="282" {FONT} font-size="16" font-weight="bold" text-anchor="middle" fill="{INK}" transform="rotate(-90 475 282)">Interconnect</text>'
def iso(x, y): return box(x, y - 9, 18, 18, "", fill=AMBER_L, stroke=AMBER, rx=3, sw=2)
for y in (190, 375):                                   # processor, memory
    b += line([(405, y), (440, y)], color=INK, arrow=False, sw=2) + iso(413, y)
for y in (150, 205, 365):                              # peripheral (2 ports), accelerator
    b += line([(510, y), (548, y)], color=INK, arrow=False, sw=2) + iso(519, y)
# peripheral: its flip-flops are scanned too
b += box(548, 115, 214, 125, "", fill=LIGHT, stroke=INK, rx=10)
b += text(655, 145, "Peripheral", fs=16, bold=True)
b += chain(570, 180, 4)
# accelerator with registers
b += box(548, 280, 214, 170, "", fill=GREEN_L, stroke=GREEN, rx=10, sw=1.8)
b += text(625, 312, "Accelerator", fs=16, bold=True)
b += box(565, 335, 100, 95, "", fill="#FFFFFF", stroke=GREEN)
b += text(615, 362, "datapath", fs=13)
b += chain(573, 386, 3, sz=14, step=36, sw=1.3)                  # scanned like any other logic
for i in range(3):
    b += box(690, 340 + i * 30, 55, 22, "REG", fill=GREEN, stroke=GREEN, fs=11, color="#FFFFFF", bold=True, rx=3)
    b += line([(665, 351 + i * 30), (690, 351 + i * 30)], color=GREEN, arrow=False, sw=1.6)
# badges
b += badge(398, 122, 1, BLUE) + badge(755, 122, 1, BLUE) + badge(658, 342, 1, BLUE)   # every scanned block
b += badge(175, 75, 2, TEAL) + badge(528, 100, 3, AMBER) + badge(398, 307, 4, PURPLE) + badge(762, 280, 5, GREEN)
# legend
L = [(1, BLUE, "Scan design", "flip-flops in all logic blocks"),
     (2, TEAL, "Boundary scan (JTAG)", "chip pins, from outside"),
     (3, AMBER, "Block isolation", "blocks around the interconnect"),
     (4, PURPLE, "Memory BIST", "embedded SRAMs"),
     (5, GREEN, "Software observability", "accelerator state")]
for i, (n, c, t1, t2) in enumerate(L):
    y = 110 + i * 78
    b += badge(880, y, n, c) + text(905, y - 1, t1, anchor="start", bold=True, fs=16) + text(905, y + 20, t2, anchor="start", fs=14, color="#4A5A68")
figs["dft_map"] = svg(1140, 530, b)

# ------------------------------------------------------------------------------------------------
# 1  From defect to failing test
b = ""
P = [(20, "1", "Physical defect"), (295, "2", "Fault model"), (570, "3", "Test pattern"), (845, "4", "Response")]
for x, n, t in P:
    b += box(x, 20, 245, 230, "", fill="#FFFFFF", stroke="#C9D2DA", rx=12)
    b += badge(x + 26, 46, n, INK) + text(x + 48, 52, t, anchor="start", fs=16, bold=True)
for x in (265, 540, 815):
    b += line([(x + 4, 135), (x + 26, 135)], sw=2.4)
# 1 defect
b += f'<rect x="50" y="95" width="185" height="18" rx="3" fill="#B8C3CC"/><rect x="50" y="155" width="185" height="18" rx="3" fill="#B8C3CC"/>'
b += f'<path d="M128 108 C112 122 122 140 116 160 C132 166 150 158 152 140 C160 126 146 104 128 108 Z" fill="{RED}" opacity="0.85"/>'
b += text(142, 205, "particle shorts two wires", fs=14, italic=True)
# 2 fault model
b += line([(330, 112), (420, 112)], arrow=False) + line([(330, 152), (420, 152)], arrow=False) + andgate(420, 92, 80) + line([(500, 132), (525, 132)])
b += cross(370, 112, 9) + text(372, 98, "stuck-at-0", fs=13, color=RED, bold=True)
b += text(417, 205, "abstract logic behavior", fs=14, italic=True)
# 3 test pattern
b += box(600, 95, 80, 80, "Tester", fs=14, fill=LIGHT)
b += box(735, 95, 70, 80, "Chip", fs=14, fill=TEAL_L, stroke=TEAL)
b += line([(680, 120), (735, 120)], color=TEAL, sw=2) + line([(735, 150), (680, 150)], color=TEAL, sw=2)
b += text(707, 106, "A,B = 1,1", fs=12, color=TEAL, bold=True)
b += text(692, 205, "apply inputs, read outputs", fs=14, italic=True)
# 4 response
b += text(905, 115, "expected", fs=14, anchor="start") + text(1040, 115, "1", fs=18, bold=True, color=TEAL)
b += text(905, 150, "observed", fs=14, anchor="start") + text(1040, 150, "0", fs=18, bold=True, color=RED)
b += box(915, 168, 105, 30, "FAIL", fill=RED, stroke=RED, color="#FFFFFF", bold=True, fs=15, rx=15)
b += text(967, 225, "chip is discarded", fs=14, italic=True)
figs["test_flow"] = svg(1110, 270, b)

# ------------------------------------------------------------------------------------------------
# 2  stuck-at fault on an AND gate
b = andgate(200, 50, 100)
b += line([(60, 75), (200, 75)], arrow=False) + line([(60, 125), (200, 125)], arrow=False) + line([(300, 100), (430, 100)])
b += text(48, 81, "A", anchor="end", bold=True, fs=17) + text(48, 131, "B", anchor="end", bold=True, fs=17) + text(442, 106, "Y", anchor="start", bold=True, fs=17)
b += cross(132, 75, 11) + text(132, 50, "stuck-at-0", fs=14, color=RED, bold=True)
b += text(85, 68, "1", fs=17, color=TEAL, bold=True) + text(85, 118, "1", fs=17, color=TEAL, bold=True)
b += text(165, 68, "0", fs=17, color=RED, bold=True)
b += text(365, 90, "1 / 0", fs=17, color=TEAL, bold=True) + text(365, 126, "good / faulty", fs=13, italic=True)
b += text(95, 172, "activate: A = 1", fs=14, anchor="start") + text(290, 172, "propagate: B = 1", fs=14, anchor="start")
figs["stuck_at"] = svg(520, 190, b)

# ------------------------------------------------------------------------------------------------
# 3  controllability and observability problems
b = text(250, 26, "(a) A node deep inside sequential logic", fs=15, bold=True)
b += text(745, 26, "(b) Logic around an embedded memory", fs=15, bold=True)
b += text(28, 135, "inputs", fs=13, anchor="start", italic=True)
b += line([(80, 130), (100, 130)])
for i, x in enumerate((100, 245, 390)):
    b += box(x, 95, 90, 70, "logic", fs=14)
    if i < 2:
        b += line([(x + 90, 130), (x + 105, 130)], arrow=False) + ff(x + 105, 112, 30, 36, "", fs=11) + line([(x + 135, 130), (x + 145, 130)])
b += line([(480, 130), (495, 130)]) + text(470, 190, "outputs", fs=13, anchor="end", italic=True)
b += f'<circle cx="290" cy="152" r="8" fill="{RED}"/>' + text(290, 85, "node N", fs=13, bold=True, color=RED)
b += line([(110, 205), (280, 205)], color=RED, sw=1.8) + text(195, 225, "hard to control", fs=13, color=RED)
b += line([(300, 205), (470, 205)], color=RED, sw=1.8) + text(385, 225, "hard to observe", fs=13, color=RED)
b += text(290, 262, "every value needs many clock cycles", fs=13, italic=True)
# memory shadow
b += box(560, 95, 110, 70, "logic", fs=14, fill="#FBE3E3", stroke=RED)
b += box(700, 85, 110, 90, "SRAM\n(black box)", fs=14, fill="#2E3B47", stroke="#2E3B47", color="#FFFFFF", bold=True)
b += box(840, 95, 110, 70, "logic", fs=14, fill="#FBE3E3", stroke=RED)
b += line([(670, 130), (700, 130)]) + line([(810, 130), (840, 130)])
b += text(615, 200, "outputs only go", fs=13, color=RED) + text(615, 218, "into the memory:", fs=13, color=RED) + text(615, 240, "unobservable", fs=14, color=RED, bold=True)
b += text(895, 200, "inputs only come", fs=13, color=RED) + text(895, 218, "from the memory:", fs=13, color=RED) + text(895, 240, "uncontrollable", fs=14, color=RED, bold=True)
figs["ctrl_obs"] = svg(1000, 280, b)

# ------------------------------------------------------------------------------------------------
# 4  scan flip-flop and scan chain
b = text(20, 26, "(a)", fs=15, bold=True, anchor="start") + text(400, 26, "(b)", fs=15, bold=True, anchor="start")
b += mux(110, 70, 34, 110, fill=BLUE_L, stroke=BLUE)
b += text(122, 100, "0", fs=12) + text(122, 158, "1", fs=12)
b += line([(30, 95), (110, 95)]) + text(24, 101, "D", anchor="end", bold=True)
b += line([(30, 155), (110, 155)], color=BLUE, sw=2.4) + text(24, 161, "SI", anchor="end", bold=True, color=BLUE)
b += line([(127, 215), (127, 170)]) + text(127, 233, "SE", bold=True)
b += line([(144, 125), (190, 125)])
b += ff(190, 95, 70, 60, "FF", clk="clk")
b += line([(260, 125), (310, 125)]) + text(318, 131, "Q / SO", anchor="start", bold=True)
c = ""
c += box(420, 50, 470, 70, "Combinational logic", fs=16)
c += line([(370, 85), (420, 85)]) + text(362, 91, "PI", anchor="end", fs=14)
c += line([(890, 85), (930, 85)]) + text(936, 91, "PO", anchor="start", fs=14)
for i, x in enumerate((470, 620, 770)):
    c += ff(x, 180, 70, 50, f"SFF{i+1}", fill=BLUE_L, stroke=BLUE)
    c += line([(x + 18, 120), (x + 18, 180)]) + line([(x + 52, 180), (x + 52, 120)])
for x0, x1 in ((380, 470), (540, 620), (690, 770), (840, 925)):
    c += line([(x0, 205), (x1, 205)], color=BLUE, sw=2.8)
c += text(372, 211, "Scan in", anchor="end", fs=14, color=BLUE, bold=True) + text(930, 211, "Scan out", anchor="start", fs=14, color=BLUE, bold=True)
b += f'<g transform="translate(120 0)">{c}</g>'
figs["scan"] = svg(1140, 260, b)

# ------------------------------------------------------------------------------------------------
# 5  JTAG architecture
# Layout without crossings: instruction path on top (IR -> decoder -> DR select from above),
# data registers grouped below, TAP controller at the bottom driving the IR/DR select from below.
BUS = 120                                              # TDI fan-out bus
IRY, DRY = 62, [222, 272, 322, 372]                    # row centres: IR, data registers
REG_X = 195                                            # leaves room between the TDI bus and the group box
b = text(66, 228, "TDI", anchor="end", bold=True, color=TEAL) + line([(72, 222), (BUS, 222)], arrow=False, color=TEAL, sw=2.2)
b += line([(BUS, IRY), (BUS, DRY[-1])], arrow=False, color=TEAL, sw=2.2) + dot(BUS, 222, TEAL)
# instruction path
b += line([(BUS, IRY), (REG_X, IRY)], color=TEAL, sw=2.2)
b += box(REG_X, IRY - 20, 300, 40, "Instruction register", fs=14)
b += line([(430, IRY + 20), (430, 112)])
b += box(350, 112, 160, 38, "Instruction decoder", fs=14)
# data registers, grouped
b += box(170, 182, 400, 222, "", fill="#FAFBFC", stroke=GREY, rx=10, sw=1.2)
b += text(182, 200, "Data registers", fs=13, anchor="start", color=GREY, bold=True)
regs = [(DRY[0], 330, "Boundary-scan register", False, TEAL_L, TEAL),
        (DRY[1], 110, "Bypass", False, LIGHT, INK),
        (DRY[2], 200, "IDCODE (optional)", True, LIGHT, INK),
        (DRY[3], 330, "Design-specific registers (optional)", True, LIGHT, INK)]
for y, w, lab_, dash, f, s_ in regs:
    b += line([(BUS, y), (REG_X, y)], color=TEAL, sw=2.2)
    b += box(REG_X, y - 17, w, 34, lab_, fs=14, dash=dash, fill=f, stroke=s_)
DMX, DMW, DMY0, DMY1 = 620, 36, 200, 394               # DR mux
b += mux(DMX, DMY0, DMW, DMY1 - DMY0)
for y, w, *_ in regs:
    b += line([(REG_X + w, y), (DMX, y)])
# decoder drives the DR select from above
b += line([(510, 131), (DMX + DMW / 2, 131), (DMX + DMW / 2, DMY0 + 7)])
b += text(DMX + DMW / 2 + 10, 170, "DR select", fs=13, italic=True, anchor="start", color="#4A5A68")
# IR/DR mux, flip-flop, TDO
MX2, MW2, M2Y0, M2Y1 = 760, 34, 40, 330
b += mux(MX2, M2Y0, MW2, M2Y1 - M2Y0)
b += line([(REG_X + 300, IRY), (MX2, IRY)])            # IR -> upper input
b += line([(DMX + DMW, 297), (MX2, 297)])              # DR mux -> lower input
OUTY = (M2Y0 + M2Y1) / 2
b += line([(MX2 + MW2, OUTY), (830, OUTY)]) + ff(830, OUTY - 25, 60, 50, "FF")
b += text(860, OUTY + 44, "on falling TCK", fs=13, italic=True, color="#4A5A68")
b += line([(890, OUTY), (940, OUTY)], color=TEAL, sw=2.2) + text(946, OUTY + 6, "TDO", anchor="start", bold=True, color=TEAL)
# TAP controller and its pins
TY = 452
b += box(470, TY, 190, 56, "TAP controller\n(16-state FSM)", fs=14, fill=TEAL_L, stroke=TEAL)
for i, p_ in enumerate(["TMS", "TCK", "TRST"]):
    y = TY + 10 + i * 18
    b += text(66, y + 5, p_, anchor="end", bold=True) + line([(72, y), (470, y)])
b += line([(660, TY + 28), (MX2 + MW2 / 2, TY + 28), (MX2 + MW2 / 2, M2Y1 - 7)])
b += text(MX2 + MW2 / 2 + 10, 400, "IR / DR select", fs=13, italic=True, anchor="start", color="#4A5A68")
# capture / shift / update to the registers
b += line([(500, TY), (500, 406)], color=GREY, dash=True)
b += text(490, 434, "capture / shift / update", fs=13, italic=True, anchor="end", color=GREY)
figs["jtag_arch"] = svg(1000, 520, b)

# ------------------------------------------------------------------------------------------------
# 6  TAP controller state machine
b = ""
W, H = 150, 40
C0, C1, C2 = 40, 300, 660
rows = {"sel": 110, "cap": 190, "sh": 270, "e1": 350, "pa": 430, "e2": 510, "up": 590}
def st(x, y, lab_, hl=False):
    return box(x, y, W, H, lab_, fs=14, rx=20, fill=TEAL_L if hl else LIGHT, stroke=TEAL if hl else INK)
def lab(x, y, v): return text(x, y, v, fs=14, color=TEAL, bold=True)
def selfloop(x, y):
    return f'<path d="M{x} {y+12} C{x-38} {y+2} {x-38} {y+38} {x} {y+28}" fill="none" stroke="{INK}" stroke-width="1.5" marker-end="url(#m{INK[1:]})"/>'
b += st(C0, 30, "Test-Logic-Reset") + st(C0, 110, "Run-Test/Idle")
b += selfloop(C0, 30) + lab(C0 - 34, 55, "1") + selfloop(C0, 110) + lab(C0 - 34, 135, "0")
b += line([(C0 + 75, 70), (C0 + 75, 110)]) + lab(C0 + 88, 95, "0")
b += line([(C0 + W, 130), (C1, 130)]) + lab(245, 124, "1")
for col, sfx in ((C1, "DR"), (C2, "IR")):
    names = {"sel": f"Select-{sfx}-Scan", "cap": f"Capture-{sfx}", "sh": f"Shift-{sfx}", "e1": f"Exit1-{sfx}",
             "pa": f"Pause-{sfx}", "e2": f"Exit2-{sfx}", "up": f"Update-{sfx}"}
    for k, y in rows.items(): b += st(col, y, names[k], hl=k in ("cap", "sh", "up"))
    cx = col + W / 2
    for a_, b_, v in (("sel", "cap", "0"), ("cap", "sh", "0"), ("sh", "e1", "1"), ("e1", "pa", "0"), ("pa", "e2", "1"), ("e2", "up", "1")):
        b += line([(cx, rows[a_] + H), (cx, rows[b_])]) + lab(cx + 12, rows[a_] + H + 25, v)
    b += selfloop(col, rows["sh"]) + lab(col - 34, rows["sh"] + 25, "0")
    b += selfloop(col, rows["pa"]) + lab(col - 34, rows["pa"] + 25, "0")
    b += line([(col, rows["e1"] + 20), (col - 50, rows["e1"] + 20), (col - 50, rows["up"] + 20), (col, rows["up"] + 20)]) + lab(col - 62, 480, "1")
    b += line([(col + W, rows["cap"] + 20), (col + W + 28, rows["cap"] + 20), (col + W + 28, rows["e1"] + 20), (col + W, rows["e1"] + 20)]) + lab(col + W + 40, 275, "1")
    b += line([(col + W, rows["e2"] + 20), (col + W + 55, rows["e2"] + 20), (col + W + 55, rows["sh"] + 20), (col + W, rows["sh"] + 20)]) + lab(col + W + 67, 400, "0")
    b += line([(cx, rows["up"] + H), (cx, 665)], arrow=False) + lab(cx + 12, 652, "0")
    b += line([(col + W, rows["up"] + 20), (col + W + 85, rows["up"] + 20), (col + W + 85, 85)], arrow=False) + lab(col + W + 97, 605, "1")
b += line([(C2 + W + 85, 85), (C1 + 75, 85), (C1 + 75, 110)])
b += line([(C2 + 75, 665), (C0 + 75, 665), (C0 + 75, 150)])
b += line([(C1 + W, 130), (C2, 130)]) + lab(555, 124, "1")
b += f'<path d="M{C2+75} 110 V92 a7 7 0 0 0 0 -14 V18 H{C0+75} V30" fill="none" stroke="{INK}" stroke-width="1.6" marker-end="url(#m{INK[1:]})"/>'
b += lab(C2 + 88, 70, "1")
b += box(C0, 250, 160, 120, "", fill="#FFFFFF", stroke="#C9D2DA", rx=8)
b += box(C0 + 12, 262, 36, 18, "", fill=TEAL_L, stroke=TEAL, rx=9) + text(C0 + 56, 276, "key states", fs=13, anchor="start")
b += text(C0 + 12, 305, "Capture: load", fs=13, anchor="start") + text(C0 + 12, 327, "Shift: TDI → TDO", fs=13, anchor="start") + text(C0 + 12, 349, "Update: apply", fs=13, anchor="start")
b += text(520, 702, "Edge labels: value of TMS sampled on the rising edge of TCK", fs=14, italic=True)
figs["tap_fsm"] = svg(1000, 718, b)

# ------------------------------------------------------------------------------------------------
# 7  boundary-scan cell
b = text(20, 55, "Data in", anchor="start", bold=True) + line([(85, 60), (640, 60)]) + dot(120, 60)
b += line([(120, 60), (120, 170), (180, 170)])
b += text(20, 216, "Scan in", anchor="start", bold=True, color=TEAL) + line([(85, 210), (180, 210)], color=TEAL, sw=2.6)
b += mux(180, 150, 30, 80, fill=TEAL_L, stroke=TEAL) + text(190, 175, "0", fs=12) + text(190, 214, "1", fs=12)
b += line([(195, 268), (195, 225)]) + text(195, 286, "ShiftDR", fs=13, italic=True)
b += line([(210, 190), (260, 190)], color=TEAL, sw=2.6)
b += ff(260, 160, 85, 60, "Capture/\nshift FF", clk="ClockDR", fill=TEAL_L, stroke=TEAL, fs=13)
b += line([(345, 190), (420, 190)], sw=1.8) + dot(378, 190, TEAL)
b += ff(420, 160, 85, 60, "Update\nFF", clk="UpdateDR", fill=TEAL_L, stroke=TEAL, fs=13)
b += line([(505, 190), (640, 190)])
b += line([(378, 190), (378, 305), (840, 305)], color=TEAL, sw=2.6) + text(846, 311, "Scan out", anchor="start", bold=True, color=TEAL)
b += mux(640, 40, 30, 170) + text(650, 66, "0", fs=12) + text(650, 194, "1", fs=12)
b += line([(655, 10), (655, 46)]) + text(663, 22, "Mode", fs=13, italic=True, anchor="start")
b += line([(670, 125), (760, 125)]) + text(766, 131, "Data out", anchor="start", bold=True)
figs["bscan_cell"] = svg(940, 325, b)

# ------------------------------------------------------------------------------------------------
# 8  boundary scan around a chip
b = box(100, 60, 500, 400, "", fill="#FFFFFF", rx=14, sw=2.2)
b += box(220, 160, 260, 200, "Core logic", fs=17, fill=LIGHT)
def bsc(x, y, w=40, h=30): return box(x, y, w, h, "", fill=TEAL_L, stroke=TEAL, rx=4, sw=1.8)
G = dict(color=GREY, arrow=False, sw=2)
for y in (175, 245, 315):                                  # side cells, wired into the core
    b += pad(88, y + 3, 24) + line([(112, y + 15), (130, y + 15)], **G) + bsc(130, y) + line([(170, y + 15), (220, y + 15)], **G)
    b += pad(588, y + 3, 24) + line([(570, y + 15), (588, y + 15)], **G) + bsc(530, y) + line([(480, y + 15), (530, y + 15)], **G)
for x in (230, 330, 430):                                  # top cells
    b += pad(x + 8, 48, 24) + line([(x + 20, 72), (x + 20, 90)], **G) + bsc(x, 90) + line([(x + 20, 120), (x + 20, 160)], **G)
ch = dict(color=TEAL, sw=2.6)
b += line([(150, 448), (150, 345)], **ch) + line([(150, 315), (150, 275)], **ch) + line([(150, 245), (150, 205)], **ch)
b += line([(150, 175), (150, 105), (230, 105)], **ch) + line([(270, 105), (330, 105)], **ch) + line([(370, 105), (430, 105)], **ch)
b += line([(470, 105), (550, 105), (550, 175)], **ch) + line([(550, 205), (550, 245)], **ch) + line([(550, 275), (550, 315)], **ch)
b += line([(550, 345), (550, 448)], **ch)
for x, lab_ in ((150, "TDI"), (290, "TMS"), (380, "TCK"), (550, "TDO")):
    b += pad(x - 12, 448, 24) + text(x, 496, lab_, bold=True, fs=14, color=TEAL if lab_ in ("TDI", "TDO") else INK)
b += box(250, 380, 200, 46, "", fill=TEAL_L, stroke=TEAL)
b += text(350, 398, "TAP controller", fs=15) + text(350, 416, "controls every cell", fs=12, italic=True, color="#4A5A68")
b += line([(290, 448), (290, 426)]) + line([(380, 448), (380, 426)])
# control (capture / shift / update / mode) to the cells: one arrow to each column of cells
b += line([(250, 392), (172, 347)], color=GREY, dash=True) + line([(450, 392), (528, 347)], color=GREY, dash=True)
b += text(176, 152, "BS cell", fs=13, anchor="start", color=TEAL, bold=True) + text(80, 195, "pad", fs=13, anchor="end", color=GREY, bold=True)
figs["bscan_chip"] = svg(700, 510, b)

# ------------------------------------------------------------------------------------------------
# 9  core test wrapper
b = box(150, 40, 560, 300, "", fill="#FFFFFF", stroke=AMBER, dash=True, rx=12, sw=2)
b += text(430, 30, "Isolation boundary", fs=14, italic=True, color=AMBER)
b += box(320, 80, 220, 180, "Block", fs=19, fill=LIGHT, bold=True)
for y in (90, 150, 210):
    b += line([(40, y + 20), (200, y + 20)]) + box(200, y, 50, 40, "ISO", fill=AMBER_L, stroke=AMBER, fs=13, bold=True) + line([(250, y + 20), (320, y + 20)])
    b += line([(540, y + 20), (610, y + 20)]) + box(610, y, 50, 40, "ISO", fill=AMBER_L, stroke=AMBER, fs=13, bold=True) + line([(660, y + 20), (820, y + 20)])
b += text(40, 268, "Functional inputs", anchor="start", fs=14) + text(820, 268, "Functional outputs", anchor="end", fs=14)
ch = dict(color=AMBER, sw=2.6)
b += line([(90, 60), (225, 60), (225, 90)], **ch) + text(84, 66, "TDI", anchor="end", bold=True, color=AMBER)
b += line([(225, 130), (225, 150)], **ch) + line([(225, 190), (225, 210)], **ch)
b += line([(225, 250), (225, 282), (635, 282), (635, 250)], **ch)
b += line([(635, 210), (635, 190)], **ch) + line([(635, 150), (635, 130)], **ch)
b += line([(635, 90), (635, 60), (780, 60)], **ch) + text(786, 66, "TDO", anchor="start", bold=True, color=AMBER)
b += box(355, 360, 150, 36, "TAP controller", fs=14, fill=TEAL_L, stroke=TEAL)
b += line([(430, 360), (430, 292)], color=GREY, dash=True) + text(440, 320, "capture / shift / update", fs=13, color=GREY, italic=True, anchor="start")
b += text(430, 428, "ISO = isolation cell   ·   the cells form a JTAG data register", fs=14, italic=True)
figs["wrapper"] = svg(860, 442, b)

# ------------------------------------------------------------------------------------------------
# 10  March MSS elements
b = ""
els = [("M0", "⇕", "w0", "0"), ("M1", "⇑", "r0,r0,w1,w1", "1"), ("M2", "⇑", "r1,r1,w0,w0", "0"),
       ("M3", "⇓", "r0,r0,w1,w1", "1"), ("M4", "⇓", "r1,r1,w0,w0", "0"), ("M5", "⇕", "r0", "0")]
for i, (m, d, ops, v) in enumerate(els):
    x0 = 50 + i * 150
    b += text(x0 + 40, 30, m, fs=16, bold=True)
    for r in range(8):
        f = PURPLE_L if v == "1" else "#FFFFFF"
        b += f'<rect x="{x0+20}" y="{50+r*28}" width="40" height="28" fill="{f}" stroke="{PURPLE}" stroke-width="1.2"/>'
        b += text(x0 + 40, 69 + r * 28, v, fs=14)
    ax = x0 + 80
    if d == "⇑": b += line([(ax, 270), (ax, 55)], color=PURPLE, sw=2.8)
    elif d == "⇓": b += line([(ax, 55), (ax, 270)], color=PURPLE, sw=2.8)
    else: b += line([(ax, 62), (ax, 265)], color=PURPLE, sw=2.8, start=True)
    b += text(x0 + 45, 305, f"{d}({ops})", fs=14)
figs["march"] = svg(940, 320, b)

# ------------------------------------------------------------------------------------------------
# 11  MBIST architecture
b = box(80, 60, 290, 250, "", fill="#FFFFFF", stroke=PURPLE, rx=10, sw=2)
b += text(300, 92, "MBIST", fs=16, bold=True, color=PURPLE) + text(300, 113, "controller", fs=16, bold=True, color=PURPLE)
b += box(100, 100, 125, 40, "March\nsequencer", fs=13, fill=PURPLE_L, stroke=PURPLE)
b += box(100, 155, 125, 35, "Address gen.", fs=13, fill=PURPLE_L, stroke=PURPLE)
b += box(100, 205, 125, 35, "Data gen.", fs=13, fill=PURPLE_L, stroke=PURPLE)
b += box(100, 255, 125, 38, "Comparator", fs=13, fill=PURPLE_L, stroke=PURPLE)
b += line([(162, 240), (162, 255)])
b += line([(-45, 120), (100, 120)]) + text(-48, 108, "start", anchor="start", fs=13, italic=True)
b += line([(100, 274), (-45, 274)]) + text(-48, 265, "pass / fail,", anchor="start", fs=13, italic=True) + text(-48, 293, "error address", anchor="start", fs=13, italic=True)
b += line([(225, 172), (410, 172)], arrow=False, color=PURPLE, sw=2.4) + line([(225, 222), (410, 222)], arrow=False, color=PURPLE, sw=2.4)
b += line([(410, 222), (410, 120), (470, 120)], color=PURPLE, sw=2.4)
b += text(250, 165, "address", fs=12, anchor="start", italic=True, color=PURPLE) + text(250, 215, "data, enables", fs=12, anchor="start", italic=True, color=PURPLE)
b += line([(162, 100), (162, 40), (485, 40), (485, 95)]) + text(320, 33, "BIST enable", fs=13, italic=True)
b += mux(470, 90, 30, 170) + text(480, 124, "1", fs=12) + text(480, 236, "0", fs=12)
b += line([(440, 330), (440, 230), (470, 230)]) + text(440, 350, "Functional access", fs=13, italic=True)
b += line([(500, 175), (550, 175)])
b += box(550, 100, 150, 150, "SRAM\nmacro", fs=16, fill=LIGHT, bold=True)
b += line([(700, 175), (850, 175)]) + text(845, 165, "read data", anchor="end", fs=13, italic=True) + dot(760, 175)
b += line([(760, 175), (760, 365), (162, 365), (162, 293)])
figs["mbist"] = svg(940, 385, f'<g transform="translate(60 0)">{b}</g>')

# ------------------------------------------------------------------------------------------------
# 12  software-visible observability: without vs. with debug registers
def accel(y0, with_regs):
    b = box(20, y0 + 45, 110, 80, "CPU", fs=17, bold=True)
    b += line([(130, y0 + 85), (190, y0 + 85)], sw=2.4, start=True) + text(160, y0 + 75, "bus", fs=12, italic=True)
    b += box(190, y0 + 10, 720, 165, "", fill="#FFFFFF", stroke=GREEN if with_regs else INK, rx=12, sw=2)
    b += text(895, y0 + 34, "Accelerator", fs=15, bold=True, anchor="end", color=GREEN if with_regs else INK)
    b += box(210, y0 + 60, 110, 50, "Control\nregisters", fs=12)
    names = ["Input", "Stage 1", "Stage 2", "Result"]
    xs = [345, 480, 615, 750]
    for k, (x, n) in enumerate(zip(xs, names)):
        hidden = (not with_regs) and k in (1, 2)
        b += box(x, y0 + 95, 110, 55, n, fs=13,
                 fill=("#ECEFF2" if hidden else GREEN_L if with_regs else LIGHT),
                 stroke=(GREY if hidden else GREEN if with_regs else INK),
                 color=(GREY if hidden else INK))
        if hidden: b += text(x + 55, y0 + 166, "hidden", fs=12, italic=True, color=RED)
        if k < 3: b += line([(x + 110, y0 + 122), (x + 135, y0 + 122)], sw=1.8)
    if with_regs:
        for x, lab_, wr in ((400, "write input", True), (535, "read", False), (670, "read", False), (805, "read", False)):
            b += box(x - 28, y0 + 52, 56, 22, "REG", fs=11, fill=GREEN, stroke=GREEN, color="#FFFFFF", bold=True, rx=4)
            b += line([(x, y0 + 74), (x, y0 + 95)] if wr else [(x, y0 + 95), (x, y0 + 74)], color=GREEN, sw=2)
            b += line([(x, y0 + 44), (x, y0 + 52)], color=GREEN, arrow=False, sw=1.2, dash=True)
        b += line([(265, y0 + 60), (265, y0 + 44), (805, y0 + 44)], color=GREEN, arrow=False, sw=1.2, dash=True)
    else:
        b += line([(805, y0 + 95), (805, y0 + 70), (330, y0 + 70)], color=INK, sw=1.6) + text(570, y0 + 64, "only the final result is visible", fs=12, italic=True)
    return b
b = text(20, 22, "(a)", fs=15, bold=True, anchor="start")
b += accel(25, False)
b += text(20, 247, "(b)", fs=15, bold=True, anchor="start")
b += accel(250, True)
figs["sw_obs"] = svg(930, 440, b)

# ------------------------------------------------------------------------------------------------
# 13  timing cost of test logic
b = text(30, 28, "(a)", fs=19, bold=True, anchor="start")
b += '<g transform="translate(0,14)">'
b += ff(40, 60, 60, 50, "FF") + line([(100, 85), (140, 85)])
b += box(140, 60, 200, 50, "Functional logic", fs=18)
b += line([(340, 85), (380, 85)]) + mux(380, 52, 28, 66, fill=AMBER_L, stroke=AMBER) + text(394, 44, "test mux", fs=16, color=AMBER, bold=True)
b += line([(408, 85), (450, 85)]) + ff(450, 60, 60, 50, "FF")
X0, S = 40, 62  # px per ns
segs = [(0.6, GREY, "clk→q"), (5.2, BLUE_L, "logic + wires"), (0.4, AMBER, "mux"), (0.3, GREY, "setup"), (3.5, GREEN_L, "slack")]
x = X0
for d, c, t in segs:
    w = d * S
    b += f'<rect x="{x}" y="175" width="{w}" height="40" fill="{c}" stroke="#FFFFFF" stroke-width="2"/>'
    if w > 40: b += text(x + w / 2, 201, t, fs=16, bold=(t == "slack"), color=GREEN if t == "slack" else INK)
    else:  # small segment: leader line to a label below, mux to the left, setup to the right
        cx = x + w / 2
        dx, anc = {"mux": (-14, "end"), "setup": (14, "start")}.get(t, (0, "middle"))
        b += line([(cx, 217), (cx + dx, 237)], color=AMBER if t == "mux" else INK, sw=1.2, arrow=False)
        b += text(cx + dx * 1.3, 254, t, fs=15, anchor=anc, color=AMBER if t == "mux" else INK, bold=(t == "mux"))
    x += w
b += line([(X0, 160), (x, 160)], sw=1.4, start=True) + text((X0 + x) / 2, 152, "clock period T", fs=17, italic=True)
b += text(680, 190, "the mux uses up", fs=18, italic=True, anchor="start") + text(680, 213, "a little slack", fs=18, italic=True, anchor="start")
b += '</g><g transform="translate(0,48)">'
b += text(30, 278, "(b)", fs=19, bold=True, anchor="start")
b += ff(40, 300, 60, 50, "FF") + line([(100, 325), (130, 325)]) + box(130, 300, 150, 50, "logic part 1", fs=17)
b += line([(280, 325), (310, 325)]) + ff(310, 300, 60, 50, "REG", fill=GREEN_L, stroke=GREEN)
b += line([(370, 325), (400, 325)]) + box(400, 300, 150, 50, "logic part 2", fs=17) + line([(550, 325), (580, 325)]) + ff(580, 300, 60, 50, "FF")
b += text(670, 320, "each half has", fs=18, italic=True, anchor="start") + text(670, 343, "far more slack", fs=18, italic=True, anchor="start")
b += "</g>"
figs["timing"] = svg(880, 420, b)

for k, v in figs.items():
    open(f"{k}.svg", "w").write(v)
print(" ".join(figs))
