// tb_bist_ctrl: the self-test controller alone. The ROM and the core are replaced
// by models: labels come from tb/vectors/standard/bist_rom.mem, and a fake core answers each
// 'go' after a variable delay with the golden class (or a wrong class on purpose).
// Requirement: FR-15.
// Cases: full sweep (150 requests in order, 142 correct, no mismatch, latency
// kept), start ignored while running, injected wrong answer -> mismatch flag,
// 30-sample subset, restart clears the counters, reset in the middle.
`timescale 1ns/1ps
module tb_bist_ctrl;
    reg        clk = 1'b0, rst_n = 1'b0;
    reg        start = 1'b0, test30 = 1'b0;
    wire [7:0] pos, correct, count, lat;
    wire       sub30, go, running, finished, mismatch;
    reg  [1:0] rom_label, rom_gold;
    reg        done = 1'b0;
    reg  [1:0] done_class = 2'd0;
    reg  [7:0] done_lat = 8'd0;

    `include "tb_util.vh"

    bist_ctrl dut (
        .clk(clk), .rst_n(rst_n), .start(start), .test30(test30),
        .pos(pos), .sub30(sub30), .rom_label(rom_label), .rom_gold(rom_gold),
        .go(go), .done(done), .done_class(done_class), .done_lat(done_lat),
        .running(running), .finished(finished), .mismatch(mismatch),
        .correct(correct), .count(count), .lat(lat)
    );

    always #10 clk = ~clk;

    reg [1:0] el [0:149], eg [0:149];
    integer   map [0:29];

    // ROM model: one-cycle registered read, like bist_rom
    always @(posedge clk) begin
        rom_label <= el[sub30 ? map[pos[4:0]] : pos];
        rom_gold  <= eg[sub30 ? map[pos[4:0]] : pos];
    end

    // Fake core: answers each go after 'delay' cycles
    integer n_go, delay, countdown, wrong_at, last_pos, order_err;
    always @(posedge clk) begin
        done <= 1'b0;
        if (countdown > 0) begin
            countdown = countdown - 1;
            if (countdown == 0) begin
                done       <= 1'b1;
                done_class <= (pos == wrong_at) ? rom_gold + 2'd1 : rom_gold;
                done_lat   <= 8'd3 + (n_go % 4);
            end
        end
        if (go) begin
            if (pos != last_pos + 1) order_err = order_err + 1;
            last_pos  = pos;
            n_go      = n_go + 1;
            countdown = 1 + (n_go % 7);       // 1..7 cycles
        end
    end

    task pulse_start;
        begin
            @(negedge clk) start = 1'b1;
            @(negedge clk) start = 1'b0;
        end
    endtask

    task wait_finished;
        integer t;
        begin
            t = 0;
            while (!finished && t < 20000) begin @(negedge clk); t = t + 1; end
            check(t < 20000, 1, "sweep finishes");
        end
    endtask

    integer fd, rc, n, a, k, lab, gol, exp150, exp30, g0;
    reg signed [15:0] t0, t1, t2, t3;
    initial begin
        fd = $fopen("tb/vectors/standard/bist_rom.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open tb/vectors/standard/bist_rom.mem"); $finish; end
        exp150 = 0;
        for (n = 0; n < 150; n = n + 1) begin
            rc = $fscanf(fd, "%d %h %h %h %h %d %d\n", a, t0, t1, t2, t3, lab, gol);
            el[a] = lab; eg[a] = gol;
            if (lab == gol) exp150 = exp150 + 1;
        end
        $fclose(fd);
        fd = $fopen("tb/vectors/standard/bist_map.mem", "r");
        exp30 = 0;
        for (k = 0; k < 30; k = k + 1) begin
            rc = $fscanf(fd, "%d\n", map[k]);
            if (el[map[k]] == eg[map[k]]) exp30 = exp30 + 1;
        end
        $fclose(fd);
        $display("INFO: expected correct 150-sweep=%0d 30-sweep=%0d", exp150, exp30);

        n_go = 0; countdown = 0; wrong_at = -1; last_pos = -1; order_err = 0;
        repeat (2) @(negedge clk);
        rst_n = 1'b1;
        repeat (2) @(negedge clk);
        check(running, 0, "idle after reset");
        check(finished, 0, "nothing finished after reset");

        // full sweep
        pulse_start;
        @(negedge clk);
        check(running, 1, "running after start");
        repeat (20) @(negedge clk);
        g0 = n_go;
        pulse_start;                          // ignored: already running
        wait_finished;
        check(n_go, 150, "150 requests");
        check(order_err, 0, "positions 0..149 in order");
        check(count, 150, "150 evaluated");
        check(correct, exp150, "correct answers");
        check(mismatch, 0, "no mismatch");
        check(lat, 8'd3 + (150 % 4), "latency of the last sample kept");
        check(running, 0, "idle after the sweep");
        repeat (50) @(negedge clk);
        check(n_go, 150, "no request after the sweep");

        // one wrong answer on purpose
        n_go = 0; last_pos = -1; wrong_at = 77;
        pulse_start;
        @(negedge clk);
        check(finished, 0, "restart clears finished");
        wait_finished;
        check(mismatch, 1, "wrong answer -> mismatch");
        check(count, 150, "150 evaluated");
        check(correct, exp150 - ((el[77] == eg[77]) ? 1 : 0) + ((el[77] == eg[77] + 2'd1) ? 1 : 0),
              "correct count with the wrong answer");
        wrong_at = -1;

        // 30-sample subset
        n_go = 0; last_pos = -1;
        test30 = 1'b1;
        pulse_start;
        test30 = 1'b0;                        // latched at start
        wait_finished;
        check(sub30, 1, "subset latched");
        check(n_go, 30, "30 requests");
        check(order_err, 0, "positions 0..29 in order");
        check(count, 30, "30 evaluated");
        check(correct, exp30, "correct answers (subset)");
        check(mismatch, 0, "no mismatch (subset)");

        // reset in the middle of a sweep
        n_go = 0; last_pos = -1;
        pulse_start;
        repeat (100) @(negedge clk);
        rst_n = 1'b0; countdown = 0;
        @(negedge clk) rst_n = 1'b1;
        repeat (20) @(negedge clk);
        check(running, 0, "reset stops the sweep");
        check(count, 0, "reset clears count");
        check(finished, 0, "reset clears finished");
        n_go = 0; last_pos = -1;
        pulse_start;
        wait_finished;
        check(count, 150, "sweep after reset");
        check(correct, exp150, "correct after reset");

        report("tb_bist_ctrl");
        $finish;
    end
endmodule
