// tb_bist_rom: the self-test ROM against tb/vectors/standard/bist_rom.mem and bist_map.mem
// (both written by gen_data.py).
// Requirement: FR-15. Checks all 150 words (features, true label, golden label),
// the 30-entry test mapping, and the one-cycle read latency of the synchronous ROM.
`timescale 1ns/1ps
module tb_bist_rom;
    reg        clk = 1'b0;
    reg  [7:0] pos = 8'd0;
    reg        test30 = 1'b0;
    wire signed [15:0] x0, x1, x2, x3;
    wire [1:0] label, gold;

    `include "tb_util.vh"

    bist_rom dut (.clk(clk), .pos(pos), .test30(test30),
                  .x0(x0), .x1(x1), .x2(x2), .x3(x3), .label(label), .gold(gold));

    always #10 clk = ~clk;

    reg signed [15:0] e0 [0:149], e1 [0:149], e2 [0:149], e3 [0:149];
    reg        [1:0]  el [0:149], eg [0:149];
    integer map [0:29];
    integer fd, rc, n, a, k, lab, gol;
    reg signed [15:0] t0, t1, t2, t3;
    reg [63:0] before;
    initial begin
        fd = $fopen("tb/vectors/standard/bist_rom.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open tb/vectors/standard/bist_rom.mem"); $finish; end
        for (n = 0; n < 150; n = n + 1) begin
            rc = $fscanf(fd, "%d %h %h %h %h %d %d\n", a, t0, t1, t2, t3, lab, gol);
            check(rc, 7, "fields per line");
            e0[a] = t0; e1[a] = t1; e2[a] = t2; e3[a] = t3; el[a] = lab; eg[a] = gol;
        end
        $fclose(fd);
        fd = $fopen("tb/vectors/standard/bist_map.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open tb/vectors/standard/bist_map.mem"); $finish; end
        for (k = 0; k < 30; k = k + 1) rc = $fscanf(fd, "%d\n", map[k]);
        $fclose(fd);

        // all 150 words, addressed directly
        for (n = 0; n < 150; n = n + 1) begin
            @(negedge clk) pos = n;
            @(negedge clk);
            check(x0, e0[n], "x0"); check(x1, e1[n], "x1");
            check(x2, e2[n], "x2"); check(x3, e3[n], "x3");
            check(label, el[n], "true label"); check(gold, eg[n], "golden label");
        end

        // test subset: position k reads Iris sample map[k]
        test30 = 1'b1;
        for (k = 0; k < 30; k = k + 1) begin
            @(negedge clk) pos = k;
            @(negedge clk);
            check({x0, x1, x2, x3}, {e0[map[k]], e1[map[k]], e2[map[k]], e3[map[k]]}, "mapped sample");
            check(label, el[map[k]], "mapped label");
        end

        // synchronous read: the output changes only at the clock edge
        test30 = 1'b0;
        @(negedge clk) pos = 8'd0;
        @(negedge clk);
        before = {x0, x1, x2, x3};
        pos = 8'd149;
        #1 check({x0, x1, x2, x3}, before, "no change before the clock edge");
        @(negedge clk);
        check({x0, x1, x2, x3}, {e0[149], e1[149], e2[149], e3[149]}, "new word after the edge");

        report("tb_bist_rom");
        $finish;
    end
endmodule
