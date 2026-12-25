// tb_frame_parser8: byte-level test of the 6-byte request frame (0xAA, 4 payload bytes, XOR).
// Requirement: FR-12, FR-13.
// Cases: good frames (random, corner values, payload full of 0xAA), sign extension to 16 bits,
// bad checksum, junk before the header, timeout in the payload and before the checksum,
// a 10-byte frame of the standard design, reset in the middle.
`timescale 1ns/1ps
module tb_frame_parser8;
    parameter TIMEOUT = 50;

    reg clk = 1'b0, rst_n = 1'b0, bv = 1'b0;
    reg  [7:0] b = 0;
    wire fv, cerr;
    wire signed [15:0] x0, x1, x2, x3;

    `include "tb_util.vh"

    frame_parser8 #(.TIMEOUT_CYCLES(TIMEOUT)) dut (
        .clk(clk), .rst_n(rst_n), .byte_in(b), .byte_valid(bv),
        .frame_valid(fv), .chk_err(cerr), .x0(x0), .x1(x1), .x2(x2), .x3(x3)
    );

    always #10 clk = ~clk;

    integer n_fv, n_err;
    always @(posedge clk) begin
        if (fv)   n_fv  = n_fv + 1;
        if (cerr) n_err = n_err + 1;
    end

    task put;                                   // one byte, then a gap like a real UART
        input [7:0]   v;
        input integer gap;
        begin
            @(negedge clk); b = v; bv = 1'b1;
            @(negedge clk); bv = 1'b0;
            repeat (gap) @(negedge clk);
        end
    endtask

    function signed [15:0] sext;                // expected 16-bit value of one payload byte
        input signed [7:0] v;
        sext = v;
    endfunction

    reg [63:0] last_ok;
    task frame;
        input [31:0] pl;
        input        corrupt;
        integer f0, e0, k;
        reg [7:0] chk;
        begin
            f0 = n_fv; e0 = n_err; chk = 8'h00;
            put(8'hAA, 3);
            for (k = 3; k >= 0; k = k - 1) begin
                put(pl[k*8 +: 8], 3);
                chk = chk ^ pl[k*8 +: 8];
            end
            put(corrupt ? ~chk : chk, 0);
            repeat (3) @(negedge clk);
            if (corrupt) begin
                check(n_fv - f0, 0, "bad checksum: no frame");
                check(n_err - e0, 1, "bad checksum: chk_err");
                check({x0, x1, x2, x3}, last_ok, "bad frame leaves features unchanged");
            end else begin
                last_ok = {sext(pl[31:24]), sext(pl[23:16]), sext(pl[15:8]), sext(pl[7:0])};
                check(n_fv - f0, 1, "one frame_valid");
                check(n_err - e0, 0, "no chk_err");
                check({x0, x1, x2, x3}, last_ok, "features, sign-extended");
            end
        end
    endtask

    integer i, f_before;
    initial begin
        n_fv = 0; n_err = 0; last_ok = 64'd0;
        repeat (2) @(negedge clk);
        check({fv, cerr, x0, x1, x2, x3}, 0, "reset values");
        rst_n = 1'b1;

        frame(32'h5238_1603, 0);                // Iris sample 0 in Q4.4
        frame(32'h807F_00FF, 0);                // -128, 127, 0, -1
        frame(32'hAAAA_AAAA, 0);                // payload full of header bytes
        frame(32'h1234_5678, 1);                // bad checksum
        for (i = 0; i < 60; i = i + 1)
            frame($random, (i % 5) == 4);

        put(8'h00, 1); put(8'h55, 1); put(8'hFF, 1);      // junk before the header
        frame(32'h0102_0304, 0);

        f_before = n_fv;
        put(8'hAA, 1); put(8'h11, 1); put(8'h22, 1);      // timeout in the payload
        repeat (TIMEOUT + 5) @(negedge clk);
        frame(32'h0A0B_0C0D, 0);
        put(8'hAA, 1); put(8'h11, 1); put(8'h22, 1); put(8'h33, 1); put(8'h44, 1);
        repeat (TIMEOUT + 5) @(negedge clk);              // timeout before the checksum
        frame(32'h7F7F_7F7F, 0);
        check(n_fv - f_before, 2, "partial frames give no result");

        // a 10-byte frame of the standard design (Iris 0): byte 5 is not the XOR of bytes 1..4
        i = n_err;
        put(8'hAA, 1); put(8'h51, 1); put(8'h9A, 1); put(8'h38, 1); put(8'h00, 1);
        put(8'h16, 1); put(8'h66, 1); put(8'h03, 1); put(8'h33, 1); put(8'hB3, 3);
        check(n_fv - f_before, 2, "standard frame is rejected");
        check(n_err - i, 1, "standard frame raises chk_err");

        put(8'hAA, 1); put(8'h01, 1);                     // reset in the middle of a frame
        rst_n = 1'b0; @(negedge clk); rst_n = 1'b1;
        frame(32'hFEDC_BA98, 0);

        report("tb_frame_parser8");
        $finish;
    end
endmodule
