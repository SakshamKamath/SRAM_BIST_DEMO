# One-slide, click-driven PowerPoint animation of the March MSS (18N) MBIST run.
# 8-word SRAM where two bits of word 5 are stuck at 0, built from native shapes
# with entrance/exit animations: each click plays one step, sweeps run automatically.
# Slide 1 is a click-through table of the fault classes each part of March MSS targets.
# usage: python march_pptx.py out.pptx
import sys
from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

N, FAULT = 8, 5
FAULT_BITS = (4, 3)             # adjacent stuck-at-0 bits of word FAULT (bit 7 = leftmost character)
TEAL, PURPLE, AMBER, DARK, RED, GREEN = "00897B", "93005F", "E39B2D", "12343B", "C62828", "2E7D32"
GREY, LIGHT, ONEF, ZEROF, BADF = "9E9E9E", "E0F2F1", "B2DFDB", "F5F5F5", "FFEBEE"
ONES, ZEROS = "1" * 8, "0" * 8
BADPOS = {7 - b for b in FAULT_BITS}                              # character positions of the faulty bits
def stored(a, v):
    """What word a holds after writing v."""
    return "".join("0" if a == FAULT and p in BADPOS else ch for p, ch in enumerate(v))
def bits(v, col=None):
    """Runs for a word, with the faulty bit positions in red."""
    return [(ch, RED if p in BADPOS else col, p in BADPOS) for p, ch in enumerate(v)]
SANS, MONO = "Calibri", "Consolas"
STEP, FADE = 420, 200           # ms per address during a sweep, fade duration

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(9144000), Emu(5143500)   # 10" x 5.625"
slide = prs.slides.add_slide(prs.slide_layouts[6])
px = lambda v: Emu(int(v * 9144000 / 1280))                       # design grid: 1280 x 720
fs = lambda v: Pt(v * 0.5625)

def box(name, x, y, w, h, fill=None, line=None, lw=1.5, lines=(), shape=MSO_SHAPE.RECTANGLE,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=4):
    s = slide.shapes.add_shape(shape, px(x), px(y), px(w), px(h))
    s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.15, 10 / min(w, h))
    st = s._element.find(qn("p:style"))
    if st is not None: s._element.remove(st)   # no theme shadow/effects
    if fill: s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = RGBColor.from_string(line); s.line.width = Pt(lw)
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
        for txt, col, b in (text if isinstance(text, list) else [(text, color, bold)]):
            r = p.add_run(); r.text = txt
            r.font.size, r.font.bold, r.font.name = fs(size), b or bold, font
            r.font.color.rgb = RGBColor.from_string(col or color)
    return s

# ---------- static layout ----------
box("Title", 40, 14, 1000, 50, lines=[("March MSS (18N) MBIST on an 8-word SRAM", 32, DARK, True)],
    align=PP_ALIGN.LEFT, margin=0)
ELEMS = [("⇕", ["w0"]), ("⇑", ["r0", "r0", "w1", "w1"]), ("⇑", ["r1", "r1", "w0", "w0"]),
         ("⇓", ["r0", "r0", "w1", "w1"]), ("⇓", ["r1", "r1", "w0", "w0"]), ("⇕", ["r0"])]
