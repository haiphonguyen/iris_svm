`timescale 1ns/1ps
module tb_pin_finder;
    localparam N = 20, CPB = 16;
    reg clk = 0, KEY = 0; reg [N-1:0] P = 20'hABCDE; wire txd;
    integer errs = 0, checks = 0, k, b; reg [7:0] v; reg [23:0] got;
    pin_finder #(.N(N), .BAUD(50_000_000/CPB), .PERIOD(1500)) dut (.CLOCK_50(clk), .KEY(KEY), .UART_TXD(txd), .P(P));
    always #10 clk = ~clk;
    task rx; begin @(negedge txd); repeat (CPB/2) @(posedge clk);
        for (b = 0; b < 8; b = b + 1) begin repeat (CPB) @(posedge clk); v[b] = txd; end
        repeat (CPB) @(posedge clk); end endtask
    initial begin
        repeat (5) @(posedge clk); KEY = 1;
        for (k = 0; k < 3; k = k + 1) begin
            rx; checks = checks + 1; if (v !== 8'hA5) errs = errs + 1;
            rx; got[7:0] = v; rx; got[15:8] = v; rx; got[23:16] = v;
            checks = checks + 1; if (got !== {4'h0, P}) begin errs = errs + 1; $display("got %h exp %h", got, {4'h0,P}); end
            P = P ^ 20'h5A5A5;
            rx; rx; rx; rx;   // skip one report (period in which P changed)
        end
        $display("%s: tb_pin_finder %0d checks, %0d errors", errs ? "FAIL" : "PASS", checks, errs); $finish;
    end
endmodule
