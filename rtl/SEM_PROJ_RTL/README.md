# DFT additions to Croc

Final RTL of the DFT semester project. Where a file shares its name with a
Croc or PULP file (e.g. `croc_domain.sv`, `obi_xbar.sv`), the file lists use
this version instead. The VAD subsystem stays in `rtl/user_domain/`.

| Folder | Contents |
|---|---|
| `soc/` | Croc top files with the DFT hooks: `croc_chip` (pads, boundary scan), `croc_domain` (MBIST per SRAM bank, JTAG chain), `soc_ctrl_regs` (MBIST registers) |
| `mbist/` | March MSS controller, its failing-address FIFO, and the SRAM wrapper that connects it to the macro's BIST port |
| `mbist/fault_sim/` | Simulation only: SRAM model with injectable faults (`run_vsim.sh --mbist-fault`) |
| `isolation/` | OBI crossbar with a JTAG-controlled cut on every port. `*_isol.sv` is the isolation-only variant |
| `bscan/` | Boundary-scan TAP (SAMPLE/PRELOAD, EXTEST, INTEST) |
| `jtag/` | TAP controller FSM, shared by the boundary-scan and crossbar TAPs |
| `tb/` | Testbench helpers: JTAG tasks (`croc_vip`, `jtag_test_simple`) |

## Enabling features

Each feature has a flag in `soc/croc_pkg.sv` (all `1` by default):

| Flag | When `0` |
|---|---|
| `MbistEnable` | No March controller; the SRAM BIST port is tied off |
| `BlockIsolEnable` | Plain crossbar, no cuts; the crossbar TAP leaves the chain |
| `BndScanEnable` | Pads connect straight to the core; the boundary-scan TAP leaves the chain |

The testbenches follow these flags and skip the tests of a disabled feature.

## JTAG chain

`TDI -> boundary scan (IR 4) -> crossbar isolation (IR 2) -> debug module -> TDO`

## Crossbar variants

`obi_xbar` parameter `JtagSubAccess`:
- `1` (default): isolation plus sub-access, where JTAG can send one real
  transaction to a subordinate.
- `0`: isolation only, using the `*_isol.sv` files.

## Running

From `vsim/`:

```sh
./run_vsim.sh --build --run ../sw/bin/test/test_mbist.hex          # MBIST from software
./run_vsim.sh --tb tb_croc_chip --plusarg +obi_jtag_test \
              --run ../sw/bin/helloworld.hex                       # crossbar isolation test
./run_vsim.sh --tb tb_croc_chip --plusarg +boot_mbist \
              --run ../sw/bin/helloworld.hex                       # MBIST over JTAG at boot
./run_vsim.sh --mbist-fault --build --run ../sw/bin/test/test_mbist.hex
```

The injected faults are listed in `mbist/fault_sim/mbist_fault_cfg_pkg.sv`.

The file lists are `vsim/compile_rtl.tcl` (simulation) and
`yosys/src/croc.flist` (synthesis). Both are edited by hand.
`run_vsim.sh --flist` and `run_synthesis.sh --flist` regenerate them from
`Bender.yml`, which does not know these files, so do not use `--flist`.
