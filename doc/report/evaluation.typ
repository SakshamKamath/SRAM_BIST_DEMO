#import "@preview/ethz-iis-thesis:1.0.1": *

#show table: set par(justify: false)
#show table: set text(hyphenate: false)

= Evaluation <chp:evaluation>

Test logic is not free: it costs area and can lengthen timing paths. This chapter first describes how the #acr("DFT") additions were verified (@sec:eval-verif), then compares Croc before and after them in terms of area (@sec:eval-area), timing (@sec:eval-timing), and closes with the testability gained in the #acr("VAD") (@sec:eval-coverage).

== Setup <sec:eval-setup>

Two designs are compared:

- *Original:* Croc with the #acr("VAD") subsystem, as described in @sec:croc, without the additions of this thesis.
- *#acr("DFT"):* the original with all additions of @chp:architecture.

All area and timing numbers are taken after logic synthesis. They show the logic that each technique adds, without the variation that placement and routing introduce. The routed design is shown in @chp:backend.

- *Area:* Yosys flow of Croc, ez130 8-track library for IHP 130 nm, typical corner (1.2 V, 25 °C). 1 #acr("GE") = one NAND2 = 5.65 µm².
- *Timing:* OpenROAD #acr("STA") on the synthesized netlist with the Croc constraints (system clock 10 ns, #acr("JTAG") clock 25 ns). Before layout there is no clock tree and no wiring, so clocks are ideal and wire delays are left out.
- *Testability:* #acr("VAD") block alone, Synopsys Design Compiler and TetraMAX, full scan with one chain, stuck-at faults, #acr("SRAM") macros as black boxes.

== Verification <sec:eval-verif>

Before measuring cost, each #acr("DFT") feature was checked in RTL simulation (QuestaSim). The approach works bottom-up, in three levels:

+ *Unit level:* the March controller and the #acr("VAD") debug registers are tested alone, with a behavioural #acr("SRAM") model.
+ *SoC level:* bare-metal C programs run on the core and use the features through their registers, as a user would on silicon.
+ *Chip level:* the testbench drives the chip pads and the #acr("JTAG") chain, with the core running a cooperating program.

=== Unit Level <sec:eval-verif-unit>

At unit level, each new block is simulated alone. The March controller and the #acr("VAD") debug registers are tested against a behavioural #acr("SRAM") model, which can also inject faults.

==== A memory model with injectable faults <sec:eval-fault-model>

The #acr("SRAM") model delivered with the technology is ideal: every read returns what was written. On it, a March test always passes, and the half of the #acr("MBIST") logic that handles failures (error FIFO, pause and resume, address readout) never runs. To test this half, the behavioural model of the IHP #acr("SRAM") macro was extended with fault injection.

The model keeps the ports of the original macro, including the #acr("BIST") port. For each fault model of @tab:mem-faults except stuck-open, it takes one mask as a parameter (@lst:fault-params). Bit $i$ of entry $a$ places that fault on bit $i$ of word $a$. All masks default to zero, so without configuration the model behaves like the ideal one.

#figure(
  ```systemverilog
  parameter EN_FAULT_INJECTION = 1'b0;           // master switch
  // One mask per fault type: bit i of entry a = fault on bit i of word a
  parameter [DataWidth-1:0] MASK_SAF_0 [0:MEM_DEPTH-1]; // stuck-at-0
  parameter [DataWidth-1:0] MASK_SAF_1 [0:MEM_DEPTH-1]; // stuck-at-1
  parameter [DataWidth-1:0] MASK_TF_01 [0:MEM_DEPTH-1]; // 0->1 write fails
  parameter [DataWidth-1:0] MASK_TF_10 [0:MEM_DEPTH-1]; // 1->0 write fails
  parameter [DataWidth-1:0] MASK_WDF   [0:MEM_DEPTH-1]; // write disturb
  parameter [DataWidth-1:0] MASK_RDF   [0:MEM_DEPTH-1]; // read destructive
  parameter [DataWidth-1:0] MASK_DRDF  [0:MEM_DEPTH-1]; // deceptive RDF
  parameter [DataWidth-1:0] MASK_IRF   [0:MEM_DEPTH-1]; // incorrect read
  // Coupling: an access to aggressor word a flips bits of victim word v
  parameter [DataWidth-1:0] MASK_CF_WRITE [0:MEM_DEPTH-1][0:MEM_DEPTH-1];
  parameter [DataWidth-1:0] MASK_CF_READ  [0:MEM_DEPTH-1][0:MEM_DEPTH-1];
  ```,
  caption: [Fault parameters of the #acr("SRAM") model.],
) <lst:fault-params>

