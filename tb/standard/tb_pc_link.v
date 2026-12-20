// tb_pc_link: plays the role of the PC serial port in front of de2i150_top.
// It sends request frames that were built by the reference PC program's own
// encode_request_frame() (file +FRAMES=, one frame of 10 hex bytes per line)
// and writes every 4-byte answer to +OUT=, for sim/cosim_pc_demo.py to decode
// with the PC program's decode_response_frame().
// Requirement: FR-12 (compatibility with the PC program), integration test.
// UART at 3.125 Mbaud (16 cycles per bit) to keep the run short.
`timescale 1ns/1ps
module tb_pc_link;
    parameter ARCH  = 0;
    parameter NMAX  = 400;
    localparam CPB  = 16;

    reg        clk = 1'b0;
    reg  [1:0] KEY = 2'b10;
    reg  [5:0] SW  = 6'd0;                    // SW[4] = 0, SW[0] = 0: PC mode
    reg        rxd = 1'b1;
    wire       txd;
    wire [7:0] LEDR, LEDG;
    wire [6:0] HEX0, HEX1, HEX2, HEX3;

    `include "tb_util.vh"

    de2i150_top #(.ARCH(ARCH), .CLK_FREQ(50_000_000), .BAUD(50_000_000 / CPB), .RX_TIMEOUT(2000),
                  .DEBOUNCE(4)) dut (
        .CLOCK_50(clk), .KEY(KEY), .SW(SW), .UART_RXD(rxd), .UART_TXD(txd),
        .LEDG(LEDG), .LEDR(LEDR), .HEX0(HEX0), .HEX1(HEX1), .HEX2(HEX2), .HEX3(HEX3)
    );

    always #10 clk = ~clk;

    task pc_send;
        input [7:0] v;
        integer b;
        begin
            rxd = 1'b0; repeat (CPB) @(posedge clk);
            for (b = 0; b < 8; b = b + 1) begin rxd = v[b]; repeat (CPB) @(posedge clk); end
            rxd = 1'b1; repeat (CPB) @(posedge clk);
        end
    endtask

    task pc_recv;
        output [7:0] v;
        output       ok;
        integer b, t;
        begin
            t = 0; ok = 1'b0; v = 8'h00;
            while (txd === 1'b1 && t < 3000) begin @(posedge clk); t = t + 1; end
            if (t < 3000) begin
                ok = 1'b1;
                repeat (CPB/2) @(posedge clk);
                for (b = 0; b < 8; b = b + 1) begin repeat (CPB) @(posedge clk); v[b] = txd; end
                repeat (CPB) @(posedge clk);
            end
        end
    endtask

    reg [8*200:1] fin, fout;
    integer fi, fo, rc, n, k;
    reg [7:0] fb [0:9];
    reg [7:0] r [0:3];
    reg       g0, g1, g2, g3;
    initial begin
        if (!$value$plusargs("FRAMES=%s", fin)) fin = "results/verification/cosim/pc_frames.hex";
        if (!$value$plusargs("OUT=%s", fout))   fout = "results/verification/cosim/pc_responses.hex";
        fi = $fopen(fin, "r");
        fo = $fopen(fout, "w");
        if (fi == 0 || fo == 0) begin
            $display("FAIL: cannot open %0s or %0s", fin, fout);
            $finish;
        end
        repeat (5) @(negedge clk);
        KEY[0] = 1'b1;
        repeat (5) @(negedge clk);
        n = 0;
        rc = 10;
        while (rc == 10 && n < NMAX) begin
            rc = $fscanf(fi, "%h %h %h %h %h %h %h %h %h %h\n",
                         fb[0], fb[1], fb[2], fb[3], fb[4], fb[5], fb[6], fb[7], fb[8], fb[9]);
            if (rc == 10) begin
                for (k = 0; k < 10; k = k + 1) pc_send(fb[k]);
                pc_recv(r[0], g0); pc_recv(r[1], g1); pc_recv(r[2], g2); pc_recv(r[3], g3);
                check(g0 & g1 & g2 & g3, 1, "answer received");
                if (g0 & g1 & g2 & g3)
                    $fdisplay(fo, "%02x %02x %02x %02x", r[0], r[1], r[2], r[3]);
                else
                    $fdisplay(fo, "TIMEOUT");
                n = n + 1;
            end
        end
        $fclose(fi);
        $fclose(fo);
        $display("INFO: %0d frames exchanged", n);
        report("tb_pc_link");
        $finish;
    end
endmodule
