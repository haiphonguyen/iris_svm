// tb_class_score: self-checking testbench for class_score (score of one class).
// Requirement: FR-03, FR-08.
// Three copies (CLASS = 0, 1, 2) receive the same sample; the expected scores come from
// the integer reference model (vector file +VEC, the same file as tb_iris_core).
// Cases:
//   A all vectors, one per cycle: score = x*w + b, two cycles after the sample
//   B mul_en = 0 holds the products, add_en = 0 holds the score
//   C asynchronous reset in the middle of a stream, then normal operation
`timescale 1ns/1ps
module tb_class_score;
    parameter DATA_W = 16;
    localparam ACC_W = 2*DATA_W + 4;
    localparam NMAX  = 1024;

    reg clk = 1'b0, rst_n = 1'b0, mul_en = 1'b0, add_en = 1'b0;
    reg  signed [DATA_W-1:0] x0 = 0, x1 = 0, x2 = 0, x3 = 0;
    wire signed [ACC_W-1:0]  s0, s1, s2;

    `include "tb_util.vh"

    class_score #(.DATA_W(DATA_W), .ACC_W(ACC_W), .CLASS(2'd0)) dut0 (
        .clk(clk), .rst_n(rst_n), .mul_en(mul_en), .add_en(add_en),
        .x0(x0), .x1(x1), .x2(x2), .x3(x3), .score(s0));
    class_score #(.DATA_W(DATA_W), .ACC_W(ACC_W), .CLASS(2'd1)) dut1 (
        .clk(clk), .rst_n(rst_n), .mul_en(mul_en), .add_en(add_en),
        .x0(x0), .x1(x1), .x2(x2), .x3(x3), .score(s1));
    class_score #(.DATA_W(DATA_W), .ACC_W(ACC_W), .CLASS(2'd2)) dut2 (
        .clk(clk), .rst_n(rst_n), .mul_en(mul_en), .add_en(add_en),
        .x0(x0), .x1(x1), .x2(x2), .x3(x3), .score(s2));

    always #10 clk = ~clk;

    reg [4*DATA_W-1:0] vx [0:NMAX-1];           // {x0, x1, x2, x3}
    reg [3*ACC_W-1:0]  vs [0:NMAX-1];           // {s0, s1, s2}
    reg [DATA_W-1:0] a, b, c, d;
    reg [ACC_W-1:0]  e0, e1, e2;
    reg [8*128:1]    vec_file;
    integer n, fd, r, lab, i;

    task expect_scores;                         // compare the three scores with vector j
        input integer    j;
        input [8*40:1]   what;
        check({s0, s1, s2}, vs[j], what);
    endtask

    initial begin
        n = 0;
        if (!$value$plusargs("VEC=%s", vec_file)) vec_file = "tb/vectors/standard/vectors_q4_12.mem";
        fd = $fopen(vec_file, "r");
        if (fd == 0) begin $display("FAIL: cannot open %0s", vec_file); $finish; end
        while (!$feof(fd) && n < NMAX) begin    // L6.17
            r = $fscanf(fd, "%h %h %h %h %h %h %h %d\n", a, b, c, d, e0, e1, e2, lab);
            if (r == 8) begin
                vx[n] = {a, b, c, d}; vs[n] = {e0, e1, e2}; n = n + 1;
            end
        end
        $fclose(fd);

        repeat (2) @(negedge clk);
        check({s0, s1, s2}, 0, "reset clears the scores");
        rst_n = 1'b1;

        // A: a new sample every cycle. Before driving sample i the outputs show sample i-2.
        mul_en = 1'b1; add_en = 1'b1;
        for (i = 0; i < n + 2; i = i + 1) begin
            if (i >= 2) expect_scores(i - 2, "stream score");
            {x0, x1, x2, x3} = vx[(i < n) ? i : 0];
            @(negedge clk);
        end

        // B: products of vector 0 are stored; vector 1 on x must not enter while mul_en = 0
        {x0, x1, x2, x3} = vx[0]; mul_en = 1'b1; add_en = 1'b0;
        @(negedge clk);
        {x0, x1, x2, x3} = vx[1]; mul_en = 1'b0; add_en = 1'b1;
        @(negedge clk);
        expect_scores(0, "score of the stored products");
        @(negedge clk);
        expect_scores(0, "mul_en = 0 holds the products");
        mul_en = 1'b1; add_en = 1'b0;
        repeat (2) @(negedge clk);
        expect_scores(0, "add_en = 0 holds the score");
        add_en = 1'b1;
        @(negedge clk);
        expect_scores(1, "add_en = 1 loads the new score");

        // C: asynchronous reset between clock edges
        #3 rst_n = 1'b0;
        #1 check({s0, s1, s2}, 0, "async reset");
        @(negedge clk); rst_n = 1'b1;
        {x0, x1, x2, x3} = vx[2];
        repeat (2) @(negedge clk);
        expect_scores(2, "score after reset");

        if (n < 150) check(n, 150, "vector file too short");
        report("tb_class_score");
        $finish;
    end
endmodule