Each fault is modelled where it acts. A transition fault blocks the write only when the cell actually changes, so a write of the same value still succeeds. A read-destructive fault flips the cell and returns the flipped value; a deceptive one returns the correct value but leaves the cell flipped, so only a second read sees the error. Stuck-at faults are applied after every access:

#figure(
  ```systemverilog
  // Write: a 0->1 transition fault keeps the cell at 0
  if (MASK_TF_01[addr][i] && !current_mem[i] && din[i])
    write_data[i] = 1'b0;

  // Read: deceptive read destructive fault
  if (MASK_DRDF[addr] != '0) begin
    dr_r         <= memory[addr];                    // correct value out
    memory[addr]  = memory[addr] ^ MASK_DRDF[addr];  // but the cell flips
  end
  ```,
  caption: [Excerpt of the fault behaviour of the #acr("SRAM") model.],
) <lst:fault-behaviour>

The March controller is tested with this fault model. Its fault configuration, however, was built for the 256 × 64 macros of the #acr("SRAM") banks. Because of the time constraints of the project, it was not adapted to the 512 × 32 frame #acrpl("SRAM") of the #acr("VAD"). The #acr("VAD") testbench therefore uses a simpler method: it forces chosen bits of the normal #acr("SRAM") model to 1 after every clock cycle. As a side benefit, the faults can be changed during the simulation, so one run tests the March with no fault, with one faulty word, and with enough faulty words to fill the error FIFO.

=== SoC Level <sec:eval-verif-soc>

At SoC level, bare-metal C programs run on the core and use the features through their registers, as an application would. A small driver hides the #acr("MBIST") register protocol (@lst:sw-api). A test program calls `mbist_run_macro()` once per memory and compares the returned failing addresses with the expected ones. The two #acr("VAD") helpers write a known frame into a frame #acr("SRAM") before the March, and read it back afterwards.

#figure(
  ```c
  // Run the March test on one SRAM macro (0..3). Blocks until the test
  // ends; fills err_addrs with the failing addresses and returns
  // MBIST_OK, MBIST_ERR_FAIL or MBIST_ERR_TIMEOUT.
  int32_t mbist_run_macro(uint32_t macro, uint32_t *err_addrs,
                          uint32_t max_errs, uint32_t *num_errs);

  // Pop one entry of a macro's error FIFO; returns 0 when it is empty.
  int     mbist_pop_erraddr(uint32_t macro, uint32_t *byte_addr);

  // Word access to a VAD frame SRAM through the debug registers.
  static uint32_t vad_read (uint32_t bank, uint32_t addr);
  static void     vad_write(uint32_t bank, uint32_t addr, uint32_t data);
  ```,
  caption: [Software test interface: #acr("MBIST") driver (`bist.h`) and #acr("VAD") frame-#acr("SRAM") helpers.],
) <lst:sw-api>

*The faulty memory in Croc.* The fault model of @sec:eval-fault-model is not part of the normal build. A second #acr("SRAM") wrapper with the same module name and ports instantiates it, and the simulation script compiles this wrapper instead of the normal one when it is called with `--mbist-fault`. The rest of Croc is unchanged. The faults themselves are listed in a configuration package (@lst:fault-cfg):

#figure(
  ```systemverilog
  localparam int unsigned FaultBank = 1;    // bank 0 holds the program

  function automatic row_mask_t saf0_init();  // stuck-at-0 faults
    row_mask_t m = '{default: '0};
    m = add_word_fault(m, 10, 32'hFFFF_FFFF); // word 10: all bits
    m = add_word_fault(m, 11, 32'h0000_0001); // word 11: bit 0
    return m;
  endfunction
  ```,
  caption: [Fault list for a simulation run (`mbist_fault_cfg_pkg.sv`).],
) <lst:fault-cfg>

Two details of Croc shape this package:

- *Only one bank is faulty.* Bank 0 holds the program and its stack, and a fault there would crash the core before the test could report it. Faults are therefore placed in bank 1 only.
- *Words are interleaved.* Each 512 × 32 bank is one 256 × 64 macro: word $w$ lies in row $w\/2$, on the even bits for an even $w$ and on the odd bits for an odd $w$. The helper `add_word_fault()` converts a word number and a bit mask into the macro layout, so faults can be written in terms of the addresses software sees.

