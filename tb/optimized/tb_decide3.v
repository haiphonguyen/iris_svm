// tb_decide3: self-checking testbench for decide3 (class from d0 = s0 - s2, d1 = s1 - s2).
// The expected class comes from the three-score argmax rule of the standard design:
// scan classes 0, 1, 2 and replace only if strictly larger, so ties go to the lowest index.
// Cases:
//   A every pair (d0, d1) when ACC_W is small (ACC_W = 5: 1024 pairs), else directed ties and extremes
//   B random pairs, wide range and near zero (many ties)
//   C valid_in = 0: valid_out drops, class and d0/d1 hold
//   D asynchronous reset in the middle
`timescale 1ns/1ps
module tb_decide3;
    parameter ACC_W  = 17;
    parameter N_RAND = 3000;

    reg clk = 1'b0, rst_n = 1'b0, vin = 1'b0;
    reg  signed [ACC_W-1:0] d0 = 0, d1 = 0;
    wire                    vout;
    wire [1:0]              cls;
    wire signed [ACC_W-1:0] o0, o1;

    `include "tb_util.vh"

    decide3 #(.ACC_W(ACC_W)) dut (
        .clk(clk), .rst_n(rst_n), .valid_in(vin), .d0(d0), .d1(d1),
        .valid_out(vout), .pred_class(cls), .d0_out(o0), .d1_out(o1)
    );

    always #10 clk = ~clk;

    // Reference: argmax over (s0, s1, s2) = (d0, d1, 0) with strict comparisons.
    function [1:0] ref_class;
        input integer s0, s1;
        integer best;
        begin
            ref_class = 2'd0; best = s0;
            if (s1 > best) begin ref_class = 2'd1; best = s1; end
            if (0  > best) ref_class = 2'd2;
        end
    endfunction

    integer i, j;
    integer lo, hi;                             // range of a signed ACC_W-bit number
    integer n_cls [0:2];
    reg [1:0] held;

    task apply;
        input integer a, b;
        begin
            d0 = a; d1 = b; vin = 1'b1;
            @(negedge clk);
            check(vout, 1, "valid_out");
            check(cls, ref_class(a, b), "pred_class");
            check({o0, o1}, {d0, d1}, "d0/d1 passed through");
            n_cls[cls] = n_cls[cls] + 1;
        end
    endtask

    initial begin
        for (i = 0; i < 3; i = i + 1) n_cls[i] = 0;
        hi = (1 << (ACC_W-1)) - 1; lo = -hi - 1;
        repeat (2) @(negedge clk);
        check(vout, 0, "reset valid_out");
        rst_n = 1'b1;

        if (ACC_W <= 6) begin                   // A: exhaustive
            for (i = lo; i <= hi; i = i + 1)
                for (j = lo; j <= hi; j = j + 1)
                    apply(i, j);
        end else begin
            apply(0, 0);                        // s0 = s1 = s2  -> 0
            apply(7, 7);                        // s0 = s1 > s2  -> 0
            apply(0, -7);                       // s0 = s2 > s1  -> 0
            apply(-7, 0);                       // s1 = s2 > s0  -> 1
            apply(-7, -7);                      // s0 = s1 < s2  -> 2
            apply(-1, -1);                      // -> 2
            apply(lo, hi); apply(hi, lo); apply(lo, lo); apply(hi, hi);
            apply(lo, 0);  apply(0, lo);  apply(hi, 0);  apply(0, hi);
            for (i = 0; i < N_RAND; i = i + 1)  // B
                apply($random % (hi + 1), $random % (hi + 1));
            for (i = 0; i < 500; i = i + 1)
                apply($random % 4, $random % 4);
        end

        // C: hold
        apply(3, 5);
        held = cls; vin = 1'b0; d0 = -1; d1 = -1;
        @(negedge clk);
        check(vout, 0, "valid_out low");
        check(cls, held, "class holds");
        i = o0; check(i, 3, "d0_out holds");

        // D: asynchronous reset between clock edges
        apply(-3, 5);
        #3 rst_n = 1'b0;
        #1 check({vout, cls}, 0, "async reset");
        @(negedge clk); rst_n = 1'b1;
        apply(5, 3);

        for (i = 0; i < 3; i = i + 1)
            check(n_cls[i] > 0, 1, "every class seen");
        report("tb_decide3");
        $finish;
    end
endmodule
