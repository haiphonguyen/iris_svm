`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : iris_svm_shared4
// Description : Resource-shared 3-class LinearSVC (One-vs-Rest) inference core.
//               Reuses 4 signed multipliers and 1 adder tree sequentially across
//               classes 0, 1, and 2 under FSM control.
//               Latency = 6 clock cycles, Initiation Interval (II) = 6 cycles.
// ============================================================================
module iris_svm_shared4 #(
    parameter integer DATA_W = 16, // Bit width of signed input features and weights
    parameter integer ACC_W  = 36, // Bit width of signed accumulator and output scores

    parameter signed [DATA_W-1:0] W0_0 = 0, // Class 0 weight for feature 0
    parameter signed [DATA_W-1:0] W0_1 = 0, // Class 0 weight for feature 1
    parameter signed [DATA_W-1:0] W0_2 = 0, // Class 0 weight for feature 2
    parameter signed [DATA_W-1:0] W0_3 = 0, // Class 0 weight for feature 3
    parameter signed [ACC_W-1:0]  B0   = 0, // Class 0 bias

    parameter signed [DATA_W-1:0] W1_0 = 0, // Class 1 weight for feature 0
    parameter signed [DATA_W-1:0] W1_1 = 0, // Class 1 weight for feature 1
    parameter signed [DATA_W-1:0] W1_2 = 0, // Class 1 weight for feature 2
    parameter signed [DATA_W-1:0] W1_3 = 0, // Class 1 weight for feature 3
    parameter signed [ACC_W-1:0]  B1   = 0, // Class 1 bias

    parameter signed [DATA_W-1:0] W2_0 = 0, // Class 2 weight for feature 0
    parameter signed [DATA_W-1:0] W2_1 = 0, // Class 2 weight for feature 1
    parameter signed [DATA_W-1:0] W2_2 = 0, // Class 2 weight for feature 2
    parameter signed [DATA_W-1:0] W2_3 = 0, // Class 2 weight for feature 3
    parameter signed [ACC_W-1:0]  B2   = 0  // Class 2 bias
) (
    input  wire                     clk,        // System clock
    input  wire                     rst_n,      // Active-low asynchronous reset
    input  wire                     valid_in,   // Input sample valid strobe
    output wire                     ready_in,   // High only in IDLE when out of reset
    input  wire signed [DATA_W-1:0] x0,         // Feature 0: sepal length
    input  wire signed [DATA_W-1:0] x1,         // Feature 1: sepal width
    input  wire signed [DATA_W-1:0] x2,         // Feature 2: petal length
    input  wire signed [DATA_W-1:0] x3,         // Feature 3: petal width

    output reg                      valid_out,  // Output prediction valid strobe
    output reg         [1:0]        pred_class, // Predicted class index (0, 1, or 2)
    output reg  signed [ACC_W-1:0]  score0,     // Decision score for class 0
    output reg  signed [ACC_W-1:0]  score1,     // Decision score for class 1
    output reg  signed [ACC_W-1:0]  score2      // Decision score for class 2
);
    localparam integer PROD_W = 2 * DATA_W;     // Exact signed product width
    localparam integer EXT_W  = ACC_W - PROD_W; // Sign-extension bits for accumulator

    // FSM state encoding
    localparam [2:0] S_IDLE   = 3'd0, // Wait for valid_in and latch inputs
                     S_C0     = 3'd1, // Multiply features with class 0 weights
                     S_C1     = 3'd2, // Accumulate class 0; multiply class 1
                     S_C2     = 3'd3, // Accumulate class 1; multiply class 2
                     S_ACC2   = 3'd4, // Accumulate class 2
                     S_DECIDE = 3'd5; // Compare 3 scores and assert valid_out

    reg [2:0] state;                                // Current FSM state
    assign ready_in = rst_n && (state == S_IDLE);   // Accept new sample only in S_IDLE

    // Latched input features held constant across all 3 class passes
    reg signed [DATA_W-1:0] x0_r, x1_r, x2_r, x3_r;

    // Multiplexed weights and bias for the 4 shared MAC units
    reg signed [DATA_W-1:0] wm0, wm1, wm2, wm3;     // Selected weights for current class
    reg signed [ACC_W-1:0]  bm;                     // Selected bias for accumulation

    // Combinational weight and bias multiplexers
    always @(*) begin
        case (state)
            S_C0: begin
                wm0 = W0_0; wm1 = W0_1; wm2 = W0_2; wm3 = W0_3; // Select class 0 weights
            end
            S_C1: begin
                wm0 = W1_0; wm1 = W1_1; wm2 = W1_2; wm3 = W1_3; // Select class 1 weights
            end
            S_C2: begin
                wm0 = W2_0; wm1 = W2_1; wm2 = W2_2; wm3 = W2_3; // Select class 2 weights
            end
            default: begin
                wm0 = 0; wm1 = 0; wm2 = 0; wm3 = 0;             // Default zero weights
            end
        endcase

        case (state)
            S_C1:    bm = B0; // Add B0 when accumulating class 0 products
            S_C2:    bm = B1; // Add B1 when accumulating class 1 products
            S_ACC2:  bm = B2; // Add B2 when accumulating class 2 products
            default: bm = 0;  // Default zero bias
        endcase
    end

    // Shared 4-multiplier product registers
    reg signed [PROD_W-1:0] p0, p1, p2, p3;

    // Sign-extend products and compute shared adder tree sum
    wire signed [ACC_W-1:0] ep0 = {{EXT_W{p0[PROD_W-1]}}, p0}; // Sign-extended product 0
    wire signed [ACC_W-1:0] ep1 = {{EXT_W{p1[PROD_W-1]}}, p1}; // Sign-extended product 1
    wire signed [ACC_W-1:0] ep2 = {{EXT_W{p2[PROD_W-1]}}, p2}; // Sign-extended product 2
    wire signed [ACC_W-1:0] ep3 = {{EXT_W{p3[PROD_W-1]}}, p3}; // Sign-extended product 3
    wire signed [ACC_W-1:0] sum_next = (ep0 + ep1) + (ep2 + ep3) + bm; // Shared adder tree

    // Internal registers storing computed scores for classes 0, 1, 2
    reg signed [ACC_W-1:0] s0_r, s1_r, s2_r;

    // Sequential FSM datapath
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state      <= S_IDLE;                   // Return FSM to IDLE
            x0_r       <= 0; x1_r <= 0; x2_r <= 0; x3_r <= 0; // Clear latched features
            p0         <= 0; p1   <= 0; p2   <= 0; p3   <= 0; // Clear product registers
            s0_r       <= 0; s1_r <= 0; s2_r <= 0;  // Clear internal score registers
            score0     <= 0;                        // Clear output score 0
            score1     <= 0;                        // Clear output score 1
            score2     <= 0;                        // Clear output score 2
            pred_class <= 2'd0;                     // Reset predicted class
            valid_out  <= 1'b0;                     // Clear valid_out strobe
        end else begin
            valid_out <= 1'b0;                      // Default valid_out to 0 each cycle

            case (state)
                S_IDLE: begin
                    if (valid_in) begin             // Accept sample when valid_in is high
                        x0_r  <= x0;                // Latch feature 0
                        x1_r  <= x1;                // Latch feature 1
                        x2_r  <= x2;                // Latch feature 2
                        x3_r  <= x3;                // Latch feature 3
                        state <= S_C0;              // Advance to class 0 multiply
                    end
                end

                S_C0: begin
                    p0    <= x0_r * wm0;            // Compute class 0 product 0
                    p1    <= x1_r * wm1;            // Compute class 0 product 1
                    p2    <= x2_r * wm2;            // Compute class 0 product 2
                    p3    <= x3_r * wm3;            // Compute class 0 product 3
                    state <= S_C1;                  // Advance to class 1 multiply
                end

                S_C1: begin
                    s0_r  <= sum_next;              // Store accumulated class 0 score
                    p0    <= x0_r * wm0;            // Compute class 1 product 0
                    p1    <= x1_r * wm1;            // Compute class 1 product 1
                    p2    <= x2_r * wm2;            // Compute class 1 product 2
                    p3    <= x3_r * wm3;            // Compute class 1 product 3
                    state <= S_C2;                  // Advance to class 2 multiply
                end

                S_C2: begin
                    s1_r  <= sum_next;              // Store accumulated class 1 score
                    p0    <= x0_r * wm0;            // Compute class 2 product 0
                    p1    <= x1_r * wm1;            // Compute class 2 product 1
                    p2    <= x2_r * wm2;            // Compute class 2 product 2
                    p3    <= x3_r * wm3;            // Compute class 2 product 3
                    state <= S_ACC2;                // Advance to final accumulation
                end

                S_ACC2: begin
                    s2_r  <= sum_next;              // Store accumulated class 2 score
                    state <= S_DECIDE;              // Advance to argmax decision
                end

                S_DECIDE: begin
                    score0    <= s0_r;              // Drive output score 0
                    score1    <= s1_r;              // Drive output score 1
                    score2    <= s2_r;              // Drive output score 2
                    if ((s0_r >= s1_r) && (s0_r >= s2_r)) // Class 0 wins (lowest-index tie break)
                        pred_class <= 2'd0;
                    else if (s1_r >= s2_r)          // Class 1 wins
                        pred_class <= 2'd1;
                    else                            // Class 2 wins
                        pred_class <= 2'd2;
                    valid_out <= 1'b1;              // Pulse valid_out for 1 cycle
                    state     <= S_IDLE;            // Ready for next sample
                end

                default: begin
                    state <= S_IDLE;                // Safe recovery to IDLE
                end
            endcase
        end
    end
endmodule
