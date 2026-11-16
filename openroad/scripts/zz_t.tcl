source scripts/startup.tcl
load_checkpoint 01_${proj_name}.floorplan
setDefaultParasitics
set_dont_use $dont_use_cells
puts "ZZ A [exec ps -o rss= -p [pid]]"; flush stdout
report_checks -path_delay max -group_path_count 1 -format end
puts "ZZ B after sys-check on floorplan [exec ps -o rss= -p [pid]]"; flush stdout
set clock_nets [get_nets -of_objects [get_pins -of_objects "*_reg" -filter "name == CLK"]]
set_dont_touch $clock_nets
repair_tie_fanout $tieHiPin
repair_tie_fanout $tieLoPin
remove_buffers
puts "ZZ C after remove_buffers [exec ps -o rss= -p [pid]]"; flush stdout
report_checks -path_delay max -format end
puts "ZZ D [exec ps -o rss= -p [pid]]"; flush stdout
repair_design
puts "ZZ E after repair_design [exec ps -o rss= -p [pid]]"; flush stdout
report_checks -path_delay max -format end
puts "ZZ F [exec ps -o rss= -p [pid]]"; flush stdout
