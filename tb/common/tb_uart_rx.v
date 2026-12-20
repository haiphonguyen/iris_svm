// tb_uart_rx: drives the RX pin with real-time delays (not tied to the clock),
// at the nominal rate and with the PC's baud rate off by -3 % .. +3 %.
// Requirement: FR-12, FR-13, NFR-06.
// Cases: corner and random bytes, baud error, back-to-back bytes, short glitch
// (no byte), stop bit = 0 (frame_err, no byte), reset in the middle of a byte.
`timescale 1ns/1ps
module tb_uart_rx;
    parameter CLK_FREQ = 50_000_000;
    parameter BAUD     = 115_200;

    reg clk = 1'b0, rst_n = 1'b0, rx = 1'b1;
    wire [7:0] data;
    wire valid, ferr;

    `include "tb_util.vh"

    uart_rx #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n(rst_n), .rx_async(rx), .data(data), .valid(valid), .frame_err(ferr)
    );

    always #10 clk = ~clk;

    // Expected bytes in a FIFO; the monitor pops one per valid pulse.
    reg [7:0] exp_q [0:255];
    integer   qh, qt, n_ferr;
    always @(posedge clk) begin
        if (valid) begin
            if (qh == qt)
                check(1, 0, "unexpected byte");
            else begin
                check(data, exp_q[qh], "received byte");
                qh = qh + 1;
            end
        end
        if (ferr) n_ferr = n_ferr + 1;
        if (valid && ferr) check(1, 0, "valid and frame_err together");
    end

    real bit_ns;

    // Drive one 8N1 frame; ppm = baud error of the "PC" in parts per million.
    task send;
        input [7:0] v;
        input integer ppm;
        input stop_bit;
        integer b;
        begin
            bit_ns = 1.0e9 / (BAUD * (1.0 + ppm / 1.0e6));
            rx = 1'b0;          #(bit_ns);
            for (b = 0; b < 8; b = b + 1) begin
                rx = v[b];      #(bit_ns);
            end
            rx = stop_bit;      #(bit_ns);
            rx = 1'b1;
        end
    endtask

    task send_ok;
        input [7:0] v;
        input integer ppm;
        begin
            exp_q[qt] = v; qt = qt + 1;
            send(v, ppm, 1'b1);
        end
    endtask

    integer i, e, before;
    initial begin
        qh = 0; qt = 0; n_ferr = 0;
        #95 rst_n = 1'b1;
        #1000;

        // nominal rate, corner bytes
        send_ok(8'h00, 0); send_ok(8'hFF, 0); send_ok(8'hAA, 0); send_ok(8'h55, 0);
        send_ok(8'h01, 0); send_ok(8'h80, 0);
        // baud error sweep, back to back (one stop bit only)
        for (e = -30000; e <= 30000; e = e + 10000)
            for (i = 0; i < 8; i = i + 1)
                send_ok($random, e);
        #20000;
        check(qh, qt, "all bytes received");

        // glitch shorter than half a bit: ignored
        before = qt;
        rx = 1'b0; #(1000); rx = 1'b1;       // 1 us low, a bit is 8.7 us
        #50000;
        check(qh, qt, "glitch gives no byte");
        check(n_ferr, 0, "glitch gives no frame error");

        // stop bit = 0: frame error, no byte
        send(8'h5A, 0, 1'b0);
        #20000;
        check(n_ferr, 1, "frame error flagged");
        check(qh, qt, "bad frame gives no byte");
        send_ok(8'hC3, 0);                   // next good byte still works
        #20000;

        // break: line held low for 30 bit times (cable pulled, PC reset ...).
        // Exactly one frame error is expected; a receiver that starts on a low
        // LEVEL instead of a falling EDGE would report one error per 10 bits.
        before = n_ferr;
        rx = 1'b0; #(30.0e9 / BAUD); rx = 1'b1;
        #20000;
        check(n_ferr - before, 1, "break gives one frame error");
        check(qh, qt, "break gives no byte");
        send_ok(8'h3C, 0);
        #20000;

        // reset in the middle of a byte, then a good byte.
        // 0xFF has no falling edge after the start bit, so the rest of the
        // interrupted frame cannot look like a new byte.
        fork
            send(8'hFF, 0, 1'b1);
            begin #30000 rst_n = 1'b0; #100 rst_n = 1'b1; end
        join
        #20000;
        send_ok(8'h96, 0);
        #20000;
        check(qh, qt, "recovered after reset");

        report("tb_uart_rx");
        $finish;
    end
endmodule
