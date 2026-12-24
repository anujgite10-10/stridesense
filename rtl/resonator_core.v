// One resonate-and-fire neuron, time-shared by all 64. No multipliers:
//   (re + j*im) <- (c + j*s) * (re + j*im) + (sum of weights of this step's events) * 32
// c and s are signed Q2.10 and are applied one bit per cycle, MSB first (shift-add).
// A spike is produced when re > threshold * 32.
module resonator_core (
  input  wire        clk, rst_n,
  input  wire        ld_par,          // shift in one of the four parameter words
  input  wire [31:0] par_word,        // {6'b0, wo[17:0], s[11:0], c[11:0], threshold[7:0], 18 x 4b weights}
  input  wire        ld_st,           // latch the neuron state, start a new neuron
  output wire [17:0] wo,              // output-layer weights of this neuron
  input  wire [31:0] st_word,         // {im[15:0], re[15:0]}
  input  wire        acc_en,          // add the weight selected by ev
  input  wire [4:0]  ev,
  input  wire        rot_en,          // one shift-add cycle
  input  wire        rot_first,       // MSB cycle (negative weight)
  output wire [31:0] st_next,
  output wire        spike
);
  reg [71:0] w;  reg [7:0] th;  reg [11:0] c, s;  reg [23:0] hi;
  assign wo = hi[17:0];
  reg signed [15:0] re, im;
  reg signed [8:0]  acc;
  reg signed [30:0] pr, pi;
  wire signed [3:0] wsel = w[{ev, 2'b00} +: 4];

  wire signed [17:0] c_re = c[11] ? {{2{re[15]}}, re} : 18'sd0;
  wire signed [17:0] s_im = s[11] ? {{2{im[15]}}, im} : 18'sd0;
  wire signed [17:0] s_re = s[11] ? {{2{re[15]}}, re} : 18'sd0;
  wire signed [17:0] c_im = c[11] ? {{2{im[15]}}, im} : 18'sd0;
  wire signed [17:0] tr = c_re - s_im;
  wire signed [17:0] ti = s_re + c_im;

  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin
      w <= 0; th <= 0; c <= 0; s <= 0; hi <= 0; re <= 0; im <= 0; acc <= 0; pr <= 0; pi <= 0;
    end else if (ld_par) begin
      {hi, s, c, th, w} <= {par_word, hi, s, c, th, w[71:32]};
      if (ld_st) begin
      re <= st_word[15:0]; im <= st_word[31:16]; acc <= 0; pr <= 0; pi <= 0;
      end
    end else begin
      if (acc_en) acc <= acc + wsel;
      if (rot_en) begin
        pr <= (pr <<< 1) + (rot_first ? -tr : tr);
        pi <= (pi <<< 1) + (rot_first ? -ti : ti);
        c <= c << 1; s <= s << 1;
      end
    end

  function signed [15:0] sat(input signed [21:0] v);
    sat = (v > 22'sd32767) ? 16'sh7fff : (v < -22'sd32768) ? 16'sh8000 : v[15:0];
  endfunction
  wire signed [21:0] re_sum = $signed(pr[30:10]) + $signed({acc, 5'b0});
  wire signed [21:0] im_sum = $signed(pi[30:10]);
  wire signed [15:0] re_n = sat(re_sum), im_n = sat(im_sum);
  assign st_next = {im_n, re_n};
  assign spike   = re_n > $signed({3'b0, th, 5'b0});
endmodule
