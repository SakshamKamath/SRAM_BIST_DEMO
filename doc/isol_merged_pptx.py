# One click-driven slide for the crossbar isolation that merges two earlier slides:
# the system view (isolate, shift / update / capture a request and a response, address map, release)
# and the scan-cell view (what the shift and update stages of one cut register hold at each step).
# The right-hand panel zooms into one cut register while the system animation runs.
# usage: python isol_merged_pptx.py out.pptx
import sys
from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

TEAL, PURPLE, AMBER, DARK, RED, GREEN = "00897B", "93005F", "E39B2D", "12343B", "C62828", "2E7D32"
GREY, LIGHT, BLUE, PALE = "9E9E9E", "E0F2F1", "1E5A8C", "F5F5F5"
SANS, MONO = "Calibri", "Consolas"
FADE = 250

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(9144000), Emu(5143500)   # 10" x 5.625"
px = lambda v: Emu(int(v * 9144000 / 1280))                       # design grid: 1280 x 720
fs = lambda v: Pt(v * 0.5625)
slide = None
IMG_DIR = sys.argv[2] if len(sys.argv) > 2 else "/home/sem26h3/Documents/SEM_PROJ/DEMO/doc"

def box(name, x, y, w, h, fill=None, line=None, lw=1.5, lines=(), shape=MSO_SHAPE.RECTANGLE,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=4, dash=False):
    s = slide.shapes.add_shape(shape, px(x), px(y), px(w), px(h))
    s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.15, 10 / min(w, h))
    st = s._element.find(qn("p:style"))
    if st is not None: s._element.remove(st)   # no theme shadow/effects
    if fill: s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(fill)
    else: s.fill.background()
    if line:
        s.line.color.rgb = RGBColor.from_string(line); s.line.width = Pt(lw)
        if dash: s.line.dash_style = 4   # dash
    else: s.line.fill.background()
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", px(margin))
    for k, ln in enumerate(lines):
        text, size, color = ln[:3]
        bold = ln[3] if len(ln) > 3 else False
        font = ln[4] if len(ln) > 4 else SANS
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = text
        r.font.size, r.font.bold, r.font.name = fs(size), bold, font
        r.font.color.rgb = RGBColor.from_string(color)
    return s

