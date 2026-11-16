#import "@preview/ethz-iis-thesis:1.0.1": *

// Tables: ragged-right text without hyphenation, so narrow cells stay readable.
#show table: set par(justify: false)
#show table: set text(hyphenate: false)

= Background <chp:background>

This chapter provides the background needed for the rest of this thesis. It follows the questions a test engineer asks about a new chip, in order:

+ *Why* must every chip be tested, and *what* are we looking for? (@sec:why-test)
+ *What makes* a chip hard to test? (@sec:ctrl-obs)
+ *How* can each part of the chip be made testable? (@sec:scan to @sec:sw-obs)
+ *What does* testability cost? (@sec:cost)

Each section builds on the previous ones, so the chapter is best read in order.

== Integrated Circuits and Their Design

An #acr("IC") is a set of electronic circuits on a small, flat piece of semiconductor material. Modern #acrpl("IC") contain billions of transistors and operate at clock frequencies of several gigahertz. #acrpl("SoC") integrate a complete system, including processor, memory, interconnect and peripherals, onto a single die, and are the focus of research at the #acr("IIS").

#acrpl("IC") are designed in #acrpl("HDL") such as VHDL or SystemVerilog. A design is written at the #acr("RTL") abstraction and synthesized to standard cells for an #acr("ASIC") or mapped to an #acr("FPGA"). All hardware in this thesis is written in SystemVerilog and targets an #acr("ASIC").

== Why Chips Must Be Tested <sec:why-test>

Verification and test answer two different questions. _Verification_ checks before fabrication that the design is correct. _Manufacturing test_ checks after fabrication that each individual chip was built correctly. Even a perfectly verified design can fail in silicon, because fabrication introduces random physical defects. Every chip must therefore be tested before it is shipped.

=== From Defects to Faults

@fig:test-flow shows the four steps from a physical defect to a rejected chip.

#figure(
  image("../assets/test_flow.svg", width: 100%),
  caption: [From a physical defect to a failing test.],
) <fig:test-flow>

+ *Physical defect.* Particles, shorts between wires, open vias and faulty transistors occur at random during fabrication.
+ *Fault model.* Defects are too diverse to be targeted one by one. They are instead described by _fault models_, abstract descriptions of how a defect changes the logic behavior.
+ *Test pattern.* A tester, usually #acr("ATE"), applies input values to the pins of the chip.
+ *Response.* The tester compares the outputs to the expected values. A chip that differs is rejected.

The most important fault models are:

- *Stuck-at faults:* a signal line is permanently fixed to logic 0 or logic 1. Each line in the netlist has two possible stuck-at faults. Despite its simplicity, this model detects a large share of real defects and remains the industry baseline.
- *Transition faults:* a line switches too slowly, so that a change arrives too late to be captured at speed. Detecting one requires two consecutive patterns.
- *Bridging faults:* two lines are shorted together, so that one dominates the other or they behave as a wired-AND or wired-OR.

#figure(
  image("../assets/stuck_at.svg", width: 60%),
  caption: [Detecting a stuck-at-0 fault on input A of an AND gate.],
) <fig:stuck-at>

@fig:stuck-at shows a stuck-at-0 fault on input A of an AND gate. For the pattern A = 1, B = 1, the good circuit outputs 1 and the faulty circuit outputs 0, so the fault is detected. In general, a test pattern must do two things to detect a fault:

+ _Activate_ the fault, by driving the faulty line to the opposite of its stuck value (A = 1).
+ _Propagate_ the difference to an observable output, by setting the other inputs along the path to non-controlling values (B = 1).


=== Measuring Test Quality

Test patterns are generated automatically from the gate-level netlist by #acr("ATPG") tools. For each fault, the tool searches for an input pattern that activates it and propagates it to an output. A fault simulator then checks which faults the final pattern set detects. It sorts every fault into one of the classes in @tab:fault-classes.


