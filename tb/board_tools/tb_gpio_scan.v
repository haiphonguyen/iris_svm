// tb_gpio_scan: self-checking testbench for the JP3 wiring-check image.
// A fast "board" (16 clocks per UART bit, report every 2000 cycles) keeps it short.
// Cases: all pins open; each pin GPIO[0], GPIO[2..35] held low alone; a short low
// pulse inside one period (must be reported once, then cleared); reset mid-way.
`timescale 1ns/1ps
module tb_gpio_scan;
    localparam CPB    = 16;
    localparam PERIOD = 2000;

    reg         clk = 1'b0;
    reg         KEY = 1'b0;                 // pressed = reset
    reg         rxd = 1'b1;
    reg  [35:2] gpio = {34{1'b1}};          // open pins read 1 (weak pull-up)
    wire        txd;

    `include "tb_util.vh"

    gpio_scan #(.CLK_FREQ(50_000_000), .BAUD(50_000_000 / CPB), .PERIOD(PERIOD)) dut (
        .CLOCK_50(clk), .KEY(KEY), .UART_RXD(rxd), .UART_TXD(txd), .GPIO_IN(gpio)
    );

    always #10 clk = ~clk;

    // receive one UART byte from txd (start bit already detected by the caller)
    task rx_byte;
        output [7:0] v;
        integer b;
        begin
            @(negedge txd);
            repeat (CPB / 2) @(posedge clk);
            check(txd, 1'b0, "start bit");
            for (b = 0; b < 8; b = b + 1) begin
                repeat (CPB) @(posedge clk);
                v[b] = txd;
            end
            repeat (CPB) @(posedge clk);
            check(txd, 1'b1, "stop bit");
        end
    endtask

    // receive one 6-byte report and return the mask
    task rx_report;
        output [35:0] m;
        reg [7:0] h, b1, b2, b3, b4, b5;
        begin
            rx_byte(h);
            check(h, 8'hA5, "report header");
            rx_byte(b1); rx_byte(b2); rx_byte(b3); rx_byte(b4); rx_byte(b5);
            check(b5[7:4], 4'h0, "unused bits of byte 5");
            m = {b5[3:0], b4, b3, b2, b1};
        end
    endtask

    reg [35:0] m;
    integer k;

    initial begin
        repeat (5) @(posedge clk);
        KEY = 1'b1;

        // 1. all pins open: two reports, mask 0
        rx_report(m); check(m, 36'd0, "all open, report 1");
        rx_report(m); check(m, 36'd0, "all open, report 2");

        // 2. GPIO[0] (UART RX pin) held low
        rxd = 1'b0;
        rx_report(m);                       // period in which the change happened
        rx_report(m); check(m, 36'd1, "GPIO[0] low");
        rxd = 1'b1;
        rx_report(m);
        rx_report(m); check(m, 36'd0, "GPIO[0] released");

        // 3. each of GPIO[2..35] held low alone
        for (k = 2; k <= 35; k = k + 1) begin
            gpio = {34{1'b1}};
            gpio[k] = 1'b0;
            rx_report(m);
            rx_report(m); check(m, (36'd1 << k), "one pin low");
        end
        gpio = {34{1'b1}};
        rx_report(m);
        rx_report(m); check(m, 36'd0, "all released");

        // 4. a 3-cycle low pulse on GPIO[20]: seen once, then cleared
        @(posedge clk); gpio[20] = 1'b0;
        repeat (3) @(posedge clk); gpio[20] = 1'b1;
        rx_report(m); check(m, (36'd1 << 20), "short pulse reported");
        rx_report(m); check(m, 36'd0, "short pulse cleared");

        // 5. reset in the middle of a report, then normal reports again
        gpio[7] = 1'b0;
        @(negedge txd);
        repeat (3 * CPB) @(posedge clk);
        KEY = 1'b0;
        repeat (5) @(posedge clk);
        check(txd, 1'b1, "TX idle during reset");
        KEY = 1'b1;
        rx_report(m); check(m, (36'd1 << 7), "after reset, GPIO[7] low");
        gpio[7] = 1'b1;
        rx_report(m);
        rx_report(m); check(m, 36'd0, "after reset, all open");

        report("tb_gpio_scan");
        $finish;
    end

    initial begin
        #50_000_000;
        $display("FAIL: tb_gpio_scan timeout");
        $finish;
    end
endmodule
