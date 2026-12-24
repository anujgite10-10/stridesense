// SPI slave (mode 0), oversampled by clk. sck must be <= clk/6.
// Frame: byte0 = {write, target[2:0], 4'b0}, byte1 = address, then data MSB first.
// Targets: 0 config/status registers (16b)  1 parameter SRAM (32b, 4 words per neuron)
//          3 sensor samples (16b, address = channel 0..8)
// The address auto-increments after every word, so one frame can stream many words.
module spi_slave (
  input  wire        clk, rst_n,
  input  wire        sck, cs_n, mosi,
  output wire        miso,
  output reg         wr_en,
  output reg  [2:0]  wr_tgt,
  output reg  [7:0]  wr_addr,
  output wire [31:0] wr_data,
  output wire [2:0]  rd_addr,
  input  wire [15:0] rd_data
);
  reg [2:0] sck_s; reg [1:0] cs_s, mosi_s;
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin sck_s <= 0; cs_s <= 2'b11; mosi_s <= 0; end
    else begin
      sck_s <= {sck_s[1:0], sck}; cs_s <= {cs_s[0], cs_n}; mosi_s <= {mosi_s[0], mosi};
    end
  wire rise = (sck_s[2:1] == 2'b01);
  wire fall = (sck_s[2:1] == 2'b10);
  wire sel  = ~cs_s[1];

  reg [31:0] sh;  reg [4:0] cnt;  reg hdr, wr;  reg [2:0] tgt;  reg [7:0] addr;
  reg [15:0] tx;
  wire [4:0] last = (!hdr && tgt == 3'd1) ? 5'd31 : 5'd15;
  wire word_done = rise && (cnt == last);

  assign wr_data = sh;
  assign rd_addr = addr[2:0];
  assign miso    = tx[15];

  reg load_tx;
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin
      sh <= 0; cnt <= 0; hdr <= 1; wr <= 0; tgt <= 0; addr <= 0; tx <= 0; load_tx <= 0;
      wr_en <= 0; wr_tgt <= 0; wr_addr <= 0;
    end else begin
      wr_en <= 0; load_tx <= 0;
      if (!sel) begin cnt <= 0; hdr <= 1; end
      else begin
        if (rise) begin
          sh  <= {sh[30:0], mosi_s[1]};
          cnt <= word_done ? 5'd0 : cnt + 5'd1;
          if (word_done) begin
            if (hdr) begin
              hdr <= 0; wr <= sh[14]; tgt <= sh[13:11]; addr <= {sh[6:0], mosi_s[1]};
              load_tx <= 1;
            end else begin
              if (wr) begin wr_en <= 1; wr_tgt <= tgt; wr_addr <= addr; end
              addr <= addr + 8'd1; load_tx <= 1;
            end
          end
        end
        if (load_tx) tx <= rd_data;
        else if (fall && !hdr && cnt != 0) tx <= {tx[14:0], 1'b0};
      end
    end
endmodule