A run then executes the normal #acr("MBIST") test program on the faulty memory:

#figure(
  ```sh
  ./run_vsim.sh --techfunctional --mbist-fault --build \
                --run ../sw/bin/test/test_mbist.hex
  ```,
  caption: [Simulation of the software #acr("MBIST") test with injected faults.],
) <lst:fault-run>

The test passes when the program reports exactly the failing addresses of the fault list. With enough faulty words, the error FIFO fills, so the same run also checks pause, readout and resume.

*Challenges and Solutions*

- *Destructive test versus program memory:* A March test leaves the memory filled with zeros, so software cannot test the #acr("SRAM") bank that holds its own code and stack; that bank is tested over #acr("JTAG") before the program is loaded (@sec:eval-boot-mbist). To show that the test really overwrites the memory, the #acr("VAD") test first fills each frame #acr("SRAM") with a pattern and afterwards checks that it reads zero.
- *Competing access from the accelerator:* Incoming audio or a running detection would access the frame #acr("SRAM") while the March test runs. The test therefore holds the #acr("VAD") in debug mode from start to end.
- *Error-FIFO overflow:* The error FIFO stores only four failing addresses. To lose none, a _paused_ state was added: when the FIFO is full, the test stops until software reads the addresses and lets it continue. The status needs a few cycles to update, so the driver waits until "paused" is gone. The driver also empties the FIFO after every test, because a new start does not.
- *Interrupt without audio:* Raising the #acr("VAD") interrupt with real audio needs a long simulation. This led to a new #acr("DFT") feature, the IRQ_TRIG command. It sets the speech flag directly, so the path to the core's interrupt handler is tested in a short run, in simulation and on the finished chip.

=== Chip Level <sec:eval-verif-chip>

At chip level, the testbench drives the chip pads and the #acr("JTAG") chain, as a tester would. It uses the tasks of @lst:tb-api. The first two reach any register through the debug module; they start #acr("MBIST") on #acr("SRAM") bank 0, which software cannot test. The others drive the #acr("JTAG") chain directly: they select the instruction of each #acr("TAP"), shift the boundary-scan register, and send one bus transaction through an isolated crossbar.

#figure(
  ```systemverilog
  // Any memory-mapped register, through the debug module.
  task jtag_read_reg32 (input  logic [31:0] addr,
                        output logic [31:0] data);
  task jtag_write_reg32(input  logic [31:0] addr,
                        input  logic [31:0] data,
                        input  bit check_write = 0);

  // Load the instruction of both new TAPs in one IR scan.
  task chain_set_ir  (input  logic [3:0] bs_instr,
                      input  logic [1:0] obi_instr);
  // Shift the boundary-scan register: drive wvec, capture rvec.
  task bs_scan_dr    (input  logic [BsrLen-1:0] wvec,
                      output logic [BsrLen-1:0] rvec);
  // XcnctSubAccess: send request a to subordinate sub, return
  // its response.
  task obi_sub_access(input  xbar_isol_t      isol,
                      input  int unsigned     sub,
                      input  sbr_obi_a_chan_t a,
                      output bit              got,
                      output sbr_obi_r_chan_t rsp);
  ```,
  caption: [Testbench interface: system-bus access over #acr("JTAG") (`croc_vip.sv`) and #acr("JTAG") chain control (`tb_croc_chip.sv`).],
) <lst:tb-api>

==== Boot-time memory test <sec:eval-boot-mbist>

The software test cannot cover #acr("SRAM") bank 0, because the program runs from it. All memories are free only at one moment: after reset, before the program is loaded. The core then still waits in the boot ROM, and the #acr("JTAG") host loads the program over the system bus. The testbench uses this moment to March-test all four macros as the first step of the boot:

+ Put the #acr("VAD") in debug mode (DBG_EN), so it does not access its frame #acrpl("SRAM").
+ Start all four controllers with one register write. Each macro has its own controller, so they run in parallel.
+ Read the status register until every macro reports _done_. If an error FIFO fills up, read out its addresses and resume the test.
+ Read the remaining failing addresses, return the controllers to idle and release the #acr("VAD").
+ Load the program and wake the core, as in the normal boot.

Waiting for _done_ is necessary: while the test runs, the March controller drives the macro through its #acr("BIST") port, and a write from the bus would be lost. The sequence only uses registers that #acr("JTAG") can already reach, so neither the boot ROM nor the hardware had to change. It is one task of the testbench interface (@lst:boot-mbist), switched on with a simulator option.

