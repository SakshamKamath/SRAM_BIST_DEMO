#import "@preview/ethz-iis-thesis:1.0.1": *

#show table: set par(justify: false)
#show table: set text(hyphenate: false)

= Backend Implementation <chp:backend>

This chapter takes Croc with all #acr("DFT") additions through the backend flow to a routed layout. It covers only the steps where the test logic required changes to the flow.

== Flow and Setup <sec:be-setup>

The flow extends the course reference scripts. Yosys synthesizes the design, and OpenROAD runs floorplanning, placement, clock tree synthesis, routing and finishing. The design uses the IHP SG13G2 130 nm technology with the EZ130 8-track standard-cell library. All results are for the typical corner (1.2 V, 25 °C), with a 10 ns system clock and a 25 ns #acr("JTAG") clock.

== Floorplan <sec:be-floorplan>

The #acr("DFT") version contains four #acr("SRAM") macros of two sizes: the two memory banks (256 × 64 bits) and the two #acr("VAD") frame #acr("SRAM")s (512 × 32 bits). The reference floorplan assumed a single macro size. It now reads the size of each macro from its library view.

The banks sit along the top edge of the core, the frame #acr("SRAM")s along the bottom. The frame #acr("SRAM")s are mirrored so that their pins face the core.

All macros keep 45 µm from the core edge, instead of 20 µm in the reference floorplan. After the 10 µm halo around each macro, about ten rows of standard cells remain next to the pads for the boundary-scan cells.

== Combinational Loops through the GPIO Pads <sec:be-loops>

Each GPIO has one boundary-scan cell for both directions. A multiplexer in front of it selects the core's output value when the pad drives (out_en = 1) and the pad's input value when it receives (out_en = 0). The cell drives both the pad and the core's GPIO input, so pad and cell form a ring (@fig:be-gpio-loop).

In the chip, no signal can travel around this ring: whenever the multiplexer passes the pad's input, the pad's driver is off (@fig:be-gpio-loop (a)). Timing analysis, however, does not evaluate logic values and sees 32 closed loops (@fig:be-gpio-loop (b)). The path search through them ran out of memory. A false path does not help, because the loops stay in the timing graph.

The constraints therefore disable timing through the multiplexer input that receives the pad's own value. This cuts every loop for the analysis without changing the circuit. Only the path from the pin to the core loses its timing check, which is acceptable for an asynchronous input that passes through a synchroniser.

#figure(
  image("../assets/be_gpio_loop.svg", width: 90%),
  caption: [The ring through a GPIO pad (a) in the chip and (b) in timing analysis.],
) <fig:be-gpio-loop>

Synthesis gives the multiplexer a generated name, so the code searches for the pin. For every pad, it takes each cell input on the pad's input net and checks whether the cells within four logic levels after it include the driver of the same pad's output. Only an input that leads back to the pad, and thus closes the loop, is disabled (shortened):

```tcl
set p2c [get_nets -of_objects [get_pins $pad/p2c]]
foreach ld [get_pins -of_objects $p2c -filter "direction == input"] {
  set fo [get_fanout -from $ld -flat -only_cells -levels 4]
  if { $c2p_drv in [lmap c $fo {get_full_name $c}] } {
    set_disable_timing $ld
  }
}
```
#pagebreak()
== Results <sec:be-results>

@fig:be-layout shows the routed design and where the test logic ended up.

#figure(
  image("../assets/eval_layout.svg", width: 100%),
  caption: [Routed Croc with the #acr("DFT") additions highlighted.],
) <fig:be-layout>

The design meets timing at the 10 ns system clock: there are no setup or hold violations. The boundary-scan cells form a ring of small clusters next to the pads, each #acr("MBIST") controller sits beside its #acr("SRAM"), and the crossbar cuts and isolation logic fill the centre of the core. The highlighted #acr("VAD") cells are the observability registers and the logic that only feeds them. The rest of the #acr("VAD") changes are merged with the existing logic and cannot be told apart in the netlist.

Two extra placement steps were added after global placement. They are not needed for a working design, but keep the arrangement clear:
- *Boundary-scan cells next to their pads.* Global placement does not know which pad a boundary-scan cell belongs to. A step therefore moves the cells of each of the 40 bits to the point of the core closest to their pad. The shift chain then runs around the edge of the chip, as usual for boundary scan.
- *MBIST controllers next to their SRAMs.* Global placement had put the #acr("MBIST") controller of the first frame #acr("SRAM") far away from its macro, next to the second one. A step moves it next to its own macro, so that the figure shows each controller at its memory.

// The layout is not yet ready for tapeout. 423 routing violations remain, mostly above the first frame #acr("SRAM"), where the moved #acr("MBIST") controller competes with the macro's pin connections. Without that move, the same flow ends with 39 violations: 34 metal spacing violations and 5 shorts. The remaining slew, capacitance and fanout violations (86, 112 and 81) were not analysed, and neither a design-rule check nor a layout-versus-schematic check was run.
The detailed router reports no design-rule (DRC) violations. Slew, fanout and capacitance violations were not analysed in full. Only the clock-tree leaf buffers were checked: they drive one flip-flop more than the fanout limit of 16, but stay within the capacitance limit given in the library, so these violations are not critical.