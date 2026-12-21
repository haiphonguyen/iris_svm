// tb_opt_sequence: the board test sequence of the optimized design, in simulation.
// The complete board top runs at its real settings (50 MHz, 1.5 Mbaud, 20 ms timeout) and the
// testbench plays the PC: requests and expected classes come from tb/vectors/optimized/opt_sequence.mem
// (model/optimized/gen_opt_sequence.py). ARCH = 0 parallel, 1 shared.
// Times are measured on the serial wires; the USB adapter and the PC are not modelled.
`timescale 1ns/1ps
module tb_opt_sequence;
    parameter ARCH = 0, EXP_LAT = 3, BURSTS = 20;
    localparam real BIT = 1.0e9 / 1.5e6;           // PC bit time, not a multiple of the FPGA clock

    reg        clk = 1'b0;
    reg  [1:0] KEY = 2'b10;
    reg        rxd = 1'b1;
    wire       txd;
    wire [7:0] LEDG, LEDR;
    wire [6:0] H0, H1, H2, H3;

    `include "tb_util.vh"

    de2i150_top_opt #(.ARCH(ARCH), .BAUD(1_500_000)) dut (
        .CLOCK_50(clk), .KEY(KEY), .SW(6'd0), .UART_RXD(rxd), .UART_TXD(txd),
        .LEDG(LEDG), .LEDR(LEDR), .HEX0(H0), .HEX1(H1), .HEX2(H2), .HEX3(H3));
    always #10 clk = ~clk;

    // ---------------- PC receiver: stores every byte with its start and stop time ----------------
    reg [7:0] rb [0:65535];
    integer   nrx = 0, i;
    real      t_rs, t_re, t_first;
    reg [7:0] v;
    initial forever begin
        @(negedge txd);
        t_rs = $realtime;
        #(BIT / 2.0);
        for (i = 0; i < 8; i = i + 1) begin #(BIT) v[i] = txd; end
        #(BIT);
        check(txd, 1'b1, "stop bit of the answer");
        rb[nrx] = v;
        if (nrx % 4 == 0) t_first = t_rs;
        t_re = t_rs + 10.0 * BIT;
        nrx = nrx + 1;
    end

    // ---------------- PC transmitter ----------------
    reg [7:0] fb [0:63];
    task send_byte;
        input [7:0] b;
        integer j;
        begin
            rxd = 1'b0; #(BIT);
            for (j = 0; j < 8; j = j + 1) begin rxd = b[j]; #(BIT); end
            rxd = 1'b1; #(BIT);
        end
    endtask

    task check_answer;                             // answer number a (4 bytes)
        input integer a, cls;
        begin
            check(rb[4*a], 8'h55, "header");
            check(rb[4*a+1], cls, "class");
            check(rb[4*a+2], EXP_LAT, "latency");
            check(rb[4*a+3], rb[4*a+1] ^ rb[4*a+2], "checksum");
        end
    endtask

    integer fd, r, kind, wt, ans, lab, cls, nb, k, n0, b, i_f, i_b;
    integer sent [1:8], good [1:8], silent, valid;
    reg [7:0] bx [0:149][0:5];
    integer bcls [0:149], nbx;
    real t0, t1, rtt, rmin, rmax, rsum, dmin, dmax;

    initial begin
        for (k = 1; k <= 8; k = k + 1) begin sent[k] = 0; good[k] = 0; end
        silent = 0; valid = 0; nbx = 0; rmin = 1e12; rmax = 0; rsum = 0; dmin = 1e12; dmax = 0;
        repeat (5) @(posedge clk);
        KEY[0] = 1'b1;
        #20000;
        fd = $fopen("tb/vectors/optimized/opt_sequence.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open opt_sequence.mem"); $finish; end
        while ($fscanf(fd, "%d %d %d %d %d %d", kind, wt, ans, lab, cls, nb) == 6) begin
            for (k = 0; k < nb; k = k + 1) r = $fscanf(fd, "%h", fb[k]);
            sent[kind] = sent[kind] + 1;
            if (kind == 8) begin                    // collected here, sent below
                for (k = 0; k < 6; k = k + 1) bx[nbx][k] = fb[k];
                bcls[nbx] = cls; nbx = nbx + 1;
            end else begin
                n0 = nrx;
                t0 = $realtime;
                for (k = 0; k < nb; k = k + 1) send_byte(fb[k]);
                t1 = $realtime;
                if (ans) begin
                    for (k = 0; k < 200 && nrx < n0 + 4; k = k + 1) #1000;
                    check(nrx, n0 + 4, "4 answer bytes");
                    check_answer(n0 / 4, cls);
                    valid = valid + 1;
                    if (rb[n0+1] == lab) good[kind] = good[kind] + 1;
                    rtt = t_re - t0;
                    rsum = rsum + rtt;
                    if (rtt < rmin) rmin = rtt;
                    if (rtt > rmax) rmax = rtt;
                    if (t_first - t1 < dmin) dmin = t_first - t1;
                    if (t_first - t1 > dmax) dmax = t_first - t1;
                end else begin
                    #(wt * 1000.0);
                    check(nrx, n0, "no answer to a malformed input");
                    if (nrx == n0) silent = silent + 1;
                end
            end
        end
        $fclose(fd);
        // T5: bursts of 150 frames without any pause
        n0 = nrx;
        t0 = $realtime;
        for (b = 0; b < BURSTS; b = b + 1)
            for (i_f = 0; i_f < 150; i_f = i_f + 1)
                for (i_b = 0; i_b < 6; i_b = i_b + 1) send_byte(bx[i_f][i_b]);
        #100000;
        check(nrx - n0, 600 * BURSTS, "burst: all answers received");
        for (k = 0; k < 150 * BURSTS; k = k + 1) check_answer(n0 / 4 + k, bcls[k % 150]);
        $display("RESULT arch=%0d t1=%0d/%0d t2=%0d/%0d t3=%0d malformed_silent=%0d/%0d valid=%0d", ARCH,
                 good[1], sent[1], good[2], sent[2], sent[3], silent, sent[4] + sent[5] + sent[6], valid + 150);
        $display("RESULT wire_rtt_us min=%0.3f mean=%0.3f max=%0.3f response_us min=%0.3f max=%0.3f", rmin / 1000.0,
                 rsum / valid / 1000.0, rmax / 1000.0, dmin / 1000.0, dmax / 1000.0);
        $display("RESULT burst_frames=%0d samples_per_s=%0.0f", 150 * BURSTS, 150.0 * BURSTS / ((t_re - t0) * 1.0e-9));
        report("tb_opt_sequence");
        $finish;
    end
endmodule