#figure(
  table(
    columns: (auto, 1fr),
    align: (left, left),
    table.header([*Class*], [*Meaning*]),
    [DT -- detected], [A pattern detects the fault with certainty.],
    [PT -- possibly detected], [Detection depends on an unknown (X) value, for example from an uninitialized memory.],
    [UD -- undetectable], [No pattern can ever detect the fault, for example on tied, unused or redundant logic.],
    [AU -- ATPG untestable], [Not detectable under the current test constraints, for example next to a memory the tool cannot see into (see @sec:ctrl-obs).],
    [ND -- not detected], [Testable in principle, but the tool found no pattern within its effort limit.],
  ),
  caption: [Fault classes reported by #acr("ATPG") tools.],
) <tab:fault-classes>

Two metrics summarize the result, using the number of faults in each class of @tab:fault-classes. The _fault coverage_ relates the detected faults to all faults. The _test coverage_ leaves out the undetectable and ATPG-untestable faults:

$ "Fault coverage" = ("DT" + "PT") / "All", quad "Test coverage" = ("DT" + "PT") / ("All" - "UD" - "AU") $

Coverage matters because it determines how many bad chips slip through. Williams and Brown @williams1981defect relate the _defect level_ $"DL"$, the fraction of shipped chips that are defective, to the process yield $Y$ and the fault coverage $"FC"$:

$ "DL" = 1 - Y^(1 - "FC") $

Even at a high yield, a few percent of missing coverage lets a noticeable number of defective chips reach customers. 


== The Core Problem: Controllability and Observability <sec:ctrl-obs>

The two steps of detecting a fault correspond to two properties of the design:

- *Controllability* is how easily an internal signal can be set to a desired value from the inputs. Activating a fault requires it.
- *Observability* is how easily an internal signal can be seen at the outputs. Propagating a fault requires it.

@fig:ctrl-obs shows the two situations where these properties are lost.

#figure(
  image("../assets/ctrl_obs.svg", width: 100%),
  // caption: [Two causes of poor testability. (a) A node deep inside sequential logic can only be reached through many clock cycles. (b) Logic next to an embedded memory cannot be tested, because #acr("ATPG") cannot see through the memory.],
  caption: [Two causes of poor testability: (a) deep sequential logic, (b) logic next to an embedded memory.],
) <fig:ctrl-obs>

*(a) Deep sequential logic.* A node deep inside a sequential circuit can only be set and seen through long sequences of clock cycles. For large designs, #acr("ATPG") cannot find these sequences in reasonable time.

*(b) Embedded memories.* #acr("ATPG") tools treat memory macros as _black boxes_, because they cannot generate patterns through them. Logic whose outputs only feed a memory therefore cannot be observed, and logic whose inputs only come from a memory cannot be controlled. Such faults end up in the AU class and set a ceiling on the reachable coverage.

#acr("DFT") solves both problems by adding structures that make internal signals directly controllable and observable. A #acr("SoC") consists of several kinds of parts, such as logic, pins, blocks, memories and accelerators, and each kind needs its own way in. @fig:dft-map gives an overview of the five techniques presented in the rest of this chapter and the part of the chip each one opens up.

#figure(
  image("../assets/dft_map.svg", width: 100%),
  caption: [The five #acr("DFT") techniques covered in this chapter and the part of a #acr("SoC") each one makes testable.],
) <fig:dft-map>

Most of the techniques in @fig:dft-map share one idea: a register cell that can be loaded and read through a serial shift path, placed at a boundary. Techniques ① to ③ in the figure apply this idea at three boundaries, from small to large: flip-flops, chip pins and blocks. Techniques ④ and ⑤ cover parts where the idea does not fit: memories and accelerators. The following sections present the techniques in this order, and each keeps its color from @fig:dft-map in all later figures.

== Testing the Logic: Scan Design <sec:scan>

Scan design (① in @fig:dft-map) solves the deep-logic problem of @fig:ctrl-obs (a), and is the most widely used #acr("DFT") technique. It replaces each flip-flop with a _scan flip-flop_: a regular flip-flop with a multiplexer in front of its data input, as shown in @fig:scan (a). A global scan-enable signal `SE` selects between the functional data input `D` and a scan input `SI`.

