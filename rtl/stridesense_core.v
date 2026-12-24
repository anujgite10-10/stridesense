// StrideSense: event-driven resonate-and-fire detector for freezing of gait.
module stridesense_core (
  input  wire clk, rst_n, sck, cs_n, mosi,
  output wire miso, cue, freeze, busy, event_o,
  output wire [1:0] cls
);
  wire wr_en; wire [2:0] wr_tgt, rd_addr; wire [7:0] wr_addr; wire [31:0] wr_data; wire [15:0] rd_data;
  wire smp_valid, frame_done, clear, fifo_clr, push, enc_busy;
  wire [11:0] enc_thr; wire [4:0] ev_id, ev; wire [5:0] ev_ptr, ev_cnt;
  wire ld_par, ld_st, acc_en, rot_en, rot_first, spike, spk_en, step_en;
  wire signed [15:0] bias0, bias1, bias2, v0, v1, v2; wire [7:0] confirm, hold;
  wire p_csb, p_web, s_csb, s_web, s_zero; wire [7:0] p_addr, s_addr;
  wire [31:0] p_q, s_q, st_next; wire [17:0] wo;
  assign event_o = push;

  spi_slave u_spi (.clk(clk), .rst_n(rst_n), .sck(sck), .cs_n(cs_n), .mosi(mosi), .miso(miso),
    .wr_en(wr_en), .wr_tgt(wr_tgt), .wr_addr(wr_addr), .wr_data(wr_data), .rd_addr(rd_addr), .rd_data(rd_data));
  spike_encoder u_enc (.clk(clk), .rst_n(rst_n), .clear(clear), .smp_valid(smp_valid), .smp_ch(wr_addr[3:0]),
    .smp(wr_data[15:0]), .thr(enc_thr), .ev_push(push), .ev_id(ev_id), .busy(enc_busy), .frame_done(frame_done));
  event_fifo u_fifo (.clk(clk), .rst_n(rst_n), .clear(fifo_clr), .push(push), .din(ev_id),
    .rd_ptr(ev_ptr), .dout(ev), .count(ev_cnt));
  resonator_core u_neu (.clk(clk), .rst_n(rst_n), .ld_par(ld_par), .par_word(p_q), .ld_st(ld_st), .wo(wo),
    .st_word(s_q), .acc_en(acc_en), .ev(ev), .rot_en(rot_en), .rot_first(rot_first),
    .st_next(st_next), .spike(spike));
  readout u_out (.clk(clk), .rst_n(rst_n), .clear(clear), .spk_en(spk_en), .wo(wo), .step_en(step_en),
    .bias0(bias0), .bias1(bias1), .bias2(bias2), .confirm(confirm), .hold(hold),
    .cls(cls), .freeze(freeze), .cue(cue), .v0_o(v0), .v1_o(v1), .v2_o(v2));
  sequencer u_ctl (.clk(clk), .rst_n(rst_n), .wr_en(wr_en), .wr_tgt(wr_tgt), .wr_addr(wr_addr),
    .wr_data(wr_data), .rd_addr(rd_addr), .rd_data(rd_data), .smp_valid(smp_valid), .frame_done(frame_done),
    .enc_thr(enc_thr), .clear(clear), .fifo_clr(fifo_clr), .ev_ptr(ev_ptr), .ev_cnt(ev_cnt),
    .ld_par(ld_par), .ld_st(ld_st), .acc_en(acc_en), .rot_en(rot_en), .rot_first(rot_first), .spike(spike),
    .spk_en(spk_en), .step_en(step_en), .bias0(bias0), .bias1(bias1), .bias2(bias2),
    .confirm(confirm), .hold(hold), .cls(cls), .freeze(freeze), .cue(cue), .v0(v0), .v1(v1), .v2(v2),
    .p_csb(p_csb), .p_web(p_web), .p_addr(p_addr), .s_csb(s_csb), .s_web(s_web), .s_addr(s_addr),
    .s_zero(s_zero), .busy(busy));

  // Parameter memory: 4 words x 64 neurons = all 256 words. State memory: 64 of 256 words used.
  sky130_sram_1kbyte_1rw1r_32x256_8 u_sram_param (.clk0(clk), .csb0(p_csb), .web0(p_web), .wmask0(4'hf),
    .addr0(p_addr), .din0(wr_data), .dout0(p_q), .clk1(1'b0), .csb1(1'b1), .addr1(8'd0), .dout1());
  sky130_sram_1kbyte_1rw1r_32x256_8 u_sram_state (.clk0(clk), .csb0(s_csb), .web0(s_web), .wmask0(4'hf),
    .addr0(s_addr), .din0(s_zero ? 32'd0 : st_next), .dout0(s_q), .clk1(1'b0), .csb1(1'b1), .addr1(8'd0), .dout1());
endmodule
