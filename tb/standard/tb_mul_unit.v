// tb_mul_unit: self-checking testbench for mul_unit.
// Requirement: FR-03, NFR-01. Model: integer multiply (independent of the RTL '*' on
// signed vectors). DATA_W <= 6: every pair of operands; otherwise corners + random.
// Cases: normal, negative, min*min, enable low (hold), reset in the middle.
`timescale 1ns/1ps
module tb_mul_unit;
    parameter DATA_W  = 16;
    parameter N_RAND  = 2000;

    reg                       clk = 1'b0;
    reg                       rst_n = 1'b0;
    reg                       en = 1'b0;
    reg  signed [DATA_W-1:0]  a = 0, b = 0;
    wire signed [2*DATA_W-1:0] p;

    `include "tb_util.vh"

    mul_unit #(.DATA_W(DATA_W)) dut (.clk(clk), .rst_n(rst_n), .en(en), .a(a), .b(b), .p(p));

    always #10 clk = ~clk;

    integer ai, bi, i, j;
    // Signed, like p: check() then extends both the same way.
    reg signed [2*DATA_W-1:0] expect;
    reg signed [2*DATA_W-1:0] held;

    // Apply one operand pair with en=1, then check the product after the clock edge.
    task apply;
        input integer av, bv;
        begin
            @(negedge clk);
            a = av; b = bv; en = 1'b1;
            @(negedge clk);
            expect = av * bv;                  // 32-bit integer product, low bits kept
            check(p, expect, "product");
        end
    endtask

    integer lo, hi;
    initial begin
        lo = -(1 << (DATA_W-1));
        hi =  (1 << (DATA_W-1)) - 1;

        repeat (2) @(negedge clk);
        check(p, 0, "reset value");
        rst_n = 1'b1;

        if (DATA_W <= 6) begin
            for (i = lo; i <= hi; i = i + 1)
                for (j = lo; j <= hi; j = j + 1)
                    apply(i, j);
        end else begin
            // corners: min, -1, 0, 1, max in every combination
            for (i = 0; i < 5; i = i + 1)
                for (j = 0; j < 5; j = j + 1)
                    apply((i==0)?lo:(i==1)?-1:(i==2)?0:(i==3)?1:hi,
                          (j==0)?lo:(j==1)?-1:(j==2)?0:(j==3)?1:hi);
            for (i = 0; i < N_RAND; i = i + 1) begin
                ai = $random; bi = $random;
                ai = ai % (1 << (DATA_W-1));   // keep inside the operand range
                bi = bi % (1 << (DATA_W-1));
                apply(ai, bi);
            end
        end

        // en = 0: product must hold while the inputs change
        @(negedge clk);
        held = p; en = 1'b0;
        for (i = 0; i < 10; i = i + 1) begin
            a = $random; b = $random;
            @(negedge clk);
            check(p, held, "hold when en=0");
        end

        // reset in the middle of operation: product clears at once
        apply(hi, hi);
        #3 rst_n = 1'b0;
        #1 check(p, 0, "async reset");
        @(negedge clk); rst_n = 1'b1;
        apply(lo, 1);

        report("tb_mul_unit");
        $finish;
    end
endmodule
