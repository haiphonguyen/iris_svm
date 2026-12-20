// tb_coef_rom: checks coef_rom against the expected table written by
// model/standard/gen_data.py (tb/vectors/standard/coef_<fmt>.mem), read with $fscanf (L6.17).
// Requirement: FR-02, FR-09. Catches swapped classes/features and width mix-ups.
// Run with the include path of the format under test, e.g. +incdir+rtl/generated/standard/q4_12
// and +COEF=tb/vectors/standard/coef_q4_12.mem.
`timescale 1ns/1ps
module tb_coef_rom;
    parameter DATA_W = 16;
    parameter ACC_W  = 2*DATA_W + 4;

    reg  [1:0]               cls;
    wire signed [DATA_W-1:0] w0, w1, w2, w3;
    wire signed [ACC_W-1:0]  bias;

    `include "tb_util.vh"

    coef_rom #(.DATA_W(DATA_W), .ACC_W(ACC_W)) dut (
        .cls(cls), .w0(w0), .w1(w1), .w2(w2), .w3(w3), .bias(bias)
    );

    reg [8*200:1] path;
    integer fd, rc, k;
    reg signed [DATA_W-1:0] e0, e1, e2, e3;   // signed like the ROM outputs
    reg signed [ACC_W-1:0]  eb;

    initial begin
        if (!$value$plusargs("COEF=%s", path))
            path = "tb/vectors/standard/coef_q4_12.mem";
        fd = $fopen(path, "r");
        if (fd == 0) begin
            $display("FAIL: cannot open %0s", path);
            $finish;
        end
        check(dut.COEF_DATA_W, DATA_W, "header DATA_W");
        check(dut.COEF_ACC_W,  ACC_W,  "header ACC_W");
        for (k = 0; k < 3; k = k + 1) begin
            rc = $fscanf(fd, "%h %h %h %h %h\n", e0, e1, e2, e3, eb);
            check(rc, 5, "fields per line");
            cls = k;
            #1;
            check(w0, e0, "w0"); check(w1, e1, "w1");
            check(w2, e2, "w2"); check(w3, e3, "w3");
            check(bias, eb, "bias");
        end
        $fclose(fd);
        cls = 2'd3;                          // unused index -> zeros
        #1;
        check({w0, w1, w2, w3, bias}, 0, "cls=3 gives zeros");

        report("tb_coef_rom");
        $finish;
    end
endmodule