#figure(
  ```systemverilog
  // March test of all MBIST macros over JTAG, before the program
  // is loaded; returns the number of failing macros.
  task jtag_boot_mbist(output int unsigned num_fail);

  // Simplified body
  jtag_write_reg32(VadSramCtrl, 32'h1);   // VAD in debug mode
  jtag_write_reg32(StartAddr,   32'hF);   // start macros 0..3
  do begin
    jtag_read_reg32(StatusAddr, status);  // {pause,fail,busy,done}
    // paused macro: read its error FIFO, then resume it
  end while (!all_done(status));
  ```,
  caption: [Boot-time memory test over #acr("JTAG") (`croc_vip.sv`), enabled with `+boot_mbist`.],
) <lst:boot-mbist>

*Challenges and Solutions*

- *Synchronising the core with #acr("JTAG"):* SAMPLE and INTEST check the connection between the pins and the core, so a test program runs on the core. It copies 8 input pins to 8 output pins, which lets the boundary-scan cells see what the core received. Under INTEST, the core must copy the value from the boundary-scan register, not the different value on the pins. Because the core is much faster than #acr("JTAG"), both sides wait for each other using fixed values on spare GPIOs: _ready_ (the program runs), _go_ (start copying) and _done_ (stop).
- *Proving complete isolation:* During isolation, the crossbar must be fully cut off from the blocks around it. If even one bus signal got through, a test could pass or fail for the wrong reason. The testbench therefore watches all crossbar ports while isolation is active: no manager may receive a grant or response, and no subordinate may receive a request. The test passes only if this never happens. Sub-access needs the opposite check: its write must really reach the memory. The testbench therefore reads the address back afterwards over the normal debug path.

== Area <sec:eval-area>

Total area grows from 148.8 kGE to 163.2 kGE: *+14.4 kGE (+9.7 %)*.

