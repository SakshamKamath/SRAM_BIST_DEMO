#!/bin/bash
# KLayout LVS of the routed DFT design: out/croc_dft_sub.gds against lvs/croc_dft_sub.spi
# (netlist from ../openroad/out/croc_dft_sub_lvs.v via v2spice.py, see lvs/croc_dft_sub.spi)
export IHP_TECH=/usr/pack/ihp-sg13-kgf/open_ihp_sg13cmos5l/sg13cmos5l_tech/v0.2
export KLAYOUT_HOME=./.klayout
export KLAYOUT_PATH="./.klayout:$IHP_TECH/klayout"
time python3 $IHP_TECH/klayout/tech/lvs/run_lvs.py \
  --layout=out/croc_dft_sub.gds \
  --netlist=lvs/croc_dft_sub.spi \
  --topcell=croc_chip \
  --run_mode=deep \
  --run_dir=lvs/run