#figure(
  image("../assets/scan.svg", width: 100%),
  caption: [(a) A mux-D scan flip-flop. (b) Scan flip-flops connected into a scan chain around the combinational logic.],
) <fig:scan>

The scan flip-flops are connected into one or more _scan chains_, as in @fig:scan (b). A scan test then proceeds in three steps:

+ *Shift in* (`SE` = 1): a pattern is shifted serially into the chain, setting every flip-flop to a chosen value.
+ *Capture* (`SE` = 0): one functional clock cycle lets the combinational logic compute its response, which the flip-flops capture.
+ *Shift out* (`SE` = 1): the response is shifted out and compared to the expected value, while the next pattern is shifted in.

Scan makes every flip-flop both controllable and observable. Testing a sequential circuit is thereby reduced to testing its combinational logic, for which #acr("ATPG") is efficient. Without scan, a high coverage of logic faults is practically out of reach, which makes it the standard for manufacturing test in almost every digital chip. The cost is one multiplexer per flip-flop and extra wiring for the chains.

Scan is added automatically, without changes to the #acr("RTL"). During synthesis, every flip-flop is mapped to a scan flip-flop. A #acr("DFT") tool then stitches them into chains on the gate-level netlist and adds the test pins.

The tester drives the scan chains directly through dedicated test pins: the scan-enable signal, one scan input and one scan output per chain. On pin-limited chips, these are usually shared with functional pins and switched over by a test-mode pin.

Scan tests the logic inside the chip, but it cannot reach the pins or the wires between chips on a board. Testing these requires access at the chip boundary, which the next technique provides.


== Access from Outside: JTAG and Boundary Scan <sec:jtag>

As chips moved into fine-pitch packages on dense boards, their pins could no longer be reached with physical probes. The Joint Test Action Group therefore defined a standard serial test interface. It was published in 1990 as IEEE Std 1149.1, commonly called #acr("JTAG"). The standard applies the scan idea to the pins of the chip (② in @fig:dft-map): a chain of cells between the pads and the core makes every pin controllable and observable. Today, the #acr("JTAG") port is also the standard access point for on-chip debugging.

=== Test Access Port

The #acr("TAP") consists of four mandatory pins and one optional pin, listed in @tab:tap-pins.

#figure(
  table(
    columns: (auto, auto, 1fr),
    align: (left, left, left),
    table.header([*Pin*], [*Direction*], [*Function*]),
    [TCK], [in], [Test clock, independent of the system clock.],
    [TMS], [in], [Test mode select, sampled on the rising edge of TCK to steer the TAP controller.],
    [TDI], [in], [Serial test data input, sampled on the rising edge of TCK.],
    [TDO], [out], [Serial test data output, updated on the falling edge of TCK.],
    [TRST], [in], [Optional asynchronous test reset, active low.],
  ),
  caption: [Pins of the #acr("JTAG") test access port.],
) <tab:tap-pins>

=== Architecture

@fig:jtag-arch shows the architecture defined by the standard. All registers sit between TDI and TDO. The _instruction register_ (IR) selects which _data register_ (DR) is connected between the two pins. The #acr("TAP") itself works with any data register. For a device to comply with the standard, however, it must provide at least two of them:

- the *bypass register*, a single flip-flop that shortens the path through chips that are not being tested;
- the *boundary-scan register*, made of the boundary-scan cells described below.

An optional *IDCODE register* identifies the device. In addition, the standard allows *design-specific data registers*, selected by private instructions. They give the tester access to any other test logic on the chip through the same four pins.

The standard describes a single #acr("TAP") per chip and does not define how several should be combined. A chip can nevertheless contain several #acrpl("TAP"), for example to keep each piece of test logic a self-contained module with its own access port, or to avoid routing control signals from one central #acr("TAP") across the whole chip. The #acrpl("TAP") are then connected one after another between TDI and TDO. To access one of them, the tester places all the others in BYPASS, so that each adds only a single bit to the path. Every #acr("TAP") in such a chain must therefore implement BYPASS, but only the one that controls the pins needs a boundary-scan register. This thesis uses several #acrpl("TAP"), mainly to simplify routing: each one sits next to the logic it controls (@sec:test-access).

