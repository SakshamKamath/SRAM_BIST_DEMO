# One click-driven slide on what each test feature costs: the chip diagram starts greyed out, each click
# lights up one feature on it (from croc_chip_postdft.svg) and adds its price tag, relative to the block it
# is part of. The last click gives the total for the chip. Areas from area_data.py (Yosys reports).
# usage: python dft_cost_pptx.py out.pptx      (writes the diagram layers to dft_cost_layers/ next to this file)
import os
import subprocess
import sys
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.oxml.ns import qn
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from area_data import NAND2_UM2, VAD_MACRO_UM2, normal_tot, normal_parts, dft_tot, dft_parts

HERE = os.path.dirname(os.path.abspath(__file__))
LAYERS = os.path.join(HERE, "dft_cost_layers")
TEAL, DARK, GREY = "00897B", "12343B", "6B6B6B"
SANS = "Calibri"

# ---------------------------------------------------------------- helpers (as in vad_obs_pptx.py)
FADE = 250

px = lambda v: Emu(int(v * 9144000 / 1280))                       # design grid: 1280 x 720
fs = lambda v: Pt(v * 0.5625)
slide = None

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

# ---------------------------------------------------------------- numbers
kge = lambda um2: um2 / NAND2_UM2 / 1e3
part = lambda parts, cat, key: sum(a for m, a in parts[cat] if key in m)
bist = {k: part(dft_parts, "March MBIST", key) for k, key in
        (("bank0", "gen_sram_bank[0]"), ("bank1", "gen_sram_bank[1]"), ("vad0", "u_bank_0"), ("vad1", "u_bank_1"))}

banks = (bist["bank0"] + bist["bank1"] + dft_tot["SRAM Bank 1"] + dft_tot["SRAM Bank 2"]
         - normal_tot["SRAM Bank 1"] - normal_tot["SRAM Bank 2"])
vad_bist = bist["vad0"] + bist["vad1"]
vad_regs = dft_tot["User domain (VAD)"] - normal_tot["User domain (VAD)"]
xbar = dft_tot["OBI cuts / JTAG isolation"] - normal_tot["OBI cuts / JTAG isolation"]
orig_total = sum(normal_tot.values())
added = sum(dft_tot.values()) - orig_total     # both include the two VAD frame SRAM macros

# ---------------------------------------------------------------- diagram layers
# 1-based line numbers in croc_chip_postdft.svg of each feature (as in croc_chip_dft_highlight.py)
def lines(*ranges):
    return {n for a, b in ranges for n in range(a, b + 1)}

FEATURES = [  # (key, name, what is counted, added µm², svg lines); cost as % of the original chip
    ("bscan", "Boundary scan", "40 pins", dft_tot["Boundary scan"],
     lines((181, 183), (198, 199), (200, 279), (289, 290), (328, 328))),
    ("mbist", "MBIST: main SRAM", "both banks", banks,
     lines((108, 110), (130, 131), (134, 135), (308, 311))),
    ("vbist", "MBIST: VAD frame SRAM", "both SRAMs", vad_bist,
     lines((165, 166), (169, 170))),
    ("vregs", "VAD debug registers", "", vad_regs,
     lines((159, 160), (178, 180))),
    ("xbar", "Crossbar isolation", "", xbar,
     lines((184, 197), (329, 331))),
]
VIEW_H = 1420                                     # crop off the legend below the chip


