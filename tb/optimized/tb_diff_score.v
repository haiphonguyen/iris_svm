// tb_diff_score: self-checking testbench for diff_score (d0 = s0 - s2 and d1 = s1 - s2).
// The expected value is derived a second way: the three class scores are computed from the
// 8-bit class weights (coef_lda3/coef_data.vh) with 32-bit integers and then subtracted.
// This checks the 9-bit difference weights and that 17 bits never overflow.
// Cases:
//   A all 5^4 = 625 corner inputs {-128, -1, 0, 1, 127}, one per cycle, latency 2
//   B random 8-bit inputs, one per cycle
//   C mul_en = 0 holds the products, add_en = 0 holds the sum
//   D asynchronous reset in the middle of a stream, then normal operation
`timescale 1ns/1ps
module tb_diff_score;
    localparam DATA_W = 8, DIFF_W = 9, ACC_W = 17;
    parameter  N_RAND = 5000;

    reg clk = 1'b0, rst_n = 1'b0, mul_en = 1'b0, add_en = 1'b0;
    reg  signed [DATA_W-1:0] x0 = 0, x1 = 0, x2 = 0, x3 = 0;
    wire signed [ACC_W-1:0]  d0, d1;

    `include "tb_util.vh"
    `include "coef_lda3/coef_data.vh"

    diff_score #(.DATA_W(DATA_W), .DIFF_W(DIFF_W), .ACC_W(ACC_W), .K(0)) dut0 (
        .clk(clk), .rst_n(rst_n), .mul_en(mul_en), .add_en(add_en),
        .x0(x0), .x1(x1), .x2(x2), .x3(x3), .d(d0));
    diff_score #(.DATA_W(DATA_W), .DIFF_W(DIFF_W), .ACC_W(ACC_W), .K(1)) dut1 (
        .clk(clk), .rst_n(rst_n), .mul_en(mul_en), .add_en(add_en),
        .x0(x0), .x1(x1), .x2(x2), .x3(x3), .d(d1));

    always #10 clk = ~clk;

    // Reference: class scores in 32-bit integers, then the differences.
    function integer score;
        input integer k, a, b, c, d;
        case (k)
            0:       score = W0_0*a + W0_1*b + W0_2*c + W0_3*d + B0;
            1:       score = W1_0*a + W1_1*b + W1_2*c + W1_3*d + B1;
            default: score = W2_0*a + W2_1*b + W2_2*c + W2_3*d + B2;
        endcase
    endfunction

    integer e0 [0:2], e1 [0:2];                 // expected values, delayed like the pipeline
    integer got0, got1, i, sent, peak;

    function integer corner;                    // 0..4 -> corner value
        input integer j;
        case (j)
            0:       corner = -128;
            1:       corner = -1;
            2:       corner = 0;
            3:       corner = 1;
            default: corner = 127;
        endcase
    endfunction

    // Drive one sample and check the answer of the sample sent two calls earlier.
    task stream;
        input integer a, b, c, d;
        begin
            x0 = a; x1 = b; x2 = c; x3 = d;
            e0[2] = e0[1]; e0[1] = e0[0];
            e1[2] = e1[1]; e1[1] = e1[0];
            e0[0] = score(0, a, b, c, d) - score(2, a, b, c, d);
            e1[0] = score(1, a, b, c, d) - score(2, a, b, c, d);
            sent = sent + 1;
            @(negedge clk);
            if (sent >= 2) begin
                got0 = d0; got1 = d1;           // sign-extend to 32 bits
                check(got0, e0[1], "d0");
                check(got1, e1[1], "d1");
                if (got0 >  peak) peak =  got0;
                if (got0 < -peak) peak = -got0;
            end
        end
    endtask

    initial begin
        sent = 0; peak = 0;
        repeat (2) @(negedge clk);
        check({d0, d1}, 0, "reset clears d");
        rst_n = 1'b1; mul_en = 1'b1; add_en = 1'b1;

        for (i = 0; i < 625; i = i + 1)                                        // A
            stream(corner(i % 5), corner((i/5) % 5), corner((i/25) % 5), corner(i/125));
        for (i = 0; i < N_RAND; i = i + 1)                                     // B
            stream($random % 128, $random % 128, $random % 128, $random % 128);

        // C: hold
        stream(82, 56, 22, 3);                  // Iris sample 0 in Q4.4
        stream(82, 56, 22, 3);
        mul_en = 1'b0; x0 = -128; x1 = 127; x2 = -128; x3 = 127;
        repeat (2) @(negedge clk);
        got0 = d0; check(got0, e0[0], "mul_en = 0 holds the products");
        add_en = 1'b0; mul_en = 1'b1;
        repeat (2) @(negedge clk);
        got0 = d0; check(got0, e0[0], "add_en = 0 holds d0");
        got1 = d1; check(got1, e1[0], "add_en = 0 holds d1");

        // D: asynchronous reset between clock edges
        #3 rst_n = 1'b0;
        #1 check({d0, d1}, 0, "async reset");
        @(negedge clk); rst_n = 1'b1; add_en = 1'b1; sent = 0;
        stream(78, 48, 22, 3);
        stream(-1, 1, -1, 1);
        stream(0, 0, 0, 0);

        $display("INFO: largest |d0| seen = %0d (17-bit limit 65535)", peak);
        report("tb_diff_score");
        $finish;
    end
endmodule