#figure(
  image("../assets/jtag_arch.svg", width: 95%),
  caption: [Architecture of an IEEE 1149.1 test access port.],
) <fig:jtag-arch>

=== TAP Controller

All registers are controlled by the #acr("TAP") controller, a 16-state #acr("FSM") driven only by TMS (@fig:tap-fsm). It has two symmetric branches: one for the selected data register and one for the instruction register. Each branch passes through the same three key states:

+ *Capture:* the register loads a parallel value, for example the current pin values.
+ *Shift:* the register shifts one bit from TDI towards TDO on every TCK cycle.
+ *Update:* the shifted value is transferred to the register's parallel outputs. The outputs therefore change only once the complete value has arrived.

The Exit and Pause states allow a shift to be interrupted. Holding TMS high for five TCK cycles returns the controller to _Test-Logic-Reset_ from any state. This guarantees a known starting point even without the optional TRST pin.

#figure(
  image("../assets/tap_fsm.svg", width: 92%),
  caption: [State diagram of the #acr("TAP") controller.],
) <fig:tap-fsm>

=== Boundary-Scan Cells

The boundary-scan register is a chain of _boundary-scan cells_, one for each signal between a pad and the core. @fig:bscan-cell shows a typical cell. Its two storage elements match the key states of the #acr("TAP") controller:

- The *capture/shift flip-flop* captures the value at the cell's data input in Capture-DR, and passes data along the chain in Shift-DR.
- The *update flip-flop* takes over the shifted value in Update-DR and holds it stable while the next value is shifted in.

An output multiplexer controlled by the `Mode` signal selects whether the cell is transparent (normal operation) or drives the held value (test operation).

#figure(
  image("../assets/bscan_cell.svg", width: 88%),
  caption: [A typical boundary-scan cell.],
) <fig:bscan-cell>

Chained together around the core, the cells form a ring from TDI to TDO, as shown in @fig:bscan-chip. A pad used in both directions needs three cells: one for its input path, one for its output path, and a _control cell_ for its output enable.

#figure(
  image("../assets/bscan_chip.svg", width: 58%),
  caption: [Boundary-scan cells between the pads and the core logic, chained from TDI to TDO.],
) <fig:bscan-chip>

=== Instructions

The instruction selects the active data register and the mode of the boundary-scan cells (@tab:jtag-instr).

#figure(
  table(
    columns: (auto, auto, 1fr),
    align: (left, left, left),
    table.header([*Instruction*], [*In IEEE 1149.1*], [*Effect*]),
    [BYPASS], [mandatory], [Selects the 1-bit bypass register. The opcode is all ones.],
    [SAMPLE/PRELOAD], [mandatory], [Captures the pin values without disturbing normal operation, or preloads the cells before a test.],
    [EXTEST], [mandatory], [The output cells drive the pins and the input cells capture them, to test the connections between chips.],
    [INTEST], [optional], [The cells drive the core inputs and capture its outputs, to test the core through its pins.],
    [IDCODE], [optional], [Selects the IDCODE register for device identification.],
    [Design-specific], [optional], [Selects a data register and can switch on a design-specific test mode.],
  ),
  caption: [Common IEEE 1149.1 instructions.],
) <tab:jtag-instr>

A test first loads an instruction, which selects a data register. In a chain, the other #acrpl("TAP") are loaded with BYPASS at the same time. The test then shifts new values into the selected register while the old ones come out at TDO. Only the #acr("TAP") that controls the pins must implement the mandatory instructions, and any opcode that is not assigned must act as BYPASS.

