// Three leaky integrators (walk, stand, freeze), arg-max decision and cue timer.
module readout (
  input  wire        clk, rst_n, clear,
  input  wire        spk_en,            // add this neuron's output weights
  input  wire [17:0] wo,                // {freeze[5:0], stand[5:0], walk[5:0]}
  input  wire        step_en,           // leak + decide, once per time step
  input  wire signed [15:0] bias0, bias1, bias2,
  input  wire [7:0]  confirm, hold,
  output reg  [1:0]  cls,               // 0 walk, 1 stand, 2 freeze
  output wire        freeze, cue,
  output wire signed [15:0] v0_o, v1_o, v2_o
);
  reg signed [19:0] v0, v1, v2;
  reg [7:0] run, tmr;
  // Warm-up: after reset or clear the encoder is still locking on to gravity, so freeze
  // decisions are ignored for the first 128 steps (2 s at 64 Hz).
  reg [7:0] warm;
  wire signed [19:0] s0 = v0 + bias0, s1 = v1 + bias1, s2 = v2 + bias2;
  wire [1:0] win = (s2 > s0 && s2 > s1) ? 2'd2 : (s1 > s0) ? 2'd1 : 2'd0;
  wire [7:0] run_n = (win != 2'd2 || !warm[7]) ? 8'd0 : (run == 8'hff) ? run : run + 8'd1;
  assign freeze = (run >= confirm) && (run != 0);
  assign cue    = (tmr != 0);
  assign v0_o = v0[19:4]; assign v1_o = v1[19:4]; assign v2_o = v2[19:4];
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin v0 <= 0; v1 <= 0; v2 <= 0; cls <= 0; run <= 0; tmr <= 0; warm <= 0; end
    else if (clear) begin v0 <= 0; v1 <= 0; v2 <= 0; cls <= 0; run <= 0; tmr <= 0; warm <= 0; end
    else if (spk_en) begin
      v0 <= v0 + $signed(wo[5:0]); v1 <= v1 + $signed(wo[11:6]); v2 <= v2 + $signed(wo[17:12]);
    end else if (step_en) begin
      cls <= win; run <= run_n;
      if (!warm[7]) warm <= warm + 8'd1;
      tmr <= (run_n >= confirm && run_n != 0) ? hold : (tmr != 0) ? tmr - 8'd1 : 8'd0;
      v0 <= v0 - (v0 >>> 5); v1 <= v1 - (v1 >>> 5); v2 <= v2 - (v2 >>> 5);
    end
endmodule
