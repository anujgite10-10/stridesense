# Apply the diode swaps and metal-1 links found by antenna_eco.py.
read_db $::env(IN); set block [ord::get_db_block]; set tech [ord::get_db_tech]; set k 0
proc mk {m name x y o} { global block; set i [odb::dbInst_create $block [[ord::get_db] findMaster $m] $name]; $i setOrient $o; $i setLocation $x $y; $i setPlacementStatus PLACED; return $i }
proc eco_diode {net fill x y o off w} { global block k; incr k
  odb::dbInst_destroy [$block findInst $fill]
  set d [mk sky130_fd_sc_hd__diode_2 "ant_eco_$k" [expr $x+$off*460] $y $o]; [$d findITerm DIODE] connect [$block findNet $net]
  foreach {s n} [list 0 $off [expr $off+2] [expr $w-$off-2]] { foreach f {8 4 2 1} { while {$n >= $f} { mk sky130_fd_sc_hd__fill_$f "fill_eco_${k}_$s" [expr $x+$s*460] $y $o; incr s $f; incr n -$f } } } }
proc eco_wire {net pts exist} { global block tech
  set w [[$block findNet $net] getWire]; set e [odb::dbWireEncoder]; $e append $w; $e newPath [$tech findLayer met1] ROUTED; set v [$tech findVia L1M1_PR]; set first 1
  foreach {x y} $pts { $e addPoint $x $y 0; if {$first && !$exist} { $e addTechVia $v; $e newPath [$tech findLayer met1] ROUTED; $e addPoint $x $y 0 }; set first 0 }
  $e addTechVia $v; $e end }
source pnr/antenna_eco_cmds.tcl
global_connect
check_placement -verbose
check_antennas -report_file results/antenna.rpt
write_db $::env(OUT); puts "DONE eco"
