// tb_reset_sync: reset goes low at once, comes back high only on the 2nd clock edge.
// Requirement: NFR-06. Cases: assert between edges, release between edges, short press.
`timescale 1ns/1ps
module tb_reset_sync;
    reg clk = 1'b0, key_n = 1'b0;
    wire rst_n;

    `include "tb_util.vh"

    reset_sync dut (.clk(clk), .rst_n_async(key_n), .rst_n_sync(rst_n));

    always #10 clk = ~clk;

    integer i;
    initial begin
        repeat (3) @(negedge clk);
        check(rst_n, 0, "held in reset");
        for (i = 0; i < 20; i = i + 1) begin
            #(3 + (i % 7));                   // release at a random point of the cycle
            key_n = 1'b1;
            #0.1 check(rst_n, 0, "not released immediately");
            @(posedge clk); #1 check(rst_n, 0, "still low after 1st edge");
            @(posedge clk); #1 check(rst_n, 1, "high after 2nd edge");
            repeat (3) @(negedge clk);
            #(2 + (i % 5));
            key_n = 1'b0;                     // press: must go low without a clock edge
            #0.1 check(rst_n, 0, "asynchronous assert");
            repeat (2) @(negedge clk);
        end
        report("tb_reset_sync");
        $finish;
    end
endmodule
