// tb_demo_rom: every slot against tb/vectors/standard/demo_rom.mem (written by gen_data.py).
// Requirement: FR-11. Line format: slot iris_index x0 x1 x2 x3 true_label golden_label.
`timescale 1ns/1ps
module tb_demo_rom;
    reg  [2:0] idx;
    wire signed [15:0] x0, x1, x2, x3;
    wire [1:0] label;

    `include "tb_util.vh"

    demo_rom dut (.idx(idx), .x0(x0), .x1(x1), .x2(x2), .x3(x3), .label(label));

    integer fd, rc, n, slot, iris, lab, pred;
    reg signed [15:0] e0, e1, e2, e3;
    initial begin
        fd = $fopen("tb/vectors/standard/demo_rom.mem", "r");
        if (fd == 0) begin
            $display("FAIL: cannot open tb/vectors/standard/demo_rom.mem");
            $finish;
        end
        for (n = 0; n < 8; n = n + 1) begin
            rc = $fscanf(fd, "%d %d %h %h %h %h %d %d\n", slot, iris, e0, e1, e2, e3, lab, pred);
            check(rc, 8, "fields per line");
            check(slot, n, "slot order");
            idx = slot;
            #1;
            check(x0, e0, "x0"); check(x1, e1, "x1"); check(x2, e2, "x2"); check(x3, e3, "x3");
            check(label, lab, "label");
        end
        $fclose(fd);
        report("tb_demo_rom");
        $finish;
    end
endmodule