def render_layers():
    src = open(os.path.join(HERE, "croc_chip_postdft.svg")).read().splitlines()
    assert src[6] == "</defs>" and src[-1] == "</svg>" and ">Bndscan<" in src[181], "croc_chip_postdft.svg changed"
    head = src[:7]
    head[1] = f'<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="{VIEW_H}" viewBox="0 0 2000 {VIEW_H}">'
    feat = set().union(*(f[-1] for f in FEATURES))
    body = list(enumerate(src[7:-1], start=8))
    grey = ('<filter id="grey"><feColorMatrix type="saturate" values="0"/><feComponentTransfer>'
            + "".join(f'<feFunc{c} type="linear" slope="0.45" intercept="0.55"/>' for c in "RGB")
            + "</feComponentTransfer></filter>")
    os.makedirs(LAYERS, exist_ok=True)
    out = {"base": head[:-1] + [grey, "</defs>", '<g filter="url(#grey)">']
           + [l for n, l in body if n not in feat and n < 312] + ["</g>", "</svg>"]}
    for key, *_, nums in FEATURES:
        out[key] = head + [l.replace("#93005f", "#00897b") for n, l in body if n in nums] + ["</svg>"]
    paths = {}
    for key, svg in out.items():
        p = os.path.join(LAYERS, key)
        open(p + ".svg", "w").write("\n".join(svg) + "\n")
        subprocess.run(["inkscape", p + ".svg", "--export-type=png", f"--export-filename={p}.png",
                        "--export-width=3000"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        paths[key] = p + ".png"
    return paths


# ---------------------------------------------------------------- slide
paths = render_layers()
prs = Presentation()
prs.slide_width, prs.slide_height = Emu(9144000), Emu(5143500)   # 10" x 5.625"
slide = prs.slides.add_slide(prs.slide_layouts[6])

title("Testability for a few percent of the chip")

IX, IY, IH = 24, 82, 600
IW = IH * 2000 / VIEW_H
pics = {k: slide.shapes.add_picture(p, px(IX), px(IY), px(IW), px(IH)) for k, p in paths.items()}
for k, pic in pics.items():
    pic.name = f"Chip {k}"

CX, CW, CH, GAP = IX + IW + 22, 1280 - (IX + IW + 22) - 24, 86, 10
clicks = [[] for _ in range(len(FEATURES) + 1)]
for i, (key, name, what, a, _) in enumerate(FEATURES):
    y = IY + i * (CH + GAP)
    c = clicks[i]
    ev(c, 0, pics[key])
    ev(c, 150, box(f"Card {key}", CX, y, CW, CH, fill="FFFFFF", line="D5D5D5", lw=1,
                       shape=MSO_SHAPE.ROUNDED_RECTANGLE))
    ev(c, 150, box(f"Pct {key}", CX + 8, y, 128, CH, lines=[(f"+{100 * a / orig_total:.1f} %", 34, TEAL, True)],
                       margin=0))
    ev(c, 150, box(f"Text {key}", CX + 140, y + 6, CW - 148, CH - 12, align=PP_ALIGN.LEFT, margin=0,
                       lines=[(name, 17, DARK, True), (f"of the chip  ·  {kge(a):.1f} kGE" + (f"  ·  {what}" if what else ""), 13, GREY)]))

y = IY + len(FEATURES) * (CH + GAP) + 4
ev(clicks[-1], 0, box("Total", CX, y, CW, IY + IH - y, fill=DARK, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                          lines=[("All of it together", 15, "B2DFDB"),
                                 (f"+{100 * added / orig_total:.1f} % of the chip", 30, "FFFFFF", True),
                                 (f"{kge(added):.1f} kGE, incl. {kge(added - sum(f[3] for f in FEATURES)):.1f} kGE of glue logic", 13, "B2DFDB")]))
attach_timing(slide, clicks)

slide.notes_slide.notes_text_frame.text = (
    f"Start: the original chip, greyed out. Each click lights up one test feature in the diagram and shows what it "
    f"adds as a share of the original chip ({kge(orig_total):.1f} kGE: logic and SRAM macros, without IO pads). "
    f"Boundary scan: one cell per signal pad plus its TAP, {kge(dft_tot['Boundary scan']):.1f} kGE, small next to the "
    "pads themselves; lets us test every pin and board connection over JTAG. "
    "March MBIST: a controller per memory that runs the March test at full speed, started by one register write; "
    "about 6 % of each SRAM it tests. "
    "VAD registers: read and drive the VAD internals; on the same netlist they raise the ATPG fault coverage from the "
    "pins from 17 % to 28 %. "
    "Crossbar isolation: scan cells in the crossbar cuts, so the interconnect can be tested on its own from JTAG, and "
    "sub-access, which reaches any memory over JTAG; the largest share because it adds logic to every bit of every cut. "
    f"Last click: everything together is {kge(added):.1f} kGE, {100 * added / orig_total:.1f} % of the original chip "
    f"({kge(orig_total):.1f} kGE, with the plain crossbar cuts).")

prs.save(sys.argv[1])
print("saved", sys.argv[1])
