// tb_argmax3: self-checking testbench for argmax3.
// Requirement: FR-04, FR-05 (tie -> lowest index), FR-07.
// Cases: every tie pattern, negative vs positive scores, random, valid low
// (outputs must hold), back-to-back samples, reset in the middle.
`timescale 1ns/1ps
module tb_argmax3;
    parameter ACC_W  = 36;
    parameter N_RAND = 2000;

    reg clk = 1'b0, rst_n = 1'b0, vin = 1'b0;
    reg  signed [ACC_W-1:0] s0 = 0, s1 = 0, s2 = 0;
    wire                    vout;
    wire [1:0]              cls;
    wire signed [ACC_W-1:0] o0, o1, o2;

    `include "tb_util.vh"

    argmax3 #(.ACC_W(ACC_W)) dut (
        .clk(clk), .rst_n(rst_n), .valid_in(vin), .s0(s0), .s1(s1), .s2(s2),
        .valid_out(vout), .pred_class(cls), .score0(o0), .score1(o1), .score2(o2)
    );

    always #10 clk = ~clk;

    // Reference: scan classes in order, replace only if strictly larger.
    function [1:0] ref_argmax;
        input signed [ACC_W-1:0] a, b, c;
        reg signed [ACC_W-1:0] best;
        begin
            ref_argmax = 2'd0; best = a;
            if (b > best) begin ref_argmax = 2'd1; best = b; end
            if (c > best) begin ref_argmax = 2'd2; end
        end
    endfunction

    integer i;
    reg [1:0] held;

    task apply;
        input signed [ACC_W-1:0] a, b, c;
        begin
            @(negedge clk);
            s0 = a; s1 = b; s2 = c; vin = 1'b1;
            @(negedge clk);
            check(vout, 1, "valid_out");
            check(cls, ref_argmax(a, b, c), "pred_class");
            check(o0, a, "score0"); check(o1, b, "score1"); check(o2, c, "score2");
        end
    endtask

    initial begin
        repeat (2) @(negedge clk);
        check(vout, 0, "reset valid_out");
        rst_n = 1'b1;

        // ties (FR-05)
        apply(10, 10, 10);    // all equal       -> 0
        apply(10, 10, 5);     // s0 = s1 > s2    -> 0
        apply(10, 5, 10);     // s0 = s2 > s1    -> 0
        apply(5, 10, 10);     // s1 = s2 > s0    -> 1
        apply(-5, -5, -9);    // negative tie    -> 0
        apply(-9, -5, -5);    //                 -> 1
        // sign: a negative score is smaller than zero
        apply(-1, 0, -2);     // -> 1
        apply(-1, -2, 0);     // -> 2
        apply({1'b1, {(ACC_W-1){1'b0}}}, {1'b0, {(ACC_W-1){1'b1}}}, 0);  // min, max, 0 -> 1
        for (i = 0; i < N_RAND; i = i + 1)
            apply($random, $random, $random);
        // small range: many random ties
        for (i = 0; i < 200; i = i + 1)
            apply($random % 3, $random % 3, $random % 3);

        // valid_in low: valid_out drops, label holds
        @(negedge clk);
        held = cls; vin = 1'b0; s0 = 100; s1 = 200; s2 = 300;
        @(negedge clk);
        check(vout, 0, "valid_out low");
        check(cls, held, "label hold");

        // reset in the middle
        apply(1, 2, 3);
        #3 rst_n = 1'b0;
        #1 check(vout, 0, "async reset");
        @(negedge clk); rst_n = 1'b1;
        apply(3, 2, 1);

        report("tb_argmax3");
        $finish;
    end
endmodule
