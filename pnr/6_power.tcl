source pnr/env.tcl
libs; read_db $::env(FINAL)
create_clock -name clk -period 2000 [get_pins pad_clk/pad/IN]
set_propagated_clock [all_clocks]; read_spef results/chip.spef
foreach v {idle active} {
  read_power_activities -scope tb_stridesense/dut -vcd results/$v.vcd
  puts "== $v"; report_power -digits 4
  foreach b {core/u_spi core/u_enc core/u_fifo core/u_ctl core/u_neu core/u_out core/u_sram_param core/u_sram_state} {
    puts "inst $b"; report_power -instances [get_cells "$b*"] -digits 4 }
}
