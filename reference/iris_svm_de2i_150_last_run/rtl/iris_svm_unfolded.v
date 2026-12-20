`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : iris_svm_unfolded
// Description : Unfolded LinearSVC (One-vs-Rest) architecture for Week 7
//               standardization-folding comparison. Includes a 2-stage on-chip
//               StandardScaler followed by the 3-stage parallel classifier.
//               Latency = 5 clock cycles, Initiation Interval (II) = 1 cycle.
// ============================================================================
module iris_svm_unfolded #(
    parameter integer DATA_W = 16, // Signed feature/weight bit width
    parameter integer FRAC_W = 12, // Fractional bits in Q-format
    parameter integer ACC_W  = 36, // Signed accumulator bit width

    parameter signed [DATA_W-1:0] MU_0      = 0, // Training mean of feature 0
    parameter signed [DATA_W-1:0] INV_STD_0 = 0, // 1/std of feature 0
    parameter signed [DATA_W-1:0] MU_1      = 0, // Training mean of feature 1
    parameter signed [DATA_W-1:0] INV_STD_1 = 0, // 1/std of feature 1
    parameter signed [DATA_W-1:0] MU_2      = 0, // Training mean of feature 2
    parameter signed [DATA_W-1:0] INV_STD_2 = 0, // 1/std of feature 2
    parameter signed [DATA_W-1:0] MU_3      = 0, // Training mean of feature 3
    parameter signed [DATA_W-1:0] INV_STD_3 = 0, // 1/std of feature 3

    parameter signed [DATA_W-1:0] W0_0 = 0, // Unfolded class 0 weight 0
    parameter signed [DATA_W-1:0] W0_1 = 0, // Unfolded class 0 weight 1
    parameter signed [DATA_W-1:0] W0_2 = 0, // Unfolded class 0 weight 2
    parameter signed [DATA_W-1:0] W0_3 = 0, // Unfolded class 0 weight 3
    parameter signed [ACC_W-1:0]  B0   = 0, // Unfolded class 0 bias

    parameter signed [DATA_W-1:0] W1_0 = 0, // Unfolded class 1 weight 0
    parameter signed [DATA_W-1:0] W1_1 = 0, // Unfolded class 1 weight 1
    parameter signed [DATA_W-1:0] W1_2 = 0, // Unfolded class 1 weight 2
    parameter signed [DATA_W-1:0] W1_3 = 0, // Unfolded class 1 weight 3
    parameter signed [ACC_W-1:0]  B1   = 0, // Unfolded class 1 bias

    parameter signed [DATA_W-1:0] W2_0 = 0, // Unfolded class 2 weight 0
    parameter signed [DATA_W-1:0] W2_1 = 0, // Unfolded class 2 weight 1
    parameter signed [DATA_W-1:0] W2_2 = 0, // Unfolded class 2 weight 2
    parameter signed [DATA_W-1:0] W2_3 = 0, // Unfolded class 2 weight 3
    parameter signed [ACC_W-1:0]  B2   = 0  // Unfolded class 2 bias
) (
    input  wire                     clk,        // System clock
    input  wire                     rst_n,      // Active-low asynchronous reset
    input  wire                     valid_in,   // Input sample valid strobe
    output wire                     ready_in,   // Ready to accept new sample
    input  wire signed [DATA_W-1:0] x0,         // Raw feature 0
    input  wire signed [DATA_W-1:0] x1,         // Raw feature 1
    input  wire signed [DATA_W-1:0] x2,         // Raw feature 2
    input  wire signed [DATA_W-1:0] x3,         // Raw feature 3

    output wire                     valid_out,  // Output prediction valid strobe
    output wire        [1:0]        pred_class, // Predicted class (0, 1, or 2)
    output wire signed [ACC_W-1:0]  score0,     // Class 0 score
    output wire signed [ACC_W-1:0]  score1,     // Class 1 score
    output wire signed [ACC_W-1:0]  score2      // Class 2 score
);
    localparam integer DIFF_W  = DATA_W + 1;           // Extra bit prevents subtraction overflow
    localparam integer SPROD_W = DIFF_W + DATA_W;      // Width of (x - mu) * inv_std
    localparam integer SHIFT_W = SPROD_W - FRAC_W + 1; // Width after arithmetic right shift

    localparam signed [SHIFT_W-1:0] SAT_MAX    = (1 << (DATA_W - 1)) - 1; // Max signed DATA_W
    localparam signed [SHIFT_W-1:0] SAT_MIN    = -(1 << (DATA_W - 1));    // Min signed DATA_W
    localparam signed [SPROD_W:0]   ROUND_HALF = (1 << (FRAC_W - 1));     // +0.5 ULP for rounding

    assign ready_in = rst_n;                   // Always ready out of reset (II = 1)
    wire accept_sample = valid_in && ready_in; // Input acceptance condition

    // Exact (DATA_W+1)-bit signed subtraction (x_i - mu_i)
    wire signed [DIFF_W-1:0] d0 = {x0[DATA_W-1], x0} - {MU_0[DATA_W-1], MU_0}; // Feature 0 centered
    wire signed [DIFF_W-1:0] d1 = {x1[DATA_W-1], x1} - {MU_1[DATA_W-1], MU_1}; // Feature 1 centered
    wire signed [DIFF_W-1:0] d2 = {x2[DATA_W-1], x2} - {MU_2[DATA_W-1], MU_2}; // Feature 2 centered
    wire signed [DIFF_W-1:0] d3 = {x3[DATA_W-1], x3} - {MU_3[DATA_W-1], MU_3}; // Feature 3 centered

    // Scaler Stage 1 registers: (x_i - mu_i) * inv_std_i
    reg signed [SPROD_W-1:0] sp0, sp1, sp2, sp3; // Scaled products
    reg                      v_sc1;              // Scaler stage 1 valid flag

    // Add 0.5 ULP before shifting right by FRAC_W (matches Python round-half-up)
    wire signed [SPROD_W:0] r0 = {sp0[SPROD_W-1], sp0} + ROUND_HALF; // Rounded product 0
    wire signed [SPROD_W:0] r1 = {sp1[SPROD_W-1], sp1} + ROUND_HALF; // Rounded product 1
    wire signed [SPROD_W:0] r2 = {sp2[SPROD_W-1], sp2} + ROUND_HALF; // Rounded product 2
    wire signed [SPROD_W:0] r3 = {sp3[SPROD_W-1], sp3} + ROUND_HALF; // Rounded product 3

    // Arithmetic right shift by FRAC_W
    wire signed [SHIFT_W-1:0] sh0 = r0[SPROD_W:FRAC_W]; // Shifted z0 candidate
    wire signed [SHIFT_W-1:0] sh1 = r1[SPROD_W:FRAC_W]; // Shifted z1 candidate
    wire signed [SHIFT_W-1:0] sh2 = r2[SPROD_W:FRAC_W]; // Shifted z2 candidate
    wire signed [SHIFT_W-1:0] sh3 = r3[SPROD_W:FRAC_W]; // Shifted z3 candidate

    // Signed saturation helper clamping SHIFT_W down to DATA_W
    function signed [DATA_W-1:0] sat_data;
        input signed [SHIFT_W-1:0] val; // Shifted signed input
        begin
            if (val > SAT_MAX)          // Clamp above positive maximum
                sat_data = SAT_MAX[DATA_W-1:0];
            else if (val < SAT_MIN)     // Clamp below negative minimum
                sat_data = SAT_MIN[DATA_W-1:0];
            else                        // Value fits in DATA_W bits
                sat_data = val[DATA_W-1:0];
        end
    endfunction

    // Scaler Stage 2 registers: saturated standardized features z0..z3
    reg signed [DATA_W-1:0] z0, z1, z2, z3; // Standardized feature registers
    reg                     v_sc2;          // Scaler stage 2 valid flag

    // 2-stage hardware StandardScaler pipeline
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            sp0   <= 0; sp1 <= 0; sp2 <= 0; sp3 <= 0; // Clear scaler products
            v_sc1 <= 1'b0;                            // Clear stage 1 valid
            z0    <= 0; z1  <= 0; z2  <= 0; z3  <= 0; // Clear standardized outputs
            v_sc2 <= 1'b0;                            // Clear stage 2 valid
        end else begin
            v_sc1 <= accept_sample;                   // Advance stage 1 valid
            if (accept_sample) begin
                sp0 <= d0 * INV_STD_0;                // Multiply centered feature 0
                sp1 <= d1 * INV_STD_1;                // Multiply centered feature 1
                sp2 <= d2 * INV_STD_2;                // Multiply centered feature 2
                sp3 <= d3 * INV_STD_3;                // Multiply centered feature 3
            end

            v_sc2 <= v_sc1;                           // Advance stage 2 valid
            if (v_sc1) begin
                z0 <= sat_data(sh0);                  // Round & saturate feature 0
                z1 <= sat_data(sh1);                  // Round & saturate feature 1
                z2 <= sat_data(sh2);                  // Round & saturate feature 2
                z3 <= sat_data(sh3);                  // Round & saturate feature 3
            end
        end
    end

    wire unused_ready; // Downstream core ready_in (unused because both are II=1)

    // Parallel 12-MAC classifier consuming standardized features z0..z3
    iris_svm_parallel #(
        .DATA_W(DATA_W), .ACC_W(ACC_W),
        .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
        .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
        .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
    ) u_clf (
        .clk       (clk),          // System clock
        .rst_n     (rst_n),        // Active-low reset
        .valid_in  (v_sc2),        // Trigger classifier when scaler finishes
        .ready_in  (unused_ready), // Always ready
        .x0        (z0),           // Standardized feature 0
        .x1        (z1),           // Standardized feature 1
        .x2        (z2),           // Standardized feature 2
        .x3        (z3),           // Standardized feature 3
        .valid_out (valid_out),    // Forward classifier valid_out
        .pred_class(pred_class),   // Forward predicted class
        .score0    (score0),       // Forward score 0
        .score1    (score1),       // Forward score 1
        .score2    (score2)        // Forward score 2
    );
endmodule
