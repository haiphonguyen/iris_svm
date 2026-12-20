// tb_adder_tree4: self-checking testbench for adder_tree4.
// Requirement: FR-03, NFR-01. Model: 64-bit signed sum (the simulator sign-extends,
// no hand-written concatenation), plus a check that the true sum fits in ACC_W.
// Cases: random, all products at +max / -min (overflow margin), mixed signs,
// largest bias, enable low (hold), reset in the middle.
`timescale 1ns/1ps
module tb_adder_tree4;
    parameter DATA_W = 16;
    parameter ACC_W  = 2*DATA_W + 4;
    parameter N_RAND = 2000;
    localparam PROD_W = 2*DATA_W;

    reg clk = 1'b0, rst_n = 1'b0, en = 1'b0;
    reg  signed [PROD_W-1:0] p0 = 0, p1 = 0, p2 = 0, p3 = 0;
    reg  signed [ACC_W-1:0]  bias = 0;
    wire signed [ACC_W-1:0]  sum;

    `include "tb_util.vh"

    adder_tree4 #(.DATA_W(DATA_W), .ACC_W(ACC_W)) dut (
        .clk(clk), .rst_n(rst_n), .en(en),
        .p0(p0), .p1(p1), .p2(p2), .p3(p3), .bias(bias), .sum(sum)
    );

    always #10 clk = ~clk;

    reg signed [63:0]       wide, lim;
    reg signed [ACC_W-1:0]  expect, held;   // signed like sum
    integer i;

    task apply;
        input signed [PROD_W-1:0] q0, q1, q2, q3;
        input signed [ACC_W-1:0]  bb;
        begin
            @(negedge clk);
            p0 = q0; p1 = q1; p2 = q2; p3 = q3; bias = bb; en = 1'b1;
            wide = q0;  wide = wide + q1;  wide = wide + q2;  wide = wide + q3;  wide = wide + bb;
            @(negedge clk);
            check((wide >= -lim) && (wide < lim), 1, "true sum fits in ACC_W");
            expect = wide[ACC_W-1:0];
            check(sum, expect, "sum");
        end
    endtask

    reg signed [PROD_W-1:0] pmax, pmin;
    reg signed [ACC_W-1:0]  bmax;
    initial begin
        lim  = 64'sd1 <<< (ACC_W-1);
        pmax = {1'b0, {(PROD_W-1){1'b1}}};
        pmin = {1'b1, {(PROD_W-1){1'b0}}};
        bmax = 64'sd1 <<< PROD_W;             // largest bias the width rule allows

        repeat (2) @(negedge clk);
        check(sum, 0, "reset value");
        rst_n = 1'b1;

        apply(pmax, pmax, pmax, pmax,  bmax);
        apply(pmin, pmin, pmin, pmin, -bmax);
        apply(pmax, pmin, pmax, pmin,  0);
        apply(-1, -1, -1, -1, -1);
        apply(0, 0, 0, 0, 0);
        for (i = 0; i < N_RAND; i = i + 1)
            apply($random, $random, $random, $random, $random);

        @(negedge clk);
        held = sum; en = 1'b0;
        for (i = 0; i < 10; i = i + 1) begin
            p0 = $random; p1 = $random; bias = $random;
            @(negedge clk);
            check(sum, held, "hold when en=0");
        end

        apply(pmax, 1, 2, 3, 4);
        #3 rst_n = 1'b0;
        #1 check(sum, 0, "async reset");
        @(negedge clk); rst_n = 1'b1;
        apply(5, -6, 7, -8, 9);

        report("tb_adder_tree4");
        $finish;
    end
endmodule
