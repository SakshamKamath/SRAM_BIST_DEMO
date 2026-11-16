# Slide 27 (Interconnect Isolation, Approach): replace the four text bars with a 3-click diagram
# (cuts -> isolation points, cuts chained to JTAG, JTAG drives/observes while the SoC is bypassed)
# and the Approach bullets below it, each bullet entering with its diagram step.
import sys
from lxml import etree
U = sys.argv[1]
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
P, A = "{%s}" % NS["p"], "{%s}" % NS["a"]
XP, XA = NS["p"], NS["a"]
E = lambda v: str(int(round(v * 914400)))
path = f"{U}/ppt/slides/slide27.xml"
tree = etree.parse(path); root = tree.getroot()
spt = root.find(".//p:cSld/p:spTree", NS)
for sp in spt.findall("p:sp", NS):
    if sp.find(".//p:cNvPr", NS).get("name").startswith("Content Placeholder"):
        spt.remove(sp)
old = root.find("p:timing", NS)
if old is not None: root.remove(old)

nid = [max(int(i) for i in root.xpath(".//p:cNvPr/@id", namespaces=NS)) + 1]
def newid():
    nid[0] += 1; return nid[0] - 1
FONT = '<a:latin typeface="Candara" panose="020E0502030303020204" pitchFamily="34" charset="0"/>'
def run(t, sz, color="FFFFFF", b=0, i=0):
    return (f'<a:r><a:rPr lang="en-IN" sz="{int(sz * 100)}" b="{b}" i="{i}" dirty="0"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'{FONT}</a:rPr><a:t xml:space="preserve">{t}</a:t></a:r>')
NOBU = ("", "<a:buNone/>")
BU = (' marL="228600" indent="-228600"', '<a:buFont typeface="Arial"/><a:buChar char="&#8226;"/>')
def para(rs, algn="ctr", bu=NOBU):
    return f'<a:p><a:pPr algn="{algn}"{bu[0]}>{bu[1]}</a:pPr>{"".join(rs)}</a:p>'
def box(name, x, y, w, h, fill=None, line=None, lw=1.5, paras=(), geom="rect", alpha=None, anchor="ctr", ins=0.05, adj=None):
    i = newid()
    a = f'<a:alpha val="{alpha}"/>' if alpha else ""
    fl = f'<a:solidFill><a:srgbClr val="{fill}">{a}</a:srgbClr></a:solidFill>' if fill else "<a:noFill/>"
    ln = f'<a:ln w="{int(lw * 12700)}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>' if line else "<a:ln><a:noFill/></a:ln>"
    av = f'<a:gd name="adj" fmla="val {adj}"/>' if adj else ""
    ps = "".join(paras) or "<a:p><a:endParaRPr lang=\"en-IN\"/></a:p>"
    el = etree.fromstring(
        f'<p:sp xmlns:p="{XP}" xmlns:a="{XA}"><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
        f'<a:prstGeom prst="{geom}"><a:avLst>{av}</a:avLst></a:prstGeom>{fl}{ln}</p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="{E(ins)}" tIns="0" rIns="{E(ins)}" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr>'
        f'<a:lstStyle/>{ps}</p:txBody></p:sp>')
    spt.append(el); return i
def text(name, x, y, w, h, rs, algn="ctr", anchor="ctr"):
    return box(name, x, y, w, h, paras=[para(rs, algn)], anchor=anchor, ins=0)
def line(name, x1, y1, x2, y2, color, lw=1.5, arrow=True, dash=None):
    i = newid()
    fh = ' flipH="1"' if x2 < x1 else ""; fv = ' flipV="1"' if y2 < y1 else ""
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    tail = '<a:tailEnd type="triangle" w="med" len="med"/>' if arrow else ""
    el = etree.fromstring(
        f'<p:cxnSp xmlns:p="{XP}" xmlns:a="{XA}"><p:nvCxnSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
        f'<p:spPr><a:xfrm{fh}{fv}><a:off x="{E(min(x1, x2))}" y="{E(min(y1, y2))}"/><a:ext cx="{E(abs(x2 - x1))}" cy="{E(abs(y2 - y1))}"/></a:xfrm>'
        f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="{int(lw * 12700)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>{d}{tail}</a:ln></p:spPr></p:cxnSp>')
    spt.append(el); return i

# palette of the crossbar slides
MGR_F, MGR_L, SUB_F, SUB_L, XB_F, XB_L = "EDE7F6", "93005F", "E3F2FD", "1E5A8C", "F4F8FB", "1E5A8C"
DARK, LINK, TEAL, CHAIN, GREEN, SOFT = "12343B", "9E9E9E", "00897B", "FF9F00", "00B050", "6B6B6B"
clicks = [[] for _ in range(3)]          # (delay ms, spid, "in"/"out")

ROWS = [1.95, 2.85, 3.75]                 # row centres
MX, MW, CW, CH = 0.85, 1.65, 0.28, 0.72
MCX = 2.86                                # manager-side cut x
XBX, XBW = 3.62, 4.76                     # crossbar
SCX = XBX + XBW + 0.48 - CW               # subordinate-side cut x
SX = SCX + CW + 0.37
MGRS = ["Manager 0", "Manager 1", "Manager 2"]
SUBS = ["Sub 0", "Sub 1", "Sub 2"]
CHY_TOP, CHY_BOT = 1.22, 4.78
mc = MCX + CW / 2; sc = SCX + CW / 2

# scan chain behind everything else (click 2)
chain = [line("Chain A", 4.92, CHY_TOP, mc, CHY_TOP, CHAIN, 2.25, False),
         line("Chain B", mc, CHY_TOP, mc, CHY_BOT, CHAIN, 2.25),
         line("Chain C", mc, CHY_BOT, sc, CHY_BOT, CHAIN, 2.25),
         line("Chain D", sc, CHY_BOT, sc, CHY_TOP, CHAIN, 2.25),
         line("Chain E", sc, CHY_TOP, 7.08, CHY_TOP, CHAIN, 2.25)]

xb = box("Xbar", XBX, 1.75, XBW, 2.65, XB_F, XB_L, 2, [para([run("Crossbar", 18, XB_L, 1)]),
         para([run("routes each request by its address", 12, XB_L)])], geom="roundRect", adj=6000)
blocks = []
for k, cy in enumerate(ROWS):
    blocks.append(box(f"Mgr {k}", MX, cy - 0.3, MW, 0.6, MGR_F, MGR_L, 1.5, [para([run(MGRS[k], 13, DARK, 1)])], geom="roundRect"))
    blocks.append(line(f"Mgr {k} link", MX + MW, cy, MCX, cy, LINK, 1.5, False))
    line(f"Mgr {k} xlink", MCX + CW, cy, XBX, cy, LINK, 1.5, False)
    box(f"Mgr cut {k}", MCX, cy - CH / 2, CW, CH, "FFFFFF", LINK, 1.25)
    blocks.append(box(f"Sub {k}", SX, cy - 0.3, MW, 0.6, SUB_F, SUB_L, 1.5, [para([run(SUBS[k], 13, DARK, 1)])], geom="roundRect"))
    blocks.append(line(f"Sub {k} link", SCX + CW, cy, SX, cy, LINK, 1.5, False))
    line(f"Sub {k} xlink", XBX + XBW, cy, SCX, cy, LINK, 1.5, False)
    box(f"Sub cut {k}", SCX, cy - CH / 2, CW, CH, "FFFFFF", LINK, 1.25)
lbl_m0 = text("Lbl cuts m", MCX + CW + 0.08, 1.4, 1.5, 0.28, [run("OBI cuts", 12, SOFT, i=1)], "l")
lbl_s0 = text("Lbl cuts s", SCX - 1.58, 1.4, 1.5, 0.28, [run("OBI cuts", 12, SOFT, i=1)], "r")

# click 1: the cuts become isolation points
c = clicks[0]
for k, cy in enumerate(ROWS):
    c.append((0, box(f"Iso m {k}", MCX, cy - CH / 2, CW, CH, TEAL, TEAL, 1.25), "in"))
    c.append((0, box(f"Iso s {k}", SCX, cy - CH / 2, CW, CH, TEAL, TEAL, 1.25), "in"))
c += [(0, lbl_m0, "out"), (0, lbl_s0, "out")]
c.append((250, text("Lbl iso m", MCX + CW + 0.08, 1.4, 1.7, 0.28, [run("isolation points", 12, TEAL, 1)], "l"), "in"))
c.append((250, text("Lbl iso s", SCX - 1.78, 1.4, 1.7, 0.28, [run("isolation points", 12, TEAL, 1)], "r"), "in"))

# click 2: chained to JTAG
c = clicks[1]
jtag = box("JTAG", 4.92, 0.98, 2.16, 0.48, DARK, None, 0, [para([run("JTAG", 15, "FFFFFF", 1)])], geom="roundRect")
c.append((0, jtag, "in"))
for d, s in zip((250, 450, 750, 1050, 1300), chain):
    c.append((d, s, "in"))
c.append((450, text("Lbl TDI", mc + 0.1, CHY_TOP - 0.3, 0.6, 0.26, [run("TDI", 11, CHAIN, 1)], "l"), "in"))
c.append((1300, text("Lbl TDO", sc - 0.7, CHY_TOP - 0.3, 0.6, 0.26, [run("TDO", 11, CHAIN, 1)], "r"), "in"))
c.append((1050, text("Lbl chain", 4.2, CHY_BOT - 0.31, 3.6, 0.27, [run("one scan chain through every cut", 11, CHAIN, 1)]), "in"))

# click 3: JTAG drives and observes, the rest of the SoC is bypassed
c = clicks[2]
for k, cy in enumerate(ROWS):
    c.append((0, box(f"Dim m {k}", MX - 0.04, cy - 0.34, MCX - MX + 0.0, 0.68, "FFFFFF", alpha=72000), "in"))
    c.append((0, box(f"Dim s {k}", SCX + CW + 0.02, cy - 0.34, SX + MW - SCX - CW + 0.02, 0.68, "FFFFFF", alpha=72000), "in"))
c.append((0, text("Lbl byp m", MX, 4.2, MW, 0.26, [run("bypassed", 11, SOFT, i=1)]), "in"))
c.append((0, text("Lbl byp s", SX, 4.2, MW, 0.26, [run("bypassed", 11, SOFT, i=1)]), "in"))
for k, cy in enumerate(ROWS):
    c.append((300, line(f"Drive {k}", MCX + CW, cy, XBX + 0.02, cy, GREEN, 3), "in"))
    c.append((700, line(f"Observe {k}", XBX + XBW, cy, SCX - 0.01, cy, GREEN, 3), "in"))
c.append((300, text("Lbl drive", XBX + 0.1, 4.03, 2.1, 0.3, [run("JTAG drives requests", 12, GREEN, 1)], "l"), "in"))
c.append((700, text("Lbl observe", XBX + XBW - 2.3, 4.03, 2.2, 0.3, [run("JTAG observes results", 12, GREEN, 1)], "r"), "in"))

# Approach band, bullets enter with their step
SZ, G = 13, "7CF5A8"
X, Y, W, H, TW = 0.72, 5.0, 11.06, 1.3, 1.4
box("Approach tag", X, Y, TW, H, "1D5F94", paras=[para([run("Approach", 15, b=1)])], geom="roundRect", adj=8000)
box("Approach box", X + TW + 0.08, Y, W - TW - 0.08, H, "2683C6", geom="roundRect", adj=8000)
BULLETS = [
    [run("Repurpose the existing OBI cuts ", SZ, G), run("in the crossbar as isolation points.", SZ)],
    [run("Connect these test points into a ", SZ), run("JTAG-accessible scan chain", SZ, G), run(".", SZ)],
    [run("Enable JTAG to independently control and observe interface signals", SZ, G), run(", bypassing normal SoC operation.", SZ)],
]
LH = (H - 0.12) / 3
for k, rs in enumerate(BULLETS):
    b = box(f"Approach {k + 1}", X + TW + 0.13, Y + 0.06 + k * LH, W - TW - 0.18, LH, paras=[para(rs, "l", BU)], ins=0.1)
    clicks[k].insert(0, (0, b, "in"))

# timing: one fade per shape, grouped by delay inside each click
ctr = [3]
def cid():
    ctr[0] += 1; return ctr[0] - 1
def effect(spid, kind, first):
    i = cid(); nt = "clickEffect" if first else "withEffect"
    vis = "visible" if kind == "in" else "hidden"
    s1, s2 = cid(), cid()
    setdelay = "0" if kind == "in" else "249"
    st = (f'<p:set><p:cBhvr><p:cTn id="{s1}" dur="1" fill="hold"><p:stCondLst><p:cond delay="{setdelay}"/></p:stCondLst></p:cTn>'
          f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
          f'<p:to><p:strVal val="{vis}"/></p:to></p:set>')
    an = (f'<p:animEffect transition="{kind}" filter="fade"><p:cBhvr><p:cTn id="{s2}" dur="250"/>'
          f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>')
    body = st + an if kind == "in" else an + st
    cls = "entr" if kind == "in" else "exit"
    return (f'<p:par><p:cTn id="{i}" presetID="10" presetClass="{cls}" presetSubtype="0" fill="hold" grpId="{0 if kind == "in" else 1}" nodeType="{nt}">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>')
pars = []
for cl in clicks:
    cp = cid(); groups = {}
    for d, s, k in cl: groups.setdefault(d, []).append((s, k))
    gx = []; first = True
    for d in sorted(groups):
        g = cid(); effs = ""
        for s, k in groups[d]:
            effs += effect(s, k, first); first = False
        gx.append(f'<p:par><p:cTn id="{g}" fill="hold"><p:stCondLst><p:cond delay="{d}"/></p:stCondLst><p:childTnLst>{effs}</p:childTnLst></p:cTn></p:par>')
    pars.append(f'<p:par><p:cTn id="{cp}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>{"".join(gx)}</p:childTnLst></p:cTn></p:par>')
ins = sorted({s for cl in clicks for _, s, k in cl if k == "in"})
outs = sorted({s for cl in clicks for _, s, k in cl if k == "out"})
bld = "".join(f'<p:bldP spid="{s}" grpId="0" animBg="1"/>' for s in ins) + "".join(f'<p:bldP spid="{s}" grpId="1" animBg="1"/>' for s in outs)
timing = etree.fromstring(
    f'<p:timing xmlns:p="{XP}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
    f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{"".join(pars)}</p:childTnLst></p:cTn>'
    f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
    f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
    f'</p:childTnLst></p:cTn></p:par></p:tnLst><p:bldLst>{bld}</p:bldLst></p:timing>')
# p:timing goes after p:clrMapOvr / p:transition, before p:extLst
ext = root.find("p:extLst", NS)
if ext is not None: ext.addprevious(timing)
else: root.append(timing)
tree.write(path, xml_declaration=True, encoding="UTF-8", standalone=True)
print("shapes up to id", nid[0] - 1)
