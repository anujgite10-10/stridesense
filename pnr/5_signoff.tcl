source pnr/env.tcl
libs; read_db $::env(FINAL); source pnr/constraints.sdc; rc
set_propagated_clock [all_clocks]
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $P/sky130hd/rcx_patterns.rules
write_spef results/chip.spef
read_spef results/chip.spef
puts "== setup"; report_worst_slack -max; report_tns
puts "== hold"; report_worst_slack -min; report_clock_skew
report_check_types -max_slew -max_cap -violators
report_checks -path_delay max -fields {slew cap} > results/timing_setup.rpt
report_checks -path_delay min > results/timing_hold.rpt
report_design_area
puts "== antenna"; check_antennas
write_verilog results/netlist_final.v
write_def results/stridesense_chip.def
puts "DONE signoff"
