// tb_bin2dec: all 256 inputs against the arithmetic of the testbench (/ and %).
// Requirement: FR-15 (decimal score on the 7-segment digits).
`timescale 1ns/1ps
module tb_bin2dec;
    reg  [7:0] bin;
    wire [1:0] h;
    wire [3:0] t, o;

    `include "tb_util.vh"

    bin2dec dut (.bin(bin), .hundreds(h), .tens(t), .ones(o));

    integer v;
    initial begin
        for (v = 0; v < 256; v = v + 1) begin
            bin = v;
            #1;
            check(h, v / 100, "hundreds");
            check(t, (v / 10) % 10, "tens");
            check(o, v % 10, "ones");
        end
        report("tb_bin2dec");
        $finish;
    end
endmodule
