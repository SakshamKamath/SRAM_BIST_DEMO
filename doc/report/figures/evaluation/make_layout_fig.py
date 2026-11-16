"""Routed Croc chip with the DFT additions in colour (SVG + PNG).

Data: - the routed layout rendered by OpenROAD (openroad/reports/06_croc_dft_sub.layout.png,
        made by openroad/scripts/06_dft_image.tcl: whole die, RES um per pixel)
      - the final DEF (openroad/out/croc_dft_sub.def) and the LEF cell sizes, for the DFT cells
The layout is darkened so the DFT cells, drawn on top in the thesis colours, stand out:
boundary scan teal, crossbar cuts and isolation amber, memory BIST purple, VAD observability green.

Run: python3 make_layout_fig.py [final.def [layout.png [um_per_px]]]   ->  eval_layout.svg, eval_layout.png
"""
import base64
import glob
import io
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
exec(open(os.path.join(HERE, "..", "background", "make_figs.py")).read().split("\nL = [")[0])

DEF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "openroad", "out", "croc_dft_sub.def")
LAYOUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "openroad", "reports", "06_croc_dft_sub.layout.png")
LAYOUT_UM_PER_PX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5     # RES of 06_dft_image.tcl
OUT_UM_PER_PX = 1.0                 # resolution of the embedded image
DIM = 0.6                           # brightness of the layout under the DFT cells
HALO_UM = 1.0                       # white outline around the DFT cells
MIN_CELL_UM = 2.5                   # single DFT cells are drawn at least this large
VAD_COL = "#FF4FA3"                 # VAD observability: pink, since thesis green vanishes in the green routing
VAD_MIN_UM = 5.0                    # ... and drawn larger: only a few dozen cells


def is_bscan(n):     # croc_chip level: boundary-scan TAP and register, and the yosys glue (_123_) around it
    return n.startswith("i_bndscan_jtag_top") or re.fullmatch(r"_\d+_", n) is not None


def is_isol(n):      # second TAP, isolation cuts and clock mux of the crossbar
    return "/gen_jtag.i_obi_jtag_top/" in n


def is_mbist(n):     # March controllers in the four SRAM wrappers + MBIST registers in SoC control
    return "/u_bist_controller/" in n or re.search(r"/i_soc_ctrl/(mbist_|erraddr_pop)", n) is not None


VAD_OBS_REGS = (r"/i_vad_csr_wrapper/(reg_sram_|sram_rd_pending|speech_sticky|reg_irq_en"   # CSR debug registers
                r"|u_vad_subsystem/last_(energy|zcr)_o\["                                   # last frame result
                r"|u_vad_subsystem/u_i2s_ingestion\.u_ping_pong\.u_bank_\d/data_o\[)")      # register after each frame SRAM
VAD_OBS_DRIVERS = set()                 # cells that only drive these registers, filled by vad_obs_drivers()


def is_vad_obs(n):   # observability registers of the VAD and the logic that only feeds them
    return re.search(VAD_OBS_REGS, n) is not None or n in VAD_OBS_DRIVERS


