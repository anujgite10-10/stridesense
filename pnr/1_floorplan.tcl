set P tools/orfs/flow/platforms
set M sky130_sram_1kbyte_1rw1r_32x256_8
set S tools/efabless_sram/$M
read_lef $P/sky130hd/lef/sky130_fd_sc_hd.tlef
read_lef $P/sky130hd/lef/sky130_fd_sc_hd_merged.lef
foreach f [glob $P/sky130io/lef/*.lef] { read_lef $f }
read_lef $S/$M.lef
read_liberty $P/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $S/${M}_TT_1p8V_25C.lib
read_liberty pnr/io_stub.lib
read_verilog results/netlist_synth.v
link_design stridesense_chip

set block [ord::get_db_block]
initialize_floorplan -die_area "0 0 1262.24 1380.40" -core_area "265.88 266.56 996.36 1113.84" -site unithd
source $P/sky130hd/make_tracks.tcl
proc um {v} { expr {int(round($v*1000))} }
proc put_fixed {inst master orient x y} {
  set b [ord::get_db_block]
  set i [$b findInst $inst]
  if {$i == "NULL"} { set i [odb::dbInst_create $b [[ord::get_db] findMaster $master] $inst] }
  $i setOrient $orient
  $i setLocation [um $x] [um $y]
  $i setPlacementStatus FIRM
}
source pnr/place.tcl
# supplies
foreach {n p t} {VDD {VPWR|VPB|vccd1|VCCD|VCCHIB} power VSS {VGND|VNB|vssd1|VSSD} ground VDDIO {VDDIO|VDDIO_Q|VSWITCH} power VSSIO {VSSIO|VSSIO_Q} ground VDDA {VDDA} power VSSA {VSSA} ground} {
  add_global_connection -net $n -inst_pattern {.*} -pin_pattern "^($p)\$" -$t
}
[ord::get_db_block] globalConnect
set_voltage_domain -name CORE -power VDD -ground VSS
define_pdn_grid -name grid -voltage_domains CORE
add_pdn_ring -grid grid -layers {met5 met4} -widths {8 8} -spacings {2 2} -core_offsets {6 6} -connect_to_pads -connect_to_pad_layers met3
add_pdn_stripe -grid grid -layer met1 -width 0.48 -pitch 5.44 -offset 0 -followpins
add_pdn_stripe -grid grid -layer met4 -width 1.6 -pitch 27.14 -offset 13.57 -extend_to_core_ring
add_pdn_stripe -grid grid -layer met5 -width 1.6 -pitch 27.2 -offset 13.6 -extend_to_core_ring
add_pdn_connect -grid grid -layers {met1 met4}
add_pdn_connect -grid grid -layers {met4 met5}
add_pdn_connect -grid grid -layers {met3 met4}
add_pdn_connect -grid grid -layers {met3 met5}
define_pdn_grid -name sram -voltage_domains CORE -macro -cells $M -halo {4 4 4 4} -grid_over_boundary
add_pdn_connect -grid sram -layers {met4 met5}
cut_rows -halo_width_x 6 -halo_width_y 6
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1
[ord::get_db_block] globalConnect
pdngen
# Four supply straps from the pads are centred off the manufacturing grid, so pdngen leaves out
# their met3-met4 via. Reuse the via array of the neighbouring strap, snapped to the grid.
proc ring_via {net x y} {
  set n [[ord::get_db_block] findNet $net]; set via NULL
  foreach w [$n getSWires] { foreach s [$w getWires] { if {[$s isVia] && [string match "via4_5_8000_24000*" [[$s getBlockVia] getName]]} { set via [$s getBlockVia]; set sw $w } } }
  if {$via == "NULL"} { puts "no via for $net"; exit 1 }
  odb::dbSBox_create $sw $via [um $x] [um $y] STRIPE
}
ring_via VDD 245.88 492.73;  ring_via VSS 255.88 793.73
ring_via VSS 1006.36 739.27; ring_via VDD 1016.36 438.27
foreach n {VDD VSS} { if {[catch {check_power_grid -net $n} e]} { puts "grid $n: $e" } else { puts "grid $n connected" } }
write_db results/1_floorplan.odb
write_def results/1_floorplan.def
puts "DONE floorplan insts [llength [$block getInsts]]"
