// tb_iris_svm_diff_shared: self-checking testbench of the shared optimized core
// (rtl/optimized/iris_svm_diff_shared.v). Same vectors as tb_iris_svm_diff, so both cores must
// give the same d0, d1 and class.
// Vectors: tb/vectors/optimized/opt_vectors.mem (model/optimized/gen_opt_data.py): x0..x3, d0, d1, class of the
// integer 3-score model. 150 Iris samples, 625 corner vectors, 5000 random, and every tie.
// Cases:
//   A back-to-back stream, valid_in held at 1: d0, d1, class, latency = 5, II = 2
//   B random gaps in valid_in
//   C reset in the middle of a stream: no valid_out afterwards until new samples
//   D valid_out stays 0 when nothing is sent
`timescale 1ns/1ps
module tb_iris_svm_diff_shared;
    localparam DATA_W = 8, DIFF_W = 9, ACC_W = 17, LAT = 5, II = 2, NMAX = 8192;

    reg clk = 1'b0, rst_n = 1'b0, valid_in = 1'b0;
    reg  signed [DATA_W-1:0] x0, x1, x2, x3;
    wire ready_in, valid_out;
    wire [1:0] pred_class;
    wire signed [ACC_W-1:0] d0, d1;

    `include "tb_util.vh"

    iris_svm_diff_shared #(.DATA_W(DATA_W), .DIFF_W(DIFF_W), .ACC_W(ACC_W)) dut (
        .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
        .x0(x0), .x1(x1), .x2(x2), .x3(x3),
        .valid_out(valid_out), .pred_class(pred_class), .d0(d0), .d1(d1)
    );
    always #10 clk = ~clk;

    reg [DATA_W-1:0] vx [0:NMAX-1][0:3];
    reg [ACC_W-1:0]  vd0 [0:NMAX-1], vd1 [0:NMAX-1];
    integer          vc [0:NMAX-1];
    integer n, fd, r, i, sent, got, cyc, gaps;
    integer t_sent [0:NMAX-1];
    integer sidx   [0:NMAX-1];                 // which vector was sent n-th
    reg [DATA_W-1:0] a, b, c, d;
    reg [ACC_W-1:0]  e0, e1;
    integer cls;

    initial begin                              // read the vector file ($fscanf, L6.17)
        n = 0;
        fd = $fopen("tb/vectors/optimized/opt_vectors.mem", "r");
        if (fd == 0) begin $display("FAIL: cannot open tb/vectors/optimized/opt_vectors.mem"); $finish; end
        while (!$feof(fd) && n < NMAX) begin
            r = $fscanf(fd, "%h %h %h %h %h %h %d\n", a, b, c, d, e0, e1, cls);
            if (r == 7) begin
                vx[n][0] = a; vx[n][1] = b; vx[n][2] = c; vx[n][3] = d;
                vd0[n] = e0; vd1[n] = e1; vc[n] = cls; n = n + 1;
            end
        end
        $fclose(fd);
    end

    // Scoreboard: answers must come back in order, LAT cycles after acceptance.
    always @(posedge clk) begin
        cyc <= cyc + 1;
        if (valid_out) begin
            if (got < sent) begin
                check({d0}, vd0[sidx[got]], "d0");   // {} = unsigned, same width as the file value
                check({d1}, vd1[sidx[got]], "d1");
                check(pred_class, vc[sidx[got]], "class");
                check(cyc - t_sent[got], LAT, "latency");
            end else
                check(1, 0, "valid_out without a sample");
            got = got + 1;
        end
    end

    task send;                                 // drive sample k until it is accepted
        input integer k;
        begin
            x0 = vx[k][0]; x1 = vx[k][1]; x2 = vx[k][2]; x3 = vx[k][3];
            valid_in = 1'b1;
            @(posedge clk); while (!ready_in) @(posedge clk);
            t_sent[sent] = cyc; sidx[sent] = k; sent = sent + 1;
            #1 valid_in = 1'b0;
        end
    endtask

    initial begin
        sent = 0; got = 0; cyc = 0; gaps = 0;
        x0 = 0; x1 = 0; x2 = 0; x3 = 0;
        repeat (3) @(posedge clk);
        #1 rst_n = 1'b1;
        @(posedge clk); #1;
        // D: idle
        repeat (10) @(posedge clk);
        check(got, 0, "no output while idle");
        // A: back-to-back (II = 2)
        for (i = 0; i < n / 2; i = i + 1) begin
            x0 = vx[i][0]; x1 = vx[i][1]; x2 = vx[i][2]; x3 = vx[i][3]; valid_in = 1'b1;
            @(posedge clk); while (!ready_in) @(posedge clk);
            t_sent[sent] = cyc; sidx[sent] = i;
            if (sent > 0) check(cyc - t_sent[sent-1], II, "II");
            sent = sent + 1; #1;
        end
        valid_in = 1'b0;
        repeat (LAT + 2) @(posedge clk); #1;
        check(got, sent, "A all answers back");
        // B: random gaps
        for (i = n / 2; i < n; i = i + 1) begin
            send(i);
            repeat ($urandom % 4) begin @(posedge clk); gaps = gaps + 1; end
            #1;
        end
        repeat (LAT + 2) @(posedge clk); #1;
        check(got, sent, "B all answers back");
        // C: reset with samples in flight; those answers are lost on purpose
        x0 = vx[0][0]; x1 = vx[0][1]; x2 = vx[0][2]; x3 = vx[0][3]; valid_in = 1'b1;
        @(posedge clk); #1; @(posedge clk); #1;
        valid_in = 1'b0; rst_n = 1'b0;
        @(posedge clk); #1;
        check(valid_out, 0, "C valid_out low in reset");
        check(ready_in, 0, "C ready_in low in reset");
        rst_n = 1'b1;
        repeat (LAT + 2) @(posedge clk); #1;
        check(valid_out, 0, "C nothing after reset");
        got = sent;                            // restart the scoreboard after the reset
        send(1); send(2);
        repeat (LAT + 2) @(posedge clk); #1;
        check(got, sent, "C answers after reset");
        $display("vectors %0d, sent %0d, gap cycles %0d", n, sent, gaps);
        report("tb_iris_svm_diff_shared");
        $finish;
    end
endmodule