Boundary scan reaches the edge of the chip, but not the blocks inside it. In an #acr("SoC"), most blocks have no pins: they receive their inputs from other blocks and send their outputs to other blocks. Testing one block therefore means testing through its neighbors, and a fault in one can hide or imitate a fault in another. The next technique brings access to the boundary of each block.

== Testing Blocks Independently: Block Isolation <sec:isolation>

_Block isolation_ (③ in @fig:dft-map) applies the boundary-scan idea to the interface of each block. _Isolation cells_, similar to boundary-scan cells, are placed on the inputs and outputs of a block and connected into a serial chain. Such test wrappers around blocks are standardized in IEEE Std 1500, which defines a dedicated serial interface and control register for them. A simpler alternative, used in this thesis, is to make the chain of isolation cells a design-specific data register of a #acr("JTAG") #acr("TAP") (@sec:jtag). The cells are then loaded and read through TDI and TDO and controlled by the Capture, Shift and Update states of the #acr("TAP") controller, exactly like boundary-scan cells (@fig:wrapper).

#figure(
  image("../assets/wrapper.svg", width: 82%),
  caption: [Isolation cells on the inputs and outputs of a block, chained as a #acr("JTAG") data register from TDI to TDO and controlled by the #acr("TAP") controller.],
) <fig:wrapper>

Isolation cells support three main modes:

- In *normal mode*, the cells are transparent and the block operates functionally.
- In *inward-facing test mode*, the input cells drive the block and the output cells capture its responses, so that the block is tested on its own.
- In *outward-facing test mode*, the output cells drive the connections to neighboring blocks and the input cells capture them, so that the connections between blocks are tested.

During any test, the cells also _isolate_ the block by holding its outputs at safe values, so that it cannot disturb the rest of the chip. Isolation cells can be placed around any individual block. In a bus-based #acr("SoC"), they can instead be placed on the links around the interconnect, as in @fig:dft-map, where a single set of cells isolates every block attached to it.

Scan, boundary scan and block isolation all rely on flip-flop-based cells. They cannot help with the largest and densest structures on a chip: the memories. These are tested with dedicated algorithms, run by on-chip self-test logic, as the next section shows.


== Testing Memories: March Tests and MBIST <sec:memory>

Embedded memories occupy a large share of the area of a modern #acr("SoC") and contain its densest structures, which makes them especially prone to defects. Yet they cannot be tested with scan: their cells are not flip-flops, they are delivered as hard macros, and #acr("ATPG") treats them as black boxes (@fig:ctrl-obs (b)). Memories are instead tested with dedicated algorithms, run by on-chip #acr("BIST") logic (④ in @fig:dft-map).

=== Memory Fault Models

Memory faults are described in terms of read and write operations on cells. They are classified along two axes:

- A fault is _static_ if one operation is enough to sensitize it, and _dynamic_ if it needs two or more operations in a row.
- A fault is _simple_ if it does not interact with other faults, and _linked_ if two faults can mask each other.

The most important static faults are listed in @tab:mem-faults.

#figure(
  table(
    columns: (auto, 1fr),
    align: (left, left),
    table.header([*Fault*], [*Behavior*]),
    [Stuck-at (SAF)], [The cell always holds 0 or always holds 1.],
    [Transition (TF)], [The cell fails to switch from 0 to 1 or from 1 to 0.],
    [Address decoder (AF)], [An address accesses no cell or several cells, or a cell is reached by several addresses.],
    [Stuck-open (SOF)], [The cell cannot be accessed, and a read returns a stale value.],
    [Read destructive (RDF)], [A read flips the cell and returns the wrong value.],
    [Deceptive read destructive (DRDF)], [A read returns the correct value but flips the cell.],
    [Incorrect read (IRF)], [A read returns the wrong value while the cell keeps its correct value.],
    [Write disturb (WDF)], [A write that does not change the value flips the cell.],
    [Coupling (CF)], [An operation on one cell (the aggressor) changes or disturbs another cell (the victim). Variants include inversion (CFin), idempotent (CFid) and state (CFst) coupling faults.],
  ),
  caption: [Important static memory fault models.],
) <tab:mem-faults>

