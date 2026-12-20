// tb_board_io_test: checks the I/O test image before it goes on the board.
// Requirement: board readiness item 4. A slow clock parameter (1 kHz "board")
// keeps the half-second tick short: 500 cycles.
`timescale 1ns/1ps
module tb_board_io_test;
    localparam CLK_FREQ = 1000, BAUD = 100;   // 10 cycles per bit
    localparam CPB = 10;

    reg        clk = 1'b0;
    reg  [3:0] KEY = 4'b1111;
    reg [17:0] SW = 18'd0;
    reg        rxd = 1'b1;
    wire       txd;
    wire [17:0] LEDR;
    wire [8:0]  LEDG;
    wire [6:0]  HEX0, HEX1, HEX2, HEX3, HEX4, HEX5, HEX6, HEX7;

    `include "tb_util.vh"

    board_io_test #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) dut (
        .CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txd),
        .LEDR(LEDR), .LEDG(LEDG),
        .HEX0(HEX0), .HEX1(HEX1), .HEX2(HEX2), .HEX3(HEX3),
        .HEX4(HEX4), .HEX5(HEX5), .HEX6(HEX6), .HEX7(HEX7)
    );

    always #10 clk = ~clk;

    function [6:0] seg;                       // hex digit -> active-low {g..a}
        input [3:0] v;
        case (v)
            0: seg = 7'b1000000; 1: seg = 7'b1111001; 2: seg = 7'b0100100; 3: seg = 7'b0110000;
            4: seg = 7'b0011001; 5: seg = 7'b0010010; 6: seg = 7'b0000010; 7: seg = 7'b1111000;
            8: seg = 7'b0000000; 9: seg = 7'b0010000; 10: seg = 7'b0001000; 11: seg = 7'b0000011;
            12: seg = 7'b1000110; 13: seg = 7'b0100001; 14: seg = 7'b0000110; default: seg = 7'b0001110;
        endcase
    endfunction

    task pc_send;
        input [7:0] v;
        integer b;
        begin
            rxd = 1'b0; repeat (CPB) @(posedge clk);
            for (b = 0; b < 8; b = b + 1) begin rxd = v[b]; repeat (CPB) @(posedge clk); end
            rxd = 1'b1; repeat (CPB) @(posedge clk);
        end
    endtask

    reg [7:0] echo;
    reg [2:0] keys_on;
    integer i, b, t;
    reg blink0;
    initial begin
        KEY[0] = 1'b0; repeat (3) @(negedge clk); KEY[0] = 1'b1;
        for (i = 0; i < 20; i = i + 1) begin
            SW = $random; KEY[3:1] = $random;
            repeat (3) @(negedge clk);
            check(LEDR, SW, "LEDR mirrors SW");
            // ~KEY[3:1] inside the call would be widened to 128 bits BEFORE the
            // inversion (context-determined width), so invert into a 3-bit reg first.
            keys_on = ~KEY[3:1];
            check(LEDG[3:1], keys_on, "LEDG shows pressed keys");
            check({HEX4, HEX3, HEX2, HEX1, HEX0},
                  {seg({2'b00, SW[17:16]}), seg(SW[15:12]), seg(SW[11:8]), seg(SW[7:4]), seg(SW[3:0])},
                  "HEX4..0 show SW in hex");
        end
        KEY[3:1] = 3'b111;
        // blink toggles every half second (500 cycles here)
        blink0 = LEDG[8];
        repeat (510) @(negedge clk);
        check(LEDG[8] != blink0, 1, "LEDG[8] blinks");
        // UART echo
        for (i = 0; i < 5; i = i + 1) begin
            fork
                pc_send(8'h41 + i);
                begin
                    t = 0;
                    while (txd === 1'b1 && t < 500) begin @(posedge clk); t = t + 1; end
                    repeat (CPB/2) @(posedge clk);
                    for (b = 0; b < 8; b = b + 1) begin repeat (CPB) @(posedge clk); echo[b] = txd; end
                end
            join
            repeat (3 * CPB) @(posedge clk);
            check(echo, 8'h41 + i, "UART echo");
        end
        report("tb_board_io_test");
        $finish;
    end
endmodule
