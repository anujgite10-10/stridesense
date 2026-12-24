`timescale 1ns/1ps
// Loads weights through the SPI pins, streams sensor samples through the SPI pins,
// and compares every time step with the integer model, bit for bit.
module tb_stridesense;
  parameter STEPS = 1920;
  parameter T = 2000;                       // 500 kHz clock
  reg clk = 0, rst_n = 0, sck = 0, cs_n = 1, mosi = 0;
  wire miso, cue, freeze, busy, event_o; wire [1:0] cls;
  always #(T/2) clk = ~clk;
`ifdef POSTLAYOUT             // flat netlist written after place and route, driven at the bond pads
  stridesense_chip dut ();
  assign dut.\pad_clk/pad .PAD = clk;
  assign dut.\pad_rst_n/pad .PAD = rst_n;
  assign dut.\pad_sck/pad .PAD = sck;
  assign dut.\pad_cs_n/pad .PAD = cs_n;
  assign dut.\pad_mosi/pad .PAD = mosi;
  assign miso = dut.\pad_miso/pad .PAD;
  assign cue = dut.\pad_cue/pad .PAD;
  assign freeze = dut.\pad_freeze/pad .PAD;
  assign busy = dut.\pad_busy/pad .PAD;
  assign event_o = dut.\pad_event/pad .PAD;
  assign cls[1] = dut.\pad_cls1/pad .PAD;
  assign cls[0] = dut.\pad_cls0/pad .PAD;
`elsif PADS                  // synthesised chip with pad ring, driven at the bond pads
  stridesense_chip dut ();
  assign dut.pad_clk.pad.PAD = clk;
  assign dut.pad_rst_n.pad.PAD = rst_n;
  assign dut.pad_sck.pad.PAD = sck;
  assign dut.pad_cs_n.pad.PAD = cs_n;
  assign dut.pad_mosi.pad.PAD = mosi;
  assign miso = dut.pad_miso.pad.PAD;
  assign cue = dut.pad_cue.pad.PAD;
  assign freeze = dut.pad_freeze.pad.PAD;
  assign busy = dut.pad_busy.pad.PAD;
  assign event_o = dut.pad_event.pad.PAD;
  assign cls[1] = dut.pad_cls1.pad.PAD;
  assign cls[0] = dut.pad_cls0.pad.PAD;
`else
  stridesense_core dut (.clk(clk), .rst_n(rst_n), .sck(sck), .cs_n(cs_n), .mosi(mosi), .miso(miso),
    .cue(cue), .freeze(freeze), .busy(busy), .event_o(event_o), .cls(cls));
`endif
  reg [31:0] pm [0:255]; reg [15:0] bias [0:3]; reg [15:0] smp [0:STEPS*9-1]; reg [59:0] exp [0:STEPS-1];
  integer i, j, k, err = 0, cyc = 0, cmax = 0, csum = 0, cue_rise = -1, evs = 0; reg [15:0] r0, r2, r3, r4, r5;
  integer c0; time t0;
  always @(posedge clk) begin cyc <= cyc + 1; if (event_o) evs <= evs + 1; end
  task b(input [31:0] d, input integer n);
    for (k = n - 1; k >= 0; k = k - 1) begin mosi = d[k]; #(3*T) sck = 1; #(3*T) sck = 0; end
  endtask
  task hdr(input w, input [2:0] t, input [7:0] a); begin cs_n = 0; #(3*T); b({16'd0, w, t, 4'b0, a}, 16); end endtask
  task fin; begin #(3*T) cs_n = 1; #(3*T); end endtask
  task rd(output [15:0] d); begin
    for (k = 15; k >= 0; k = k - 1) begin #(3*T) d[k] = miso; sck = 1; #(3*T) sck = 0; end end endtask
  initial begin
    $readmemh("tb/params.hex", pm); $readmemh("tb/bias.hex", bias);
    $readmemh("tb/samples.hex", smp); $readmemh("tb/expected.hex", exp);
    #(10*T) rst_n = 1; #(100*T);
    hdr(1, 1, 0); for (i = 0; i < 256; i = i + 1) b(pm[i], 32); fin;
    hdr(1, 0, 0); for (i = 0; i < 4; i = i + 1) b({16'd0, bias[i]}, 16); fin;
`ifdef VCD_IDLE
    #(200*T) $dumpfile("results/idle.vcd"); $dumpvars(0, dut); #(400*T) $finish;
`endif
`ifdef VCD
    #(200*T) $dumpfile("results/active.vcd"); $dumpvars(0, dut); t0 = $time;
`endif
    for (i = 0; i < STEPS; i = i + 1) begin
      hdr(1, 3, 0); for (j = 0; j < 9; j = j + 1) b({16'd0, smp[i*9+j]}, 16); fin;
      repeat (16) @(posedge clk);          // BUSY rises up to 11 clocks after the last sample bit
      c0 = cyc - 16; while (busy !== 0) @(posedge clk); #1;
      if (cyc - c0 > cmax) cmax = cyc - c0; csum = csum + cyc - c0;
      hdr(0, 0, 2); rd(r2); rd(r3); rd(r4); rd(r5); fin;
      if ({1'b0, freeze, cls, 1'b0, r5[6:0], r2, r3, r4} !== exp[i]) begin
        err = err + 1; if (err < 6) $display("MISMATCH step %0d got %h exp %h", i, {1'b0, freeze, cls, 1'b0, r5[6:0], r2, r3, r4}, exp[i]); end
      if (cue && cue_rise < 0) cue_rise = i;
    end
    $display("RESULT steps=%0d mismatches=%0d events=%0d max_wait_cycles=%0d cue_first_step=%0d", STEPS, err, evs, cmax, cue_rise);
`ifdef VCD
    $display("ACTIVE_NS %0d", $time - t0);
`endif
    $finish;
  end
endmodule
