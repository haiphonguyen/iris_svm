// Sample code for the home page and the playground. Files are separated by "//== name.v".
const R = String.raw;
export const demo = R`//== counter.v
module counter (
  input            clk,
  input            rst,
  input            en,
  output reg [3:0] q,
  output           full
);
  assign full = (q == 4'd15);

  always @(posedge clk)
    if (rst)     q <= 4'd0;
    else if (en) q <= q + 4'd1;
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1, en = 0;
  wire [3:0] q;
  wire full;

  counter dut (.clk(clk), .rst(rst), .en(en), .q(q), .full(full));

  always #5 clk = ~clk;

  initial begin
    @(negedge clk) rst = 0;
    en = 1;
    repeat (5) @(negedge clk);
    en = 0;
    repeat (2) @(negedge clk);
    $display("t=%0t  q=%0d  full=%b", $time, q, full);
    en = 1;
    repeat (12) @(negedge clk);
    $display("t=%0t  q=%0d  full=%b", $time, q, full);
    $finish;
  end
endmodule
`;
export const samples = [
  { name: 'Bộ đếm 4 bit', text: demo },
  { name: 'Khung trống: thiết kế và testbench', text: R`//== design.v
module design_top (
  input  a,
  input  b,
  output y
);
  assign y = a & b;
endmodule
//== tb.v
module tb;
  reg a, b;
  wire y;

  design_top dut (.a(a), .b(b), .y(y));

  initial begin
    $monitor("t=%0t  a=%b b=%b  y=%b", $time, a, b, y);
    a = 0; b = 0;
    #10 b = 1;
    #10 a = 1;
    #10 $finish;
  end
endmodule
` },
  { name: 'ALU 8 bit', text: R`//== alu.v
module alu (
  input      [7:0] a, b,
  input      [1:0] op,
  output reg [7:0] y,
  output           zero
);
  assign zero = (y == 8'd0);

  always @(*)
    case (op)
      2'b00:   y = a + b;
      2'b01:   y = a - b;
      2'b10:   y = a & b;
      default: y = a | b;
    endcase
endmodule
//== tb.v
module tb;
  reg  [7:0] a, b;
  reg  [1:0] op;
  wire [7:0] y;
  wire       zero;
  integer i;

  alu dut (.a(a), .b(b), .op(op), .y(y), .zero(zero));

  initial begin
    a = 8'd25; b = 8'd25;
    for (i = 0; i < 4; i = i + 1) begin
      op = i;
      #10 $display("op=%b  y=%0d  zero=%b", op, y, zero);
    end
    $finish;
  end
endmodule
` },
  { name: 'Đèn giao thông (FSM và bộ đếm)', text: R`//== traffic.v
module traffic (
  input            clk,
  input            rst,
  output reg [2:0] light   // {red, yellow, green}
);
  localparam GREEN = 2'd0, YELLOW = 2'd1, RED = 2'd2;
  reg [1:0] state, next;
  reg [2:0] cnt;
  wire done = (cnt == 3'd0);

  always @(posedge clk)
    if (rst) begin
      state <= RED;
      cnt   <= 3'd4;
    end else begin
      state <= next;
      if (done)
        cnt <= (next == GREEN) ? 3'd5 : (next == YELLOW) ? 3'd1 : 3'd4;
      else
        cnt <= cnt - 3'd1;
    end

  always @(*) begin
    next = state;
    if (done)
      case (state)
        GREEN:   next = YELLOW;
        YELLOW:  next = RED;
        default: next = GREEN;
      endcase
  end

  always @(*)
    case (state)
      GREEN:   light = 3'b001;
      YELLOW:  light = 3'b010;
      default: light = 3'b100;
    endcase
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1;
  wire [2:0] light;

  traffic dut (.clk(clk), .rst(rst), .light(light));
  always #5 clk = ~clk;

  initial begin
    $monitor("t=%0t  light=%b", $time, light);
    #12 rst = 0;
    #300 $finish;
  end
endmodule
` },
  { name: 'Bộ phát UART', text: R`//== uart_tx.v
module uart_tx #(parameter DIV = 4) (
  input       clk,
  input       rst,
  input       start,
  input [7:0] data,
  output      tx,
  output      busy
);
  reg [9:0]  shift;
  reg [3:0]  left;    // bits still to send
  reg [15:0] cnt;

  assign busy = (left != 0);
  assign tx   = busy ? shift[0] : 1'b1;

  always @(posedge clk)
    if (rst) begin
      left  <= 0;
      cnt   <= 0;
      shift <= 10'h3FF;
    end else if (!busy) begin
      if (start) begin
        shift <= {1'b1, data, 1'b0};
        left  <= 10;
        cnt   <= 0;
      end
    end else if (cnt == DIV - 1) begin
      cnt   <= 0;
      shift <= {1'b1, shift[9:1]};
      left  <= left - 1;
    end else
      cnt <= cnt + 1;
endmodule
//== tb.v
module tb;
  reg clk = 0, rst = 1, start = 0;
  reg [7:0] data = 8'h41;
  wire tx, busy;

  uart_tx dut (.clk(clk), .rst(rst), .start(start), .data(data), .tx(tx), .busy(busy));
  always #5 clk = ~clk;

  initial begin
    @(negedge clk) rst = 0;
    start = 1;
    @(negedge clk) start = 0;
    wait (!busy);
    #40 $display("Gui xong 8'h%h luc t=%0t", data, $time);
    $finish;
  end
endmodule
` },
];
