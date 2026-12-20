`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Testbench   : tb_iris_svm_core
// Description : Self-checking scoreboard testbench for iris_svm_parallel,
//               iris_svm_shared4, and iris_svm_unfolded across 8/12/16-bit.
// ============================================================================
module tb_iris_svm_core;
    parameter integer ARCH_MODE = 0;   // 0=parallel, 1=shared4, 2=unfolded(16-bit)
    parameter integer BIT_WIDTH = 16;  // Operand bit width: 8, 12, or 16
    parameter integer NUM_VECS  = 166; // 150 Iris samples + 16 directed vectors

    localparam integer DATA_W = (ARCH_MODE == 2) ? 16 : BIT_WIDTH; // Active feature width
    localparam integer ACC_W  = 2 * DATA_W + 4;                    // Active accumulator width

    reg                      clk;         // Testbench clock
    reg                      rst_n;       // Active-low reset
    reg                      valid_in;    // Input valid signal
    wire                     ready_in;    // DUT ready signal
    reg  signed [DATA_W-1:0] x0, x1, x2, x3; // Input features

    wire                     valid_out;   // DUT output valid
    wire [1:0]               pred_class;  // DUT predicted class
    wire signed [ACC_W-1:0]  score0, score1, score2; // DUT class scores

    // Generate 50 MHz clock (20 ns period)
    initial clk = 1'b0;
    always #10 clk = ~clk;

    // ------------------------------------------------------------------------
    // DUT instantiation selected by ARCH_MODE and BIT_WIDTH
    // ------------------------------------------------------------------------
    generate
        if (ARCH_MODE == 2) begin : gen_unfolded
            `include "../rtl/generated/coeffs_unfolded_q4_12.vh" // Load unfolded Q4.12 coeffs
            iris_svm_unfolded #(
                .DATA_W(U_DATA_W), .FRAC_W(U_FRAC_W), .ACC_W(U_ACC_W),
                .MU_0(MU_0), .INV_STD_0(INV_STD_0),
                .MU_1(MU_1), .INV_STD_1(INV_STD_1),
                .MU_2(MU_2), .INV_STD_2(INV_STD_2),
                .MU_3(MU_3), .INV_STD_3(INV_STD_3),
                .W0_0(UW0_0), .W0_1(UW0_1), .W0_2(UW0_2), .W0_3(UW0_3), .B0(UB0),
                .W1_0(UW1_0), .W1_1(UW1_1), .W1_2(UW1_2), .W1_3(UW1_3), .B1(UB1),
                .W2_0(UW2_0), .W2_1(UW2_1), .W2_2(UW2_2), .W2_3(UW2_3), .B2(UB2)
            ) u_dut (
                .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                .valid_out(valid_out), .pred_class(pred_class),
                .score0(score0), .score1(score1), .score2(score2)
            );
        end else if (BIT_WIDTH == 8) begin : gen_q4_4
            `include "../rtl/generated/coeffs_folded_q4_4.vh" // Load 8-bit Q4.4 coeffs
            if (ARCH_MODE == 0) begin : gen_p
                iris_svm_parallel #(
                    .DATA_W(COEFF_DATA_W), .ACC_W(COEFF_ACC_W),
                    .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                    .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                    .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
                ) u_dut (
                    .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                    .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                    .valid_out(valid_out), .pred_class(pred_class),
                    .score0(score0), .score1(score1), .score2(score2)
                );
            end else begin : gen_s
                iris_svm_shared4 #(
                    .DATA_W(COEFF_DATA_W), .ACC_W(COEFF_ACC_W),
                    .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                    .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                    .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
                ) u_dut (
                    .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                    .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                    .valid_out(valid_out), .pred_class(pred_class),
                    .score0(score0), .score1(score1), .score2(score2)
                );
            end
        end else if (BIT_WIDTH == 12) begin : gen_q4_8
            `include "../rtl/generated/coeffs_folded_q4_8.vh" // Load 12-bit Q4.8 coeffs
            if (ARCH_MODE == 0) begin : gen_p
                iris_svm_parallel #(
                    .DATA_W(COEFF_DATA_W), .ACC_W(COEFF_ACC_W),
                    .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                    .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                    .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
                ) u_dut (
                    .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                    .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                    .valid_out(valid_out), .pred_class(pred_class),
                    .score0(score0), .score1(score1), .score2(score2)
                );
            end else begin : gen_s
                iris_svm_shared4 #(
                    .DATA_W(COEFF_DATA_W), .ACC_W(COEFF_ACC_W),
                    .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                    .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                    .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
                ) u_dut (
                    .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                    .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                    .valid_out(valid_out), .pred_class(pred_class),
                    .score0(score0), .score1(score1), .score2(score2)
                );
            end
        end else begin : gen_q4_12
            `include "../rtl/generated/coeffs_folded_q4_12.vh" // Load 16-bit Q4.12 coeffs
            if (ARCH_MODE == 0) begin : gen_p
                iris_svm_parallel #(
                    .DATA_W(COEFF_DATA_W), .ACC_W(COEFF_ACC_W),
                    .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                    .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                    .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
                ) u_dut (
                    .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                    .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                    .valid_out(valid_out), .pred_class(pred_class),
                    .score0(score0), .score1(score1), .score2(score2)
                );
            end else begin : gen_s
                iris_svm_shared4 #(
                    .DATA_W(COEFF_DATA_W), .ACC_W(COEFF_ACC_W),
                    .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                    .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                    .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
                ) u_dut (
                    .clk(clk), .rst_n(rst_n), .valid_in(valid_in), .ready_in(ready_in),
                    .x0(x0), .x1(x1), .x2(x2), .x3(x3),
                    .valid_out(valid_out), .pred_class(pred_class),
                    .score0(score0), .score1(score1), .score2(score2)
                );
            end
        end
    endgenerate

    // ------------------------------------------------------------------------
    // Dedicated Tie-Break DUT instances (verify lowest-index wins: 0 < 1 < 2)
    // ------------------------------------------------------------------------
    reg tie_vin;                                          // Tie-test valid_in
    wire tie_r0, tie_v0, tie_r1, tie_v1;                  // Tie-test handshakes
    wire [1:0] tie_c0, tie_c1;                            // Tie-test predicted classes
    wire signed [35:0] tie_s00, tie_s01, tie_s02;         // Tie-test A scores
    wire signed [35:0] tie_s10, tie_s11, tie_s12;         // Tie-test B scores

    generate
        if (ARCH_MODE == 1) begin : gen_tie_shared
            // Tie A: s0 == s1 == s2 == 100 -> must choose class 0
            iris_svm_shared4 #(.DATA_W(16), .ACC_W(36), .B0(36'sd100), .B1(36'sd100), .B2(36'sd100)) u_tie0 (
                .clk(clk), .rst_n(rst_n), .valid_in(tie_vin), .ready_in(tie_r0),
                .x0(16'sd0), .x1(16'sd0), .x2(16'sd0), .x3(16'sd0),
                .valid_out(tie_v0), .pred_class(tie_c0), .score0(tie_s00), .score1(tie_s01), .score2(tie_s02)
            );
            // Tie B: s0 = -10, s1 == s2 == 50 -> must choose class 1
            iris_svm_shared4 #(.DATA_W(16), .ACC_W(36), .B0(-36'sd10), .B1(36'sd50), .B2(36'sd50)) u_tie1 (
                .clk(clk), .rst_n(rst_n), .valid_in(tie_vin), .ready_in(tie_r1),
                .x0(16'sd0), .x1(16'sd0), .x2(16'sd0), .x3(16'sd0),
                .valid_out(tie_v1), .pred_class(tie_c1), .score0(tie_s10), .score1(tie_s11), .score2(tie_s12)
            );
        end else begin : gen_tie_parallel
            // Tie A: s0 == s1 == s2 == 100 -> must choose class 0
            iris_svm_parallel #(.DATA_W(16), .ACC_W(36), .B0(36'sd100), .B1(36'sd100), .B2(36'sd100)) u_tie0 (
                .clk(clk), .rst_n(rst_n), .valid_in(tie_vin), .ready_in(tie_r0),
                .x0(16'sd0), .x1(16'sd0), .x2(16'sd0), .x3(16'sd0),
                .valid_out(tie_v0), .pred_class(tie_c0), .score0(tie_s00), .score1(tie_s01), .score2(tie_s02)
            );
            // Tie B: s0 = -10, s1 == s2 == 50 -> must choose class 1
            iris_svm_parallel #(.DATA_W(16), .ACC_W(36), .B0(-36'sd10), .B1(36'sd50), .B2(36'sd50)) u_tie1 (
                .clk(clk), .rst_n(rst_n), .valid_in(tie_vin), .ready_in(tie_r1),
                .x0(16'sd0), .x1(16'sd0), .x2(16'sd0), .x3(16'sd0),
                .valid_out(tie_v1), .pred_class(tie_c1), .score0(tie_s10), .score1(tie_s11), .score2(tie_s12)
            );
        end
    endgenerate

    // ------------------------------------------------------------------------
    // Expected vector memories loaded from Python-exported .mem file
    // ------------------------------------------------------------------------
    reg signed [DATA_W-1:0] vec_x0 [0:NUM_VECS-1]; // Input feature 0 vectors
    reg signed [DATA_W-1:0] vec_x1 [0:NUM_VECS-1]; // Input feature 1 vectors
    reg signed [DATA_W-1:0] vec_x2 [0:NUM_VECS-1]; // Input feature 2 vectors
    reg signed [DATA_W-1:0] vec_x3 [0:NUM_VECS-1]; // Input feature 3 vectors
    reg signed [ACC_W-1:0]  vec_s0 [0:NUM_VECS-1]; // Expected score 0
    reg signed [ACC_W-1:0]  vec_s1 [0:NUM_VECS-1]; // Expected score 1
    reg signed [ACC_W-1:0]  vec_s2 [0:NUM_VECS-1]; // Expected score 2
    reg [1:0]               vec_cl [0:NUM_VECS-1]; // Expected class label

    // Scoreboard FIFO tracking in-flight transactions
    integer sb_head, sb_tail;            // FIFO head and tail pointers
    integer sb_vec_idx   [0:511];        // Vector index for each accepted sample
    integer sb_accept_cy [0:511];        // Acceptance cycle for latency check

    integer cyc_cnt;                     // Free-running cycle counter
    integer score_mismatches;            // Count of score mismatches
    integer label_mismatches;            // Count of label mismatches
    integer protocol_errors;             // Count of handshake/reset errors
    integer checked_count;               // Total verified transactions
    integer measured_latency;            // Measured latency (cycles)
    integer measured_ii;                 // Measured initiation interval (cycles)
    integer first_accept_cy;             // Cycle of first accepted sample
    integer second_accept_cy;            // Cycle of second accepted sample
    integer sb_active;                   // Enable scoreboard checking

    // Increment cycle counter on rising edge
    always @(posedge clk) begin
        if (!rst_n)
            cyc_cnt <= 0;                // Clear cycle counter in reset
        else
            cyc_cnt <= cyc_cnt + 1;      // Increment cycle counter
    end

    // Self-checking scoreboard monitor on DUT valid_out
    integer exp_idx;                     // Expected vector index from FIFO
    integer lat_now;                     // Latency of current transaction
    always @(posedge clk) begin
        if (rst_n && sb_active) begin
            if (valid_out) begin
                if (sb_head == sb_tail) begin // Unexpected output with empty FIFO
                    $display("ERROR [cyc=%0d]: Unexpected valid_out with empty scoreboard!", cyc_cnt);
                    protocol_errors = protocol_errors + 1;
                end else begin
                    exp_idx = sb_vec_idx[sb_head];             // Pop expected vector index
                    lat_now = cyc_cnt - sb_accept_cy[sb_head]; // Compute cycle latency
                    if (measured_latency < 0)
                        measured_latency = lat_now;            // Record first latency
                    if (score0 !== vec_s0[exp_idx] ||
                        score1 !== vec_s1[exp_idx] ||
                        score2 !== vec_s2[exp_idx]) begin      // Verify exact 3-class scores
                        $display("SCORE MISMATCH vec=%0d: got (%0d,%0d,%0d) exp (%0d,%0d,%0d)",
                                 exp_idx, score0, score1, score2,
                                 vec_s0[exp_idx], vec_s1[exp_idx], vec_s2[exp_idx]);
                        score_mismatches = score_mismatches + 1;
                    end
                    if (pred_class !== vec_cl[exp_idx]) begin  // Verify predicted label
                        $display("LABEL MISMATCH vec=%0d: got %0d exp %0d",
                                 exp_idx, pred_class, vec_cl[exp_idx]);
                        label_mismatches = label_mismatches + 1;
                    end
                    sb_head = (sb_head + 1) % 512;             // Advance FIFO head
                    checked_count = checked_count + 1;         // Increment checked counter
                end
            end
        end
    end

    integer fd, rc, idx, gap;            // File handle, scan status, loop vars
    reg [1023:0] vec_path;               // Path to .mem vector file
    reg [1023:0] vcd_path;               // Optional VCD waveform output path
    reg [3:0]    tmp_cl;                 // Temporary 4-bit hex class holder
    integer      tie_checked;            // Count of verified tie-break DUTs

    // Main test sequence
    initial begin
        if ($value$plusargs("VCD=%s", vcd_path)) begin // Enable VCD dump if requested
            $dumpfile(vcd_path);
            $dumpvars(0, tb_iris_svm_core);
        end

        if (!$value$plusargs("VEC=%s", vec_path)) begin // Select default .mem vector file
            if (ARCH_MODE == 2)
                vec_path = "vectors/vectors_unfolded_q4_12.mem";
            else if (BIT_WIDTH == 8)
                vec_path = "vectors/vectors_folded_q4_4.mem";
            else if (BIT_WIDTH == 12)
                vec_path = "vectors/vectors_folded_q4_8.mem";
            else
                vec_path = "vectors/vectors_folded_q4_12.mem";
        end

        fd = $fopen(vec_path, "r");      // Open expected vector file
        if (fd == 0) begin
            $display("FATAL: Cannot open vector file %0s", vec_path);
            $finish;
        end
        for (idx = 0; idx < NUM_VECS; idx = idx + 1) begin // Parse all 166 hex vectors
            rc = $fscanf(fd, "%h %h %h %h %h %h %h %h\n",
                         vec_x0[idx], vec_x1[idx], vec_x2[idx], vec_x3[idx],
                         vec_s0[idx], vec_s1[idx], vec_s2[idx], tmp_cl);
            if (rc != 8) begin
                $display("FATAL: Bad vector line %0d (rc=%0d)", idx, rc);
                $finish;
            end
            vec_cl[idx] = tmp_cl[1:0];   // Store 2-bit expected class
        end
        $fclose(fd);                     // Close vector file

        // Initialize counters and control signals
        score_mismatches = 0;
        label_mismatches = 0;
        protocol_errors  = 0;
        checked_count    = 0;
        measured_latency = -1;
        measured_ii      = -1;
        first_accept_cy  = -1;
        second_accept_cy = -1;
        sb_head          = 0;
        sb_tail          = 0;
        sb_active        = 0;
        tie_vin          = 1'b0;

        // TEST 1: Verify reset isolation ignores valid_in while rst_n=0
        rst_n    = 1'b0;
        valid_in = 1'b1;
        x0 = vec_x0[0]; x1 = vec_x1[0]; x2 = vec_x2[0]; x3 = vec_x3[0];
        repeat (4) @(posedge clk);
        if (valid_out !== 1'b0 || ready_in !== 1'b0) begin
            $display("ERROR: Reset failed (valid_out=%b ready_in=%b)", valid_out, ready_in);
            protocol_errors = protocol_errors + 1;
        end
        @(negedge clk);
        valid_in = 1'b0;
        rst_n    = 1'b1;
        repeat (8) begin                 // Ensure no spurious output after reset release
            @(posedge clk);
            if (valid_out !== 1'b0) begin
                $display("ERROR: Spurious valid_out leaked after reset!");
                protocol_errors = protocol_errors + 1;
            end
        end

        // TEST 2: Back-to-back full 166-vector regression (150 Iris + 16 directed)
        sb_active = 1;
        idx = 0;
        while (idx < NUM_VECS) begin
            @(negedge clk);
            valid_in = 1'b1;             // Keep valid_in asserted continuously
            x0 = vec_x0[idx]; x1 = vec_x1[idx]; x2 = vec_x2[idx]; x3 = vec_x3[idx];
            @(posedge clk);
            if (valid_in && ready_in) begin // Sample accepted on handshake
                sb_vec_idx[sb_tail]   = idx;
                sb_accept_cy[sb_tail] = cyc_cnt;
                sb_tail = (sb_tail + 1) % 512;
                if (first_accept_cy < 0)
                    first_accept_cy = cyc_cnt; // Record 1st sample cycle
                else if (second_accept_cy < 0) begin
                    second_accept_cy = cyc_cnt; // Record 2nd sample cycle
                    measured_ii = second_accept_cy - first_accept_cy; // Compute II
                end
                idx = idx + 1;           // Advance to next vector
            end
        end
        @(negedge clk);
        valid_in = 1'b0;

        repeat (20) @(posedge clk);      // Wait for pipeline/FSM to drain
        if (sb_head != sb_tail) begin
            $display("ERROR: Scoreboard not drained after Test 2 (head=%0d tail=%0d)", sb_head, sb_tail);
            protocol_errors = protocol_errors + 1;
        end

        // TEST 3: Mid-flight reset recovery
        sb_active = 0;
        @(negedge clk);
        valid_in = 1'b1;
        x0 = vec_x0[50]; x1 = vec_x1[50]; x2 = vec_x2[50]; x3 = vec_x3[50];
        @(posedge clk);                  // Accept sample
        @(negedge clk);
        valid_in = 1'b0;
        @(posedge clk);                  // Wait 1 cycle in flight
        @(negedge clk);
        rst_n = 1'b0;                    // Assert reset mid-flight
        repeat (2) @(posedge clk);
        @(negedge clk);
        rst_n = 1'b1;                    // Release reset
        repeat (10) begin                // Ensure aborted sample never emits valid_out
            @(posedge clk);
            if (valid_out !== 1'b0) begin
                $display("ERROR: Stale valid_out leaked after mid-flight reset!");
                protocol_errors = protocol_errors + 1;
            end
        end

        // TEST 4: Sparse / irregular handshake post-reset (15 samples)
        sb_head   = 0;
        sb_tail   = 0;
        sb_active = 1;
        for (idx = 0; idx < 15; idx = idx + 1) begin
            gap = (idx % 4) + 1;         // Variable idle gap between samples
            repeat (gap) @(posedge clk);
            while (!ready_in) @(posedge clk); // Wait until DUT is ready
            @(negedge clk);
            valid_in = 1'b1;
            x0 = vec_x0[idx * 10]; x1 = vec_x1[idx * 10]; x2 = vec_x2[idx * 10]; x3 = vec_x3[idx * 10];
            @(posedge clk);
            if (valid_in && ready_in) begin
                sb_vec_idx[sb_tail]   = idx * 10;
                sb_accept_cy[sb_tail] = cyc_cnt;
                sb_tail = (sb_tail + 1) % 512;
            end
            @(negedge clk);
            valid_in = 1'b0;
        end
        repeat (20) @(posedge clk);
        if (sb_head != sb_tail) begin
            $display("ERROR: Scoreboard not drained after Test 4");
            protocol_errors = protocol_errors + 1;
        end

        // TEST 5: Dedicated lowest-index tie-break check
        sb_active = 0;
        tie_checked = 0;
        while (!(tie_r0 && tie_r1)) @(posedge clk); // Wait until both tie DUTs ready
        @(negedge clk);
        tie_vin = 1'b1;                  // Trigger both tie DUTs
        @(posedge clk);
        @(negedge clk);
        tie_vin = 1'b0;
        repeat (15) begin
            @(posedge clk);
            if (tie_v0) begin            // Check s0==s1==s2 -> class 0
                if (tie_c0 !== 2'd0) begin
                    $display("ERROR: Tie-break (s0==s1==s2) got %0d expected 0", tie_c0);
                    label_mismatches = label_mismatches + 1;
                end
                tie_checked = tie_checked + 1;
            end
            if (tie_v1) begin            // Check s1==s2>s0 -> class 1
                if (tie_c1 !== 2'd1) begin
                    $display("ERROR: Tie-break (s1==s2>s0) got %0d expected 1", tie_c1);
                    label_mismatches = label_mismatches + 1;
                end
                tie_checked = tie_checked + 1;
            end
        end
        if (tie_checked != 2) begin
            $display("ERROR: Tie-break DUTs did not produce 2 outputs (got %0d)", tie_checked);
            protocol_errors = protocol_errors + 1;
        end

        // Print final self-checking verdict
        $display("================================================================");
        $display("ARCH_MODE=%0d BIT_WIDTH=%0d | CHECKED=%0d | SCORE_ERR=%0d LABEL_ERR=%0d PROTO_ERR=%0d",
                 ARCH_MODE, BIT_WIDTH, checked_count, score_mismatches, label_mismatches, protocol_errors);
        $display("MEASURED_LATENCY=%0d cycles | MEASURED_II=%0d cycles",
                 measured_latency, measured_ii);
        if (score_mismatches == 0 && label_mismatches == 0 && protocol_errors == 0 && checked_count == NUM_VECS + 15)
            $display("TB_VERDICT: PASS");
        else
            $display("TB_VERDICT: FAIL");
        $display("================================================================");
        $finish;
    end
endmodule
