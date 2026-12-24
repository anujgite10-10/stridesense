# List failing pins with the fillers and same-net diodes around them.
read_db $::env(IN); set b [ord::get_db_block]; check_antennas -report_file results/ant_in.rpt
set f [open results/ant_in.rpt]; set t [read $f]; close $f; set o [open /tmp/ant.lst w]; array unset seen
proc bx {i} { set z [$i getBBox]; return "([$z xMin],[$z yMin],[$z xMax],[$z yMax])" }
foreach l [split $t "\n"] {
  if {[regexp {^\s*Pin: *(\S+)/(\w+) \((\S+)\)} $l -> in pn m]} { set c [list $in $pn $m] }
  if {[string match "*VIOL*" $l] && ![info exists seen($c)]} { set seen($c) 1; lassign $c in pn m; set i [$b findInst $in]; set bb [$i getBBox]; set net [[$i findITerm $pn] getNet]; set fl {}; set di {}
    foreach q [$b getInsts] { set mn [[$q getMaster] getName]; if {![string match "*fill*" $mn] && ![string match "*diode*" $mn]} continue
      set z [$q getBBox]; if {abs([$z yMin]-[$bb yMin]) > 2800 || [$z xMax] < [$bb xMin]-12000 || [$z xMin] > [$bb xMax]+12000} continue
      if {[string match "*diode*" $mn]} { if {[[[$q findITerm DIODE] getNet] getName] == [$net getName]} { lappend di "([bx $q],'[$q getOrient]')" } } else { lappend fl "([bx $q],'[$q getOrient]','$mn','[$q getName]')" } }
    puts $o "('$in','$pn','$m','[$net getName]','[$i getOrient]',[bx $i],\[[join $fl ,]\],\[[join $di ,]\])" } }
close $o
