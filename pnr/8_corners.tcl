# Setup and hold at slow, typical and fast corners, with extracted wires.
# The SRAM vendor supplies a typical-corner library only, so the SRAM is the same in all three.
source pnr/env.tcl
define_corners ss tt ff
read_liberty -corner ss tools/corners/sky130_fd_sc_hd__ss_100C_1v60.lib
read_liberty -corner tt $P/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty -corner ff tools/corners/sky130_fd_sc_hd__ff_n40C_1v95.lib
foreach c {ss tt ff} { read_liberty -corner $c $S/${M}_TT_1p8V_25C.lib; read_liberty -corner $c pnr/io_stub.lib }
read_db $::env(FINAL); source pnr/constraints.sdc; set_propagated_clock [all_clocks]
foreach c {ss tt ff} { read_spef -corner $c results/chip.spef }
foreach c {ss tt ff} {
  puts "== $c setup"; report_checks -corner $c -path_delay max -format end -digits 3
  puts "== $c hold";  report_checks -corner $c -path_delay min -format end -digits 3
  report_checks -corner $c -path_delay min > results/timing_hold_$c.rpt
  report_checks -corner $c -path_delay max > results/timing_setup_$c.rpt }
puts "== all corners"; report_worst_slack -max; report_worst_slack -min; report_tns
