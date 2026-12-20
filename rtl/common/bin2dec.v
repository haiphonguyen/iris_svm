// bin2dec: 8-bit unsigned number -> three decimal digits for the 7-segment display.
// Requirement: FR-15 (show the self-test score, e.g. 142, in decimal).
// Comparisons and subtractions instead of a divider: a '/' or '%' by 10 would
// build a large divider circuit for a value that is only 0..255.
module bin2dec (
    input  wire [7:0] bin,
    output reg  [1:0] hundreds,   // 0..2
    output reg  [3:0] tens,       // 0..9
    output reg  [3:0] ones        // 0..9
);

    reg [7:0] rem;                // bin without the hundreds (0..99)
    reg [7:0] low;                // rem without the tens (0..9)
    integer   k;

    always @(*) begin
        if (bin >= 8'd200) begin
            hundreds = 2'd2;
            rem      = bin - 8'd200;
        end else if (bin >= 8'd100) begin
            hundreds = 2'd1;
            rem      = bin - 8'd100;
        end else begin
            hundreds = 2'd0;
            rem      = bin;
        end
        // tens = largest k (0..9) with 10*k <= rem; the loop unrolls into 9 comparators
        tens = 4'd0;
        for (k = 1; k <= 9; k = k + 1)
            if (rem >= 10 * k)
                tens = k[3:0];
        low  = rem - ({1'b0, tens, 3'b000} + {3'b000, tens, 1'b0});   // 10*tens = 8*tens + 2*tens
        ones = low[3:0];
    end

endmodule
