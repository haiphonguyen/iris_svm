// tb_resp_sender: resp_sender + uart_tx together; a testbench UART decoder reads
// the line and checks the 4-byte answer [0x55, class, latency, class^latency].
// Requirement: FR-12. Fast baud (10 cycles per bit) keeps the run short;
// uart_tx at the real rate is covered by tb_uart_tx.
`timescale 1ns/1ps
module tb_resp_sender;
    localparam CPB = 10;

    reg clk = 1'b0, rst_n = 1'b0, send = 1'b0;
    reg  [1:0] cls = 0;
    reg  [7:0] lat = 0;
    wire tx_start, tx_done, tx_busy, tx, busy;
    wire [7:0] tx_data;

    `include "tb_util.vh"

    resp_sender dut (
        .clk(clk), .rst_n(rst_n), .send(send), .cls(cls), .lat(lat),
        .tx_start(tx_start), .tx_data(tx_data), .tx_done(tx_done), .busy(busy)
    );
    uart_tx #(.CLK_FREQ(50_000_000), .BAUD(5_000_000)) u_tx (
        .clk(clk), .rst_n(rst_n), .start(tx_start), .din(tx_data),
        .tx(tx), .busy(tx_busy), .done(tx_done)
    );

    always #10 clk = ~clk;

    // Testbench UART receiver: wait for a start bit, sample in the middle of each bit.
    task get_byte;
        output [7:0] v;
        integer k, t;
        begin
            t = 0;
            while (tx === 1'b1 && t < 2000) begin @(posedge clk); t = t + 1; end
            if (t >= 2000) begin
                check(1, 0, "no start bit");
                v = 8'hxx;
            end else begin
                repeat (CPB/2) @(posedge clk);
                check(tx, 0, "start bit");
                for (k = 0; k < 8; k = k + 1) begin
                    repeat (CPB) @(posedge clk);
                    v[k] = tx;
                end
                repeat (CPB) @(posedge clk);
                check(tx, 1, "stop bit");
            end
        end
    endtask

    reg [7:0] r0, r1, r2, r3;
    task answer;
        input [1:0] c;
        input [7:0] l;
        begin
            @(negedge clk); cls = c; lat = l; send = 1'b1;
            @(negedge clk); send = 1'b0; cls = ~c; lat = ~l;   // inputs may change after send
            check(busy, 1, "busy after send");
            get_byte(r0); get_byte(r1); get_byte(r2); get_byte(r3);
            check(r0, 8'h55, "header");
            check(r1, {6'd0, c}, "class byte");
            check(r2, l, "latency byte");
            check(r3, {6'd0, c} ^ l, "checksum byte");
            repeat (CPB + 4) @(negedge clk);
            check(busy, 0, "idle after 4 bytes");
            check(tx, 1, "line idle");
        end
    endtask

    integer i;
    initial begin
        repeat (2) @(negedge clk);
        rst_n = 1'b1;
        repeat (2) @(negedge clk);
        check(busy, 0, "idle after reset");
        answer(2'd0, 8'd3);
        answer(2'd1, 8'd6);
        answer(2'd2, 8'hFF);
        for (i = 0; i < 20; i = i + 1)
            answer($random, $random);
        report("tb_resp_sender");
        $finish;
    end
endmodule
