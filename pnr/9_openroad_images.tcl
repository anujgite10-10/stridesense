# Pictures drawn by OpenROAD itself (run with: openroad -gui -exit pnr/9_openroad_images.tcl).
# Same steps as OpenROAD-flow-scripts' save_images.tcl. Colours are OpenROAD's own.
source pnr/env.tcl
libs; read_db $::env(FINAL); source pnr/constraints.sdc; rc
set_propagated_clock [all_clocks]; read_spef results/chip.spef
set O layout/openroad; set core "255 255 1007 1125"; set rd 0.6; set rf 0.4
proc on  {args} { foreach c $args { if {[catch {gui::set_display_controls $c visible true}]}  { puts "NO CONTROL $c" } } }
proc off {args} { foreach c $args { if {[catch {gui::set_display_controls $c visible false}]} { puts "NO CONTROL $c" } } }
proc fresh {} { off "*"; on "Layers/*" "Shape Types/*" "Misc/Instances/Pins" "Misc/Scale bar" "Misc/Detailed view" "Misc/Highlight selected" }
gui::clear_highlights -1; gui::clear_selections; gui::fit
# a: floorplan, power stripes, macros and I/O pads
fresh; on "Nets/Power" "Nets/Ground" "Instances/Macro" "Instances/Pads/*"
save_image -area "-12 -12 1275 1393" -resolution $rd $O/a_floorplan_power.png
# b: clock nets, buffers, flip-flops
fresh; on "Nets/Clock" "Instances/Macro" "Instances/StdCells/Clock tree/*" "Instances/StdCells/Sequential"
select -name "clkbuf*" -type Inst
save_image -area $core -resolution $rf $O/b_clock_tree.png
gui::clear_selections
foreach c [all_clocks] { save_clocktree_image $O/b_clock_tree_diagram.png -clock [get_name $c] -width 2200 -height 1100 }
# c: placement density heat map, 10 um bins
fresh; off "Shape Types/Routing/*"; on "Instances/*"; off "Instances/Physical/*"
gui::set_heatmap Placement GridX 10; gui::set_heatmap Placement GridY 10
foreach k {Taps Filler IO} { gui::set_heatmap Placement $k 0 }
gui::set_heatmap Placement ShowLegend 1
on "Heat Maps/Placement Density"
save_image -area $core -resolution $rf $O/c_cell_density.png
gui::dump_heatmap Placement results/placement_density.csv
off "Heat Maps/Placement Density"
# extra: placement, routing
save_image -area $core -resolution $rf $O/d_placement.png
fresh; on "Nets/*" "Instances/*"; off "Nets/Power" "Nets/Ground" "Instances/Physical/*"
save_image -area $core -resolution $rf $O/e_routing.png
fresh; on "Nets/*" "Instances/*"
save_image -area "-12 -12 1275 1393" -resolution $rd $O/f_whole_chip.png
puts "DONE images"
