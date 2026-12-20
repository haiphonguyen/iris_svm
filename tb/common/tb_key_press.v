// tb_key_press: exactly one pulse per press, none while held or on release.
// Requirement: FR-11. Cases: long press, short press, many presses, pulse width,
// and with DEBOUNCE > 0: glitches shorter than the filter give no pulse, a
// bouncing press gives exactly one pulse.
`timescale 1ns/1ps
module tb_key_press;
    parameter DEBOUNCE = 0;
    reg clk = 1'b0, rst_n = 1'b0, key_n = 1'b1;
    wire press;

    `include "tb_util.vh"

    key_press #(.DEBOUNCE(DEBOUNCE)) dut (.clk(clk), .rst_n(rst_n), .key_n_async(key_n), .press(press));

    always #10 clk = ~clk;

    integer pulses, width, i, j;
    always @(posedge clk) begin
        if (press) pulses = pulses + 1;
    end

    // hold the key for 'cycles' clock cycles, release, expect 'exp' pulses
    task press_for;
        input integer cycles;
        input integer exp;
        integer before;
        begin
            before = pulses;
            #7 key_n = 1'b0;                  // asynchronous to the clock
            repeat (cycles) @(posedge clk);
            #5 key_n = 1'b1;
            repeat (DEBOUNCE + 6) @(posedge clk);
            check(pulses - before, exp, "pulses per press");
        end
    endtask

    initial begin
        pulses = 0;
        repeat (2) @(negedge clk);
        rst_n = 1'b1;
        repeat (3) @(negedge clk);
        check(pulses, 0, "no pulse after reset");
        press_for(DEBOUNCE + 1, 1);
        press_for(DEBOUNCE + 3, 1);
        press_for(DEBOUNCE + 200, 1);
        for (i = 0; i < 30; i = i + 1)
            press_for(DEBOUNCE + 1 + (i % 9), 1);
        if (DEBOUNCE > 2) begin
            // glitches shorter than the filter are ignored
            for (i = 1; i < DEBOUNCE - 1; i = i + 3)
                press_for(i, 0);
            // contact bounce: short lows and highs, then held -> one pulse
            j = pulses;
            for (i = 0; i < 5; i = i + 1) begin
                #7 key_n = 1'b0; repeat (2) @(posedge clk);
                #3 key_n = 1'b1; repeat (1) @(posedge clk);
            end
            key_n = 1'b0;
            repeat (DEBOUNCE + 10) @(posedge clk);
            key_n = 1'b1;
            repeat (DEBOUNCE + 10) @(posedge clk);
            check(pulses - j, 1, "bouncing press -> one pulse");
        end
        // pulse must be exactly one cycle wide
        width = 0;
        #7 key_n = 1'b0;
        for (j = 0; j < DEBOUNCE + 10; j = j + 1) begin
            @(negedge clk);
            if (press) width = width + 1;
        end
        check(width, 1, "pulse width one cycle");
        key_n = 1'b1;
        report("tb_key_press");
        $finish;
    end
endmodule
