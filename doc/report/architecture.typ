#import "@preview/ethz-iis-thesis:1.0.1": *

#show table: set par(justify: false)
#show table: set text(hyphenate: false)

= Integration into Croc <chp:architecture>

This chapter first introduces Croc, the platform of this thesis, and identifies where it lacks testability. It then describes how each #acr("DFT") technique of @chp:background is integrated into Croc.

== The Croc Platform <sec:croc>

This thesis applies the techniques of @chp:background to Croc, a small open-source #acr("SoC") from the PULP Platform @croc of ETH Zürich and the University of Bologna. Croc was created for teaching: its #acr("RTL") is kept simple and easy to follow, and it comes with a complete open-source flow for building a chip in the IHP SG13G2 130 nm technology. This makes it a good platform for adding test structures, because every part of the design can be inspected and modified.

#figure(
  image("../assets/croc_chip_predft.svg", width: 95%),
  caption: [The Croc chip before the #acr("DFT") additions.],
) <fig:croc-arch>

As shown in @fig:croc-arch, Croc is split into two parts:

- The *Croc domain* contains a CVE2 RISC-V core (a minimal fork of the Ibex core), two SRAM banks, an #acr("OBI") crossbar, a debug module, and a set of simple peripherals: UART, GPIO, timer, a boot ROM and SoC control registers.
- The *user domain* is reserved for custom designs, such as peripherals and accelerators. In this project, it hosts a #acr("VAD") subsystem with its own two SRAMs, described below.

The chip is booted and debugged through a #acr("JTAG") port connected to a RISC-V debug module, which gives an external debugger access to the core and the whole address space. The #acr("SoC") is surrounded by a ring of pads that connect it to the package: input, output and bidirectional pads for the signals, and power pads.

=== The Open Bus Interface

All on-chip communication in Croc uses the #acr("OBI") protocol, a simple point-to-point protocol between a _manager_, which issues requests, and a _subordinate_, which serves them. It has two channels:

- The *A channel* carries the request: address, write enable, byte enables and write data. A transfer takes place when the manager asserts `req` and the subordinate answers with `gnt` in the same cycle.
- The *R channel* carries the response: read data and an error flag. It is marked valid by `rvalid`, one or more cycles after the request was granted.

The crossbar connects the managers (the core and the debug module) to the subordinates (the SRAM banks, the peripherals and the user domain). Register stages, called _cuts_, can be placed on both channels to break long timing paths. These cuts form the boundary of each block at the crossbar, which makes them the natural place for the isolation cells of @sec:isolation.

=== Memory Map

The processor reaches every block through a single address space, shown in @tab:soc-mem-map. The crossbar decodes each address into one of three regions:

- the *peripheral bus*, a demultiplexer that serves the debug module and the simple peripherals;
- the two *SRAM banks*, connected directly to the crossbar;
- the *user domain*, which holds the #acr("VAD") subsystem.

The #acr("VAD") subsystem is connected as a single #acr("OBI") subordinate. Through it, the processor configures the accelerator. When the accelerator detects speech, it raises a wake-up event. Because the address map of the user domain is a parameter, the subsystem needs no changes to the rest of Croc.

