// tb_bist_cycles: measures how many clock cycles one on-chip self-test sweep (150 samples)
// takes, for the standard top (OPT = 0, ARCH 0/1) and the optimized top (OPT = 1, ARCH 0/1).
// This is the on-chip throughput of the request path without the UART link.
`timescale 1ns/1ps
module tb_bist_cycles;
    parameter OPT = 0, ARCH = 0;
    reg clk = 1'b0; reg [1:0] KEY = 2'b10; reg [5:0] SW = 6'b010000; reg rxd = 1'b1;
    wire txd; wire [7:0] LEDR, LEDG; wire [6:0] H0, H1, H2, H3;
    integer t0, t1;
    generate if (OPT) begin : g_o
        de2i150_top_opt #(.ARCH(ARCH), .DEBOUNCE(4)) dut (.CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txd),
            .LEDG(LEDG), .LEDR(LEDR), .HEX0(H0), .HEX1(H1), .HEX2(H2), .HEX3(H3));
    end else begin : g_s
        de2i150_top #(.ARCH(ARCH), .DEBOUNCE(4)) dut (.CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txd),
            .LEDG(LEDG), .LEDR(LEDR), .HEX0(H0), .HEX1(H1), .HEX2(H2), .HEX3(H3));
    end endgenerate
    always #10 clk = ~clk;
    integer cyc = 0;
    always @(posedge clk) cyc <= cyc + 1;
    initial begin
        repeat (5) @(posedge clk); KEY[0] = 1'b1; repeat (10) @(posedge clk);
        KEY[1] = 1'b0; repeat (20) @(posedge clk); KEY[1] = 1'b1;
        wait (LEDG[2] == 1'b1); t0 = cyc;           // running
        wait (LEDG[2] == 1'b0); t1 = cyc;           // finished
        $display("RESULT OPT=%0d ARCH=%0d: %0d cycles for %0d samples = %0.2f cycles/sample -> %0.2f M samples/s at 50 MHz",
                 OPT, ARCH, t1 - t0, LEDR, (t1 - t0) * 1.0 / LEDR, 50.0 * LEDR / (t1 - t0));
        $finish;
    end
endmodule
