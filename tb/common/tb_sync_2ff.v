// tb_sync_2ff: checks the 2-cycle delay and the reset value of sync_2ff.
// Requirement: NFR-06. Cases: reset value, random input, reset in the middle.
`timescale 1ns/1ps
module tb_sync_2ff;
    parameter WIDTH = 3;
    parameter [WIDTH-1:0] RESET_VAL = 3'b101;

    reg clk = 1'b0, rst_n = 1'b0;
    reg  [WIDTH-1:0] d = 0;
    wire [WIDTH-1:0] q;

    `include "tb_util.vh"

    sync_2ff #(.WIDTH(WIDTH), .RESET_VAL(RESET_VAL)) dut (.clk(clk), .rst_n(rst_n), .d_async(d), .q(q));

    always #10 clk = ~clk;

    reg [WIDTH-1:0] h1, h2;   // input one and two edges ago
    integer i;
    initial begin
        repeat (2) @(negedge clk);
        check(q, RESET_VAL, "reset value");
        rst_n = 1'b1;
        h1 = RESET_VAL; h2 = RESET_VAL;
        for (i = 0; i < 300; i = i + 1) begin
            d = $random;
            @(posedge clk);
            h2 = h1; h1 = d;
            @(negedge clk);
            check(q, h2, "q equals input from two edges ago");
        end
        #3 rst_n = 1'b0;
        #1 check(q, RESET_VAL, "async reset");
        report("tb_sync_2ff");
        $finish;
    end
endmodule
