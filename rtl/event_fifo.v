// Holds the events of one time step (max 9 channels x 4 = 36). The sequencer
// replays the list once per neuron, so reads are addressed, not destructive.
module event_fifo (
  input  wire       clk, rst_n, clear, push,
  input  wire [4:0] din,
  input  wire [5:0] rd_ptr,
  output wire [4:0] dout,
  output reg  [5:0] count
);
  reg [4:0] mem [0:35];
  integer i;
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin count <= 0; for (i = 0; i < 36; i = i + 1) mem[i] <= 0; end
    else if (clear) count <= 0;
    else if (push && count != 6'd36) begin mem[count] <= din; count <= count + 6'd1; end
  assign dout = (rd_ptr < 6'd36) ? mem[rd_ptr] : 5'd0;
endmodule
