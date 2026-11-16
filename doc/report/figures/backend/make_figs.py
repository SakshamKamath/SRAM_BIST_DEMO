"""Backend-chapter figures (SVG). Run: python3 make_figs.py

Reuses the drawing helpers and colours of ../background/make_figs.py.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "..", "background", "make_figs.py")).read()
exec(_src.split("\nL = [")[0])

F = {}
EXT = "#5B6875"

# ================================================================ GPIO loop: chip vs. timing analysis
def tri(x, y, w, h, right=True, fill="#FFFFFF", stroke=INK):
    """buffer triangle with its base at x, pointing right (or left)."""
    tip = x + w if right else x - w
    return f'<path d="M{x} {y-h/2} L{tip} {y} L{x} {y+h/2} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>'


def gpio_panel(oy, sta):
    """sta=False: the chip with out_en = 0 (pad receives). sta=True: what timing analysis sees."""
    Y = lambda y: y + oy
    ON = dict(color=GREEN, sw=2.6)                       # path that carries a signal
    OFF = dict(color="#B8C2CB", sw=2, dash=True)         # path that is switched off
    LOOP = dict(color=RED, sw=2.6)
    o = ""
    # pad with driver and input buffer
    o += box(40, Y(95), 230, 240, "", fill="#FFFFFF", stroke=GREY, rx=8, dash=True)
    o += text(155, Y(322), "GPIO pad", fs=17, bold=True, color=EXT)
    o += f'<rect x="8" y="{Y(203)}" width="26" height="26" rx="3" fill="{GREY}"/>' + text(21, Y(252), "pin", fs=15, color=EXT)
    drv_stroke = GREY if not sta else INK
    o += tri(190, Y(150), 46, 40, right=False, stroke=drv_stroke, fill="#FFFFFF" if sta else "#EEF1F4")
    o += text(167, Y(190), "driver" + ("" if sta else ": off"), fs=14, color=RED if not sta else EXT, italic=True, bold=not sta)
    o += line([(167, Y(115)), (167, Y(136))], color=GREY, sw=1.6) + text(167, Y(110), "out_en" + ("" if sta else " = 0"), fs=13, color=EXT, bold=not sta)
    o += tri(144, Y(282), 46, 40, right=True)
    o += text(167, Y(252), "input buffer", fs=14, color=EXT, italic=True)
    # pin node and input side
    o += line([(90, Y(216)), (34, Y(216))], color=GREY, sw=2, arrow=False)
    up = LOOP if sta else OFF                            # c2p -> driver -> pin
    dn = LOOP if sta else ON                             # pin -> input buffer -> p2c -> mux 0
    o += line([(270, Y(150)), (190, Y(150))], **up)
    o += line([(144, Y(150)), (90, Y(150)), (90, Y(216))], arrow=False, **{k: v for k, v in up.items()})
    o += line([(90, Y(216)), (90, Y(282)), (144, Y(282))], **dn)
    o += dot(90, Y(216), RED if sta else GREEN)
    o += text(278, Y(142), "c2p", fs=14, anchor="start", color=EXT) + text(283, Y(274), "p2c", fs=14, anchor="start", color=EXT)
    # out_en multiplexer
    MX, MY, MW, MH = 400, Y(190), 34, 130
    o += mux(MX, MY, MW, MH)
    o += text(MX + 11, MY + 33, "1", fs=13) + text(MX + 11, MY + 107, "0", fs=13)
    o += line([(190, Y(282)), (MX, Y(282))], **dn)
    o += line([(352, Y(216)), (MX, Y(216))], **(dict(color=GREY, sw=2) if sta else OFF))
    o += text(346, Y(221), "gpio_o", fs=14, anchor="end", color=EXT)
    o += line([(MX + MW / 2, Y(370)), (MX + MW / 2, MY + MH - 12)], color=GREY, sw=2)
    o += text(MX + MW / 2, Y(388), "out_en" + ("" if sta else " = 0"), fs=14, color=EXT, bold=not sta)
    o += text(MX + MW / 2, MY - 10, "out_en mux", fs=14, color=EXT, bold=True)
    # boundary-scan cell and its two loads
    mid = LOOP if sta else ON
    o += line([(MX + MW, Y(255)), (490, Y(255))], **mid)
    o += box(490, Y(225), 140, 60, "Boundary-\nscan cell", fill=TEAL_L, stroke=TEAL, color=TEAL, fs=15, bold=True, sw=2)
    o += line([(630, Y(255)), (690, Y(255))], **mid) + dot(690, Y(255), RED if sta else GREEN)
    o += line([(690, Y(255)), (740, Y(255))], **(dict(color=GREY, sw=2) if sta else ON))
    o += box(740, Y(230), 150, 50, "GPIO input\n(synchroniser)", fill=LIGHT, stroke=GREY, color=EXT, fs=14)
    o += line([(690, Y(255)), (690, Y(70)), (320, Y(70)), (320, Y(150)), (270, Y(150))], **up)
    if sta:
        o += f'<g stroke="{RED}" stroke-width="3.4"><line x1="372" y1="{Y(270)}" x2="388" y2="{Y(294)}"/><line x1="388" y1="{Y(270)}" x2="372" y2="{Y(294)}"/></g>'
        o += text(335, Y(322), "timing disabled", fs=14, color=RED, bold=True)
        o += text(815, Y(302), "also untimed:", fs=13.5, color=EXT, italic=True) + text(815, Y(319), "asynchronous input", fs=13.5, color=EXT, italic=True)
        o += text(505, Y(55), "a closed loop, cut at one pin", fs=14.5, color=RED, bold=True)
        o += text(540, Y(128), "Every connection counts as active.", fs=14, color=INK, italic=True)
    else:
        o += text(505, Y(55), "no signal can go round", fs=14.5, color=GREEN, bold=True)
        o += text(540, Y(120), "The mux passes the pad input, but the driver", fs=14, color=INK, italic=True)
        o += text(540, Y(138), "is off. With out_en = 1 it is the other way round.", fs=14, color=INK, italic=True)
    return o


b = text(10, 26, "(a)", fs=17, bold=True, anchor="start") + text(44, 26, "In the chip, with out_en = 0 (the pin is an input)", fs=16, anchor="start", color=INK)
b += gpio_panel(0, sta=False)
b += text(10, 446, "(b)", fs=17, bold=True, anchor="start") + text(44, 446, "In timing analysis: the value of out_en is ignored", fs=16, anchor="start", color=INK)
b += gpio_panel(420, sta=True)
F["be_gpio_loop"] = svg(900, 820, b)

# ================================================================ GPIO ring and where it is cut (thesis figure)
b = ""
LOOP = dict(color=RED, sw=2.8)
OUT = dict(color=BLUE, sw=2.6)
# pad with driver and input buffer
b += box(40, 70, 220, 230, "", fill="#FFFFFF", stroke=GREY, rx=8, dash=True)
b += text(150, 290, "GPIO pad", fs=19.5, bold=True, color=EXT)
b += f'<rect x="8" y="172" width="26" height="26" rx="3" fill="{GREY}"/>' + text(21, 222, "pin", fs=18.5, color=EXT)
b += tri(185, 115, 44, 38, right=False) + text(163, 150, "driver", fs=17, color=EXT, italic=True)
b += line([(163, 80), (163, 99)], color=GREY, sw=1.6) + text(185, 88, "out_en", fs=16.5, color=EXT, anchor="start")
b += tri(140, 245, 44, 38, right=True) + text(163, 215, "input buffer", fs=17, color=EXT, italic=True)
b += line([(90, 185), (34, 185)], color=GREY, sw=2, arrow=False) + dot(90, 185, RED)
# ring: cell -> c2p -> driver -> pin -> input buffer -> mux input 0
b += line([(640, 225), (680, 225), (680, 40), (300, 40), (300, 115), (185, 115)], **LOOP)
b += line([(141, 115), (90, 115), (90, 185)], color=RED, sw=2.8, arrow=False)
b += line([(90, 185), (90, 245), (140, 245)], **LOOP)
MX, MY, MW, MH = 420, 165, 34, 120
b += line([(184, 245), (300, 245), (300, 260), (MX, 260)], **LOOP)
b += mux(MX, MY, MW, MH) + text(MX + 11, MY + 31, "1", fs=16.5) + text(MX + 11, MY + 99, "0", fs=16.5)
b += text(MX + MW / 2, MY - 10, "out_en mux", fs=17.5, bold=True, color=EXT)
b += line([(MX + MW / 2, 330), (MX + MW / 2, MY + MH - 12)], color=GREY, sw=1.8) + text(MX + MW / 2, 348, "out_en", fs=16.5, color=EXT)
b += line([(MX + MW, 225), (500, 225)], **LOOP)
b += box(500, 195, 140, 60, "Boundary-\nscan cell", fill=TEAL_L, stroke=TEAL, color=TEAL, fs=18.5, bold=True, sw=2)
# cut
b += f'<g stroke="{RED}" stroke-width="3.6"><line x1="383" y1="248" x2="399" y2="272"/><line x1="399" y1="248" x2="383" y2="272"/></g>'
b += text(345, 304, "timing disabled", fs=17.5, color=RED, bold=True)
# output path enters at input 1
b += line([(350, 190), (MX, 190)], **OUT) + text(344, 196, "gpio_o", fs=17.5, anchor="end", color=BLUE, bold=True)
# core input
b += line([(680, 225), (760, 225)], color=GREY, sw=2) + dot(680, 225, RED)
b += box(760, 200, 120, 50, "core\ninput", fill=LIGHT, stroke=GREY, color=EXT, fs=17.5)
# why the ring is harmless
b += text(325, 78, "out_en = 1: the mux ignores input 0", fs=17, color=INK, italic=True, anchor="start")
b += text(325, 102, "out_en = 0: the driver is off", fs=17, color=INK, italic=True, anchor="start")
b += text(325, 126, "→ no signal goes round in the chip", fs=17, color=INK, italic=True, anchor="start")
# legend
LY = 390
b += line([(40, LY), (80, LY)], color=RED, sw=2.8, arrow=False) + text(88, LY + 6, "ring seen by timing analysis", fs=17, anchor="start")
b += line([(400, LY), (440, LY)], color=BLUE, sw=2.6, arrow=False) + text(448, LY + 6, "output path: enters at input 1, stays timed", fs=17, anchor="start")
b += line([(40, LY + 34), (80, LY + 34)], color=GREY, sw=2, arrow=False) + text(88, LY + 40, "pin → core: untimed after the cut (asynchronous input)", fs=17, anchor="start")
F["be_gpio_cut"] = svg(900, 450, b)

for k, v in F.items():
    open(os.path.join(HERE, f"{k}.svg"), "w").write(v)
print("wrote", ", ".join(F))
