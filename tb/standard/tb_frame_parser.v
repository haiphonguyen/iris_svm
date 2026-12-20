// tb_frame_parser: byte-level test of the PC frame (0xAA, 8 payload bytes, XOR).
// Requirement: FR-12, FR-13.
// Cases: good frames (random and corner values, payload containing 0xAA),
// bad checksum, junk before the header, timeout in the middle of a frame,
// back-to-back frames, reset in the middle.
`timescale 1ns/1ps
module tb_frame_parser;
    parameter TIMEOUT = 50;

    reg clk = 1'b0, rst_n = 1'b0, bv = 1'b0;
    reg  [7:0] b = 0;
    wire fv, cerr;
    wire signed [15:0] x0, x1, x2, x3;

    `include "tb_util.vh"

    frame_parser #(.TIMEOUT_CYCLES(TIMEOUT)) dut (
        .clk(clk), .rst_n(rst_n), .byte_in(b), .byte_valid(bv),
        .frame_valid(fv), .chk_err(cerr), .x0(x0), .x1(x1), .x2(x2), .x3(x3)
    );

    always #10 clk = ~clk;

    integer n_fv, n_err;
    reg [63:0] last_ok;
    always @(posedge clk) begin
        if (fv) n_fv = n_fv + 1;
        if (cerr) n_err = n_err + 1;
    end

    task put;                                 // one byte, then a gap like a real UART
        input [7:0] v;
        input integer gap;
        begin
            @(negedge clk); b = v; bv = 1'b1;
            @(negedge clk); bv = 1'b0;
            repeat (gap) @(negedge clk);
        end
    endtask

    reg [7:0] chk;
    integer k;
    task frame;
        input [63:0] pl;
        input        corrupt;
        integer f0, e0;
        begin
            f0 = n_fv; e0 = n_err;
            chk = 8'h00;
            put(8'hAA, 3);
            for (k = 7; k >= 0; k = k - 1) begin
                put(pl[k*8 +: 8], 3);
                chk = chk ^ pl[k*8 +: 8];
            end
            put(corrupt ? ~chk : chk, 0);
            repeat (3) @(negedge clk);
            if (corrupt) begin
                check(n_fv - f0, 0, "bad checksum: no frame");
                check(n_err - e0, 1, "bad checksum: chk_err");
            end else begin
                check(n_fv - f0, 1, "one frame_valid");
                check({x0, x1, x2, x3}, pl, "features");
                last_ok = pl;
            end
        end
    endtask

    integer i;
    initial begin
        n_fv = 0; n_err = 0;
        repeat (2) @(negedge clk);
        rst_n = 1'b1;

        frame(64'h519a_3800_1666_0333, 0);   // Iris #0 in Q4.12
        frame(64'h8000_7fff_0000_ffff, 0);   // extremes
        frame(64'hAAAA_AAAA_AAAA_AAAA, 0);   // payload full of header bytes
        frame(64'h1234_5678_9abc_def0, 1);   // bad checksum
        check({x0, x1, x2, x3}, last_ok, "bad frame leaves features unchanged");
        for (i = 0; i < 40; i = i + 1)
            frame({$random, $random}, (i % 5) == 4);

        // junk before the header
        put(8'h00, 1); put(8'h55, 1); put(8'hFF, 1);
        frame(64'h0102_0304_0506_0708, 0);

        // timeout: header + 3 bytes, silence, then a complete frame
        put(8'hAA, 1); put(8'h11, 1); put(8'h22, 1); put(8'h33, 1);
        repeat (TIMEOUT + 5) @(negedge clk);
        frame(64'h0a0b_0c0d_0e0f_1011, 0);

        // without the timeout, these 3 leftover bytes would corrupt the next frame
        put(8'hAA, 1); put(8'h44, 1);
        repeat (TIMEOUT + 5) @(negedge clk);
        frame(64'h7fff_7fff_7fff_7fff, 0);

        // reset in the middle of a frame
        put(8'hAA, 1); put(8'h01, 1);
        rst_n = 1'b0; @(negedge clk); rst_n = 1'b1;
        frame(64'hfedc_ba98_7654_3210, 0);

        report("tb_frame_parser");
        $finish;
    end
endmodule
