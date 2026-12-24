// StrideSense chip top: core logic plus a SKY130 pad ring (12 signal pads; the 12 supply
// pads are added at floorplan). Bond pads are reached through each pad cell's PAD pin, so
// this module has no ports of its own.
module gpio_in (output wire core_in);
  wire hi, lo, one, zero;
  sky130_fd_sc_hd__conb_1 tie (.HI(one), .LO(zero));
  sky130_ef_io__gpiov2_pad_wrapped pad (.IN(core_in), .OUT(zero), .OE_N(one), .INP_DIS(zero),
    .DM({zero, zero, one}), .TIE_HI_ESD(hi), .TIE_LO_ESD(lo), .HLD_H_N(hi), .ENABLE_H(hi),
    .ENABLE_VDDA_H(hi), .ENABLE_INP_H(lo), .ENABLE_VSWITCH_H(lo), .ENABLE_VDDIO(one), .IB_MODE_SEL(zero),
    .VTRIP_SEL(zero), .SLOW(zero), .HLD_OVR(zero), .ANALOG_EN(zero), .ANALOG_SEL(zero), .ANALOG_POL(zero));
endmodule
module gpio_out (input wire core_out);
  wire hi, lo, one, zero;
  sky130_fd_sc_hd__conb_1 tie (.HI(one), .LO(zero));
  sky130_ef_io__gpiov2_pad_wrapped pad (.IN(), .OUT(core_out), .OE_N(zero), .INP_DIS(one),
    .DM({one, one, zero}), .TIE_HI_ESD(hi), .TIE_LO_ESD(lo), .HLD_H_N(hi), .ENABLE_H(hi),
    .ENABLE_VDDA_H(hi), .ENABLE_INP_H(lo), .ENABLE_VSWITCH_H(lo), .ENABLE_VDDIO(one), .IB_MODE_SEL(zero),
    .VTRIP_SEL(zero), .SLOW(zero), .HLD_OVR(zero), .ANALOG_EN(zero), .ANALOG_SEL(zero), .ANALOG_POL(zero));
endmodule

module stridesense_chip;
  wire clk, rst_n, sck, cs_n, mosi, miso, cue, freeze, busy, event_o, tie1;
  wire [1:0] cls, rs;
  // reset synchroniser: asserts immediately, releases on the clock
  sky130_fd_sc_hd__conb_1  u_one (.HI(tie1), .LO());
  sky130_fd_sc_hd__dfrtp_1 u_rs0 (.CLK(clk), .D(tie1),  .RESET_B(rst_n), .Q(rs[0]));
  sky130_fd_sc_hd__dfrtp_4 u_rs1 (.CLK(clk), .D(rs[0]), .RESET_B(rst_n), .Q(rs[1]));
  stridesense_core core (.clk(clk), .rst_n(rs[1]), .sck(sck), .cs_n(cs_n), .mosi(mosi), .miso(miso),
    .cue(cue), .freeze(freeze), .busy(busy), .event_o(event_o), .cls(cls));
  gpio_in pad_clk (.core_in(clk));
  gpio_in pad_rst_n (.core_in(rst_n));
  gpio_in pad_sck (.core_in(sck));
  gpio_in pad_cs_n (.core_in(cs_n));
  gpio_in pad_mosi (.core_in(mosi));
  gpio_out pad_miso (.core_out(miso));
  gpio_out pad_cue (.core_out(cue));
  gpio_out pad_freeze (.core_out(freeze));
  gpio_out pad_busy (.core_out(busy));
  gpio_out pad_event (.core_out(event_o));
  gpio_out pad_cls1 (.core_out(cls[1]));
  gpio_out pad_cls0 (.core_out(cls[0]));
endmodule