def wire(name, x1, y1, x2, y2, color=DARK, lw=2.5, arrow=True, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
    c.name = name
    st = c._element.find(qn("p:style"))
    if st is not None: c._element.remove(st)
    c.line.color.rgb = RGBColor.from_string(color); c.line.width = Pt(lw)
    if dash: c.line.dash_style = 4
    if arrow:
        ln = c.line._get_or_add_ln()
        etree.SubElement(ln, qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    return c

def title(text):
    box("Title", 40, 14, 1200, 50, lines=[(text, 32, DARK, True)], align=PP_ALIGN.LEFT, margin=0)

def caption(name, text):
    return box(name, 0, 628, 1280, 92, fill=DARK, lines=[(s, 22, "FFFFFF") for s in text.split("\n")],
               align=PP_ALIGN.LEFT, margin=40)

def ev(c, t, shp, kind="in"):
    c.append((t, shp, kind))

def attach_timing(sl, clicks):
    ids = [2]
    def nid():
        ids[0] += 1; return ids[0]
    grp = {}                                  # (spid, kind) -> grpId
    def effect(spid, kind, node):
        g = grp.setdefault((spid, kind), 0 if kind == "in" else 1)
        eid, a, b = nid(), nid(), nid()
        tgt = f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        vis = lambda cid, d, v: (f'<p:set><p:cBhvr><p:cTn id="{cid}" dur="1" fill="hold"><p:stCondLst><p:cond delay="{d}"/></p:stCondLst></p:cTn>'
                                 f'{tgt}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                                 f'<p:to><p:strVal val="{v}"/></p:to></p:set>')
        fade = lambda cid, d: (f'<p:animEffect transition="{d}" filter="fade"><p:cBhvr><p:cTn id="{cid}" dur="{FADE}"/>{tgt}</p:cBhvr></p:animEffect>')
        body = vis(a, 0, "visible") + fade(b, "in") if kind == "in" else fade(a, "out") + vis(b, FADE - 1, "hidden")
        cls = "entr" if kind == "in" else "exit"
        return (f'<p:par><p:cTn id="{eid}" presetID="10" presetClass="{cls}" presetSubtype="0" fill="hold" grpId="{g}" nodeType="{node}">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>')

    seq = []
    for c in clicks:
        times = sorted({t for t, _, _ in c})
        outer = nid()
        inner = []
        for gi, t in enumerate(times):
            pid = nid()
            effs = [effect(s.shape_id, k, ("clickEffect" if gi == 0 else "afterEffect") if j == 0 else "withEffect")
                    for j, (_, s, k) in enumerate([x for x in c if x[0] == t])]
            inner.append(f'<p:par><p:cTn id="{pid}" fill="hold"><p:stCondLst><p:cond delay="{t}"/></p:stCondLst>'
                         f'<p:childTnLst>{"".join(effs)}</p:childTnLst></p:cTn></p:par>')
        seq.append(f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>'
                   f'<p:childTnLst>{"".join(inner)}</p:childTnLst></p:cTn></p:par>')
    bld = "".join(f'<p:bldP spid="{s}" grpId="{g}" animBg="1"/>' for (s, _), g in grp.items())
    NS = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
    timing = (f'<p:timing {NS}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
              '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
              + "".join(seq) +
              '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
              '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
              f'</p:childTnLst></p:cTn></p:par></p:tnLst><p:bldLst>{bld}</p:bldLst></p:timing>')
    sl._element.append(etree.fromstring(timing))

def chip(name, x, y, text, color):
    return box(name, x, y, 230, 28, fill=color, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
               lines=[(text, 15, "FFFFFF", True)], margin=0)

# =====================================================================================
# The slide
# =====================================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
title("Crossbar isolation in action")

MGRS = ["Manager 0", "Manager 1", "Manager 2", "Manager 3"]
SUBS = ["Sub 0", "Sub 1", "Sub 2", "Sub 3", "Sub 4"]
MX, MW, MH = 40, 170, 74
my = lambda i: 140 + i * 112
CMX, CW = 222, 30                      # manager-side cut strips
XX, XW, XY, XH = 300, 420, 120, 470    # crossbar
CSX = 732                              # subordinate-side cut strips
SX, SW, SH = 774, 180, 66
sy = lambda j: 132 + j * 94
PX, PW = 980, 270                      # panel
MAPX, MAPW, MAPY, MAPH = 300, 380, 76, 36
mcut = lambda i: (CMX, my(i) - 4, CW, MH + 8)
scut = lambda j: (CSX, sy(j) - 4, CW, SH + 8)
MCX, SCX_ = CMX + CW / 2, CSX + CW / 2

box("Xbar", XX, XY, XW, XH, fill="F4F8FB", line=BLUE, lw=2, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
    lines=[("Crossbar", 24, BLUE, True), ("routes each request by its address", 16, BLUE)],
    anchor=MSO_ANCHOR.BOTTOM, margin=14)
for i, m in enumerate(MGRS):
    box(f"Mgr {i}", MX, my(i), MW, MH, fill="EDE7F6", line=PURPLE, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        lines=[(m, 19, DARK, True)], margin=4)
    box(f"Mgr cut {i}", *mcut(i), fill="FFFFFF", line=TEAL, lw=1.5)
    wire(f"Mgr {i} link", MX + MW, my(i) + MH / 2, CMX, my(i) + MH / 2, GREY, 1.5, arrow=False)
    wire(f"Mgr {i} xlink", CMX + CW, my(i) + MH / 2, XX, my(i) + MH / 2, GREY, 1.5, arrow=False)
for j, s in enumerate(SUBS):
    box(f"Sub {j}", SX, sy(j), SW, SH, fill="E3F2FD", line=BLUE, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        lines=[(s, 18, DARK, True)], margin=4)
    box(f"Sub cut {j}", *scut(j), fill="FFFFFF", line=TEAL, lw=1.5)
    wire(f"Sub {j} xlink", XX + XW, sy(j) + SH / 2, CSX, sy(j) + SH / 2, GREY, 1.5, arrow=False)
    wire(f"Sub {j} link", CSX + CW, sy(j) + SH / 2, SX, sy(j) + SH / 2, GREY, 1.5, arrow=False)
box("Map", MAPX, MAPY, MAPW, MAPH, fill=PALE, line=GREY, lw=1.5,
    lines=[("Address map: built in", 15, DARK, True)], margin=2)

def panel(name, mode, driver, color):
    return box(name, PX, 120, PW, 470, fill="FFFFFF", line=GREY, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
               lines=[("Mode", 13, GREY, True), (mode, 22, color, True), (f"crossbar driven by {driver}", 14, DARK, True)],
               align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, margin=14)
def route(name, i, j, color=AMBER, lw=4):
    return wire(name, CMX + CW, my(i) + MH / 2, CSX, sy(j) + SH / 2, color, lw)
def back(name, j, i, color=GREEN, lw=4):
    return wire(name, CSX, sy(j) + SH / 2, CMX + CW, my(i) + MH / 2, color, lw)
def fill_cut(name, geo, color):
    return box(name, *geo, fill=color, line=TEAL, lw=1.5)
def tag(name, x, y, text, color, w=170):
    return box(name, x, y, w, 26, fill="FFFFFF", line=color, lw=1.2, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
               lines=[(text, 14, color, True)], margin=0)
def mtag(name, i, text, color):
    return tag(name, MX + 10, my(i) + MH + 2, text, color, 150)
def stag(name, j, text, color):
    return tag(name, SX + 30, sy(j) + SH - 6, text, color, 130)

panel("Panel normal", "Normal", "the managers", PURPLE)

# ---- the daisy chain: TDI -> map register -> manager cuts 0..3 -> subordinate cuts 4..0 -> TDO
BOT = 606
CHAIN = []
CHAIN.append(("seg", [(604, 50), (660, 50), (660, MAPY)]))
CHAIN.append(("reg", (MAPX, MAPY, MAPW, MAPH)))
CHAIN.append(("seg", [(MAPX, MAPY + MAPH / 2), (MCX, MAPY + MAPH / 2), (MCX, mcut(0)[1])]))
for i in range(4):
    CHAIN.append(("reg", mcut(i)))
    if i < 3:
        CHAIN.append(("seg", [(MCX, mcut(i)[1] + mcut(i)[3]), (MCX, mcut(i + 1)[1])]))
CHAIN.append(("seg", [(MCX, mcut(3)[1] + mcut(3)[3]), (MCX, BOT), (SCX_, BOT), (SCX_, scut(4)[1] + scut(4)[3])]))
for j in range(4, -1, -1):
    CHAIN.append(("reg", scut(j)))
    if j > 0:
        CHAIN.append(("seg", [(SCX_, scut(j)[1]), (SCX_, scut(j - 1)[1] + scut(j - 1)[3])]))
CHAIN.append(("seg", [(SCX_, scut(0)[1]), (SCX_, 94), (800, 94)]))
CH_TDO = len(CHAIN) - 1
CH_MAP = 1
CH_S4 = next(k for k, (t, g) in enumerate(CHAIN) if t == "reg" and g == scut(4))

def chain_draw(prefix, color, lw, dash, sel=None):
    out = []
    for k, (t, g) in enumerate(CHAIN):
        if sel is not None and k not in sel:
            out.append([]); continue
        if t == "seg":
            pts = g
            out.append([wire(f"{prefix} {k}.{n}", *pts[n], *pts[n + 1], color, lw,
                             arrow=(n == len(pts) - 2), dash=dash) for n in range(len(pts) - 1)])
        else:
            out.append([box(f"{prefix} {k}", *g, fill=None, line=color, lw=lw + 1)])
    return out

def pulse(c, t0, first, last, prefix, dt=90):
    lit = chain_draw(prefix, AMBER, 4, False, set(range(first, last + 1)))
    k_end = t0
    for n, k in enumerate(range(first, last + 1)):
        for s in lit[k]: ev(c, t0 + n * dt, s)
        k_end = t0 + n * dt
    for k in range(first, last + 1):
        for s in lit[k]: ev(c, k_end + 400, s, "out")
    return k_end + 400

# ---- zoom: one cut register, bit by bit (input / shift stage / update stage)
p_iso = panel("Panel iso", "Isolated", "JTAG", TEAL)        # created first so the zoom sits on top of it
ZX, ZW = PX + 14, PW - 28
ZCX, ZCW, ZCG = PX + 82, 40, 5              # cells
ZROW = {"in": 276, "sh": 336, "up": 396}
ZH = 40
zx = lambda k: ZCX + k * (ZCW + ZCG)
zoom_static = [
    box("Zoom head", ZX, 204, ZW, 24, lines=[("Inside one cut register", 15, TEAL, True)], align=PP_ALIGN.LEFT, margin=0),
    box("Zoom rule", ZX, 200, ZW, 2, fill="DDDDDD"),
]
for k, h in enumerate(("valid", "p2", "p1", "p0")):
    zoom_static.append(box(f"Zoom col {k}", zx(k), 258, ZCW, 16, lines=[(h, 12, GREY)], margin=0))
for r, (a, b) in (("in", ("input", "from the bus")), ("sh", ("shift", "on the chain")), ("up", ("update", "drives the bus"))):
    zoom_static.append(box(f"Zoom lab {r}", ZX, ZROW[r], 66, ZH, lines=[(a, 15, DARK, True), (b, 11, GREY)],
                           align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, margin=0))
zarr = {}
for r0, r1 in (("in", "sh"), ("sh", "up")):
    zarr[r1] = wire(f"Zoom arr {r1}", zx(1.5) + ZCW / 2 - 2, ZROW[r0] + ZH, zx(1.5) + ZCW / 2 - 2, ZROW[r1], GREY, 1.5)
    zoom_static.append(zarr[r1])

state = {"rows": {}, "sub": None, "op": None}
def zrow_boxes(name, r, bits, color=GREY, fill="FFFFFF", bold=False, lw=1.2):
    return [box(f"{name} {k}", zx(k), ZROW[r], ZCW, ZH, fill=fill, line=color if color != GREY else "BDBDBD", lw=lw,
                lines=[(str(b), 18, color if color != GREY else "9E9E9E", bold, MONO)], margin=0) for k, b in enumerate(bits)]
def zset(c, t, r, bits, color=GREY, fill="FFFFFF", tagn=""):
    """Show new values in zoom row r at time t (they fade in over the old ones, which then go)."""
    new = zrow_boxes(f"Z {r} {len(clicks)} {t} {tagn}", r, bits, color, fill, color != GREY, 1.6 if color != GREY else 1.2)
    for s in new: ev(c, t, s)
    for s in state["rows"].get(r, []): ev(c, t + FADE, s, "out")
    state["rows"][r] = new
def zsub(c, t, text, color=GREY):
    s = box(f"Zoom sub {len(clicks)} {t}", ZX, 228, ZW, 22, lines=[(text, 14, color, True)], align=PP_ALIGN.LEFT, margin=0)
    if state["sub"] is not None: ev(c, t, state["sub"], "out")
    ev(c, t, s); state["sub"] = s
def zop(c, t, n):
    a, b = OPS[n]
    s = box(f"Zop {len(clicks)} {t}", ZX, 456, ZW, 62, fill="FFF3E0", line=AMBER, lw=2.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            lines=[(a, 18, AMBER, True), (b, 13, DARK, True)], margin=2)
    if state["op"] is not None: ev(c, t, state["op"], "out")
    ev(c, t, s); state["op"] = s
def zhl(c, t, r, color, t_out=None):
    """Outline a whole zoom row (and the arrow into it) for a moment."""
    o = box(f"Zhl {r} {len(clicks)} {t}", zx(0) - 4, ZROW[r] - 4, 4 * ZCW + 3 * ZCG + 8, ZH + 8, line=color, lw=3,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    ev(c, t, o)
    if r in zarr:
        a = wire(f"Zhl arr {r} {len(clicks)} {t}", zx(1.5) + ZCW / 2 - 2, ZROW[r] - 20, zx(1.5) + ZCW / 2 - 2, ZROW[r], color, 3)
        ev(c, t, a); ev(c, t_out if t_out else t + 1500, a, "out")
    ev(c, t_out if t_out else t + 1500, o, "out")

OPS = [("Shift-DR", "one bit per TCK, TDI → TDO"), ("Update-DR", "shift → update, all bits at once"),
       ("Capture-DR", "input → shift, all bits at once")]
REQ = [1, 1, 0, 1]                          # valid + payload of the request
SHIFT_IN = [[1, 0, 0, 0], [0, 1, 0, 0], [1, 0, 1, 0], [1, 1, 0, 1]]     # bits enter at valid and move toward p0
SHIFT_OUT = [[0, 1, 1, 0], [0, 0, 1, 1], [0, 0, 0, 1], [0, 0, 0, 0]]    # captured bits leave toward TDO

caption("Caption 0", "The crossbar connects managers (core, debug, …) to subordinates (memories, peripherals).\n"
                     "Each link has a cut register (teal). Click to follow a transaction.")
clicks = []
def click():
    clicks.append([]); return clicks[-1]

# 1: normal transaction
c = click()
r1 = route("Route normal", 2, 3, PURPLE)
ev(c, 0, r1)
ev(c, 0, caption("Caption 1", "Normal mode: manager 2 reads from subordinate 3 through the crossbar.\n"
                              "If this fails on silicon: is the bug in the manager, the crossbar or the memory?"))

# 2: isolate, the chain appears, the zoom opens on an empty cut
c = click()
ev(c, 0, r1, "out")
iso_cuts = [fill_cut(f"Iso mgr cut {i}", mcut(i), LIGHT) for i in range(4)] + \
           [fill_cut(f"Iso sub cut {j}", scut(j), LIGHT) for j in range(5)]
for s in iso_cuts: ev(c, 0, s)
waits = [mtag(f"Wait {i}", i, "waits", RED) for i in range(4)]
for s in waits: ev(c, 300, s)
chain = [s for el in chain_draw("Chain", AMBER, 2, True) for s in el]
for k, s in enumerate(chain): ev(c, 500 + k * 25, s)
tdi = box("TDI", 540, 36, 62, 28, lines=[("TDI", 17, AMBER, True)], align=PP_ALIGN.RIGHT, margin=2)
tdo = box("TDO", 802, 80, 70, 28, lines=[("TDO", 17, AMBER, True)], align=PP_ALIGN.LEFT, margin=2)
ev(c, 500, tdi); ev(c, 500 + len(chain) * 25, tdo)
ev(c, 0, p_iso)
for s in zoom_static: ev(c, 300, s)
for r in ("in", "sh", "up"): zset(c, 300, r, [0, 0, 0, 0])
zsub(c, 300, "every cut: a scan cell per bit")
ev(c, 0, caption("Caption 2", "Isolation: managers wait, subordinates see nothing, the crossbar runs on the JTAG clock.\n"
                              "Every cut register is a row of scan cells: a shift stage on the chain, an update stage on the bus."))

# 3: Shift-DR, a request lands in manager 3's cut, bit by bit
c = click()
zsub(c, 0, "manager 3's cut", PURPLE)
zop(c, 0, 0)
t_end = pulse(c, 0, 0, CH_TDO, "Shift a")
zhl(c, 0, "sh", AMBER, t_out=4 * 450 + 300)
for n, bits in enumerate(SHIFT_IN):
    zset(c, 300 + n * 450, "sh", bits, AMBER, "FFF3E0", tagn=f"f{n}")
inj = fill_cut("Inject m3", mcut(3), AMBER)
inj_t = tag("Inject tag", 24, my(3) + MH + 30, "request loaded", AMBER, 150)
ev(c, t_end, inj); ev(c, t_end, inj_t)
ev(c, 0, caption("Caption 3", "Shift-DR: bits move along the chain, one place per TCK. When it stops, manager 3's cut holds\n"
                              "a request (valid = 1 + payload) in its shift stage; the bus does not see it yet."))

# 4: Update-DR, copied to the update stage, driven for one TCK
c = click()
zop(c, 0, 1)
zhl(c, 0, "up", AMBER)
zset(c, 200, "up", REQ, AMBER, "FFF3E0")
r2 = route("Route test", 3, 4)
ev(c, 700, r2)
ev(c, 0, caption("Caption 4", "Update-DR: all shift-stage bits move to the update stage at once, and manager 3's cut drives\n"
                              "the request into the crossbar for exactly one TCK. The crossbar routes it toward subordinate 4."))

# 5: Capture-DR, subordinate 4's cut records it
c = click()
zsub(c, 0, "subordinate 4's cut", BLUE)
for r in ("in", "sh", "up"): zset(c, 0, r, [0, 0, 0, 0])
zop(c, 0, 2)
zset(c, 300, "in", REQ, GREEN, "E8F5E9")
zhl(c, 800, "sh", GREEN)
zset(c, 1000, "sh", REQ, GREEN, "E8F5E9")
got4 = fill_cut("Got s4", scut(4), GREEN)
got4_t = stag("Got s4 tag", 4, "captured", GREEN)
ev(c, 1000, got4); ev(c, 1000, got4_t)
zeros = [stag(f"Zero s{j}", j, "nothing", GREY) for j in range(4)]
for s in zeros: ev(c, 1000, s)
ev(c, 0, caption("Caption 5", "Capture-DR: every subordinate-side cut copies its input into the shift stage at once.\n"
                              "Only subordinate 4's cut holds the request; the other cuts saw nothing."))

# 6: Shift-DR, read the result out at TDO
c = click()
for s in [r2] + zeros: ev(c, 0, s, "out")
zop(c, 0, 0)
t_end = pulse(c, 0, CH_S4, CH_TDO, "Shift b", dt=140)
zhl(c, 0, "sh", AMBER, t_out=4 * 450 + 300)
for n, bits in enumerate(SHIFT_OUT):
    zset(c, 300 + n * 450, "sh", bits, AMBER, "FFF3E0", tagn=f"o{n}")
zsub(c, 4 * 450 + 300, "read at TDO: 1101 ✓", GREEN)
read_t = tag("Read tag", 872, 66, "Sub 4 got it ✓", GREEN, 100)
ev(c, t_end, read_t)
ev(c, 0, caption("Caption 6", "Shift-DR again: the captured bits leave at TDO while the next pattern comes in at TDI.\n"
                              "JTAG reads: the request reached subordinate 4, the one its address belongs to."))

# 7: response, same three steps the other way
c = click()
for s in (inj, inj_t, got4, got4_t, read_t): ev(c, 0, s, "out")
zsub(c, 0, "same three steps, other way", GREY)
for r in ("in", "sh", "up"): zset(c, 0, r, [0, 0, 0, 0])
rsp4 = fill_cut("Rsp s4", scut(4), AMBER)
rsp4_t = stag("Rsp s4 tag", 4, "response", AMBER)
zop(c, 0, 0); ev(c, 300, rsp4); ev(c, 300, rsp4_t)
zop(c, 1100, 1)
rb = back("Route back", 4, 3)
ev(c, 1300, rb)
zop(c, 2200, 2)
gotm3 = fill_cut("Got m3", mcut(3), GREEN)
gotm3_t = tag("Got m3 tag", 24, my(3) + MH + 30, "response ✓", GREEN, 150)
ev(c, 2400, gotm3); ev(c, 2400, gotm3_t)
ev(c, 0, caption("Caption 7", "The response is tested the same way: shift it into subordinate 4's cut, update, then capture.\n"
                              "It returns only to manager 3's cut, the manager that asked. No core, software or memory involved."))

# 8: a different address map, shifted in from TDI
c = click()
for s in (rsp4, rsp4_t, rb, gotm3, gotm3_t): ev(c, 0, s, "out")
zsub(c, 0, "the map register is scan cells too", GREY)
zop(c, 0, 0)
t_end = pulse(c, 0, 0, CH_MAP, "Shift c", dt=250)
map_j = box("Map jtag", MAPX, MAPY, MAPW, MAPH, fill="FFF3E0", line=AMBER, lw=2.5,
            lines=[("Address map: from JTAG (changed)", 15, AMBER, True)], margin=2)
ev(c, t_end, map_j)
inj2 = fill_cut("Inject m3 b", mcut(3), AMBER)
inj2_t = tag("Inject tag b", 24, my(3) + MH + 30, "same request", AMBER, 150)
ev(c, t_end, inj2); ev(c, t_end, inj2_t)
zop(c, t_end + 700, 1)
r3 = route("Route new map", 3, 3)
ev(c, t_end + 900, r3)
zop(c, t_end + 1600, 2)
got3 = fill_cut("Got s3", scut(3), GREEN)
got3_t = stag("Got s3 tag", 3, "captured ✓", GREEN)
ev(c, t_end + 1800, got3); ev(c, t_end + 1800, got3_t)
ev(c, 0, caption("Caption 8", "The address map is the first register in the chain. Shift in a changed map and the same request\n"
                              "now goes where the new map says: check a suspected decoding error without new silicon."))

# 9: release
c = click()
zrest = [state["sub"], state["op"]] + [s for r in state["rows"].values() for s in r] + zoom_static
for s in [map_j, inj2, inj2_t, r3, got3, got3_t, tdi, tdo] + iso_cuts + waits + chain + zrest:
    ev(c, 0, s, "out")
ev(c, 0, panel("Panel exit", "Normal", "the managers", PURPLE))
r6 = route("Route after", 2, 3, PURPLE)
ev(c, 600, r6)
ev(c, 0, caption("Caption 9", "Leaving isolation (BYPASS) reopens the cuts and restores the built-in map.\n"
                              "The system runs as before; the test leaves nothing behind."))
attach_timing(slide, clicks)
slide.notes_slide.notes_text_frame.text = (
    f"{len(clicks)} clicks. The right panel zooms into one cut register: each bit is a scan cell with a shift stage "
    "(on the JTAG chain) and an update stage (drives the bus); the input row is what the bus delivers. "
    "Click 3: Shift-DR moves the request bits in one place per TCK (valid enters first and moves toward p0). "
    "Click 4: Update-DR copies the shift stage into the update stage at once; it drives req + payload for exactly one "
    "TCK, then req drops, so the request is sent only once. Click 5: Capture-DR copies the input row of every "
    "subordinate-side cut into its shift stage at once. Click 6: Shift-DR reads that out at TDO while the next pattern "
    "comes in, so one scan reads the last step and loads the next. "
    "Croc mapping: managers 0-3 = user, debug, core data, core instruction; subordinates 0-4 = error, peripherals, "
    "user/VAD, SRAM bank 0, SRAM bank 1. Real cuts hold a request (A) and a response (R) cell, each payload + valid; "
    "the zoom shows 4 bits. tb_croc_chip +obi_jtag_test: 23 of 23 checks pass.")
prs.save(sys.argv[1])
print(len(clicks), "clicks,", len(slide.shapes), "shapes")
