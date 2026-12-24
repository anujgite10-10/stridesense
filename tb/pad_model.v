`timescale 1ns/1ps
// Functional stand-in for the GPIO pad: OE_N=0 drives PAD, INP_DIS=0 passes PAD to IN.
module sky130_ef_io__gpiov2_pad_wrapped (output IN, IN_H, TIE_HI_ESD, TIE_LO_ESD, inout PAD, AMUXBUS_A, AMUXBUS_B, PAD_A_NOESD_H, PAD_A_ESD_0_H, PAD_A_ESD_1_H,
  input OUT, OE_N, INP_DIS, HLD_H_N, ENABLE_H, ENABLE_VDDA_H, ENABLE_INP_H, ENABLE_VSWITCH_H, ENABLE_VDDIO, IB_MODE_SEL, VTRIP_SEL, SLOW, HLD_OVR, ANALOG_EN, ANALOG_SEL, ANALOG_POL, input [2:0] DM);
  assign TIE_HI_ESD = 1'b1, TIE_LO_ESD = 1'b0;
  assign PAD = (OE_N === 1'b0 && DM === 3'b110) ? OUT : 1'bz;
  assign IN  = (INP_DIS === 1'b0 && ENABLE_H === 1'b1) ? PAD : 1'b0;
  assign IN_H = IN;
endmodule
