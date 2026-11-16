# Boundary-scan cell placement
#
# Moves the cells of every boundary-scan register (BSR) bit next to the pad it
# belongs to. Called in 02_placement after global placement and before detailed
# placement, which then legalizes the moved cells on the nearest free sites.
#
# Cells of BSR bit i:
# - its two flip-flops, bsc_shiftreg_q[i] and bsc_latchedreg_q[i]
# - the boundary glue at the croc_chip level (no '/' in the name) that drives
#   the pad's c2p pin or reads its p2c pin (the BSR muxes)
# - the cell driving each flip-flop's D pin, if it only drives that flip-flop

# BSR bit order, see croc_chip.sv (InOfs, OutOfs, UnusedOfs, GpioOfs)
proc bscan_pads {} {
  set pads [list pad_uart_rx_i pad_testmode_i pad_uart_tx_o pad_status_o]
  for {set i 0} {$i < 4}  {incr i} { lappend pads "pad_unused${i}_o" }
  for {set i 0} {$i < 32} {incr i} { lappend pads "pad_gpio${i}_io" }
  return $pads
}

proc bscan_is_glue { inst } {
  # standard cell at the croc_chip level (the SoC is its own hierarchy)
  return [expr {[string first "/" [$inst getName]] < 0 &&
                [[$inst getMaster] getType] == "CORE" &&
                ![$inst isFixed]}]
}

# Instances on a net, excluding 'self'; dir = "out" (drivers) or "in" (loads)
proc bscan_net_insts { net self dir } {
  set res [list]
  if { $net == "NULL" } { return $res }
  foreach it [$net getITerms] {
    set inst [$it getInst]
    if { $inst == $self } { continue }
    if { $dir == "out" && ![$it isOutputSignal] } { continue }
    if { $dir == "in"  && ![$it isInputSignal] }  { continue }
    lappend res $inst
  }
  return $res
}

proc bscan_bit_cells { block i pad } {
  set cells [list]
  set wrap "i_bndscan_jtag_top.i_bndscan_jtag_wrap"
  foreach reg [list bsc_shiftreg_q bsc_latchedreg_q] {
    set ff [$block findInst "${wrap}.${reg}_${i}__reg"]
    if { $ff == "NULL" } { utl::warn FLW 101 "BSR flop ${reg}\[$i\] not found"; continue }
    lappend cells $ff
    # D-pin driver, if it only drives this flop
    set d [$ff findITerm D]
    if { $d == "NULL" } { continue }
    set dnet [$d getNet]
    foreach drv [bscan_net_insts $dnet $ff out] {
      if { [bscan_is_glue $drv] && [llength [bscan_net_insts $dnet $drv in]] == 1 } {
        lappend cells $drv
      }
    }
  }
  set p [$block findInst $pad]
  foreach {pin dir} [list c2p out p2c in] {
    set it [$p findITerm $pin]
    if { $it == "NULL" } { continue }
    foreach inst [bscan_net_insts [$it getNet] $p $dir] {
      if { [bscan_is_glue $inst] } { lappend cells $inst }
    }
  }
  return [lsort -unique $cells]
}

proc place_bscan_near_pads { {inset 12.0} } {
  set block [ord::get_db_block]
  set core  [ord::get_core_area]
  lassign $core cx0 cy0 cx1 cy1
  set moved 0
  set i 0
  foreach pad [bscan_pads] {
    set p [$block findInst $pad]
    if { $p == "NULL" } { utl::warn FLW 102 "Pad $pad not found"; incr i; continue }
    set bb [$p getBBox]
    set px [ord::dbu_to_microns [expr {([$bb xMin] + [$bb xMax]) / 2}]]
    set py [ord::dbu_to_microns [expr {([$bb yMin] + [$bb yMax]) / 2}]]
    # closest point of the core box, moved inwards by 'inset'
    set tx [expr {min(max($px, $cx0 + $inset), $cx1 - $inset)}]
    set ty [expr {min(max($py, $cy0 + $inset), $cy1 - $inset)}]
    set cells [bscan_bit_cells $block $i $pad]
    foreach c $cells {
      $c setLocation [ord::microns_to_dbu $tx] [ord::microns_to_dbu $ty]
      $c setPlacementStatus PLACED
      incr moved
    }
    utl::report [format "BSR bit %2d  %-16s %2d cells -> (%.1f, %.1f)" $i $pad [llength $cells] $tx $ty]
    incr i
  }
  utl::report "Boundary scan: moved $moved cells next to their pads"
}

# Report: distance of every BSR flop to its pad (after placement)
proc report_bscan_distance { file } {
  set block [ord::get_db_block]
  set fh [open $file w]
  puts $fh [format "%-4s %-16s %-18s %10s" bit pad flop dist_um]
  set i 0
  set worst 0.0
  foreach pad [bscan_pads] {
    set p [$block findInst $pad]
    set pb [$p getBBox]
    foreach reg [list bsc_shiftreg_q bsc_latchedreg_q] {
      set ff [$block findInst "i_bndscan_jtag_top.i_bndscan_jtag_wrap.${reg}_${i}__reg"]
      if { $ff == "NULL" } { continue }
      set fb [$ff getBBox]
      # Manhattan distance between the flop and the pad's inner edge box
      set dx [expr {max(0, max([$pb xMin] - [$fb xMax], [$fb xMin] - [$pb xMax]))}]
      set dy [expr {max(0, max([$pb yMin] - [$fb yMax], [$fb yMin] - [$pb yMax]))}]
      set d  [ord::dbu_to_microns [expr {$dx + $dy}]]
      set worst [expr {max($worst, $d)}]
      puts $fh [format "%-4d %-16s %-18s %10.1f" $i $pad $reg $d]
    }
    incr i
  }
  puts $fh [format "worst: %.1f um" $worst]
  close $fh
  utl::report [format "Boundary scan: worst flop-to-pad distance %.1f um (%s)" $worst $file]
}