#figure(
  table(
    columns: (1.6fr, 1fr, 1fr, 1fr),
    align: (left, right, right, right),
    table.header([*Block*], [*Original (kGE)*], [*With DFT (kGE)*], [*Change (kGE)*]),
    [#acr("SRAM") bank 0], [16.6], [16.7], [+0.1],
    [#acr("SRAM") bank 1], [16.6], [16.7], [+0.1],
    [CVE2 core], [25.5], [25.8], [+0.3],
    [Peripherals and others], [38.7], [38.8], [+0.1],
    [User domain (#acr("VAD"))], [34.8], [36.8], [+2.0],
    [Crossbar cuts and isolation], [16.6], [23.5], [+6.9],
    [March MSS controllers], [--], [3.7], [+3.7],
    [Boundary scan], [--], [1.2], [+1.2],
    [*Total*], [*148.8*], [*163.2*], [*+14.4*],
  ),
  caption: [Area of each block after synthesis.],
) <tab:eval-area>

#figure(
  image("../assets/eval_area.svg", width: 100%),
  caption: [Area added by each #acr("DFT") technique, in kGE and as a percentage of the original Croc (148.8 kGE).],
) <fig:eval-area>

*Observations:*

- *Block isolation is the largest cost (6.9 kGE).* All signals between the crossbar and its nine ports pass through cuts, about 2000 flip-flops. Each flip-flop gets a scan multiplexer, and each cut gets handshake logic that drives the bus from #acr("JTAG") during isolation. This increases the area of the cuts by 42 %.
- *Memory #acr("BIST") costs 3.7 kGE*, about 0.9 kGE per controller. 
- *Boundary scan is cheap (1.2 kGE)*, about 30 #acr("GE") per pin.


== Timing <sec:eval-timing>

@fig:eval-timing compares the worst setup slack of the path groups that pass through added #acr("DFT") logic.

#figure(
  image("../assets/eval_timing.svg", width: 100%),
  caption: [Worst setup slack of the path groups that pass through #acr("DFT") logic (10 ns system clock).],
) <fig:eval-timing>

*Observations:*

- *All paths meet the 10 ns clock in both designs.*
- *The #acr("VAD") datapath gets faster (1.43 ns → 4.61 ns).* The register added after each frame #acr("SRAM") (@sec:arch-vad) splits its longest path.
- *Pad paths get slower by 0.1–0.8 ns.* Each passes through a boundary-scan multiplexer. The GPIO input loses most (0.78 ns): its value reaches the core through the boundary-scan cell, whose output also drives the pad's output driver, a load about 17 times larger than a flip-flop input.
- *The crossbar slack drops by only 0.04 ns (5.21 ns → 5.17 ns).* The scan multiplexer in front of each cut flip-flop adds just one gate delay.

== Memory Access Latency <sec:eval-latency>

Slack shows whether the clock can stay at 10 ns. A second question is whether a memory access now takes more clock cycles. @tab:eval-latency compares the three paths through which data reaches a memory.

#figure(
  table(
    columns: (auto, 1fr, auto),
    align: (left + horizon, left + horizon, center + horizon),
    table.header([*Path*], [*Added by #acr("DFT")*], [*Extra cycles*]),
    [#acr("SRAM") banks], [Multiplexers only; the March controller uses the macro's own #acr("BIST") port], [0],
    [Crossbar], [A multiplexer in front of each existing cut], [0],
    [#acr("VAD") frame #acrpl("SRAM")], [A register after each frame #acr("SRAM") (@sec:arch-vad)], [1 per sample],
  ),
  caption: [Effect of the #acr("DFT") additions on memory access latency.],
) <tab:eval-latency>

The processor therefore sees no change: a read from an #acr("SRAM") bank still returns its data one cycle after the request, and the crossbar keeps its number of stages.

Increasing the latency is acceptable for the #acr("VAD"), because it is not time-critical: it has far more time to process a frame than it needs, so a few extra cycles per sample cost nothing that the application can notice. In return, the added register makes the DSP fully testable with scan (@sec:eval-coverage) and gives its critical path more slack (@sec:eval-timing).

Only the #acr("VAD") becomes slower. Its DSP reads the samples of a frame one by one, and because of the added register it now needs three clock cycles per sample instead of two. Processing a frame of 320 samples therefore takes about 960 cycles instead of 640.

This does not slow down the application. The DSP only has to finish a frame before the next one has arrived, and audio arrives slowly: one I²S bit takes 16 system cycles, and a sample has at least 16 bits. A new frame therefore takes at least

$ 320 "samples" times 16 "bits" times 16 "cycles" = 81920 "cycles". $

// == Integration across SRAM Backends <sec:eval-backends>

// A standard test interface must not depend on the memory behind it. The #acr("MBIST") controller was therefore integrated with two different #acr("SRAM") backends:

// - *Technology macro wrapper:* the IHP SG13G2 macros, through the SRAM wrapper of Croc. The controller drives the dedicated #acr("BIST") port of the macro.
// - *Behavioural model:* the fault-injection model of @sec:eval-fault-model, with its own wrapper.

// *Observations:*

// - *One interface for every backend.* Both wrappers have the same module name and ports. A single compile option selects the backend, and no other file of Croc changes.
// - *One interface for every memory shape.* The four macros differ: an SRAM bank is a 64-bit macro holding two interleaved 32-bit words, a frame #acr("SRAM") is a native 32-bit macro. The wrapper hides the difference: software uses the same registers for all four, and the error buffers report word addresses within the macro.
// - *The software driver is backend-independent.* The same test programs run unchanged on both backends; only the expected result differs.
// - *Limitation:* both backends offer a #acr("BIST") port. The generic `tc_sram` model of the PULP platform has none, and neither does the #acr("FPGA") memory used by the Croc FPGA flow. Supporting them requires a multiplexer in front of the memory inputs. No #acr("FPGA") prototype was built, since it would need the same change.

== Bonus: Testability of the VAD <sec:eval-coverage>

The #acr("VAD") changes were made for software observability. As a bonus, they also remove almost all untestable faults from its DSP core.

*Experiment:* full-scan #acr("ATPG") on the original and the #acr("DFT") #acr("VAD"). @fig:eval-dsp counts the DSP-core faults that are untestable with scan.

#figure(
  image("../assets/eval_dsp.svg", width: 100%),
  caption: [Untestable DSP-core faults with full scan, in the original and the #acr("DFT") design.],
) <fig:eval-dsp>

*Observations:*

- *3174 untestable faults drop to 0.* All 3110 ATPG-untestable and 64 partially detected faults are gone.
- *DSP-core coverage rises from 48.2 % to 99.5 %*, and the coverage of the whole #acr("VAD") from 67.1 % to 88.7 %.
- *Cause:* in the original, the DSP reads the frame #acr("SRAM") directly. The #acr("SRAM") is a black box for #acr("ATPG"), so the squarer, the energy adder and the zero-crossing logic behind it see an unknown value and cannot be tested. The register added after each frame #acr("SRAM") (@sec:arch-vad) is a scan flip-flop, so scan can now set every input of the datapath.