def vad_obs_drivers(path, comps):
    """Cells whose output drives only D pins of VAD observability registers (their input muxes).
    The rest of the added VAD logic is merged with the existing logic and has no telling name."""
    regs = {c[0] for c in comps if re.search(VAD_OBS_REGS, c[0])}
    drivers, stmt, innets = set(), "", False
    with open(path) as fh:
        for ln in fh:
            if not innets:
                innets = ln.startswith("NETS")
                continue
            if ln.startswith("END NETS"):
                break
            stmt += ln
            if ";" not in ln:
                continue
            pins = [(i.replace("\\", ""), p) for i, p in re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", stmt.split("+")[0])]
            stmt = ""
            outs = [i for i, p in pins if p in ("Y", "Q", "QN")]
            loads = [(i, p) for i, p in pins if p not in ("Y", "Q", "QN")]
            if len(outs) == 1 and loads and all(i in regs and p == "D" for i, p in loads):
                if not outs[0].endswith("_reg"):
                    drivers.add(outs[0])
    return drivers


GROUPS = [("Boundary scan", TEAL, is_bscan),
          ("Crossbar cuts and isolation", AMBER, is_isol),
          ("Memory BIST", PURPLE, is_mbist),
          ("VAD observability", VAD_COL, is_vad_obs)]


def lef_sizes():
    sizes = {}
    for f in glob.glob(os.path.join(ROOT, "technology", "lef", "*.lef")):
        name = None
        for ln in open(f, errors="ignore"):
            t = ln.split()
            if len(t) >= 2 and t[0] == "MACRO":
                name = t[1]
            elif name and len(t) >= 4 and t[0] == "SIZE":
                sizes[name] = (float(t[1]), float(t[3]))
                name = None
    return sizes


COMP = re.compile(r"-\s+(\S+)\s+(\S+).*?\+\s+(?:PLACED|FIXED|FIRM|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)", re.S)


def read_def(path):
    dbu, die, comps = 1000, None, []
    with open(path) as fh:
        it = iter(fh)
        for ln in it:
            if ln.startswith("UNITS DISTANCE MICRONS"):
                dbu = int(ln.split()[3])
            elif ln.startswith("DIEAREA"):
                v = [int(x) for x in re.findall(r"-?\d+", ln)]
                die = (v[0] / dbu, v[1] / dbu, v[-2] / dbu, v[-1] / dbu)
            elif ln.startswith("COMPONENTS"):
                stmt = ""
                for ln in it:
                    if ln.startswith("END COMPONENTS"):
                        break
                    stmt += ln
                    if ";" in ln:
                        m = COMP.search(stmt)
                        if m:
                            name, master, x, y, ori = m.groups()
                            comps.append((name.replace("\\", ""), master, int(x) / dbu, int(y) / dbu, ori))
                        stmt = ""
                break
    return die, comps


def text_width(s, fs):
    """Width of s in px at font size fs, measured with the figure font (Liberation Sans)."""
    try:
        from PIL import ImageFont
        path = subprocess.check_output(["fc-match", "-f", "%{file}", "Liberation Sans"]).decode()
        font = ImageFont.truetype(path, size=100)
        w = font.getlength(s) if hasattr(font, "getlength") else font.getsize(s)[0]   # Pillow >= 8 / older
        return w * fs / 100
    except Exception:                          # no font tools: estimate
        return 7.2 * fs / 14 * len(s)


def main():
    sizes = lef_sizes()
    die, comps = read_def(DEF)
    VAD_OBS_DRIVERS.update(vad_obs_drivers(DEF, comps))
    dx0, dy0, dx1, dy1 = die

    lay = Image.open(LAYOUT).convert("RGB")
    W, H = lay.size
    s = 1.0 / LAYOUT_UM_PER_PX                  # layout px per um
    assert abs(W - (dx1 - dx0) * s) < 2 and abs(H - (dy1 - dy0) * s) < 2, "layout image does not cover the die"
    img = Image.eval(lay, lambda v: int(v * DIM))
    dr = ImageDraw.Draw(img)

    def size(master, ori):
        w, h = sizes.get(master, (0, 0))
        return (h, w) if ori in ("E", "W", "FE", "FW") else (w, h)

    macros, cells = [], []
    for c in comps:
        if c[1].startswith("RM_IHPSG13"):
            macros.append(c)
        elif not c[1].startswith(("sg13cmos5l_", "bondpad", "FILLER", "WELLTAP", "DECAP", "FILL")):
            cells.append(c)

    count = {g[0]: 0 for g in GROUPS}
    boxes = []
    for c in cells:
        for gname, col, match in GROUPS:
            if match(c[0]):
                count[gname] += 1
                w, h = size(c[1], c[4])
                mn = VAD_MIN_UM if col == VAD_COL else MIN_CELL_UM
                w, h = max(w, mn), max(h, mn)
                x0, y1 = (c[2] - dx0) * s, H - (c[3] - dy0) * s
                boxes.append(([x0, y1 - h * s, x0 + w * s, y1], col))
                break
    hp = HALO_UM * s                            # white halo first, then all fills on top
    for (x0, ya, x1, yb), _ in boxes:
        dr.rectangle([x0 - hp, ya - hp, x1 + hp, yb + hp], fill="#FFFFFF")
    for bx, col in boxes:
        dr.rectangle(bx, fill=col)

    out = img.resize((round((dx1 - dx0) / OUT_UM_PER_PX), round((dy1 - dy0) / OUT_UM_PER_PX)), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=90)
    jpg = base64.b64encode(buf.getvalue()).decode()

    # ---- SVG: die image, macro labels, labels with arrows on both sides ----
    SW = 960
    M = 150                                     # white margin left and right for the labels
    k = SW / (dx1 - dx0)                        # svg px per um
    SH = (dy1 - dy0) * k
    PAD = 50                                    # white margin above and below, for the labels

    def to_svg(x, y):
        return M + (x - dx0) * k, PAD + SH - (y - dy0) * k

    uri = f"data:image/jpeg;base64,{jpg}"
    b = (f'<image xmlns:xlink="http://www.w3.org/1999/xlink" x="{M}" y="{PAD}" width="{SW}" height="{SH:.1f}" '
         f'href="{uri}" xlink:href="{uri}"/>')
    labels = {"gen_sram_bank[0]": "SRAM bank 0", "gen_sram_bank[1]": "SRAM bank 1",
              "u_bank_0": "VAD frame SRAM 0", "u_bank_1": "VAD frame SRAM 1"}
    for c in macros:
        w, h = size(c[1], c[4])
        lab = next((v for kk, v in labels.items() if kk in c[0]), "SRAM")
        cx, cy = to_svg(c[2] + w / 2, c[3] + h / 2)
        b += text(cx, cy + 5, lab, fs=14, color="#FFFFFF")

    # Arrow targets. A group's core is its cells within CORE_UM of their median position (this
    # drops the few cells placed far away); the arrow ends on the core cell nearest to its label.
    CORE_UM = 60.0

    def core(pick):
        pts = [(c[2], c[3]) for c in cells if pick(c[0])]
        xs, ys = sorted(p[0] for p in pts), sorted(p[1] for p in pts)
        mx, my = xs[len(xs) // 2], ys[len(ys) // 2]
        near = [p for p in pts if abs(p[0] - mx) + abs(p[1] - my) <= CORE_UM]
        return [to_svg(*p) for p in (near or pts)]

    def nearest(pts, x, y):
        return min(pts, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)

    def dense(pts, r=6.0, n=12):                # points with at least n others within r svg px
        grid = {}
        for p in pts:
            grid.setdefault((int(p[0] // r), int(p[1] // r)), []).append(p)
        def count(p):
            gx, gy = int(p[0] // r), int(p[1] // r)
            return sum(1 for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((gx + i, gy + j), ())
                       if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= r * r)
        return [p for p in pts if count(p) > n]

    def ctrl(sram):                             # MBIST controller of one SRAM wrapper
        return core(lambda n: sram in n and "/u_bist_controller/" in n)

    groups = {
        "bsr":  core(lambda n: n.startswith("i_bndscan_jtag_top.i_bndscan_jtag_wrap.bsc_") and "_q_1__reg" in n),
        "xbar": dense([to_svg(c[2], c[3]) for c in cells if is_isol(c[0])]),
        "vad":  core(is_vad_obs),
        "b0": ctrl("gen_sram_bank[0]"), "b1": ctrl("gen_sram_bank[1]"),
        "v0": ctrl("u_bank_0"), "v1": ctrl("u_bank_1"),
    }
    cy = lambda g: sorted(p[1] for p in groups[g])[len(groups[g]) // 2]
    def gap_x(tag):                             # centre of the gap between a pair of SRAMs
        m = sorted((c for c in macros if tag in c[0]), key=lambda c: c[2])
        return to_svg((m[0][2] + size(m[0][1], m[0][4])[0] + m[1][2]) / 2, 0)[0]

    def arrow(x0, y0, x1, y1, col, gap=5.0, hl=13.0, hw=6.5, halo=2.2):
        """Arrow from (x0, y0) that stops 'gap' px before (x1, y1). Line and head get a white
        outline, so they stand out both on the dark chip and on the cells they point at."""
        d = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        tx, ty = x1 - ux * gap, y1 - uy * gap            # tip
        bx, by = tx - ux * hl, ty - uy * hl              # base of the head
        def head(l, w, sx, sy):
            return f"{sx},{sy} {sx - ux * l - uy * w},{sy - uy * l + ux * w} {sx - ux * l + uy * w},{sy - uy * l - ux * w}"
        o = line([(x0, y0), (bx, by)], color="#FFFFFF", arrow=False, sw=4.5)
        o += f'<polygon points="{head(hl + 2 * halo, hw + halo, tx + ux * halo, ty + uy * halo)}" fill="#FFFFFF"/>'
        o += line([(x0, y0), (bx + ux * 2, by + uy * 2)], color=col, arrow=False, sw=2)
        o += f'<polygon points="{head(hl, hw, tx, ty)}" fill="{col}"/>'
        return o

    callouts = [  # side, label position (y, or x for "B"), text lines, colour, target groups
        ("L", cy("bsr"), ["Boundary scan"], TEAL, ["bsr"]),
        # both frame-SRAM controllers end up in one cluster next to frame SRAM 1, so the right
        # label points at it and the left one only at the controller of bank 0
        ("L", cy("b0") + 60, ["Memory BIST"], PURPLE, ["b0"]),
        ("R", (cy("b1") + cy("v1")) / 2, ["Memory BIST"], PURPLE, ["b1", "v0", "v1"]),
        ("T", gap_x("gen_sram_bank"), ["Crossbar cuts and isolation"], AMBER, ["xbar"]),
        ("B", gap_x("u_bank_"), ["VAD observability"], VAD_COL, ["vad"]),
    ]
    for side, pos, lab, col, tgts in callouts:
        if side == "L":
            x0, y0 = M - 10, pos
        elif side == "R":
            x0, y0 = M + SW + 10, pos
        elif side == "T":
            x0, y0 = pos, PAD - 10
        else:
            x0, y0 = pos, PAD + SH + 10
        b += f'<circle cx="{x0}" cy="{y0}" r="3" fill="{col}"/>'
        for g in tgts:
            # side labels: the cell nearest to the label; top/bottom labels: straight through the
            # SRAM gap, to the first cell on (or close to) the vertical line below/above the label
            if side in "LR":
                ax, ay = nearest(groups[g], x0, y0)
            else:
                ax, ay = min(groups[g], key=lambda p: 6 * abs(p[0] - x0) + abs(p[1] - y0))
            b += arrow(x0, y0, ax, ay, col)
        for i, t in enumerate(lab):
            dy = (i - (len(lab) - 1) / 2) * 19
            if side == "L":
                b += text(M - 18, y0 + 5 + dy, t, fs=15, anchor="end", color=INK, bold=True)
            elif side == "R":
                b += text(M + SW + 18, y0 + 5 + dy, t, fs=15, anchor="start", color=INK, bold=True)
            elif side == "T":
                b += text(x0, y0 - 12, t, fs=15, color=INK, bold=True)
            else:
                b += text(x0, y0 + 22 + i * 19, t, fs=15, color=INK, bold=True)
    open(os.path.join(HERE, "eval_layout.svg"), "w").write(svg(SW + 2 * M, int(SH + 2 * PAD), b))
    out.save(os.path.join(HERE, "eval_layout.png"))
    print("cells:", len(cells), "macros:", len(macros))
    for g in GROUPS:
        print(f"  {g[0]:<28} {count[g[0]]:6d} cells")
    print("written", os.path.join(HERE, "eval_layout.svg"))


if __name__ == "__main__":
    main()
