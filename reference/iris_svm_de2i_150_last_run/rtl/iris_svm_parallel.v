`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : iris_svm_parallel
// Description : Parallel 3-class LinearSVC (One-vs-Rest) inference core.
//               Computes 12 products in parallel, sums each class + bias, and
//               selects the highest score (ties pick lowest class index).
//               Latency = 3 clock cycles, Initiation Interval (II) = 1 cycle.
// ============================================================================
module iris_svm_parallel #(
    parameter integer DATA_W = 16, // Bit width of signed input features and weights
    parameter integer ACC_W  = 36, // Bit width of signed accumulator and output scores

    parameter signed [DATA_W-1:0] W0_0 = 0, // Class 0 weight for feature 0
    parameter signed [DATA_W-1:0] W0_1 = 0, // Class 0 weight for feature 1
    parameter signed [DATA_W-1:0] W0_2 = 0, // Class 0 weight for feature 2
    parameter signed [DATA_W-1:0] W0_3 = 0, // Class 0 weight for feature 3
    parameter signed [ACC_W-1:0]  B0   = 0, // Class 0 bias (scaled to 2*FRAC_W)

    parameter signed [DATA_W-1:0] W1_0 = 0, // Class 1 weight for feature 0
    parameter signed [DATA_W-1:0] W1_1 = 0, // Class 1 weight for feature 1
    parameter signed [DATA_W-1:0] W1_2 = 0, // Class 1 weight for feature 2
    parameter signed [DATA_W-1:0] W1_3 = 0, // Class 1 weight for feature 3
    parameter signed [ACC_W-1:0]  B1   = 0, // Class 1 bias (scaled to 2*FRAC_W)

    parameter signed [DATA_W-1:0] W2_0 = 0, // Class 2 weight for feature 0
    parameter signed [DATA_W-1:0] W2_1 = 0, // Class 2 weight for feature 1
    parameter signed [DATA_W-1:0] W2_2 = 0, // Class 2 weight for feature 2
    parameter signed [DATA_W-1:0] W2_3 = 0, // Class 2 weight for feature 3
    parameter signed [ACC_W-1:0]  B2   = 0  // Class 2 bias (scaled to 2*FRAC_W)
) (
    input  wire                     clk,        // System clock
    input  wire                     rst_n,      // Active-low asynchronous reset
    input  wire                     valid_in,   // Input sample valid strobe
    output wire                     ready_in,   // Core ready to accept a sample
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

    assign ready_in = rst_n;                    // Always ready when not in reset (II = 1)
    wire accept_sample = valid_in && ready_in;  // Handshake condition to accept input

    // Stage 1 registers: 12 parallel signed products
    reg signed [PROD_W-1:0] p00, p01, p02, p03; // Class 0 products
    reg signed [PROD_W-1:0] p10, p11, p12, p13; // Class 1 products
    reg signed [PROD_W-1:0] p20, p21, p22, p23; // Class 2 products
    reg                     v_s1;               // Stage 1 valid flag

    // Stage 2 registers: 3 parallel class scores
    reg signed [ACC_W-1:0]  s0_r, s1_r, s2_r;   // Registered class sums + biases
    reg                     v_s2;               // Stage 2 valid flag

    // Sign-extend class 0 products to ACC_W
    wire signed [ACC_W-1:0] e00 = {{EXT_W{p00[PROD_W-1]}}, p00}; // Sign-extended p00
    wire signed [ACC_W-1:0] e01 = {{EXT_W{p01[PROD_W-1]}}, p01}; // Sign-extended p01
    wire signed [ACC_W-1:0] e02 = {{EXT_W{p02[PROD_W-1]}}, p02}; // Sign-extended p02
    wire signed [ACC_W-1:0] e03 = {{EXT_W{p03[PROD_W-1]}}, p03}; // Sign-extended p03

    // Sign-extend class 1 products to ACC_W
    wire signed [ACC_W-1:0] e10 = {{EXT_W{p10[PROD_W-1]}}, p10}; // Sign-extended p10
    wire signed [ACC_W-1:0] e11 = {{EXT_W{p11[PROD_W-1]}}, p11}; // Sign-extended p11
    wire signed [ACC_W-1:0] e12 = {{EXT_W{p12[PROD_W-1]}}, p12}; // Sign-extended p12
    wire signed [ACC_W-1:0] e13 = {{EXT_W{p13[PROD_W-1]}}, p13}; // Sign-extended p13

    // Sign-extend class 2 products to ACC_W
    wire signed [ACC_W-1:0] e20 = {{EXT_W{p20[PROD_W-1]}}, p20}; // Sign-extended p20
    wire signed [ACC_W-1:0] e21 = {{EXT_W{p21[PROD_W-1]}}, p21}; // Sign-extended p21
    wire signed [ACC_W-1:0] e22 = {{EXT_W{p22[PROD_W-1]}}, p22}; // Sign-extended p22
    wire signed [ACC_W-1:0] e23 = {{EXT_W{p23[PROD_W-1]}}, p23}; // Sign-extended p23

    // 3-stage synchronous pipeline with async active-low reset
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p00 <= 0; p01 <= 0; p02 <= 0; p03 <= 0; // Clear class 0 products
            p10 <= 0; p11 <= 0; p12 <= 0; p13 <= 0; // Clear class 1 products
            p20 <= 0; p21 <= 0; p22 <= 0; p23 <= 0; // Clear class 2 products
            v_s1 <= 1'b0;                           // Clear stage 1 valid

            s0_r <= 0; s1_r <= 0; s2_r <= 0;        // Clear stage 2 scores
            v_s2 <= 1'b0;                           // Clear stage 2 valid

            score0     <= 0;                        // Clear output score 0
            score1     <= 0;                        // Clear output score 1
            score2     <= 0;                        // Clear output score 2
            pred_class <= 2'd0;                     // Reset predicted class to 0
            valid_out  <= 1'b0;                     // Clear output valid strobe
        end else begin
            // Stage 1: Compute all 12 feature-weight products
            v_s1 <= accept_sample;                  // Advance valid flag to stage 1
            if (accept_sample) begin
                p00 <= x0 * W0_0; p01 <= x1 * W0_1; p02 <= x2 * W0_2; p03 <= x3 * W0_3; // Class 0 MAC products
                p10 <= x0 * W1_0; p11 <= x1 * W1_1; p12 <= x2 * W1_2; p13 <= x3 * W1_3; // Class 1 MAC products
                p20 <= x0 * W2_0; p21 <= x1 * W2_1; p22 <= x2 * W2_2; p23 <= x3 * W2_3; // Class 2 MAC products
            end

            // Stage 2: Sum products and add bias for each class
            v_s2 <= v_s1;                           // Advance valid flag to stage 2
            if (v_s1) begin
                s0_r <= (e00 + e01) + (e02 + e03) + B0; // Balanced adder tree for class 0
                s1_r <= (e10 + e11) + (e12 + e13) + B1; // Balanced adder tree for class 1
                s2_r <= (e20 + e21) + (e22 + e23) + B2; // Balanced adder tree for class 2
            end

            // Stage 3: Select argmax class (lowest index wins ties)
            valid_out <= v_s2;                      // Drive output valid strobe
            if (v_s2) begin
                score0 <= s0_r;                     // Latch final class 0 score
                score1 <= s1_r;                     // Latch final class 1 score
                score2 <= s2_r;                     // Latch final class 2 score
                if ((s0_r >= s1_r) && (s0_r >= s2_r)) // Class 0 wins (>= breaks ties to 0)
                    pred_class <= 2'd0;
                else if (s1_r >= s2_r)              // Class 1 wins (>= breaks 1-vs-2 tie to 1)
                    pred_class <= 2'd1;
                else                                // Otherwise class 2 wins
                    pred_class <= 2'd2;
            end
        end
    end
endmodule
