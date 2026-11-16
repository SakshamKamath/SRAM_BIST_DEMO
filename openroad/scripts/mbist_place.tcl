# MBIST controller placement
#
# Moves the MBIST controller of an SRAM wrapper into a band along the pin edge of
# its own macro, if global placement left it far away (median distance > 'far').
# Without this, global placement can pull a controller far away from its SRAM:
# the macro pins span the whole macro width, so they do not anchor it, while
# the MBIST registers in SoC control and the shared error logic pull it away.
# Called in 02_placement after global placement and before detailed placement,
# which then legalizes the moved cells.
#
# Cells moved: the u_bist_controller cells in the macro's parent hierarchy. The
# muxes in front of the macro stay where global placement put them; packing them
# against the pins as well made that edge unroutable.
# The band is as wide as the macro, starts 'gap' um from the pin edge (outside
# the row-cut halo) and is filled to 'density', but at least 'min_h' um high.
# Cells keep their relative order from global placement.

proc mbist_wrapper_cells { block macro } {
  set name   [$macro getName]
  set prefix "[string range $name 0 [string last / $name]]u_bist_controller"
  set cells [list]
  foreach inst [$block getInsts] {
    if { [string first $prefix [$inst getName]] != 0 } { continue }
    if { [[$inst getMaster] getType] != "CORE" || [$inst isFixed] } { continue }
    lappend cells $inst
  }
  return $cells
}

# median Manhattan distance (um) between a list of cells and a macro
proc mbist_median_distance { macro cells } {
  set mb [$macro getBBox]
  set ds [list]
  foreach c $cells {
    set cb [$c getBBox]
    set dx [expr {max(0, max([$mb xMin] - [$cb xMax], [$cb xMin] - [$mb xMax]))}]
    set dy [expr {max(0, max([$mb yMin] - [$cb yMax], [$cb yMin] - [$mb yMax]))}]
    lappend ds [ord::dbu_to_microns [expr {$dx + $dy}]]
  }
  set ds [lsort -real $ds]
  return [list [lindex $ds [expr {[llength $ds] / 2}]] [lindex $ds end]]
}

proc place_mbist_near_srams { {far 100.0} {density 0.25} {min_h 40.0} {gap 12.0} } {
  set block [ord::get_db_block]
  foreach macro [$block getInsts] {
    if { ![string match RM_IHPSG13_* [[$macro getMaster] getName]] } { continue }
    set cells [mbist_wrapper_cells $block $macro]
    if { ![llength $cells] } { continue }
    set med [lindex [mbist_median_distance $macro $cells] 0]
    if { $med <= $far } {
      utl::report [format "MBIST: %s controller already %.1f um from its SRAM, not moved" [$macro getName] $med]
      continue
    }

    # pins are on the bottom edge of the master: bottom for R0, top for MX
    set orient [$macro getOrient]
    set bb [$macro getBBox]
    set mx0 [ord::dbu_to_microns [$bb xMin]]
    set mx1 [ord::dbu_to_microns [$bb xMax]]
    set my0 [ord::dbu_to_microns [$bb yMin]]
    set my1 [ord::dbu_to_microns [$bb yMax]]
    set area 0.0
    foreach c $cells {
      set m [$c getMaster]
      set area [expr {$area + [ord::dbu_to_microns [$m getWidth]] * [ord::dbu_to_microns [$m getHeight]]}]
    }
    set bw [expr {$mx1 - $mx0}]
    set bh [expr {max($area / ($density * $bw), $min_h)}]
    switch $orient {
      R0      { set by1 [expr {$my0 - $gap}]; set by0 [expr {$by1 - $bh}] }
      MX      { set by0 [expr {$my1 + $gap}]; set by1 [expr {$by0 + $bh}] }
      default { utl::warn FLW 103 "[$macro getName]: orientation $orient not handled"; continue }
    }

    # scale the global-placement positions (dbu) into the band (um)
    set xs [list]; set ys [list]
    foreach c $cells { lassign [$c getLocation] x y; lappend xs $x; lappend ys $y }
    set gx0 [tcl::mathfunc::min {*}$xs]; set gx1 [tcl::mathfunc::max {*}$xs]
    set gy0 [tcl::mathfunc::min {*}$ys]; set gy1 [tcl::mathfunc::max {*}$ys]
    set sx [expr {$gx1 > $gx0 ? double($bw) / ($gx1 - $gx0) : 0.0}]
    set sy [expr {$gy1 > $gy0 ? double($bh) / ($gy1 - $gy0) : 0.0}]
    foreach c $cells x $xs y $ys {
      set m  [$c getMaster]
      set cw [ord::dbu_to_microns [$m getWidth]]
      set ch [ord::dbu_to_microns [$m getHeight]]
      set nx [expr {$mx0 + min(($x - $gx0) * $sx, $bw - $cw)}]
      set ny [expr {$by0 + min(($y - $gy0) * $sy, $bh - $ch)}]
      $c setLocation [ord::microns_to_dbu $nx] [ord::microns_to_dbu $ny]
      $c setPlacementStatus PLACED
    }
    utl::report [format "MBIST: %3d controller cells of %s (median %.1f um away) -> band x %.1f-%.1f, y %.1f-%.1f" \
                 [llength $cells] [$macro getName] $med $mx0 $mx1 $by0 $by1]
  }
}

# Report: distance of every MBIST controller to its macro (after placement)
proc report_mbist_distance { file } {
  set block [ord::get_db_block]
  set fh [open $file w]
  puts $fh [format "%-90s %6s %10s %10s" wrapper cells median_um worst_um]
  foreach macro [$block getInsts] {
    if { ![string match RM_IHPSG13_* [[$macro getMaster] getName]] } { continue }
    set cells [mbist_wrapper_cells $block $macro]
    if { ![llength $cells] } { continue }
    lassign [mbist_median_distance $macro $cells] med worst
    set n [string range [$macro getName] 0 [string last / [$macro getName]]]
    puts $fh [format "%-90s %6d %10.1f %10.1f" $n [llength $cells] $med $worst]
  }
  close $fh
  utl::report "MBIST: controller-to-SRAM distances in $file"
}
