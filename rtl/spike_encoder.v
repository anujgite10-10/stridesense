// Send-on-delta encoder. Each of the 9 accelerometer channels keeps a reference.
// While |x - ref| >= threshold, one event is emitted and ref moves one threshold
// towards x (at most 4 events per sample). Event id = {channel[3:0], falling}.
module spike_encoder (
  input  wire        clk, rst_n, clear,
  input  wire        smp_valid,
  input  wire [3:0]  smp_ch,
  input  wire signed [15:0] smp,
  input  wire [11:0] thr,
  output wire        ev_push,
  output wire [4:0]  ev_id,
  output wire        busy,
  output reg         frame_done      // pulses after channel 8 has been encoded
);
  reg signed [15:0] ref_q [0:8];
  reg signed [15:0] x;  reg [3:0] ch;  reg [2:0] n;  reg run;
  wire signed [15:0] r  = ref_q[ch];
  wire signed [17:0] d  = x - r;
  wire signed [17:0] t  = {6'b0, thr};
  wire up = (d >= t), dn = (d <= -t);
  wire go = run && (up || dn) && (n != 3'd4) && (thr != 0);
  assign ev_push = go;
  assign ev_id   = {ch, dn};
  assign busy    = run;
  integer i;
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin
      for (i = 0; i < 9; i = i + 1) ref_q[i] <= 0;
      x <= 0; ch <= 0; n <= 0; run <= 0; frame_done <= 0;
    end else begin
      frame_done <= 0;
      if (clear) begin for (i = 0; i < 9; i = i + 1) ref_q[i] <= 0; run <= 0; end
      else if (!run) begin
        if (smp_valid && smp_ch < 4'd9) begin x <= smp; ch <= smp_ch; n <= 0; run <= 1; end
      end else if (go) begin
        ref_q[ch] <= up ? r + {4'b0, thr} : r - {4'b0, thr};
        n <= n + 3'd1;
      end else begin
        run <= 0; frame_done <= (ch == 4'd8);
      end
    end
endmodule