Other fault types need dedicated tests. Data-retention faults, where a cell slowly loses its value, need pauses between write and read. Neighborhood pattern-sensitive faults need specific data patterns in the surrounding cells.

=== March Tests

_March tests_ are the standard way to test memories. A March test is a sequence of _March elements_. Each element visits every address in a fixed order and applies the same short list of operations to each cell before moving on. The notation is:

- ⇑ ascending address order, ⇓ descending order, and ⇕ either order;
- `w0` and `w1`: write a 0 or a 1;
- `r0` and `r1`: read and expect a 0 or a 1.

The length of a March test is given as a multiple of the number of words $N$, so the test time grows only linearly with the memory size. @tab:march compares common March tests.

#figure(
  table(
    columns: (auto, auto, 1fr),
    align: (left, center, left),
    table.header([*Test*], [*Length*], [*Detects*]),
    [MATS+], [5N], [SAF, AF],
    [March C−], [10N], [SAF, TF, AF, unlinked CFin, CFid, CFst],
    [March SS], [22N], [All static simple faults],
    [March MSS], [18N], [All static simple faults, with fewer operations than March SS],
  ),
  caption: [Common March tests and the faults they detect.],
) <tab:march>

This thesis uses March MSS @harutunyan2005marchmss, for three reasons:

- *Coverage.* Cheaper tests such as March C− miss faults that only appear on a repeated read or on a write that does not change the cell, such as deceptive read destructive and write disturb faults. March MSS detects all static simple faults.
- *Test time.* March SS reaches the same coverage, but March MSS needs only 18N instead of 22N operations, which shortens the test by almost a fifth.
- *Hardware cost.* Every element has at most four operations and follows the same pattern, which keeps the controller small.


March MSS consists of six elements:

$ ⇕(w 0); ⇑(r 0, r 0, w 1, w 1); ⇑(r 1, r 1, w 0, w 0); ⇓(r 0, r 0, w 1, w 1); ⇓(r 1, r 1, w 0, w 0); ⇕(r 0) $

@fig:march shows how the memory contents evolve during the test. Each part of the algorithm targets specific faults:

- The repeated reads detect faults that only appear on the second access to a cell, such as deceptive read destructive faults.
- The repeated writes detect write disturb faults.
- Running the elements in both address directions exposes coupling faults between any two cells, whichever has the lower address.

#figure(
  image("../assets/march.svg", width: 95%),
  caption: [The six elements of March MSS on an eight-word memory, with the cell contents after each element.],
) <fig:march>

=== Memory Built-In Self-Test

An external tester reaches the memories only through the test access port. Each operation needs a serial transfer of address and data, and each read value must be shifted out to be compared. Running the test in software on the processor avoids this, but is cumbersome: every memory macro needs its own routine. #acr("MBIST") logic on the chip applies one operation per clock cycle at full speed and reports only pass or fail. As shown in @fig:mbist, an #acr("MBIST") controller consists of:

- a March sequencer, which steps through the elements;
- an address generator and a data generator, which produce the addresses and data for each operation;
- a comparator, which checks every read against the expected value.

A multiplexer in front of the memory, or a dedicated test port on the macro, hands the memory over to the controller during the test. The result is a pass/fail flag. The addresses of failing words can also be recorded and used to repair the memory with redundant rows or columns.

#figure(
  image("../assets/mbist.svg", width: 92%),
  caption: [Architecture of a memory built-in self-test.],
) <fig:mbist>

#acr("MBIST") needs only a start signal and can be repeated in the field, for example at every power-up.

#acr("MBIST") verifies the memory cells and its own path into the macro. The functional logic that writes to and reads from the memory, however, stays hidden from #acr("ATPG") behind the macro (@fig:ctrl-obs (b)). For blocks that are controlled by software, the last technique offers a cheap way around this.

== Observing Accelerators through Software <sec:sw-obs>

