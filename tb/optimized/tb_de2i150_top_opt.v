// tb_de2i150_top_opt: self-checking testbench of the optimized board top (rtl/optimized/de2i150_top_opt.v).
// Data: tb/vectors/optimized/opt_samples.mem (x0..x3 Q4.4 hex, true label, model class), tb/vectors/standard/bist_map.mem.
//   T1 PC mode: 150 compact frames (AA x0 x1 x2 x3 XOR) -> answer 55 class lat class^lat,
//      class = integer model, lat = 3
//   T2 bad checksum: no answer, LEDG[7] on; next good frame answered, LEDG[7] off
//   T3 frame cut after 3 bytes: dropped by the timeout; next frame answered
//   T4 self-test, 150 samples: "P" + correct count, LEDR = 150; SW[3] = 1 shows "L-03"
//   T5 self-test, 30 test samples: "P" + correct count, LEDR = 30
//   T6 stand-alone: all 8 ROM slots (SW[3:1]) give " C-k" with the model class
`timescale 1ns/1ps
module tb_de2i150_top_opt;
    parameter  ARCH = 0, EXP_LAT = 3;       // shared core: ARCH = 1, EXP_LAT = 5
    localparam CPB = 16, TIMEOUT = 2000, DEB = 4;

    reg        clk = 1'b0;
    reg  [1:0] KEY = 2'b10;
    reg  [5:0] SW  = 6'd0;
    reg        rxd = 1'b1;
    wire       txd;
    wire [7:0] LEDR, LEDG;
    wire [6:0] HEX0, HEX1, HEX2, HEX3;

    `include "tb_util.vh"

    de2i150_top_opt #(.ARCH(ARCH), .CLK_FREQ(50_000_000), .BAUD(50_000_000 / CPB),
                      .RX_TIMEOUT(TIMEOUT), .DEBOUNCE(DEB)) dut (
        .CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txd),
        .LEDG(LEDG), .LEDR(LEDR), .HEX0(HEX0), .HEX1(HEX1), .HEX2(HEX2), .HEX3(HEX3)
    );
    always #10 clk = ~clk;

    localparam [4:0] DASH = 16, P = 17, L = 18, BLANK = 31, C = 12;
    function [6:0] seg;                        // same segment table as tb_de2i150_top
        input [4:0] code;
        reg [8*7:1] l;
        integer i;
        reg [7:0] ch;
        begin
            case (code)
                0: l = "abcdef";   1: l = "bc";      2: l = "abdeg";   3: l = "abcdg";
                4: l = "bcfg";     5: l = "acdfg";   6: l = "acdefg";  7: l = "abc";
                8: l = "abcdefg";  9: l = "abcdfg";  12: l = "adef";   16: l = "g";
                17: l = "abefg";   18: l = "def";
                default: l = "";
            endcase
            seg = 7'b1111111;
            for (i = 0; i < 7; i = i + 1) begin
                ch = l[i*8+1 +: 8];
                if (ch >= "a" && ch <= "g") seg[ch - "a"] = 1'b0;
            end
        end
    endfunction

    reg [7:0] sx [0:149][0:3];
    integer slab [0:149], spred [0:149], smap [0:29];
    integer demo_idx [0:7];
    integer fd, r, n, k, good150, good30;
    reg [7:0] a, b, c, d;
    integer la, pr;

    task pc_send;
        input [7:0] v;
        integer i;
        begin
            rxd = 1'b0; repeat (CPB) @(posedge clk);
            for (i = 0; i < 8; i = i + 1) begin rxd = v[i]; repeat (CPB) @(posedge clk); end
            rxd = 1'b1; repeat (CPB) @(posedge clk);
        end
    endtask

    task pc_recv;
        output [7:0] v;
        output       ok;
        integer i, t;
        begin
            t = 0; ok = 1'b0; v = 8'h00;
            while (txd === 1'b1 && t < 3000) begin @(posedge clk); t = t + 1; end
            if (t < 3000) begin
                ok = 1'b1;
                repeat (CPB/2) @(posedge clk);
                for (i = 0; i < 8; i = i + 1) begin repeat (CPB) @(posedge clk); v[i] = txd; end
                repeat (CPB) @(posedge clk);
            end
        end
    endtask

    task pc_frame;
        input [7:0] x0, x1, x2, x3;
        input       corrupt;
        reg   [7:0] chk;
        begin
            chk = x0 ^ x1 ^ x2 ^ x3;
            pc_send(8'hAA); pc_send(x0); pc_send(x1); pc_send(x2); pc_send(x3);
            pc_send(corrupt ? ~chk : chk);
        end
    endtask

    reg [7:0] r0, r1, r2, r3;
    reg       g0, g1, g2, g3;
    task pc_query;
        input integer i;
        begin
            pc_frame(sx[i][0], sx[i][1], sx[i][2], sx[i][3], 1'b0);
            pc_recv(r0, g0); pc_recv(r1, g1); pc_recv(r2, g2); pc_recv(r3, g3);
            check(g0 & g1 & g2 & g3, 1, "PC got 4 bytes");
            check(r0, 8'h55, "answer header");
            check(r1, spred[i], "answer class");
            check(r2, EXP_LAT, "answer latency");
            check(r3, r1 ^ r2, "answer checksum");
        end
    endtask

    task press_key1;
        begin
            KEY[1] = 1'b0; repeat (DEB + 10) @(posedge clk);
            KEY[1] = 1'b1; repeat (DEB + 10) @(posedge clk);
        end
    endtask

    task check_hex;
        input [4:0] c3, c2, c1, c0;
        input [8*24:1] what;
        begin
            check(HEX3, seg(c3), what); check(HEX2, seg(c2), what);
            check(HEX1, seg(c1), what); check(HEX0, seg(c0), what);
        end
    endtask

    initial begin
        n = 0;
        fd = $fopen("tb/vectors/optimized/opt_samples.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open tb/vectors/optimized/opt_samples.mem"); $finish; end
        while (!$feof(fd) && n < 150) begin
            r = $fscanf(fd, "%h %h %h %h %d %d\n", a, b, c, d, la, pr);
            if (r == 6) begin
                sx[n][0] = a; sx[n][1] = b; sx[n][2] = c; sx[n][3] = d;
                slab[n] = la; spred[n] = pr; n = n + 1;
            end
        end
        $fclose(fd);
        fd = $fopen("tb/vectors/standard/bist_map.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open tb/vectors/standard/bist_map.mem"); $finish; end
        for (k = 0; k < 30; k = k + 1) r = $fscanf(fd, "%d\n", smap[k]);
        $fclose(fd);
        demo_idx[0] = 38; demo_idx[1] = 42; demo_idx[2] = 22; demo_idx[3] = 57;
        demo_idx[4] = 93; demo_idx[5] = 56; demo_idx[6] = 127; demo_idx[7] = 147;
        good150 = 0; good30 = 0;
        for (k = 0; k < 150; k = k + 1) if (slab[k] == spred[k]) good150 = good150 + 1;
        for (k = 0; k < 30; k = k + 1)  if (slab[smap[k]] == spred[smap[k]]) good30 = good30 + 1;
        check(n, 150, "samples read");

        repeat (5) @(posedge clk);
        KEY[0] = 1'b1;
        repeat (10) @(posedge clk);

        // T1
        for (k = 0; k < 150; k = k + 1) pc_query(k);
        check(LEDR, 150, "T1 LEDR counts inferences");
        // T2
        pc_frame(sx[0][0], sx[0][1], sx[0][2], sx[0][3], 1'b1);
        pc_recv(r0, g0);
        check(g0, 0, "T2 no answer to bad checksum");
        check(LEDG[7], 1, "T2 checksum LED on");
        pc_query(77);
        check(LEDG[7], 0, "T2 checksum LED off");
        // T3
        pc_send(8'hAA); pc_send(sx[5][0]); pc_send(sx[5][1]);
        repeat (TIMEOUT + 50) @(posedge clk);
        pc_recv(r0, g0);
        check(g0, 0, "T3 no answer to cut frame");
        pc_query(133);
        // T4
        SW = 6'b010000;
        repeat (10) @(posedge clk);
        check_hex(DASH, DASH, DASH, DASH, "T4 before sweep");
        press_key1;
        repeat (150 * 20) @(posedge clk);
        check(LEDR, 150, "T4 150 samples");
        check(LEDG[1], 0, "T4 no mismatch");
        check_hex(P, good150 / 100, (good150 / 10) % 10, good150 % 10, "T4 P + correct");
        SW[3] = 1'b1;
        repeat (10) @(posedge clk);
        check_hex(L, DASH, 0, EXP_LAT, "T4 L-nn");
        SW[3] = 1'b0;
        // T5
        SW[5] = 1'b1;
        repeat (10) @(posedge clk);
        press_key1;
        repeat (30 * 20) @(posedge clk);
        check(LEDR, 30, "T5 30 samples");
        check_hex(P, good30 / 100, (good30 / 10) % 10, good30 % 10, "T5 P + correct");
        // T6
        SW = 6'b000001;
        for (k = 0; k < 8; k = k + 1) begin
            SW[3:1] = k;
            repeat (10) @(posedge clk);
            press_key1;
            repeat (20) @(posedge clk);
            check_hex(BLANK, C, DASH, spred[demo_idx[k]], "T6 stand-alone class");
        end
        $display("correct: %0d/150, %0d/30", good150, good30);
        report("tb_de2i150_top_opt");
        $finish;
    end
endmodule
