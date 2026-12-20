// tb_lockstep_ref: our de2i150_top next to the RTL that was run on the DE2i-150
// on 2026-12-15 (reference/iris_svm_de2i_150_last_run; simulated from the copy in
// build/sim/ref_copy/ whose only change is the prefix ref_ on module names). Both get exactly the same KEY, SW and UART input; at every
// checkpoint the board outputs (LEDG, LEDR, HEX3..HEX0) and the bytes each one
// sent back on UART_TXD must be identical.
// Requirement: FR-10..FR-15 (same observable behaviour as the board-tested build).
//
// Not compared (deliberate difference, tested in tb_de2i150_top T7): a frame sent
// while the board is NOT in PC mode. The reference keeps it and answers late,
// after the switch is moved back; this design drops it.
//
//   S1 reset            S2 stand-alone ROM, 8 samples     S3 PC mode, 166 frames
//   S4 bad checksum     S5 noise bytes                    S6 partial frame + 20 ms timeout
//   S7 self-test 150 + latency display                    S8 self-test 30
//   S9 back to PC / ROM S10 reset during a self-test      S11 200 random frames
`timescale 1ns/1ps
module tb_lockstep_ref;
    parameter ARCH = 0;
    localparam CPB = 20;                       // 2.5 Mbaud: both designs divide to 20 cycles/bit
    localparam DEB = 8;

    reg        clk = 1'b0;
    reg  [1:0] KEY = 2'b10;
    reg  [5:0] SW  = 6'd0;
    reg        rxd = 1'b1;
    wire       txa, txb;
    wire [7:0] ledg_a, ledr_a, ledg_b, ledr_b;
    wire [6:0] h0a, h1a, h2a, h3a, h0b, h1b, h2b, h3b;

    `include "tb_util.vh"

    // A: board-tested reference build
    ref_de2i_150_top #(.ARCH_SHARED(ARCH), .CLK_FREQ(50_000_000), .BAUD_RATE(50_000_000 / CPB),
                   .DEBOUNCE_CYCLES(DEB)) ref_dut (
        .CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txa),
        .LEDG(ledg_a), .LEDR(ledr_a), .HEX0(h0a), .HEX1(h1a), .HEX2(h2a), .HEX3(h3a)
    );

    // B: this project (20 ms timeout = 1_000_000 cycles, fixed in the reference)
    de2i150_top #(.ARCH(ARCH), .CLK_FREQ(50_000_000), .BAUD(50_000_000 / CPB),
                  .RX_TIMEOUT(1_000_000), .DEBOUNCE(DEB)) our_dut (
        .CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txb),
        .LEDG(ledg_b), .LEDR(ledr_b), .HEX0(h0b), .HEX1(h1b), .HEX2(h2b), .HEX3(h3b)
    );

    always #10 clk = ~clk;

    // ---------- UART monitors: decode every byte each design sends ----------
    reg [7:0] qa [0:4095], qb [0:4095];
    integer   na, nb;
    initial begin na = 0; nb = 0; end

    always begin : mon_a
        integer b;
        reg [7:0] v;
        @(negedge txa);
        repeat (CPB/2) @(posedge clk);
        for (b = 0; b < 8; b = b + 1) begin repeat (CPB) @(posedge clk); v[b] = txa; end
        repeat (CPB) @(posedge clk);
        qa[na] = v; na = na + 1;
    end

    always begin : mon_b
        integer b;
        reg [7:0] v;
        @(negedge txb);
        repeat (CPB/2) @(posedge clk);
        for (b = 0; b < 8; b = b + 1) begin repeat (CPB) @(posedge clk); v[b] = txb; end
        repeat (CPB) @(posedge clk);
        qb[nb] = v; nb = nb + 1;
    end

    // ---------- PC side ----------
    task pc_send;
        input [7:0] v;
        integer b;
        begin
            rxd = 1'b0; repeat (CPB) @(posedge clk);
            for (b = 0; b < 8; b = b + 1) begin rxd = v[b]; repeat (CPB) @(posedge clk); end
            rxd = 1'b1; repeat (CPB) @(posedge clk);
        end
    endtask

    reg [7:0] chk;
    task pc_frame;
        input [15:0] a, b, c, d;
        input        corrupt;
        begin
            chk = a[15:8] ^ a[7:0] ^ b[15:8] ^ b[7:0] ^ c[15:8] ^ c[7:0] ^ d[15:8] ^ d[7:0];
            pc_send(8'hAA);
            pc_send(a[15:8]); pc_send(a[7:0]); pc_send(b[15:8]); pc_send(b[7:0]);
            pc_send(c[15:8]); pc_send(c[7:0]); pc_send(d[15:8]); pc_send(d[7:0]);
            pc_send(corrupt ? ~chk : chk);
        end
    endtask

    // wait until both have sent 'want' bytes in total (or give up), then let things settle
    task wait_bytes;
        input integer want;
        integer t;
        begin
            t = 0;
            while ((na < want || nb < want) && t < 5000) begin @(negedge clk); t = t + 1; end
            repeat (50) @(negedge clk);
        end
    endtask

    integer compared_bytes;
    initial compared_bytes = 0;

    // every board output and every UART byte so far must be the same
    task compare;
        input [8*40:1] what;
        integer k;
        begin
            check(ledg_a, ledg_b, what);
            check(ledr_a, ledr_b, what);
            check({h3a, h2a, h1a, h0a}, {h3b, h2b, h1b, h0b}, what);
            check(na, nb, "UART byte count");
            for (k = compared_bytes; k < na && k < nb; k = k + 1)
                check(qa[k], qb[k], "UART byte");
            compared_bytes = (na < nb) ? na : nb;
        end
    endtask

    task press_key1;
        begin
            #3 KEY[1] = 1'b0; repeat (DEB + 20) @(posedge clk);
            #3 KEY[1] = 1'b1; repeat (DEB + 40) @(posedge clk);
            @(negedge clk);
        end
    endtask

    task wait_bist;
        integer t;
        begin
            t = 0;
            while (!(ledg_a[3] && ledg_b[3]) && t < 100000) begin @(negedge clk); t = t + 1; end
            check(t < 100000, 1, "both self-tests finish");
            repeat (20) @(negedge clk);
        end
    endtask

    reg [15:0] ux [0:165][0:3];
    reg [35:0] sc0, sc1, sc2;
    reg [3:0]  tmp;
    integer fd, rc, n, s;
    reg [15:0] r0, r1, r2, r3;
    initial begin
        fd = $fopen("tb/vectors/standard/vectors_q4_12.mem", "r");
        for (n = 0; n < 166; n = n + 1)
            rc = $fscanf(fd, "%h %h %h %h %h %h %h %h\n", ux[n][0], ux[n][1], ux[n][2], ux[n][3], sc0, sc1, sc2, tmp);
        $fclose(fd);

        // S1 reset
        repeat (5) @(negedge clk);
        KEY[0] = 1'b1;
        repeat (20) @(negedge clk);
        compare("S1 after reset");

        // S2 stand-alone ROM
        SW = 6'b000001;
        repeat (10) @(negedge clk);
        compare("S2 mode change");
        for (s = 0; s < 8; s = s + 1) begin
            SW[3:1] = s;
            repeat (10) @(negedge clk);
            press_key1;
            repeat (20) @(negedge clk);
            compare("S2 ROM sample");
        end

        // S3 PC mode, every vector
        SW = 6'd0;
        repeat (10) @(negedge clk);
        compare("S3 mode change");
        for (n = 0; n < 166; n = n + 1) begin
            pc_frame(ux[n][0], ux[n][1], ux[n][2], ux[n][3], 1'b0);
            wait_bytes(compared_bytes + 4);
            compare("S3 PC frame");
        end

        // S4 bad checksum, then a good frame
        pc_frame(ux[3][0], ux[3][1], ux[3][2], ux[3][3], 1'b1);
        repeat (2000) @(negedge clk);
        compare("S4 bad checksum");
        pc_frame(ux[70][0], ux[70][1], ux[70][2], ux[70][3], 1'b0);
        wait_bytes(compared_bytes + 4);
        compare("S4 good frame after bad");

        // S5 noise bytes, then a good frame
        pc_send(8'h00); pc_send(8'hFF); pc_send(8'h55); pc_send(8'h13); pc_send(8'h42);
        repeat (200) @(negedge clk);
        compare("S5 noise");
        pc_frame(ux[110][0], ux[110][1], ux[110][2], ux[110][3], 1'b0);
        wait_bytes(compared_bytes + 4);
        compare("S5 good frame after noise");

        // S6 partial frame, 20 ms timeout, good frame
        pc_send(8'hAA); pc_send(8'h12); pc_send(8'h34);
        repeat (1_000_100) @(negedge clk);
        compare("S6 after timeout");
        pc_frame(ux[140][0], ux[140][1], ux[140][2], ux[140][3], 1'b0);
        wait_bytes(compared_bytes + 4);
        compare("S6 good frame after timeout");

        // S7 self-test, 150 samples, then latency display
        SW = 6'b010000;
        repeat (10) @(negedge clk);
        compare("S7 before run");
        press_key1;
        wait_bist;
        compare("S7 self-test 150");
        SW[3] = 1'b1;
        repeat (10) @(negedge clk);
        compare("S7 latency display");
        SW[3] = 1'b0;

        // S8 self-test, 30 samples
        SW[5] = 1'b1;
        repeat (10) @(negedge clk);
        press_key1;
        wait_bist;
        compare("S8 self-test 30");

        // S9 back to PC mode (last class shown), one frame; then ROM mode
        SW = 6'd0;
        repeat (10) @(negedge clk);
        compare("S9 PC after self-test");
        pc_frame(ux[33][0], ux[33][1], ux[33][2], ux[33][3], 1'b0);
        wait_bytes(compared_bytes + 4);
        compare("S9 PC frame");
        SW = 6'b001011;                       // ROM sample 5
        repeat (10) @(negedge clk);
        press_key1;
        repeat (20) @(negedge clk);
        compare("S9 ROM after self-test");

        // S10 reset in the middle of a self-test
        SW = 6'b010000;
        repeat (10) @(negedge clk);
        press_key1;
        repeat (300) @(negedge clk);
        #3 KEY[0] = 1'b0; repeat (5) @(negedge clk); KEY[0] = 1'b1;
        repeat (20) @(negedge clk);
        compare("S10 reset during self-test");
        SW = 6'd0;
        repeat (10) @(negedge clk);
        compare("S10 PC mode after reset");

        // S11 random frames over the whole 16-bit range
        for (n = 0; n < 200; n = n + 1) begin
            r0 = $random; r1 = $random; r2 = $random; r3 = $random;
            pc_frame(r0, r1, r2, r3, 1'b0);
            wait_bytes(compared_bytes + 4);
            compare("S11 random frame");
        end

        $display("INFO: %0d UART bytes compared, ref sent %0d, ours sent %0d", compared_bytes, na, nb);
        report("tb_lockstep_ref");
        $finish;
    end
endmodule
