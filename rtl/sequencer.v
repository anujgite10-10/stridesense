// Control: configuration registers, SRAM access and the per-step neuron loop.
module sequencer (
  input  wire        clk, rst_n,
  // SPI write bus / read bus
  input  wire        wr_en, input wire [2:0] wr_tgt, input wire [7:0] wr_addr,
  input  wire [31:0] wr_data, input wire [2:0] rd_addr, output reg [15:0] rd_data,
  // encoder / fifo
  output wire        smp_valid, input wire frame_done,
  output reg  [11:0] enc_thr, output wire clear, output wire fifo_clr,
  output reg  [5:0]  ev_ptr, input wire [5:0] ev_cnt,
  // neuron core
  output wire        ld_par, ld_st, acc_en, rot_en, rot_first, input wire spike,
  // readout
  output wire        spk_en, step_en,
  output reg signed [15:0] bias0, bias1, bias2, output reg [7:0] confirm, hold,
  input  wire [1:0]  cls, input wire freeze, cue,
  input  wire signed [15:0] v0, v1, v2,
  // SRAM ports
  output wire        p_csb, p_web, s_csb, s_web,
  output wire [7:0]  p_addr, s_addr, output wire s_zero,
  output wire        busy
);
  localparam INIT=3'd0, IDLE=3'd1, READ=3'd2, ACC=3'd4, ROT=3'd5, WB=3'd6, STEP=3'd7;
  reg [2:0] st;  reg [5:0] nrn;  reg [3:0] k;  reg clr_req;
  reg [15:0] steps;  reg [6:0] nspk, nspk_q;

  wire w_p = wr_en && wr_tgt == 3'd1;
  wire w_r = wr_en && wr_tgt == 3'd0;
  assign smp_valid = wr_en && wr_tgt == 3'd3;
  assign clear = clr_req;
  assign busy  = (st != IDLE);

  // READ takes 5 cycles: addresses go out in k=0..3, words arrive in k=1..4
  assign ld_par = (st == READ) && (k != 0);
  assign ld_st  = (st == READ) && (k == 4'd4);
  assign acc_en = (st == ACC);
  assign rot_en = (st == ROT);
  assign rot_first = (k == 0);
  assign spk_en = (st == WB) && spike;
  assign step_en = (st == STEP);
  assign fifo_clr = (st == STEP) || clr_req;

  // host writes to the parameter SRAM are allowed only while the core is idle
  wire host_p = w_p && !busy;
  assign p_addr = host_p ? wr_addr : {nrn, k[1:0]};
  assign p_csb = !((st == READ && k < 4'd4) || host_p);  assign p_web = !host_p;
  assign s_addr = {2'b00, nrn};
  assign s_csb = !((st == READ && k == 4'd3) || st == WB || st == INIT);
  assign s_web = !(st == WB || st == INIT);
  assign s_zero = (st == INIT);

  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin
      st <= INIT; nrn <= 0; k <= 0; ev_ptr <= 0; steps <= 0; nspk <= 0; nspk_q <= 0; clr_req <= 0;
      enc_thr <= 12'd40; bias0 <= 0; bias1 <= 0; bias2 <= 0; confirm <= 8'd8; hold <= 8'd128;
    end else begin
      clr_req <= 0;
      if (w_r) case (wr_addr[2:0])
        3'd0: enc_thr <= wr_data[11:0];
        3'd1: bias0 <= wr_data[15:0];
        3'd2: bias1 <= wr_data[15:0];
        3'd3: bias2 <= wr_data[15:0];
        3'd4: {hold, confirm} <= wr_data[15:0];
        3'd5: clr_req <= wr_data[0];
        default: ;
      endcase
      if (clr_req) begin st <= INIT; nrn <= 0; steps <= 0; end
      else case (st)
        INIT: begin nrn <= nrn + 6'd1; if (nrn == 6'd63) st <= IDLE; end
        IDLE: if (frame_done) begin st <= READ; nrn <= 0; nspk <= 0; k <= 0; end
        READ: if (k == 4'd4) begin ev_ptr <= 0; k <= 0; st <= (ev_cnt == 0) ? ROT : ACC; end
              else k <= k + 4'd1;
        ACC:  begin ev_ptr <= ev_ptr + 6'd1; if (ev_ptr + 6'd1 == ev_cnt) st <= ROT; end
        ROT:  begin k <= k + 4'd1; if (k == 4'd11) begin st <= WB; k <= 0; end end
        WB:   begin nspk <= nspk + {6'd0, spike}; nrn <= nrn + 6'd1; st <= (nrn == 6'd63) ? STEP : READ; end
        default: begin steps <= steps + 16'd1; nspk_q <= nspk; st <= IDLE; end   // STEP
      endcase
    end

  always @* case (rd_addr)
    3'd0: rd_data = {8'h5A, 2'b0, busy, cue, freeze, 1'b0, cls};
    3'd1: rd_data = steps;
    3'd2: rd_data = v0;
    3'd3: rd_data = v1;
    3'd4: rd_data = v2;
    3'd5: rd_data = {9'd0, nspk_q};
    3'd6: rd_data = {4'd0, enc_thr};
    default: rd_data = {hold, confirm};
  endcase
endmodule
