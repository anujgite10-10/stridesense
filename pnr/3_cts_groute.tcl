source pnr/env.tcl
libs; read_db results/2_place.odb; source pnr/constraints.sdc; rc
set_dont_use {*probe* *lpflow*}
set_routing_layers -signal met1-met5 -clock met3-met5
set_wire_rc -signal -layer met2; set_wire_rc -clock -layer met5
repair_clock_inverters
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_8 -buf_list "sky130_fd_sc_hd__clkbuf_4 sky130_fd_sc_hd__clkbuf_8" -sink_clustering_enable
set_propagated_clock [all_clocks]
estimate_parasitics -placement
repair_clock_nets
set_placement_padding -global -left 0 -right 0
detailed_placement
estimate_parasitics -placement
repair_timing -hold -hold_margin 0.05
detailed_placement
check_placement -verbose
global_connect
pin_access
global_route -guide_file results/route.guide -congestion_iterations 60 -verbose
repair_antennas sky130_fd_sc_hd__diode_2 -iterations 3
check_placement -verbose
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
global_connect
write_db results/3_groute.odb
report_worst_slack -min; report_worst_slack -max; report_clock_skew
puts "DONE global route"
