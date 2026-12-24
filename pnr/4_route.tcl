source pnr/env.tcl
read_db results/3_groute.odb
detailed_route -output_drc results/route_drc.rpt -output_maze results/maze.log -bottom_routing_layer met1 -top_routing_layer met5 -droute_end_iter 50 -verbose 1
write_db results/4_route.odb
puts "DONE route"
