# gate-level activity for the power estimate: clock only, then 24 time steps back to back
M="tb/tb_stridesense.v tb/pad_model.v tb/cells_functional.v tb/physical_only.v tb/sky130_sram_1kbyte_1rw1r_32x256_8.v results/netlist_final.v"
iverilog -g2005 -DPOSTLAYOUT -DVCD_IDLE -Ptb_stridesense.STEPS=1 -o /tmp/pi $M && vvp /tmp/pi | grep -v readmem
iverilog -g2005 -DPOSTLAYOUT -DVCD -Ptb_stridesense.STEPS=24 -o /tmp/pa $M && vvp /tmp/pa | grep -v readmem | tee results/active.log
