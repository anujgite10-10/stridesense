set P tools/orfs/flow/platforms
set M sky130_sram_1kbyte_1rw1r_32x256_8
set S tools/efabless_sram/$M
proc libs {} { global P S M
  read_liberty $P/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
  read_liberty $S/${M}_TT_1p8V_25C.lib
  read_liberty pnr/io_stub.lib }
proc rc {} { global P; source $P/sky130hd/setRC.tcl }
