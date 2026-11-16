# One click-driven slide: how the March MBIST sits next to an SRAM (interfaces abstracted away).
# Follows march_bist_controller.sv, tc_sram_impl_mod.sv / vad_frame_sram.sv and the MBIST registers in
# soc_ctrl_regs.sv. No addresses or register offsets on the slide.
# usage: python mbist_pptx.py out.pptx
import sys
from pptx import Presentation
from pptx.util import Emu
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
import slide_helpers as H
from slide_helpers import box, wire, ev, TEAL, DARK

SOFT = "6B6B6B"
# blocks that were there before, in the colours of the chip diagram (core red, bus green, SRAM blue)
CPU_F, CPU_L, CPU_T = "FDECEA", "C62828", "8E1B1B"
BUS_F, BUS_L, BUS_T = "E8F5E9", "2E7D32", "1B5E20"
MEM_F, MEM_L, MEM_T, MEM_D = "E3F2FD", "1E88E5", "0D47A1", "1565B0"
REGS, AMBER = "00695C", "F59E0B"                     # added: registers (darker teal), test enable

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(9144000), Emu(5143500)   # 10" x 5.625"
slide = H.slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = H.RGBColor.from_string("F6F8FA")
H.title("March MBIST: a self-test next to every SRAM")


def label(name, x, y, w, text, color=SOFT, size=13, align=PP_ALIGN.CENTER):
    return box(name, x, y, w, 24, lines=[(text, size, color)], align=align, margin=0)


clicks = [[] for _ in range(5)]

# ---- click 4 (drawn first so it sits behind): the same block on every memory
for k, off in enumerate((24, 12)):
    ev(clicks[4], 0, box(f"Stack macro {k}", 860 + off, 110 - off, 380, 470, fill=MEM_F, line=MEM_L, lw=1, shape=MSO_SHAPE.ROUNDED_RECTANGLE))

# ---- start: the system as it was
box("CPU", 40, 150, 200, 80, fill=CPU_F, line=CPU_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[("CPU", 20, CPU_T, True)])
box("Bus", 330, 150, 260, 80, fill=BUS_F, line=BUS_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[("System bus", 20, BUS_T, True)])
wire("CPU-bus", 240, 190, 330, 190, BUS_L, 2.5)
box("Macro", 860, 110, 380, 470, fill=MEM_F, line=MEM_L, lw=1.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
    lines=[("SRAM macro", 18, MEM_T, True)], anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, margin=10)
box("Array", 1090, 160, 130, 390, fill=MEM_D, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[("Memory", 18, "FFFFFF", True), ("array", 18, "FFFFFF", True)])
box("Normal port", 860, 160, 130, 60, fill="BBDEFB", line=MEM_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lines=[("Normal port", 15, MEM_T, True)])
box("Test port", 860, 380, 130, 90, fill="FFFFFF", line=MEM_L, dash=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
    lines=[("Built-in", 13, MEM_T), ("test port", 15, MEM_T, True)])
