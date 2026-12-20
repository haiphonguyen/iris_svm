// sync_2ff: two flip-flop synchronizer for signals that come from outside the
// clock domain (switches, keys, UART line).
// Requirement: NFR-06 (metastability handling for asynchronous inputs).
// The first FF may go metastable when the input changes near a clock edge;
// the second FF gives it a full clock period to settle before anyone uses it.
// Only use this for single-bit signals or bits that are independent of each other
// (each switch is independent, so a vector of switches is fine).
module sync_2ff #(
    parameter             WIDTH     = 1,
    parameter [WIDTH-1:0] RESET_VAL = {WIDTH{1'b0}}   // idle level of the input
) (
    input  wire             clk,
    input  wire             rst_n,
    input  wire [WIDTH-1:0] d_async,
    output reg  [WIDTH-1:0] q
);

    reg [WIDTH-1:0] meta;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            meta <= RESET_VAL;
            q    <= RESET_VAL;
        end else begin
            meta <= d_async;
            q    <= meta;
        end
    end

endmodule