A hardware accelerator usually works on its own. The processor configures it through a few memory-mapped _control registers_. The accelerator then processes data from its own source, for example an audio interface, and reports only the final result. Everything in between is hidden, as @fig:sw-obs (a) shows. If the result is wrong, it is hard to tell which stage caused the error. Scan offers no quick answer. The chip may have no scan chains at all. Where it does, the chip must be halted and long internal chains shifted out through the test port. Even then, the snapshot does not include the memory contents, because memory cells are not part of any scan chain (@fig:ctrl-obs (b)).

#figure(
  image("../assets/sw_obs.svg", width: 95%),
  caption: [Accelerator (a) without and (b) with debug registers.],
) <fig:sw-obs>

Software-visible observability (⑤ in @fig:dft-map) reuses the mechanism that is already there. Additional _debug registers_ are placed on the same bus as the control registers and connected to the inputs and intermediate results of the accelerator, as in @fig:sw-obs (b). A test then becomes a short program:

+ *Write a known input.* Software writes test data directly into the accelerator, bypassing its normal data source.
+ *Run step by step.* Software starts the computation, or a single step of it.
+ *Read and compare.* Software reads the intermediate and final results and compares them to a reference model of the algorithm. A mismatch points directly to the stage that failed.

This approach needs no extra pins and no tester. The test runs as ordinary software on the finished chip, and the same registers help with debugging in the lab. The cost is a few registers and their bus logic. A register that holds an intermediate value can even split a long path into two shorter ones and improve timing, as the next section shows.

== The Cost of Test Logic <sec:cost>

#acr("DFT") is not free. Every technique adds area, in the form of cells, controllers and wiring, and it may add delay to functional paths. The delay is evaluated with #acr("STA"), which checks every path between two registers against the clock period without simulating patterns. For a path launched and captured by the same clock with period $T_"clk"$, the _setup slack_ is

$ "slack" = T_"clk" - t_"setup" - (t_"clk→q" + t_"logic" + t_"wire") $

Here $t_"clk→q"$ is the clock-to-output delay of the launching register, $t_"logic"$ and $t_"wire"$ are the delays of the logic and wires along the path, and $t_"setup"$ is the setup time of the capturing register. Clock skew is neglected in this simple form. A negative slack means the path is too slow. The path with the smallest slack is the _critical path_, which limits the maximum clock frequency.

#figure(
  image("../assets/timing.svg", width: 100%),
  caption: [Timing impact of (a) a test multiplexer and (b) a test register.],
) <fig:timing>

As @fig:timing shows, test logic affects timing in two opposite ways:

- *A test multiplexer* in a functional path adds about one gate delay. The cost grows when the multiplexer drives a heavy load, such as an I/O pad.
- *A test register* in the middle of a long path splits it into two shorter paths, which can improve timing.

A good #acr("DFT") design keeps these costs small while removing as many testability gaps as possible.

== Summary

@tab:dft-summary summarizes the techniques covered in this chapter. Only boundary scan and block isolation are standardized. This thesis uses IEEE 1149.1 for both: block isolation is built as a design-specific 1149.1 data register instead of an IEEE 1500 wrapper.

#figure(
  table(
    columns: (1.4fr, 1.05fr, 1.15fr, 1.4fr),
    align: (left, left, left, left),
    table.header([*Technique*], [*Makes testable*], [*Standard*], [*Main cost*]),
    [① Scan design], [Internal logic], [None], [One multiplexer per flip-flop, scan wiring],
    [② Boundary scan], [Chip pins], [IEEE 1149.1], [Cells at every pad, TAP controller],
    [③ Block isolation], [Block interfaces], [IEEE 1500 (here: IEEE 1149.1)], [Cells at every block terminal],
    [④ Memory BIST], [Embedded memories], [None], [Controller per memory, port multiplexer],
    [⑤ Software observability], [Accelerator state], [None], [Extra registers and bus logic],
  ),
  caption: [Summary of the #acr("DFT") techniques covered in this chapter.],
) <tab:dft-summary>

@chp:architecture introduces Croc, the platform of this thesis, and describes how these techniques are integrated into it.
