// core_opt_wrap: used ONLY to measure the optimized core in Quartus (not on the board).
// Same idea as core_synth_wrap: one register on every core input and output, all ports
// virtual pins. s0_q/s1_q carry d0/d1 (the optimized core has two scores, not three).
module core_opt_wrap #(
    parameter ARCH   = 0,                // 0: iris_svm_diff, 1: iris_svm_diff_shared
    parameter DATA_W = 8,
    parameter DIFF_W = 9,
    parameter ACC_W  = 17
) (
    input  wire                     clk,
    input  wire                     rst_n,
    input  wire                     valid_in,
    input  wire signed [DATA_W-1:0] x0, x1, x2, x3,
    output reg                      ready_q,
    output reg                      valid_q,
    output reg         [1:0]        class_q,
    output reg  signed [ACC_W-1:0]  s0_q, s1_q
);
    reg                     v_r;
    reg signed [DATA_W-1:0] x0_r, x1_r, x2_r, x3_r;
    wire                    ready, valid;
    wire [1:0]              cls;
    wire signed [ACC_W-1:0] d0, d1;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            v_r <= 1'b0; x0_r <= 0; x1_r <= 0; x2_r <= 0; x3_r <= 0;
            ready_q <= 1'b0; valid_q <= 1'b0; class_q <= 2'd0; s0_q <= 0; s1_q <= 0;
        end else begin
            v_r <= valid_in; x0_r <= x0; x1_r <= x1; x2_r <= x2; x3_r <= x3;
            ready_q <= ready; valid_q <= valid; class_q <= cls; s0_q <= d0; s1_q <= d1;
        end
    end

    generate
        if (ARCH == 0) begin : g_par
            iris_svm_diff #(.DATA_W(DATA_W), .DIFF_W(DIFF_W), .ACC_W(ACC_W)) u_core (
                .clk(clk), .rst_n(rst_n), .valid_in(v_r), .ready_in(ready),
                .x0(x0_r), .x1(x1_r), .x2(x2_r), .x3(x3_r),
                .valid_out(valid), .pred_class(cls), .d0(d0), .d1(d1));
        end else begin : g_sh
            iris_svm_diff_shared #(.DATA_W(DATA_W), .DIFF_W(DIFF_W), .ACC_W(ACC_W)) u_core (
                .clk(clk), .rst_n(rst_n), .valid_in(v_r), .ready_in(ready),
                .x0(x0_r), .x1(x1_r), .x2(x2_r), .x3(x3_r),
                .valid_out(valid), .pred_class(cls), .d0(d0), .d1(d1));
        end
    endgenerate
endmodule
