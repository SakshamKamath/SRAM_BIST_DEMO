# Stage 06: Image of the routed chip for the DFT layout figure
#
# Loads the final database (out/${proj_name}.odb) and saves the full routed layout
# (cells, routing, power grid, pads) of the whole die at a fixed scale:
#   reports/06_${proj_name}.layout.png    RES um per pixel, origin = die origin
# doc/report/figures/evaluation/make_layout_fig.py colours the DFT cells on top.

source scripts/startup.tcl
read_db ${out_dir}/${proj_name}.odb

set res [expr {[info exists ::env(RES)] ? $::env(RES) : 0.5}]

set controls [default_view]
lappend controls [list "Misc/Instances/Names" false]
lappend controls [list "Misc/Scale bar"       false]

set area [ord::get_die_area]
generate_image $area $res $controls ${report_dir}/06_${proj_name}.layout.png
utl::report "Saved ${report_dir}/06_${proj_name}.layout.png (die $area, $res um/px)"
exit
