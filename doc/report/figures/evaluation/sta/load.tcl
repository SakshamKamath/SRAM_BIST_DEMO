set L /home/sem26h3/Documents/SEM_PROJ/NORMAL/technology/lib
set F /home/sem26h3/Documents/SEM_PROJ/NORMAL/technology/lef
read_lef $F/ez130_cmos5l_tech.lef
read_lef $F/ez130_8t.lef
read_lef $F/sg13cmos5l_io.lef
read_lef $F/bondpad5l_70x70.lef
foreach f [glob $F/RM_IHPSG13*.lef] { read_lef $f }
read_liberty $L/ez130_8t_tt_1p20v_25c.lib
read_liberty $L/sg13cmos5l_io_typ_1p2V_3p3V_25C.lib
foreach f [glob $L/RM_IHPSG13*_typ_1p20V_25C.lib] { read_liberty $f }
read_verilog $::env(NET)
link_design croc_chip
cd /home/sem26h3/Documents/SEM_PROJ/DEMO/openroad
read_sdc src/constraints.sdc
if {[info exists ::env(CASE)]} { eval $::env(CASE) }
