source pnr/env.tcl
libs; read_db results/1_floorplan.odb; source pnr/constraints.sdc; rc
set block [ord::get_db_block]
proc put_fixed args {}
source pnr/place.tcl
# 1. export the netlist with each cell's block; loose cells (pad ties, reset flops) join the control block
set names [array names region]; set cells {}; array unset id
foreach i [$block getInsts] {
  if {[$i isFixed]} continue
  if {[string match "pad_*/tie" [$i getName]]} {           ;# pad tie cells go to the core edge nearest their pad
    set bb [[$block findInst [string map {/tie /pad} [$i getName]]] getBBox]
    set px [expr ([$bb xMin]+[$bb xMax])/2]; set py [expr ([$bb yMin]+[$bb yMax])/2]
    $i setOrient R0; $i setLocation [expr max(267000,min(993000,$px))] [expr max(268000,min(1108000,$py))]; $i setPlacementStatus PLACED; continue }
  set r [lsearch $names "core/u_ctl"]; set k 0
  foreach n $names { if {[string match "$n/*" [$i getName]]} { set r $k }; incr k }
  set id([$i getName]) [llength $cells]; lappend cells [list [$i getName] $r [expr [[$i getMaster] getWidth]/1000.]]
}
set f [open /tmp/cells.txt w]; puts $f "[llength $names] [llength $cells]"
foreach n $names { puts $f $region($n) }; foreach c $cells { puts $f $c }; close $f
set out {}; set pins 0
foreach n [$block getNets] {
  if {[$n getSigType] != "SIGNAL"} continue
  set it [$n getITerms]; if {[llength $it] < 2 || [llength $it] > 150} continue
  set m {}; set a 1e9; set b -1e9; set c 1e9; set d -1e9
  foreach t $it { set i [$t getInst]
    if {[info exists id([$i getName])]} { lappend m $id([$i getName]) } else {
      set bb [$t getBBox]; set px [expr ([$bb xMin]+[$bb xMax])/2000.]; set py [expr ([$bb yMin]+[$bb yMax])/2000.]
      if {$px<$a} {set a $px}; if {$px>$b} {set b $px}; if {$py<$c} {set c $py}; if {$py>$d} {set d $py} } }
  if {[llength $m] == 0} continue
  set m [lsort -unique -integer $m]; incr pins [llength $m]; lappend out "[llength $m] $a $b $c $d $m"
}
set f [open /tmp/nets.txt w]; puts $f "[llength $out] $pins"; foreach l $out { puts $f $l }; close $f
# 2. region-constrained annealing
puts [exec /tmp/region_place /tmp/cells.txt /tmp/nets.txt /tmp/place.txt]
set f [open /tmp/place.txt]; while {[gets $f l] >= 0} { lassign $l n x y; set i [$block findInst $n]
  $i setOrient R0; $i setLocation [expr int($x*1000)] [expr int($y*1000)]; $i setPlacementStatus PLACED }; close $f
# 3. legalise, then fix slow or overloaded nets
detailed_placement
set_dont_use {*probe* *lpflow*}
estimate_parasitics -placement
repair_design
# Antenna protection up front: every logic input on a long net gets a diode beside it (inputs of
# the same net within 16 um share one), so no long wire can charge a gate during manufacturing.
set k 0; set dm [[ord::get_db] findMaster sky130_fd_sc_hd__diode_2]
foreach n [$block getNets] {
  if {[$n getSigType] != "SIGNAL"} continue
  set bb [$n getTermBBox]; if {[$bb dx] + [$bb dy] < 230000} continue
  set near {}
  foreach t [$n getITerms] { set i [$t getInst]
    if {[$t getIoType] != "INPUT" || ![string match "sky130_fd_sc_hd*" [[$i getMaster] getName]] || [[$t getMTerm] getName] == "CLK"} continue
    set b [$i getBBox]; set x [$b xMax]; set y [$b yMin]; set skip 0
    foreach q $near { if {abs([lindex $q 0]-$x) + abs([lindex $q 1]-$y) < 16000} { set skip 1; break } }
    if {$skip} continue
    lappend near [list $x $y]; set d [odb::dbInst_create $block $dm "ant_[incr k]"]
    [$d findITerm DIODE] connect $n; $d setOrient R0; $d setLocation $x $y; $d setPlacementStatus PLACED } }
puts "antenna diodes $k"
global_connect
detailed_placement
check_placement -verbose
write_db results/2_place.odb
save_image -resolution 1 /tmp/pl.png
report_worst_slack; puts "DONE place"
