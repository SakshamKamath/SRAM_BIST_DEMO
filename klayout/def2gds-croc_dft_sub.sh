#!/bin/bash
# bash version of def2gds-croc for the DFT design (croc_dft_sub), incl. the 256x64 bank macro
export IHP_TECH=/usr/pack/ihp-sg13-kgf/open_ihp_sg13cmos5l/sg13cmos5l_tech/v0.2
export technology=sg13cmos5l
export KLAYOUT_HOME=./.klayout
export KLAYOUT_PATH="./.klayout:$IHP_TECH/klayout"
mkdir -p ./out; rm -f ./out/croc_dft_sub.gds
klayout -zz -rd design_name=croc_chip \
        -rd in_def=../openroad/out/croc_dft_sub.def \
        -rd in_files="../technology/gds/sg13cmos5l_stdcell.gds ../technology/gds/ez130_8t.gds ../technology/gds/sg13cmos5l_io.gds ../technology/gds/bondpad5l_70x70.gds ../technology/gds/RM_IHPSG13_1P_512x32_c2_bm_bist.gds ../technology/gds/RM_IHPSG13_1P_256x64_c2_bm_bist.gds" \
        -rd out_file=./out/croc_dft_sub.gds \
        -rd tech_file=./.klayout/tech/${technology}.lyt \
        -rd layer_map='' -rd seal_file='' -rd config_file='' -rd lef_files='../technology/lef/ez130_cmos5l_tech.lef' \
        -rd allow_empty='RM_IHPSG13_(1P|2P)_BITKIT_16x2_(CORNER|EDGE_TB|LE_con_corner|LE_con_edge_lr|LE_con_tap_lr|POWER_ramtap|TAP|TAP_LR)$' \
        -rm .klayout/def2stream.py
