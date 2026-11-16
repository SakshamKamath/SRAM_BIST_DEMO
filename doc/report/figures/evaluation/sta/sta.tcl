source [file dirname [info script]]/load.tcl
set_false_path -through [get_pins -hierarchical *i_tc_clk_mux2_rst_no/i_mux/Y]
# GPIO pad input -> same pad output only exists while the driver is off (out_en = 0)
set_false_path -from [get_ports gpio*] -to [get_ports gpio*]
# functional mode: the isolation clock mux selects the system clock
set m [get_pins -of_objects [get_cells -hierarchical *i_main_xbar*dft_tck_mux*] -filter "direction == input"]
set m [lsearch -all -inline -glob [lmap p $m {get_full_name $p}] */S0]
set m [get_pins $m]
puts "isol mux sel pins: [llength $m]"
foreach p $m { set_case_analysis 0 $p }
proc w {name args} {
  set p [lindex [eval find_timing_paths -path_delay max -group_count 1 $args] 0]
  if {$p eq ""} { puts "RES $name none"; return }
  puts "RES $name [format %.2f [get_property $p slack]] | [get_full_name [get_property $p startpoint]] -> [get_full_name [get_property $p endpoint]]"
}
set sysd [all_registers -clock clk_sys -data_pins]
set sysc [all_registers -clock clk_sys -clock_pins]
proc pick {l pat {not ""}} { set o {}; foreach p $l { set n [get_full_name $p]; if {[string match $pat $n] && ($not eq "" || ![string match $not $n])} {lappend o $p} }; return $o }
w core   -from $sysc -to [pick $sysd *i_core_wrap*]
w xbar   -from $sysc -to [pick $sysd *i_main_xbar*]
w vad    -from $sysc -to [pick $sysd *i_user*]
w sys_r2r -from $sysc -to $sysd
w jtg_r2r -from [all_registers -clock clk_jtg -clock_pins] -to [all_registers -clock clk_jtg -data_pins]
w in2reg_sys -from [all_inputs] -to $sysd
w reg2out_sys -from $sysc -to [all_outputs]
w gpio_out -to [get_ports gpio*]
w gpio_in -from [get_ports gpio*]
w uart_tx -to [get_ports uart_tx_o]
w uart_rx -from [get_ports uart_rx_i]
w tdo -to [get_ports jtag_tdo_o]
