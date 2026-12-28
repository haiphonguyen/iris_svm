// Arrays with several dimensions and zero replication: printed values are compared with ModelSim.
`timescale 1ns/1ns
module tb_arrays;
  parameter Z = 0;
  reg [7:0] m [0:3][0:2]; reg [3:0] c [2:1][5:3][0:1]; reg signed [7:0] p = -5; reg [1:0] i; integer a, b, k;
  wire [7:0] q = m[i][1]; wire [8:0] z = {{Z{p[7]}}, p, 1'b1};
  initial begin
    for (a = 0; a < 4; a = a + 1) for (b = 0; b < 3; b = b + 1) m[a][b] = a * 16 + b;
    for (a = 1; a < 3; a = a + 1) for (b = 3; b < 6; b = b + 1) for (k = 0; k < 2; k = k + 1) c[a][b][k] <= a + b + k;
    m[2][1][7:4] = 4'hf; m[3][2][0] = 1'b1; i = 2; #1;
    for (a = 0; a < 4; a = a + 1) $display("%h %h %h", m[a][0], m[a][1], m[a][2]);
    $display("%0d %0d %h %h", c[2][5][1], c[1][3][0], q, z); $display("%h %h", m[1][3], m[4][0]); $display("%b %h", m[2][1][5], m[3][2][7:4]);
    i = 3; #1 $display("%h", q); $finish;
  end
endmodule
