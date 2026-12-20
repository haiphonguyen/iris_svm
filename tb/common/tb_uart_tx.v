// tb_uart_tx: checks every clock cycle of the serial line at the real rate
// (50 MHz, 115200 baud -> 434 cycles per bit).
// Requirement: FR-12. Cases: corner bytes, random bytes, back-to-back bytes,
// start while busy (ignored), done pulse, reset while sending.
`timescale 1ns/1ps
module tb_uart_tx;
    parameter CLK_FREQ = 50_000_000;
    parameter BAUD     = 115_200;
    localparam CPB = (CLK_FREQ + BAUD/2) / BAUD;

    reg clk = 1'b0, rst_n = 1'b0, start = 1'b0;
    reg  [7:0] din = 0;
    wire tx, busy, done;

    `include "tb_util.vh"

    uart_tx #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n(rst_n), .start(start), .din(din), .tx(tx), .busy(busy), .done(done)
    );

    always #10 clk = ~clk;

    integer b, c, n_done;
    reg [9:0] frame;
    reg [7:0] next_byte;

    // Send one byte and check the line value in every cycle of its 10 bits.
    task send_and_check;
        input [7:0] v;
        begin
            @(negedge clk);
            din = v; start = 1'b1;
            @(negedge clk);
            start = 1'b0; din = ~v;           // din may change after start
            frame = {1'b1, v, 1'b0};
            for (b = 0; b < 10; b = b + 1)
                for (c = 0; c < CPB; c = c + 1) begin
                    check(tx, frame[b], "line value");
                    check(busy, 1, "busy while sending");
                    if (b == 3 && c == 5) begin  // a start in the middle must be ignored
                        start = 1'b1; din = 8'h00;
                    end else begin
                        start = 1'b0;
                    end
                    @(negedge clk);
                end
            check(done, 1, "done pulse after stop bit");
            check(busy, 0, "idle after stop bit");
            check(tx, 1, "line idle high");
        end
    endtask

    integer i;
    initial begin
        repeat (2) @(negedge clk);
        check(tx, 1, "idle high in reset");
        rst_n = 1'b1;
        repeat (3) @(negedge clk);
        check(busy, 0, "idle");
        send_and_check(8'h00);
        send_and_check(8'hFF);
        send_and_check(8'h55);
        send_and_check(8'hAA);
        send_and_check(8'h01);
        send_and_check(8'h80);
        for (i = 0; i < 10; i = i + 1)
            send_and_check($random);

        // reset in the middle of a byte: line returns to idle at once
        @(negedge clk); din = 8'h00; start = 1'b1;
        @(negedge clk); start = 1'b0;
        repeat (CPB * 3) @(negedge clk);
        rst_n = 1'b0;
        #1 check(tx, 1, "reset -> line high");
        check(busy, 0, "reset -> not busy");
        @(negedge clk); rst_n = 1'b1;
        send_and_check(8'h3C);

        report("tb_uart_tx");
        $finish;
    end
endmodule