EX0, EY0, EW, EH, EG = 40, 78, 190, 92, 12
for i, (dr, ops) in enumerate(ELEMS):
    x = EX0 + i * (EW + EG)
    box(f"Elem M{i}", x, EY0, EW, EH, fill="FFFFFF", line=GREY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    box(f"Elem M{i} name", x + 8, EY0 + 4, 120, 36, lines=[(f"M{i}  {dr}", 22, DARK, True)], align=PP_ALIGN.LEFT, margin=2)
    cw = 40
    ox = x + (EW - len(ops) * cw - (len(ops) - 1) * 4) / 2
    for k, op in enumerate(ops):
        box(f"Elem M{i} op{k}", ox + k * (cw + 4), EY0 + 48, cw, 30, fill="FFFFFF", line=GREY, lw=1,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[(op, 18, DARK, True, MONO)], margin=0)

MX, MY, MW, RH = 150, 212, 240, 48
box("SRAM label", MX, MY - 36, 300, 30, lines=[("SRAM (word = 8 bits)", 18, DARK)], align=PP_ALIGN.LEFT, margin=0)
init = [stored(a, "".join("01"[(a * 7 + b) % 3 == 0] for b in range(8))) for a in range(N)]
def cell(name, a, v, line=GREY, lw=1):
    fill = ONEF if v == ONES else ZEROF if v == ZEROS or a != FAULT else BADF
    return box(name, MX, MY + a * RH + 4, MW, RH - 8, fill=fill, line=line, lw=lw,
               lines=[(bits(v) if a == FAULT else v, 24, DARK, False, MONO)], margin=0)
for a in range(N):
    box(f"Addr {a}", MX - 110, MY + a * RH, 100, RH, lines=[(f"addr {a}", 18, DARK)], align=PP_ALIGN.RIGHT, margin=0)
    cell(f"Word {a}", a, init[a], RED if a == FAULT else GREY, 2.5 if a == FAULT else 1)
box("SAF0 badge", 0, MY + FAULT * RH + 3, 76, RH - 6, fill=RED, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
    lines=[("2 bits", 16, "FFFFFF", True), ("SAF0", 16, "FFFFFF", True)], margin=0)

PX, PY, PW, PH = 654, 206, 290, 250
def panel(name, lines):
    return box(name, PX, PY, PW, PH, fill="FFFFFF", line=GREY, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
               lines=lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, margin=16)
panel("Panel intro", [("Before the run", 24, TEAL, True), ("", 10, DARK),
                      ("Word 5: two adjacent bits stuck at 0 (red).", 20, DARK), ("", 10, DARK),
                      ("Each read checks the whole word.", 20, DARK)])

QX, QY = 970, 212
box("Log label", QX, QY - 36, 280, 30, lines=[("Failing-address log (4 entries)", 18, DARK)], align=PP_ALIGN.LEFT, margin=0)
for k in range(4):
    box(f"Log slot {k}", QX, QY + k * 52, 250, 44, fill="FAFAFA", line=GREY)
SY = QY + 4 * 52 + 20
FLAGS = [("busy", TEAL), ("done_o", TEAL), ("fail_o", RED)]
def flag(k, val, name):
    nm, col = FLAGS[k]
    return box(name, QX + k * 86, SY, 78, 56, fill=col if val else "FAFAFA", line=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
               lines=[(nm, 17, "FFFFFF" if val else col), (str(val), 19, "FFFFFF" if val else col, True, MONO)], margin=0)
for k in range(3):
    flag(k, 0, f"Flag {FLAGS[k][0]} 0")

def caption(name, text):
    return box(name, 0, 628, 1280, 92, fill=DARK, lines=[(s, 22, "FFFFFF") for s in text.split("\n")],
               align=PP_ALIGN.LEFT, margin=40)
caption("Caption intro", "8-word SRAM, 6 March elements, 18 operations per word (144 in total).\nClick to start the test.")

# ---------- animation timeline ----------
clicks = []          # each click: list of (time_ms, shape, "in" | "out")
def click():
    clicks.append([]); return clicks[-1]
def ev(c, t, shp, kind="in"):
    c.append((t, shp, kind))

ELEM_PANEL = [
    ("M0  ⇕(w0)", "Initialise to 0."),
    ("M1  ⇑(r0,r0,w1,w1)", "Read 0 twice, write 1 twice."),
    ("M2  ⇑(r1,r1,w0,w0)", "Read 1 twice, write 0 twice."),
    ("M3  ⇓(r0,r0,w1,w1)", "As M1, going down."),
    ("M4  ⇓(r1,r1,w0,w0)", "As M2, going down."),
    ("M5  ⇕(r0)", "Every word must read 0."),
]
ELEM_CAP = [
    "M0 ⇕(w0): initialise the whole SRAM to 0.",
    "M1 ⇑(r0,r0,w1,w1): double reads catch read-destructive faults,\ndouble writes catch write-disturb faults.",
    "M2 ⇑(r1,r1,w0,w0): every word should now read all 1s.",
    "M3 ⇓(r0,r0,w1,w1): repeating the test going down catches coupling faults\nbetween neighbouring cells.",
    "M4 ⇓(r1,r1,w0,w0): second check for all 1s, going down.",
    "M5 ⇕(r0): final read, every word must hold 0.",
]
def elem_panel(e, tag=""):
    t, d = ELEM_PANEL[e]
    return panel(f"Panel M{e}{tag}", [(f"Element M{e}", 24, TEAL, True), (t.split("  ")[1], 20, DARK, True, MONO),
                                      ("", 10, DARK), (d, 20, DARK), ("", 10, DARK),
                                      ("addresses " + ("7 → 0" if "⇓" in t else "0 → 7"), 20, DARK)])

state = {"cur": None, "hl": None, "mem": list(init)}
def step_tag(e, a):
    ops = ELEMS[e][1]
    reads = [o for o in ops if o[0] == "r"]
    writes = [o for o in ops if o[0] == "w"]
    bad_read = a == FAULT and any(o == "r1" for o in reads)
    lost = a == FAULT and "w1" in writes          # only the faulty bits lose the write
    txt = ""
    if reads:
        txt = " ".join(reads) + (" ✗" if bad_read else " ✓")
    if writes:
        txt += ("  " if reads else "") + " ".join(writes) + (" partial" if lost else "")
    return txt, RED if (bad_read or lost) else DARK

def sweep(c, t, e, addrs, defer=None):
    """Pointer frame + op tag walk over addrs; written values appear as overlays.
    The write at address `defer` is not shown; it is returned so a later click can show it."""
    ops = ELEMS[e][1]
    wval = ONES if "w1" in ops else (ZEROS if "w0" in ops else None)
    for a in addrs:
        if state["cur"]:
            for s in state["cur"]: ev(c, t, s, "out")
        if wval is not None and state["mem"][a] != stored(a, wval):
            v = stored(a, wval)
            ov = cell(f"M{e} word {a} := {v}", a, v, RED if a == FAULT else GREY, 2.5 if a == FAULT else 1)
            if a == defer: state["deferred"] = ov
            else: ev(c, t + 150, ov)
            state["mem"][a] = v
        fr = box(f"M{e} ptr {a}", MX - 4, MY + a * RH + 1, MW + 8, RH - 2, line=AMBER, lw=3.5)
        txt, col = step_tag(e, a)
        tg = box(f"M{e} tag {a}", MX + MW + 12, MY + a * RH + 8, 250, RH - 16, fill="FFFFFF", line=AMBER, lw=1,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[(txt, 16, col, True, MONO)], margin=0)
        ev(c, t, fr); ev(c, t, tg)
        state["cur"] = (fr, tg)
        t += STEP
    return t

def finish(c, t, e, ok):
    for s in state["cur"]: ev(c, t, s, "out")
    state["cur"] = None
    x = EX0 + e * (EW + EG)
    ev(c, t, box(f"M{e} result", x + EW - 44, EY0 + 4, 36, 36, lines=[("✓" if ok else "✗", 24, GREEN if ok else RED, True)], margin=0))

def start_elem(c, e, extra_panel=None):
    if state["hl"]: ev(c, 0, state["hl"], "out")
    x = EX0 + e * (EW + EG)
    hl = box(f"M{e} highlight", x - 2, EY0 - 2, EW + 4, EH + 4, line=TEAL, lw=4, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    state["hl"] = hl
    ev(c, 0, hl); ev(c, 0, elem_panel(e)); ev(c, 0, caption(f"Caption M{e}", ELEM_CAP[e]))
    return 600

def log_push(c, t, k, e):
    ev(c, t, box(f"Log entry {k}", QX, QY + k * 52, 250, 44, fill="FDE4EC", line=PURPLE,
                 lines=[(f"addr 5  (M{e})", 19, PURPLE, True, MONO)], margin=0))

# click 1: M0
c = click(); t = start_elem(c, 0); ev(c, 0, flag(0, 1, "Flag busy 1"))
finish(c, sweep(c, t, 0, range(N)), 0, True)

# M1: stop at the lost write
c = click(); t = start_elem(c, 1); sweep(c, t, 1, range(FAULT + 1))
c = click()
ev(c, 0, panel("Panel M1 lost", [("Write partly lost", 24, RED, True), ("", 10, DARK), ("addr 5   op w1", 20, DARK, True, MONO),
                                 ("write  11111111", 20, DARK, False, MONO), ([("stored ", None, False)] + bits(stored(FAULT, ONES)), 20, DARK, False, MONO),
                                 ("", 10, DARK), ("Not flagged yet.", 20, DARK)]))
ev(c, 0, caption("Caption M1 lost", "Two adjacent bits of word 5 are stuck at 0, so they silently ignore the write of 1.\nThe reads of 0 before it still pass: a stuck-at-0 bit reads 0 correctly."))
c = click(); ev(c, 0, elem_panel(1, " again")); ev(c, 0, caption("Caption M1 again", ELEM_CAP[1]))
finish(c, sweep(c, 300, 1, range(FAULT + 1, N)), 1, True)

# M2: first detection
c = click(); t = start_elem(c, 2); sweep(c, t, 2, range(FAULT + 1), defer=FAULT)
c = click()
ev(c, 0, panel("Panel M2 mismatch", [("MISMATCH", 24, RED, True), ("", 10, DARK), ("addr 5   op r1", 20, DARK, True, MONO),
                                     ([("read     ", None, False)] + bits(stored(FAULT, ONES)), 20, DARK, False, MONO),
                                     ("expected 11111111", 20, DARK, False, MONO), ("", 10, DARK),
                                     ("Detected in M2.", 20, DARK)]))
ev(c, 0, caption("Caption M2 mismatch", f"Read of word 5 returns {stored(FAULT, ONES)} where 11111111 is expected:\nthe two faulty bits are enough for the whole word to fail."))
c = click()
log_push(c, 0, 0, 2); ev(c, 0, flag(2, 1, "Flag fail_o 1"))
ev(c, 0, caption("Caption M2 push", "Address 5 is written to the failing-address log and fail_o goes high. The second r1 fails too,\nbut each address is logged only once per element (read_logged)."))
c = click(); ev(c, 0, elem_panel(2, " again")); ev(c, 0, caption("Caption M2 again", ELEM_CAP[2])); ev(c, 0, state["deferred"])
finish(c, sweep(c, 300, 2, range(FAULT + 1, N)), 2, False)

# M3: full sweep, the lost write is shown in the tag only
c = click(); t = start_elem(c, 3)
finish(c, sweep(c, t, 3, range(N - 1, -1, -1)), 3, True)

# M4: second detection, going down
c = click(); t = start_elem(c, 4); sweep(c, t, 4, range(N - 1, FAULT - 1, -1), defer=FAULT)
c = click()
ev(c, 0, panel("Panel M4 mismatch", [("MISMATCH", 24, RED, True), ("", 10, DARK), ("addr 5   op r1", 20, DARK, True, MONO),
                                     ([("read     ", None, False)] + bits(stored(FAULT, ONES)), 20, DARK, False, MONO),
                                     ("expected 11111111", 20, DARK, False, MONO), ("", 10, DARK),
                                     ("Detected again in M4.", 20, DARK)]))
log_push(c, 0, 1, 4)
ev(c, 0, caption("Caption M4 mismatch", "Same fault, found again in M4: address 5 gets a second log entry."))
c = click(); ev(c, 0, elem_panel(4, " again")); ev(c, 0, caption("Caption M4 again", ELEM_CAP[4])); ev(c, 0, state["deferred"])
finish(c, sweep(c, 300, 4, range(FAULT - 1, -1, -1)), 4, False)

# M5
c = click(); t = start_elem(c, 5)
finish(c, sweep(c, t, 5, range(N)), 5, True)

# summary
c = click()
ev(c, 0, state["hl"], "out")
ev(c, 0, flag(0, 0, "Flag busy 0")); ev(c, 0, flag(1, 1, "Flag done_o 1"))
ev(c, 0, panel("Panel summary", [("Run complete", 24, TEAL, True), ("144 operations = 18N", 20, DARK), ("", 10, DARK),
                                 ("Log: addr 5 (M2, M4)", 20, PURPLE), ("", 10, DARK),
                                 ("No fault: empty log", 20, DARK)]))
ev(c, 0, caption("Caption summary", "Software (or JTAG) reads STATUS, then reads the log out through the ERRADDR registers\n"
                                    "in SoC Regs to get the failing addresses. A full log stops the run (ERR_ABORT)."))

# ---------- timing XML ----------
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

attach_timing(slide, clicks)

slide.notes_slide.notes_text_frame.text = (
    f"{len(clicks)} clicks. Sweeps play by themselves after a click; the run pauses at the fault so you can explain it. "
    "March MSS: {⇕(w0); ⇑(r0,r0,w1,w1); ⇑(r1,r1,w0,w0); ⇓(r0,r0,w1,w1); ⇓(r1,r1,w0,w0); ⇕(r0)} = 18N. "
    f"Adjacent bits {FAULT_BITS[0]} and {FAULT_BITS[1]} of word 5 are stuck at 0: they ignore the w1 writes, so word 5 reads {stored(FAULT, ONES)} instead of 11111111 and the r1 reads in M2 and M4 fail. Each failing address is logged "
    "once per element in the 4-entry failing-address log and fail_o goes high. Software or JTAG then reads STATUS and reads out the log "
    "through the ERRADDR registers in SoC Regs. Use Back (left arrow) to step backwards.")
# ---------- slide 1: fault classes per part of March MSS ----------
anim_slide = slide
slide = prs.slides.add_slide(prs.slide_layouts[6])
box("Title", 40, 14, 1200, 50, lines=[("What each part of March MSS catches", 32, DARK, True)],
    align=PP_ALIGN.LEFT, margin=0)
for i, (dr, ops) in enumerate(ELEMS):
    x = EX0 + i * (EW + EG)
    box(f"Elem M{i}", x, EY0, EW, EH, fill="FFFFFF", line=GREY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    box(f"Elem M{i} name", x + 8, EY0 + 4, 120, 36, lines=[(f"M{i}  {dr}", 22, DARK, True)], align=PP_ALIGN.LEFT, margin=2)
    ox = x + (EW - len(ops) * 40 - (len(ops) - 1) * 4) / 2
    for k, op in enumerate(ops):
        box(f"Elem M{i} op{k}", ox + k * 44, EY0 + 48, 40, 30, fill="FFFFFF", line=GREY, lw=1,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[(op, 18, DARK, True, MONO)], margin=0)

def chip_hl(name, e, k):
    ops = ELEMS[e][1]
    x = EX0 + e * (EW + EG) + (EW - len(ops) * 40 - (len(ops) - 1) * 4) / 2 + k * 44
    return box(name, x - 4, EY0 + 44, 48, 38, line=AMBER, lw=3.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
def elem_hl(name, e):
    return box(name, EX0 + e * (EW + EG) - 3, EY0 - 3, EW + 6, EH + 6, line=AMBER, lw=3.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE)

C1, C2, C3 = (40, 236), (276, 676), (952, 288)          # (x, width) of the three columns
TY, HH, RH2 = 186, 34, 52
for (x, w), t in zip((C1, C2, C3), ("Part of the test", "Faults it targets", "Injected in our simulation")):
    box(f"Head {t}", x, TY, w, HH, fill=DARK, lines=[(t, 18, "FFFFFF", True)], align=PP_ALIGN.LEFT, margin=10)

ROWS = [
    ("M0 ⇕(w0)", "Puts every cell in a known state; detects nothing on its own.", "—", None,
     [("chip", 0, 0)]),
    ("1st read (r0 / r1)", "Stuck-at (SAF), transition faults (TF) left by the previous write, "
     "read-destructive (RDF) and incorrect-read (IRF) faults.",
     "SAF0, SAF1 (Croc, --mbist-fault); RDF (tb_march_bist_top)", GREEN,
     [("chip", e, 0) for e in range(1, 6)]),
    ("2nd read (r0 / r1)", "Deceptive read-destructive (DRDF): the 1st read returns the right value "
     "but flips the cell, so only the 2nd read sees it.", "Not injected (DRDF mask exists, unused)", GREY,
     [("chip", e, 1) for e in range(1, 5)]),
    ("1st write (w1 / w0)", "Transition write (0→1 or 1→0): sensitises up and down transition faults, "
     "caught by the next read.", "TF 0→1 (tb_march_bist_top)", GREEN,
     [("chip", e, 2) for e in range(1, 5)]),
    ("2nd write (w1 / w0)", "Non-transition write (same value again): sensitises write-destructive "
     "faults (WDF), caught by the next read.", "Not injected (WDF mask exists, unused)", GREY,
     [("chip", e, 3) for e in range(1, 5)]),
    ("⇑ then ⇓ order", "Two-cell coupling faults with the aggressor below (⇑) or above (⇓) the victim: "
     "CFst, CFds, CFtr, CFwd, CFrd, CFdrd, CFir.", "Not injected (CF masks exist, unused)", GREY,
     [("elem", e) for e in range(1, 5)]),
    ("M5 ⇕(r0)", "Final read: catches faults sensitised by the last w0 of M4.", "—", None,
     [("chip", 5, 0)]),
]
fclicks, prev = [], []
for r, (pat, catches, sim, simc, hls) in enumerate(ROWS):
    y = TY + HH + r * RH2
    bg = "FFFFFF" if r % 2 == 0 else "F5F5F5"
    c = []; fclicks.append(c)
    for s in prev: ev(c, 0, s, "out")
    ev(c, 0, box(f"Row {r} part", *C1[:1], y, C1[1], RH2, fill=bg, line="E0E0E0", lw=0.75,
                 lines=[(pat, 19, TEAL, True)], align=PP_ALIGN.LEFT, margin=10))
    ev(c, 0, box(f"Row {r} faults", C2[0], y, C2[1], RH2, fill=bg, line="E0E0E0", lw=0.75,
                 lines=[(catches, 17, DARK)], align=PP_ALIGN.LEFT, margin=10))
    ev(c, 0, box(f"Row {r} sim", C3[0], y, C3[1], RH2, fill=bg, line="E0E0E0", lw=0.75,
                 lines=[(sim, 16, simc or GREY, simc == GREEN)], align=PP_ALIGN.LEFT, margin=10))
    prev = [chip_hl(f"Row {r} hl {k}", h[1], h[2]) if h[0] == "chip" else elem_hl(f"Row {r} hl {k}", h[1])
            for k, h in enumerate(hls)]
    for s in prev: ev(c, 0, s)
c = []; fclicks.append(c)
for s in prev: ev(c, 0, s, "out")
ev(c, 0, box("Caveats", 40, TY + HH + 7 * RH2 + 6, 1200, 50, lines=[
    ("Caveats: our controller writes solid all-0 / all-1 words, so coupling between bits of the same word is not fully covered. "
     "The coverage claim comes from the paper; only the green faults were injected in simulation.", 16, RED)],
    align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, margin=0))
box("Credit", 0, 628, 1280, 92, fill=DARK, lines=[
    ("March MSS (18N) covers all unlinked static faults in RAMs. Algorithm by G. Harutyunyan, V. A. Vardanian and Y. Zorian,", 18, "FFFFFF"),
    ("“Minimal March Tests for Unlinked Static Faults in Random Access Memories”, Proc. IEEE VLSI Test Symposium (VTS), 2005.", 18, "FFFFFF", False)],
    align=PP_ALIGN.LEFT, margin=40)
attach_timing(slide, fclicks)
slide.notes_slide.notes_text_frame.text = (
    "8 clicks: one table row per click (the matching operations light up in the element bar), then the caveats. "
    "Algorithm credit: G. Harutyunyan, V. A. Vardanian, Y. Zorian, 'Minimal March Tests for Unlinked Static Faults in "
    "Random Access Memories', IEEE VTS 2005. In our RTL the fault model (RM_IHPSG13_1P_core_behavioral_bm_bist_fault_model.v) "
    "supports SAF, TF, RDF, IRF, DRDF, WDF and coupling masks; Croc's --mbist-fault run enables SAF0/SAF1 and "
    "tb_march_bist_top enables SAF1, TF 0->1 and RDF.")
lst = prs.slides._sldIdLst
lst.insert(0, lst[-1])                    # fault table first, animation second
slide = anim_slide

prs.save(sys.argv[1])
print(len(clicks), "clicks,", len(slide.shapes), "shapes,", sum(len(c) for c in clicks), "effects")
