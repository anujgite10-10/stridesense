# Dump instances and pin connections straight from the layout database, for LVS.
read_db $::env(FINAL)
set f [open /tmp/conn.txt w]
foreach i [[ord::get_db_block] getInsts] {
  puts $f "I [$i getName] [[$i getMaster] getName]"
  foreach t [$i getITerms] { set n [$t getNet]; if {$n != "NULL"} { puts $f "P [[$t getMTerm] getName] [$n getName]" } } }
close $f
# Pin shapes of the SRAMs and signal pads, plus one shape per logic pin, in chip coordinates.
set f [open /tmp/pins.txt w]
foreach i [[ord::get_db_block] getInsts] {
  set m [[$i getMaster] getName]; set macro [expr {[string match "sky130_sram*" $m] || [string match "sky130_ef_io__gpio*" $m] || [string match "sky130_ef_io__vccd*" $m] || [string match "sky130_ef_io__vssd*" $m]}]
  if {!$macro && ![string match "sky130_fd_sc_hd*" $m]} continue
  if {[string match "*fill*" $m] || [string match "*tap*" $m]} continue
  set tr [$i getTransform]; set of [$tr getOffset]; set o "[$i getOrient] $of"
  foreach t [$i getITerms] { set n [$t getNet]; if {$n == "NULL"} continue
    if {[$n getSigType] != "SIGNAL" && !$macro} continue
    foreach mp [[$t getMTerm] getMPins] { foreach b [$mp getGeometry] {
      if {[$b getTechLayer] == "NULL"} continue
      puts $f "[expr {$macro ? {M} : {C}}] [$i getName] [[$t getMTerm] getName] [$n getName] [[$b getTechLayer] getName] [$b xMin] [$b yMin] [$b xMax] [$b yMax] $o" } } } }
close $f
