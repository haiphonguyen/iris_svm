// tb_infer_ctrl: infer_ctrl with a behavioural stand-in for the SVM core
// (adjustable latency, ready that can stay low), so the controller is tested alone.
// Requirement: FR-06, FR-11, FR-12, FR-15.
// Cases: ROM, UART and self-test requests (right sample to the core, send_resp only
// for UART, bist_done only for the self-test, counters), valid held while ready is
// low, request while the sender is busy (must wait), latency 3 and 6 cycles,
// priority when two requests wait, reset in the middle.
`timescale 1ns/1ps
module tb_infer_ctrl;
    reg clk = 1'b0, rst_n = 1'b0;
    reg demo_go = 0, uart_go = 0, bist_go = 0, sender_busy = 0;
    reg  signed [15:0] dx0 = 16'h1112, dx1 = 16'h2222, dx2 = 16'h3333, dx3 = 16'h4444;
    reg  signed [15:0] ux0 = 16'h5555, ux1 = 16'h6666, ux2 = 16'h7777, ux3 = 16'h0888;
    reg  signed [15:0] bx0 = 16'h0999, bx1 = 16'h0aaa, bx2 = 16'h0bbb, bx3 = 16'h0ccc;
    wire core_valid;
    reg  core_ready = 1'b1;
    wire signed [15:0] cx0, cx1, cx2, cx3;
    reg  core_vout = 1'b0;
    reg  [1:0] core_cls = 0;
    wire has_result, send_resp, bist_done;
    wire [1:0] res_class;
    wire [7:0] res_lat, infer_cnt;

    `include "tb_util.vh"

    infer_ctrl dut (
        .clk(clk), .rst_n(rst_n),
        .demo_go(demo_go), .demo_x0(dx0), .demo_x1(dx1), .demo_x2(dx2), .demo_x3(dx3),
        .uart_go(uart_go), .uart_x0(ux0), .uart_x1(ux1), .uart_x2(ux2), .uart_x3(ux3),
        .bist_go(bist_go), .bist_x0(bx0), .bist_x1(bx1), .bist_x2(bx2), .bist_x3(bx3),
        .core_valid(core_valid), .core_ready(core_ready),
        .core_x0(cx0), .core_x1(cx1), .core_x2(cx2), .core_x3(cx3),
        .core_valid_out(core_vout), .core_class(core_cls),
        .has_result(has_result), .res_class(res_class), .res_lat(res_lat),
        .infer_cnt(infer_cnt), .bist_done(bist_done),
        .send_resp(send_resp), .sender_busy(sender_busy)
    );

    always #10 clk = ~clk;

    // Stand-in core: on handshake, remember x0[1:0]%3 as the class and answer LAT cycles later.
    integer LAT, countdown, n_accept, n_send, n_bdone, send_cyc, cap_cyc, cyc;
    reg [63:0] seen_x;
    reg [63:0] order [0:3];
    always @(posedge clk) begin
        cyc = cyc + 1;
        core_vout <= 1'b0;
        if (countdown > 0) begin
            countdown = countdown - 1;
            if (countdown == 0) core_vout <= 1'b1;
        end
        if (core_valid && core_ready) begin
            if (n_accept < 4) order[n_accept] = {cx0, cx1, cx2, cx3};
            n_accept = n_accept + 1;
            seen_x   = {cx0, cx1, cx2, cx3};
            core_cls <= cx0[1:0] % 3;
            countdown = LAT - 1;
        end
        if (send_resp) begin n_send = n_send + 1; send_cyc = cyc; end
        if (bist_done) n_bdone = n_bdone + 1;
        if (core_vout) cap_cyc = cyc;         // edge where infer_ctrl captures the result
    end

    // src: 0 ROM, 1 UART, 2 self-test
    task request;
        input integer src;
        integer a0, s0, b0, c0;
        reg [63:0] exp_x;
        begin
            a0 = n_accept; s0 = n_send; b0 = n_bdone; c0 = infer_cnt;
            exp_x = (src == 1) ? {ux0, ux1, ux2, ux3} : (src == 2) ? {bx0, bx1, bx2, bx3}
                                                              : {dx0, dx1, dx2, dx3};
            @(negedge clk);
            if (src == 1) uart_go = 1'b1; else if (src == 2) bist_go = 1'b1; else demo_go = 1'b1;
            @(negedge clk);
            uart_go = 1'b0; demo_go = 1'b0; bist_go = 1'b0;
            repeat (LAT + 6) @(negedge clk);
            check(n_accept - a0, 1, "one handshake");
            check(seen_x, exp_x, "core got the right sample");
            check(res_lat, LAT, "measured latency");
            check(res_class, exp_x[49:48] % 3, "result class");
            check(n_send - s0, (src == 1) ? 1 : 0, "send_resp only for UART");
            check(n_bdone - b0, (src == 2) ? 1 : 0, "bist_done only for self-test");
            check(infer_cnt - c0, (src == 2) ? 0 : 1, "counter counts ROM/UART only");
        end
    endtask

    integer i, a0, c0;
    initial begin
        LAT = 3; countdown = 0; n_accept = 0; n_send = 0; n_bdone = 0; cyc = 0;
        repeat (2) @(negedge clk);
        rst_n = 1'b1;
        @(negedge clk);
        check(core_valid, 0, "idle");
        check(has_result, 0, "no result after reset");

        request(2);
        check(has_result, 0, "self-test result does not set has_result");
        request(0);
        check(has_result, 1, "has_result after ROM request");
        request(1);
        LAT = 6;
        request(0);
        request(1);
        request(2);
        check(infer_cnt, 4, "inference counter");

        // ready low for a while: valid must stay high, and only one handshake happens
        core_ready = 1'b0;
        a0 = n_accept;
        @(negedge clk); demo_go = 1'b1; @(negedge clk); demo_go = 1'b0;
        for (i = 0; i < 10; i = i + 1) begin
            @(negedge clk);
            check(core_valid, 1, "valid held while not ready");
        end
        core_ready = 1'b1;
        repeat (LAT + 6) @(negedge clk);
        check(n_accept - a0, 1, "one handshake after ready");

        // UART request while the sender is busy: nothing happens until it is free
        sender_busy = 1'b1;
        a0 = n_accept;
        @(negedge clk); uart_go = 1'b1; @(negedge clk); uart_go = 1'b0;
        repeat (20) @(negedge clk);
        check(n_accept - a0, 0, "waits for sender");
        sender_busy = 1'b0;
        repeat (LAT + 6) @(negedge clk);
        check(n_accept - a0, 1, "runs when sender is free");

        // send_resp comes one cycle after the result register is written
        @(negedge clk); uart_go = 1'b1; @(negedge clk); uart_go = 1'b0;
        repeat (LAT + 6) @(negedge clk);
        check(send_cyc - cap_cyc, 1, "send_resp one cycle after capture");

        // three requests while busy: order is self-test, UART, ROM
        core_ready = 1'b0;
        a0 = n_accept;
        @(negedge clk); demo_go = 1'b1; @(negedge clk); demo_go = 1'b0;   // taken first (core idle)
        @(negedge clk); demo_go = 1'b1; uart_go = 1'b1; bist_go = 1'b1;
        @(negedge clk); demo_go = 1'b0; uart_go = 1'b0; bist_go = 1'b0;
        n_accept = 0;
        core_ready = 1'b1;
        repeat (4 * (LAT + 4) + 30) @(negedge clk);
        check(n_accept, 4, "four handshakes");
        check(order[0], {dx0, dx1, dx2, dx3}, "first: ROM (was already taken)");
        check(order[1], {bx0, bx1, bx2, bx3}, "then self-test");
        check(order[2], {ux0, ux1, ux2, ux3}, "then UART");
        check(order[3], {dx0, dx1, dx2, dx3}, "then ROM");

        // reset in the middle of WAIT
        @(negedge clk); demo_go = 1'b1; @(negedge clk); demo_go = 1'b0;
        repeat (2) @(negedge clk);
        rst_n = 1'b0; @(negedge clk); rst_n = 1'b1;
        countdown = 0;
        repeat (10) @(negedge clk);
        check(has_result, 0, "reset clears result");
        check(infer_cnt, 0, "reset clears counter");
        check(core_valid, 0, "reset -> idle");
        request(1);

        report("tb_infer_ctrl");
        $finish;
    end
endmodule
