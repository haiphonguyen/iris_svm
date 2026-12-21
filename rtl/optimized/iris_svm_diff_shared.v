// iris_svm_diff_shared: resource-shared version of the optimized core.
// Same model and same results as iris_svm_diff (LDA, 8-bit Q4.4, two difference scores),
// but 4 multipliers are reused for d0 and d1 instead of 8 constant multipliers.
// Latency 5 cycles, one sample every 2 cycles (II = 2).
//
// Pipeline of one sample accepted in cycle 0:
//   cycle   : 0      1        2        3        4        5
//   FSM     : IDLE   MUL0     MUL1
//   mul out :        -> p(d0) -> p(d1)
//   add out :                 -> d0    -> d1
//   d0_r    :                          -> d0
//   decide3 :                                   -> valid_out (cycle 5)
// The next sample may be accepted in cycle 2 (MUL1). Its d0 reaches d0_r at the end of
// cycle 5, after decide3 has read the old value at the end of cycle 4.
// FSM style follows L5.18 (state register and next-state logic in separate always blocks).
module iris_svm_diff_shared #(
    parameter DATA_W = 8,
    parameter DIFF_W = 9,
    parameter ACC_W  = 17
) (
    input  wire                     clk,
    input  wire                     rst_n,
    input  wire                     valid_in,
    output wire                     ready_in,
    input  wire signed [DATA_W-1:0] x0,
    input  wire signed [DATA_W-1:0] x1,
    input  wire signed [DATA_W-1:0] x2,
    input  wire signed [DATA_W-1:0] x3,
    output wire                     valid_out,
    output wire        [1:0]        pred_class,
    output wire signed [ACC_W-1:0]  d0,
    output wire signed [ACC_W-1:0]  d1
);

    localparam PW = DATA_W + DIFF_W;     // signed x signed product width
    `include "coef_diff.vh"

    generate
        if ((COEF_DATA_W != DATA_W) || (COEF_DIFF_W != DIFF_W) || (COEF_ACC_W != ACC_W)) begin : g_check
            ERROR_coef_diff_width_mismatch u_stop ();
        end
    endgenerate

    // ---------------- control ----------------
    localparam [1:0] IDLE = 2'd0,
                     MUL0 = 2'd1,
                     MUL1 = 2'd2;

    reg [1:0] state, nxt_state;
    reg       ready, load_x, mul_en, k;  // k: which difference is multiplied (0: d0, 1: d1)

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            state <= IDLE;
        else
            state <= nxt_state;
    end

    always @(*) begin
        nxt_state = state;
        ready     = 1'b0;
        load_x    = 1'b0;
        mul_en    = 1'b0;
        k         = 1'b0;
        case (state)
            IDLE: begin
                ready = 1'b1;
                if (valid_in) begin
                    load_x    = 1'b1;
                    nxt_state = MUL0;
                end
            end
            MUL0: begin
                mul_en    = 1'b1;
                nxt_state = MUL1;
            end
            MUL1: begin
                mul_en    = 1'b1;
                k         = 1'b1;
                ready     = 1'b1;
                nxt_state = IDLE;
                if (valid_in) begin
                    load_x    = 1'b1;
                    nxt_state = MUL0;
                end
            end
            default: nxt_state = IDLE;
        endcase
    end

    assign ready_in = rst_n & ready;

    // ---------------- input sample, held for both passes ----------------
    reg signed [DATA_W-1:0] x0_r, x1_r, x2_r, x3_r;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            x0_r <= {DATA_W{1'b0}}; x1_r <= {DATA_W{1'b0}};
            x2_r <= {DATA_W{1'b0}}; x3_r <= {DATA_W{1'b0}};
        end else if (load_x) begin
            x0_r <= x0; x1_r <= x1; x2_r <= x2; x3_r <= x3;
        end
    end

    // ---------------- stage 1: 4 shared multipliers ----------------
    wire signed [DIFF_W-1:0] c0 = k ? D1_0 : D0_0;
    wire signed [DIFF_W-1:0] c1 = k ? D1_1 : D0_1;
    wire signed [DIFF_W-1:0] c2 = k ? D1_2 : D0_2;
    wire signed [DIFF_W-1:0] c3 = k ? D1_3 : D0_3;

    reg signed [PW-1:0] p0, p1, p2, p3;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p0 <= {PW{1'b0}}; p1 <= {PW{1'b0}}; p2 <= {PW{1'b0}}; p3 <= {PW{1'b0}};
        end else if (mul_en) begin
            p0 <= x0_r * c0;
            p1 <= x1_r * c1;
            p2 <= x2_r * c2;
            p3 <= x3_r * c3;
        end
    end

    // Tags that travel with the data: valid bit and difference index of each stage.
    reg m_valid, m_k, a_valid, a_k;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            m_valid <= 1'b0; m_k <= 1'b0;
            a_valid <= 1'b0; a_k <= 1'b0;
        end else begin
            m_valid <= mul_en;  m_k <= k;
            a_valid <= m_valid; a_k <= m_k;
        end
    end

    // ---------------- stage 2: shared adder tree ----------------
    wire signed [ACC_W-1:0] bias = m_k ? DB1 : DB0;
    wire signed [ACC_W-1:0] e0 = {{(ACC_W-PW){p0[PW-1]}}, p0};
    wire signed [ACC_W-1:0] e1 = {{(ACC_W-PW){p1[PW-1]}}, p1};
    wire signed [ACC_W-1:0] e2 = {{(ACC_W-PW){p2[PW-1]}}, p2};
    wire signed [ACC_W-1:0] e3 = {{(ACC_W-PW){p3[PW-1]}}, p3};

    reg signed [ACC_W-1:0] sum, d0_r;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            sum <= {ACC_W{1'b0}};
        else if (m_valid)
            sum <= (e0 + e1) + (e2 + e3) + bias;
    end

    // d0 waits here one cycle; d1 goes straight from the adder to decide3.
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            d0_r <= {ACC_W{1'b0}};
        else if (a_valid && !a_k)
            d0_r <= sum;
    end

    decide3 #(.ACC_W(ACC_W)) u_dec (
        .clk(clk), .rst_n(rst_n), .valid_in(a_valid & a_k), .d0(d0_r), .d1(sum),
        .valid_out(valid_out), .pred_class(pred_class), .d0_out(d0), .d1_out(d1)
    );

endmodule