#figure(
  table(
    columns: 5,
    align: (center + horizon, center + horizon, left, left, left),
    table.header(
      table.cell(colspan: 3, align: center)[*Region*], [*Start address*], [*End address*],
    ),
    table.cell(rowspan: 10)[*System bus*],
    table.cell(rowspan: 7)[*Peripheral bus*],
    [Debug module], [`0x0000_0000`], [`0x0003_FFFF`],
    [Boot ROM],     [`0x0200_0000`], [`0x0200_3FFF`],
    [CLINT],        [`0x0204_0000`], [`0x0207_FFFF`],
    [SoC control],  [`0x0300_0000`], [`0x0300_0FFF`],
    [UART],         [`0x0300_2000`], [`0x0300_2FFF`],
    [GPIO],         [`0x0300_5000`], [`0x0300_5FFF`],
    [Timer],        [`0x0300_A000`], [`0x0300_AFFF`],
    table.cell(rowspan: 2)[*SRAMs*],
    [SRAM bank 0],  [`0x1000_0000`], [`0x1000_07FF`],
    [SRAM bank 1],  [`0x1000_0800`], [`0x1000_0FFF`],
    table.cell(rowspan: 1)[*User bus*],
    [#acr("VAD") subsystem], [`0x2000_0000`], [`0x2FFF_FFFF`],
  ),
  caption: [Memory map of the Croc #acr("SoC") with the #acr("VAD") subsystem.],
) <tab:soc-mem-map>

=== Voice Activity Detection Accelerator

The #acr("VAD") accelerator decides whether an audio stream contains speech. Audio samples arrive over an I²S interface and are written into a _ping-pong buffer_ made of two frame SRAMs: while one frame is being filled, the previous one is processed. For each frame of $N$ samples $x[n]$, the accelerator computes the short-term energy $E$ and the zero-crossing rate $Z$:

$ E = sum_(n=0)^(N-1) x[n]^2, quad Z = sum_(n=1)^(N-1) bb(1)[op("sgn")(x[n]) != op("sgn")(x[n-1])] $

Voiced speech has high energy and a relatively low zero-crossing rate. Silence has low energy, and noise tends to have a high zero-crossing rate. A frame is therefore classified as speech if $E$ exceeds an energy threshold and $Z$ stays below a zero-crossing threshold. Both thresholds are programmable through memory-mapped registers. A detection raises a wake-up event.


=== Testability of Croc

@tab:croc-gaps maps each technique of @chp:background to the part of Croc where it is needed, and to the gap it closes. These gaps define the scope of this thesis.

#figure(
  {
    show table: set par(justify: false)
    show table: set text(hyphenate: false)
    table(
      columns: (auto, 1fr, 1.75fr),
      align: (left + horizon, left + horizon, left + horizon),
      inset: (x: 6pt, y: 5pt),
      table.header([*Technique*], [*Where in Croc*], [*Gap without it*]),
      [① Scan design], [All logic], [Internal flip-flops are reachable only through functional operation.],
      [② Boundary scan], [I/O pads], [Pins cannot be driven or observed apart from the core.],
      [③ Block isolation], [Blocks around the crossbar], [A block can be tested only through the processor and the crossbar.],
      [④ Memory BIST], [SRAM banks, VAD frame SRAMs], [Memories are black boxes to #acr("ATPG") and have no self-test.],
      [⑤ Software observability], [VAD accelerator], [The accelerator's internal state is invisible to software.],
    )
  },
  caption: [Where each #acr("DFT") technique applies in Croc, and the gap it closes.],
) <tab:croc-gaps>

Before any of these techniques can be added, one question must be answered for all of them: how does a tester reach the new test logic? @sec:test-access answers it. The sections after it then add the techniques one at a time, in the order in which a new chip is tested: first the pins, then the interconnect, then the memories, and finally the accelerator. Each step relies on the parts checked by the steps before it.

== Test Access <sec:test-access>

Pins are the scarcest resource of a small chip. Every pad added for test is a pad taken from the application, and it enlarges the pad ring. Croc, however, already has a test port: the #acr("JTAG") port of its debug module. All test logic of this thesis is reached through this port. The new #acr("TAP")s are daisy-chained in front of the debug #acr("TAP") on the same TDI, TDO, TMS, TCK and TRST pins, so the chip needs no additional pins.


The test logic itself needs two kinds of access. Boundary scan and block isolation must work even when the processor does not: they test the pins and the crossbar, on which every program depends. #acr("MBIST") and the #acr("VAD") debug registers can instead be controlled by software, which needs no external equipment and can be repeated in the field. The architecture therefore provides two access paths to the test logic, shown in @fig:test-access.


#figure(
  image("../assets/jtag_chain.svg", width: 100%),
  caption: [The two access paths to the test logic.],
) <fig:test-access>

*Path 1: #acr("JTAG") data registers.* Boundary scan and block isolation each get their own #acr("TAP"). As described in @sec:jtag, the #acr("TAP")s are daisy-chained between TDI and TDO and share TMS, TCK and TRST. The new #acr("TAP")s come first, followed by the existing debug #acr("TAP"). Each #acr("TAP") also selects BYPASS (@tab:jtag-instr) for any opcode it does not use. All registers on this path are clocked by TCK, so they work without the system clock and without the core.

Separate #acr("TAP")s keep each piece of test logic a self-contained module. The boundary-scan #acr("TAP") sits at the top level next to the pads, and the interconnect #acr("TAP") sits inside the crossbar, so no control signals have to be routed across the chip. Each module can be removed or reused on its own. The debug #acr("TAP") is left unchanged: the standard RISC-V debug tools keep working and only need to know the instruction-register lengths of the #acr("TAP")s in front of it.

*Path 2: memory-mapped registers.* #acr("MBIST") and the #acr("VAD") observability features are controlled through registers on the system bus. The core reaches them with ordinary loads and stores. When the core cannot be used, the debug module reaches the same registers from #acr("JTAG") through its system-bus access. These registers are much cheaper than a #acr("TAP"): each one is a few flip-flops on a bus that already exists.


The two paths complement each other. Path 2 depends on a working bus, and checking the bus is exactly what Path 1 does first.

Internal scan chains (① in @tab:croc-gaps) are not part of the #acr("RTL"). They are inserted by the synthesis tool together with dedicated test pins. In this thesis, scan is evaluated only on the #acr("VAD") accelerator, as a reference point for its observability registers.

== Boundary Scan <sec:arch-bscan>

In the figures of the following sections, the existing Croc design is drawn in grey, and the additions of this thesis are drawn in the colour of their technique.

The first test of a new chip on a new board asks whether the chip and the board are connected correctly. When a pin shows no activity, the fault may be in the core, in the pad, or on the board, and from the outside these look the same.

Boundary scan, as described in @chp:background, places a cell between each signal pad and the core. In Croc, the boundary-scan #acr("TAP") and its register sit in the chip top level, between the pad ring and the #acr("SoC"), as shown in @fig:arch-bscan. The register has 40 cells, one for each signal pad:

- the UART receive and transmit pins and the test-mode pin;
- the status pin and four unused pins;
- the 32 GPIO pins.

The #acr("JTAG") pins have no cells, as the standard requires, and the power pads carry no signal. The clock and reset pins have none either, so their paths stay free of test logic. The GPIO output enables have no control cells: the direction of each pad is set by the GPIO peripheral, and EXTEST cannot change it. After reset, all GPIO pads are inputs, so EXTEST can only observe them until software configures them as outputs.

#figure(
  image("../assets/arch_bscan.svg", width: 100%),
  caption: [Boundary scan in Croc (only 16 of the 32 GPIO cells are drawn).],
) <fig:arch-bscan>

The #acr("TAP") has a 4-bit instruction register and the four instructions of @tab:arch-bscan-ir. It has no IDCODE register, because the debug #acr("TAP") already identifies the chip.

#figure(
  table(
    columns: (auto, auto, 1fr),
    align: (center + horizon, left + horizon, left + horizon),
    table.header([*Opcode*], [*Instruction*], [*Effect*]),
    [0], [BYPASS], [Normal operation; the #acr("TAP") is a short path from TDI to TDO.],
    [1], [SAMPLE/PRELOAD], [Captures every pin while the chip runs normally, and preloads the cells with safe values.],
    [2], [EXTEST], [The cells drive the output pins and capture the input pins; the core is cut off.],
    [3], [INTEST], [The cells drive the core inputs and capture the core outputs; the pins are cut off.],
    [4--15], [BYPASS], [Every unused opcode selects BYPASS.],
  ),
  caption: [Instructions of the boundary-scan #acr("TAP").],
) <tab:arch-bscan-ir>

With these instructions, a silent pin can be traced. SAMPLE/PRELOAD shows whether the core drives the pin. EXTEST drives the pin directly, independent of the core. INTEST feeds the core known input values, whatever the board drives.

== Block Isolation around the Crossbar <sec:arch-isol>

Once the pins are known to work, the next part to check is the interconnect. Every instruction fetch, load and store in Croc passes through the #acr("OBI") crossbar. When an access fails, the fault can lie in the manager that issued it, in the crossbar, or in the subordinate that should have served it. From the outside these cases look the same. Moreover, without a working core there is no way to send a request into the crossbar at all.

As described in @sec:croc, register stages called cuts already form the boundary of each block at the crossbar. In this thesis, the cuts serve as the isolation cells: every cut is extended with a shift path, so it can be loaded and read from #acr("JTAG"). Cuts are placed on all four manager ports (user domain, debug module, core data and core instruction; the user-domain manager port is not used by the #acr("VAD") but exists in the crossbar) and on all five subordinate ports (error subordinate, peripheral bus, user domain and the two SRAM banks). @fig:arch-isol shows the cuts around the crossbar and how they are chained.

#figure(
  image("../assets/arch_isol.svg", width: 100%),
  caption: [Block isolation around the #acr("OBI") crossbar, with an example test (①→②).],
) <fig:arch-isol>

The cuts are controlled by the interconnect #acr("TAP"), which has a 2-bit instruction register and the instructions of @tab:arch-isol-ir. Apart from BYPASS, they are design-specific.

#figure(
  table(
    columns: (auto, auto, auto, 1fr),
    align: (center + horizon, left + horizon, left + horizon, left + horizon),
    table.header([*Opcode*], [*Instruction*], [*In IEEE 1149.1*], [*Effect*]),
    [0], [BYPASS], [mandatory], [Normal operation; the cuts are ordinary register stages and the crossbar uses its fixed address map.],
    [1], [XcnctIsolation], [design-specific], [Isolates the crossbar from all blocks and drives it from #acr("JTAG").],
    [2], [XcnctSubAccess], [design-specific], [Isolation, plus real bus transactions from the cuts to the subordinates.],
    [3], [BYPASS], [mandatory], [The unused opcode selects BYPASS.],
  ),
  caption: [Instructions of the interconnect #acr("TAP").],
) <tab:arch-isol-ir>

In XcnctIsolation, a clock multiplexer moves the cuts and the crossbar from the system clock to TCK. The cuts stall every manager and drive the crossbar only with the values shifted in from #acr("JTAG"). All cuts form one #acr("JTAG") data register, together with an isolation register that holds the address map and the default route of the crossbar.

XcnctSubAccess adds access to the subordinates. A cut in front of a subordinate can issue one real bus transaction to it and capture the reply. The subordinate stays on the system clock, so the request and its reply cross between the two clock domains through synchronisers.


In isolation, a test takes two scans of the data register. The first scan shifts a request into a manager-side cut, which drives it into the crossbar at Update-DR (① in @fig:arch-isol). The second scan captures the outputs of all subordinate-side cuts and shifts them out (②). The request must appear only at the subordinate that its address decodes to. If it appears elsewhere or nowhere, the crossbar is faulty. If it appears correctly, the crossbar works, and a failing access must come from the manager or the subordinate. The whole test runs over #acr("JTAG"), without the core or any software.

Because the address map is taken from #acr("JTAG") during isolation, the decoder can also be tested with other maps, for example with the two SRAM banks swapped. Outside isolation, the fixed map is used again. Selecting BYPASS or resetting the #acr("TAP") moves the cuts back to the system clock and returns the crossbar to normal operation.


== Memory Built-In Self-Test <sec:arch-mbist>

With the pins and the crossbar checked, software can run, and the memories come next. Croc contains four SRAM macros: the two SRAM banks and the two frame SRAMs of the #acr("VAD"). To #acr("ATPG"), all of them are black boxes.

Each macro gets its own March MSS controller, placed inside its SRAM wrapper, as shown in @fig:arch-mbist. The controller uses the dedicated #acr("BIST") port of the IHP SRAM macros, which the macro selects internally while the test runs. No multiplexer is added to the functional path. The controller runs on the system clock, so the memory is tested at its operating speed. In the SRAM banks, each 64-bit row holds two 32-bit words, and the controller uses the bit mask of the macro to write one word at a time.

#figure(
  image("../assets/arch_mbist.svg", width: 100%),
  caption: [Memory #acr("BIST") in each SRAM wrapper.],
) <fig:arch-mbist>

A pass/fail result is not enough for diagnosis, because it does not say where the memory fails. Each controller therefore writes the address of every failing read into a small error buffer of four entries. When the buffer is full, the controller pauses. Software reads the addresses and then lets the test resume, so every failing address is reported, not only the first one.

The controllers are reached through the memory-mapped registers of Path 2 (@sec:test-access). These registers sit in the SoC control block and are listed in @tab:arch-mbist-regs. START, RESUME_OR_RESET, ERRADDR_READ and STATUS have one bit or field per macro: first the two SRAM banks, then the macros of the user domain. Each macro also has its own ERRADDR register. The #acr("VAD") frame SRAMs connect to the same registers through ports of the user domain, so all four memories are controlled in the same way.


#figure(
  table(
    columns: (auto, auto, 1fr),
    align: (left + horizon, left + horizon, left + horizon),
    table.header([*Offset (Hex)*], [*Register*], [*Function*]),
    [`0x40`], [START], [Starts the test of each selected macro.],
    [`0x44`], [RESUME_OR_RESET], [Resumes a paused test, or returns a finished controller to idle.],
    [`0x48`], [ERRADDR_READ], [Removes the oldest entry from the error buffer.],
    [`0x4C`], [STATUS], [Four bits per macro: done, busy, fail and paused.],
    [`0x50` + 4$i$], [ERRADDR $i$], [Oldest failing address of macro $i$; bit 31 marks it valid.],
  ),
  caption: [#acr("MBIST") registers in the SoC control block (base address `0x0300_0000`).],
) <tab:arch-mbist-regs>

The test is destructive: the tested memory holds only zeros afterwards. Software therefore cannot test the memory it runs from. The test program is linked so that its code and stack stay in SRAM bank 0, and it tests bank 1 and the #acr("VAD") frame SRAMs. Bank 0 is tested through the debug module instead, which reaches the same registers from #acr("JTAG") before any program is loaded.

== Observability of Custom Accelerators <sec:arch-vad>

The last part to test is the custom accelerator. Such a block usually reports only a final result, and the #acr("VAD") is no exception: in normal operation, its only visible result is a wake-up event. When none arrives, software cannot tell where the problem is: the audio may never have been stored, the energy or zero-crossing computation may be wrong, or the final decision may be wrong. Exercising the accelerator also requires an audio stream on the I²S interface.

=== Good Practices <sec:arch-practices>

Following @chp:background, a few measures make a custom block observable and testable. They apply to any such block, such as the accelerators built in student projects on Croc:

- *Reuse the bus.* Place the debug registers in the existing register file. They need no new pins, no #acr("TAP") and no clock crossing.
- *Replace the data source.* Let software write the inputs directly, so that a test needs no external signal such as an audio stream.
- *Run one stage at a time.* Give each stage its own command, so that a failure points to a single stage.
- *Make intermediate results readable.* A register that software can read at each stage boundary shows where a wrong value first appears.
- *Register memory outputs.* A register directly after each #acr("SRAM") lets #acr("ATPG") control the logic behind the macro.
- *Guard the debug commands.* Let them act only while a debug enable is set, so normal operation cannot be disturbed by accident.

=== Application to the #acr("VAD")

The #acr("VAD") follows all of these practices. Its debug registers extend the existing #acr("VAD") register file, as shown in @fig:arch-vad, and are listed in @tab:arch-vad-regs. They also add an interrupt to the core: when enabled, a sticky speech flag raises it until software clears the flag.

#figure(
  image("../assets/arch_vad.svg", width: 100%),
  caption: [Debug registers of the #acr("VAD") accelerator.],
) <fig:arch-vad>

#figure(
  table(
    columns: (auto, auto, 1fr),
    align: (left + horizon, left + horizon, left + horizon),
    table.header([*Offset (Hex)*], [*Register*], [*Function*]),
    [`0x2C`], [SRAM_CTRL], [DBG_EN, bank select, address auto-increment, interrupt enable.],
    [`0x30`], [SRAM_ADDR], [Address of the next frame-SRAM access.],
    [`0x34`], [SRAM_WDATA], [Data for a frame-SRAM write.],
    [`0x38`], [SRAM_CMD], [Commands: WRITE, READ, KICK, EVAL, IRQ_TRIG.],
    [`0x3C`], [SRAM_RDATA], [Data of the last frame-SRAM read.],
    [`0x40`], [SRAM_STATUS], [Sticky speech flag, buffer banks, write position, interrupt level.],
    [`0x44`, `0x48`], [LAST_ENERGY], [Energy of the last frame (48 bit); writable for EVAL.],
    [`0x4C`], [LAST_ZCR], [Zero crossings of the last frame; writable for EVAL.],
  ),
  caption: [Observability registers of the #acr("VAD") subsystem (base address `0x2000_0000`).],
) <tab:arch-vad-regs>

Two registers control everything. SRAM_CTRL holds the settings, such as the debug enable DBG_EN and the bank select. SRAM_CMD triggers actions: each bit is a command, and writing a 1 to a bit runs that command once. The registers and commands cover four needs:

- *Access to the frame SRAMs.* Setting DBG_EN hands the frame SRAMs to software, and incoming audio is dropped. Software selects a bank, writes the word address to SRAM_ADDR, and issues WRITE to store the word in SRAM_WDATA, or READ to load a word into SRAM_RDATA. With auto-increment enabled, the address advances after every WRITE or READ, so a whole frame is transferred with one data access and one command per word, without rewriting the address.
- *Running one stage at a time.* KICK runs the full computation on the selected bank, as if that frame had just arrived over I²S, so no audio input is needed. EVAL runs only the speech decision, on energy and zero-crossing values that software writes to LAST_ENERGY and LAST_ZCR.
- *Observing the state.* The energy and zero-crossing rate of the last frame can be read, and SRAM_STATUS shows the speech flag, the active buffer banks, the write position of the audio input and the interrupt level.
- *Injecting a detection.* IRQ_TRIG sets the speech flag as if speech had been detected. With the interrupt enabled, this raises the interrupt, so the path to the core and the software handler are tested without audio and without the computation.

WRITE, READ, KICK and EVAL take effect only while DBG_EN is set, so normal operation cannot be disturbed by accident. IRQ_TRIG also works in normal operation.

A register directly after each frame #acr("SRAM") holds the sample read from the macro. The squarer, the energy adder and the zero-crossing logic therefore start from a scan flip-flop instead of the black-box macro. The same register also splits the longest path of the accelerator, from the frame #acr("SRAM") to the energy accumulator.



== Summary <sec:arch-summary>

@fig:dft-overview shows all additions of this thesis in the Croc chip, and @tab:arch-summary lists them with the numbering of @tab:dft-summary. Scan (①) is not part of the #acr("RTL") and is therefore not listed. Every listed technique is reached from the existing #acr("JTAG") port, so the chip needs no additional pins.

#figure(
  image("../assets/dft_overview.svg", width: 100%),
  caption: [All #acr("DFT") additions of this thesis (coloured) in Croc (grey).],
) <fig:dft-overview>

#figure(
  table(
    columns: (auto, 1fr, 1fr, auto),
    align: (left + horizon, left + horizon, left + horizon, left + horizon),
    table.header([*Technique*], [*Added to Croc*], [*Controlled through*], [*Clock*]),
    [② Boundary scan], [40 cells around the pad ring], [Boundary-scan #acr("TAP")], [TCK],
    [③ Block isolation], [Isolation cuts on all 9 crossbar ports], [Interconnect #acr("TAP")], [TCK#footnote[In XcnctSubAccess, the transactions to the subordinates run on the system clock. Requests and replies cross between TCK and the system clock through synchronisers.]],
    [④ Memory BIST], [One March MSS controller per SRAM macro], [SoC control registers], [System],
    [⑤ Software observability], [Debug registers in the #acr("VAD")], [#acr("VAD") registers], [System],
  ),
  caption: [Summary of the #acr("DFT") architecture of Croc.],
) <tab:arch-summary>

@chp:backend takes the design with these blocks through the backend flow to a routed layout.
