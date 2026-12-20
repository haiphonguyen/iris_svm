// tb_controller: self-checking testbench for the shared-core FSM (L3.21: test
// every state and transition). A small cycle model in the testbench predicts
// ready / load_x / mul_en / cls for each cycle.
// Requirement: FR-06, FR-08, NFR-03.
// Cases: idle, single sample, valid held high (back-to-back, measures II),
// random valid, reset in the middle of MUL1.
`timescale 1ns/1ps
module tb_controller;
    parameter OVERLAP = 1;

    reg clk = 1'b0, rst_n = 1'b0, valid_in = 1'b0;
    wire ready, load_x, mul_en;
    wire [1:0] cls;

    `include "tb_util.vh"

    controller #(.OVERLAP(OVERLAP)) dut (
        .clk(clk), .rst_n(rst_n), .valid_in(valid_in),
        .ready(ready), .load_x(load_x), .mul_en(mul_en), .cls(cls)
    );

    always #10 clk = ~clk;

    // Model: phase 0 = idle, 1..3 = multiplying class phase-1.
    integer phase;
    reg     m_ready, m_load, m_mul;
    reg [1:0] m_cls;

    always @(*) begin
        m_mul   = (phase != 0);
        m_cls   = (phase != 0) ? phase - 1 : 0;
        m_ready = (phase == 0) || (OVERLAP != 0 && phase == 3);
        m_load  = m_ready && valid_in;
    end

    // Check outputs in the middle of each cycle, then advance the model at the edge.
    integer accepts, last_accept, cyc, ii;
    always @(posedge clk) begin
        if (!rst_n)
            phase = 0;
        else begin
            if (m_load) begin
                if (last_accept >= 0) begin
                    ii = cyc - last_accept;
                end
                last_accept = cyc;
                accepts = accepts + 1;
            end
            if (m_load)               phase = 1;
            else if (phase == 3)      phase = 0;
            else if (phase != 0)      phase = phase + 1;
        end
        cyc = cyc + 1;
    end

    always @(negedge clk) begin
        if (rst_n) begin
            check(ready,  m_ready, "ready");
            check(load_x, m_load,  "load_x");
            check(mul_en, m_mul,   "mul_en");
            check(cls,    m_cls,   "cls");
        end
    end

    integer i, exp_ii;
    initial begin
        phase = 0; accepts = 0; last_accept = -1; cyc = 0; ii = -1;
        exp_ii = (OVERLAP != 0) ? 3 : 4;
        repeat (3) @(negedge clk);
        rst_n = 1'b1;
        repeat (3) @(negedge clk);           // idle

        // one sample
        valid_in = 1'b1; @(negedge clk); valid_in = 1'b0;
        repeat (6) @(negedge clk);

        // valid held high: steady state II
        valid_in = 1'b1;
        repeat (20) @(negedge clk);
        valid_in = 1'b0;
        check(ii, exp_ii, "initiation interval");
        repeat (6) @(negedge clk);

        // random valid
        for (i = 0; i < 300; i = i + 1) begin
            valid_in = $random;
            @(negedge clk);
        end
        valid_in = 1'b0;
        repeat (5) @(negedge clk);

        // reset while in MUL1
        valid_in = 1'b1; @(negedge clk); valid_in = 1'b0;
        @(negedge clk);                       // now in MUL1
        rst_n = 1'b0;
        #1 check(ready, 1'b1, "reset -> IDLE (ready)");
        check(mul_en, 1'b0, "reset -> no mul_en");
        @(negedge clk); rst_n = 1'b1;
        repeat (4) @(negedge clk);

        check(accepts > 50, 1, "enough samples accepted");
        report("tb_controller");
        $finish;
    end
endmodule
