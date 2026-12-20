// bist_ctrl: on-chip self-test. On 'start' it sends every sample of bist_rom
// (150, or the 30 held-out test samples) through the real SVM core, one at a
// time, and counts correct answers, answers that differ from the integer model
// (mismatch) and the measured core latency.
// Requirement: FR-15. Same behaviour as the board-tested build (HEX "P142" /
// "P027"), written as a separate FSM per L5.18 instead of inside the top.
//
//   IDLE --start--> READ --> SEND --> WAIT --done & last--> IDLE
//                    ^                  |
//                    +---- done & !last-+
//   READ: one cycle for the synchronous ROM read
//   SEND: one-cycle request to infer_ctrl (go)
//   WAIT: wait for the result of that request (done)
module bist_ctrl (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       start,        // 1-cycle pulse (KEY[1] in self-test mode)
    input  wire       test30,       // SW[5]: 0 = all 150 samples, 1 = 30 test samples
    output reg  [7:0] pos,          // ROM position being tested
    output reg        sub30,        // subset latched at start (drives the ROM mapping)
    input  wire [1:0] rom_label,    // true class of the sample at 'pos'
    input  wire [1:0] rom_gold,     // integer-model class of the sample at 'pos'
    output reg        go,           // request one inference (1 cycle)
    input  wire       done,         // result of that request is ready (1 cycle)
    input  wire [1:0] done_class,
    input  wire [7:0] done_lat,
    output wire       running,
    output reg        finished,     // a sweep has completed (results are valid)
    output reg        mismatch,     // some answer differed from the integer model
    output reg  [7:0] correct,      // answers equal to the true class
    output reg  [7:0] count,        // samples evaluated
    output reg  [7:0] lat           // core latency of the last sample (cycles)
);

    localparam [1:0] IDLE = 2'd0,
                     READ = 2'd1,
                     SEND = 2'd2,
                     WAIT = 2'd3;

    reg [1:0] state, nxt_state;
    reg       clear, tally, advance, finish;   // FSM outputs to the datapath

    wire [7:0] last = sub30 ? 8'd29 : 8'd149;

    assign running = (state != IDLE);

    // State register
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            state <= IDLE;
        else
            state <= nxt_state;
    end

    // Next state and outputs
    always @(*) begin
        nxt_state = state;
        clear     = 1'b0;
        go        = 1'b0;
        tally     = 1'b0;
        advance   = 1'b0;
        finish    = 1'b0;
        case (state)
            IDLE: begin
                if (start) begin
                    clear     = 1'b1;
                    nxt_state = READ;
                end
            end
            READ: nxt_state = SEND;
            SEND: begin
                go        = 1'b1;
                nxt_state = WAIT;
            end
            WAIT: begin
                if (done) begin
                    tally = 1'b1;
                    if (pos == last) begin
                        finish    = 1'b1;
                        nxt_state = IDLE;
                    end else begin
                        advance   = 1'b1;
                        nxt_state = READ;
                    end
                end
            end
            default: nxt_state = IDLE;
        endcase
    end

    // Datapath: counters and flags
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            pos      <= 8'd0;
            sub30    <= 1'b0;
            finished <= 1'b0;
            mismatch <= 1'b0;
            correct  <= 8'd0;
            count    <= 8'd0;
            lat      <= 8'd0;
        end else begin
            if (clear) begin
                pos      <= 8'd0;
                sub30    <= test30;
                finished <= 1'b0;
                mismatch <= 1'b0;
                correct  <= 8'd0;
                count    <= 8'd0;
            end
            if (tally) begin
                count <= count + 1'b1;
                lat   <= done_lat;
                if (done_class == rom_label)
                    correct <= correct + 1'b1;
                if (done_class != rom_gold)
                    mismatch <= 1'b1;
            end
            if (advance)
                pos <= pos + 1'b1;
            if (finish)
                finished <= 1'b1;
        end
    end

endmodule