box("Switch", 1012, 160, 44, 310, fill="FFFFFF", line=MEM_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
label("Lbl switch", 990, 476, 88, "switch", MEM_T, 12)
wire("Normal-switch", 990, 190, 1012, 190, MEM_L, 2.5)
wire("Switch-array", 1056, 315, 1090, 315, MEM_L, 2.5)
wire("Bus-normal", 590, 190, 860, 190, MEM_L, 2.5)
cap0 = H.caption("Cap 0", "Normal operation: the CPU reads and writes the SRAM over the bus.\n"
                          "The SRAM macro already has a separate test port, but nothing uses it.")

# ---- click 0: a March controller on the test port
c = clicks[0]
ctrl = box("Controller", 500, 350, 260, 150, fill=TEAL, anchor=MSO_ANCHOR.TOP, margin=12, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
           lines=[("March controller", 19, "FFFFFF", True), ("write · read back · compare", 13, "E0F2F1")])
ev(c, 0, ctrl)
ev(c, 150, wire("Ctrl-test", 760, 405, 860, 405, TEAL, 3))
ev(c, 150, wire("Test-ctrl", 860, 445, 760, 445, TEAL, 3))
ev(c, 150, wire("Test-switch", 990, 425, 1012, 425, TEAL, 3))
ev(c, 150, label("Lbl write", 762, 380, 96, "pattern", TEAL, 12))
ev(c, 150, label("Lbl read", 762, 450, 96, "read data", TEAL, 12))
ev(c, 0, cap0, "out")
cap1 = H.caption("Cap 1", "Each SRAM gets its own March controller on that test port: it walks every address,\n"
                          "writes the March patterns, reads them back and compares. The normal path is untouched.")
ev(c, 0, cap1)

# ---- click 1: software starts it and reads the status
c = clicks[1]
ev(c, 0, box("Regs", 40, 350, 250, 150, fill=REGS, anchor=MSO_ANCHOR.TOP, margin=12, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             lines=[("MBIST registers", 19, "FFFFFF", True), ("in the SoC control block", 13, "E0F2F1")]))
ev(c, 150, wire("CPU-regs", 140, 230, 140, 350, TEAL, 3))
ev(c, 150, wire("Regs-ctrl", 290, 395, 500, 395, TEAL, 3))
ev(c, 150, wire("Ctrl-regs", 500, 445, 290, 445, TEAL, 3))
ev(c, 150, label("Lbl start", 292, 368, 206, "start", TEAL, 13))
ev(c, 150, label("Lbl status", 292, 450, 206, "done · busy · fail", TEAL, 13))
ev(c, 0, cap1, "out")
cap2 = H.caption("Cap 2", "Software starts the test with one register write and then polls one status word:\n"
                          "busy while it runs, then done, and fail if any word read back wrong.")
ev(c, 0, cap2)

# ---- click 2: failing addresses
c = clicks[2]
ev(c, 0, box("Log", 520, 450, 220, 38, fill="FFFFFF", lines=[("failing-address log", 13, TEAL, True)],
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, margin=2))
ev(c, 150, wire("Log-regs", 520, 480, 290, 480, TEAL, 3))
ev(c, 150, label("Lbl addr", 292, 484, 206, "failing address, pause", TEAL, 13))
ev(c, 0, cap2, "out")
cap3 = H.caption("Cap 3", "Each failing address is stored in a small log that software reads out one by one.\n"
                          "If the log fills up, the test pauses until software resumes it, so no fault is lost.")
ev(c, 0, cap3)

# ---- click 3: test port vs. normal port, the switch in the macro
c = clicks[3]
ev(c, 0, wire("En 1", 640, 350, 640, 300, AMBER, 3, arrow=False))
ev(c, 0, wire("En 2", 640, 300, 1012, 300, AMBER, 3))
ev(c, 0, label("Lbl en", 660, 274, 180, "test enable", AMBER, 14, PP_ALIGN.LEFT))
ev(c, 0, cap3, "out")
cap4 = H.caption("Cap 4", "While the test runs, the controller switches the macro over to its test port;\n"
                           "afterwards the memory is back on the bus, cleared, and ready to use.")
ev(c, 0, cap4)

# ---- click 4: the same on every memory
c = clicks[4]
ev(c, 150, box("Times4", 1150, 590, 90, 30, lines=[("× 4", 22, TEAL, True)], margin=0))
ev(c, 0, cap4, "out")
ev(c, 0, H.caption("Cap 5", "The same block sits on all four SRAMs (two main banks, two VAD frame memories).\n"
                            "One register set controls them all, and they can be tested at the same time."))

H.attach_timing(slide, clicks)
slide.notes_slide.notes_text_frame.text = (
    "Start: the SRAM is used over the bus as before. The IHP SRAM macro has a built-in BIST port (address, data, "
    "bit mask, enables) and a BIST-enable input that selects it; the original design leaves it unused. "
    "Click 1: march_bist_controller sits next to every macro and drives that port. It runs March MSS (18N): "
    "6 elements, each address read twice and written twice per element, up and down the address range. "
    "Click 2: the controls come from MBIST registers in soc_ctrl: per memory a start bit and a resume-or-reset bit, "
    "and a status nibble {pause, fail, busy, done}. "
    "Click 3: every failing address is stored in a small failing-address log per memory, which software reads out through a "
    "read window; when the log is full the controller waits in a pause state for resume (continue) or reset. "
    "Click 4: BIST enable switches the macro to the test port only for the duration of the test; the March test "
    "ends with the array all zeros. "
    "Click 5: two main SRAM banks and two VAD frame SRAMs, each with its own controller and status; the start bits "
    "are separate, so they can run in parallel. Cost: about 6 % of each SRAM (see the area slide).")

prs.save(sys.argv[1])
print("saved", sys.argv[1])
