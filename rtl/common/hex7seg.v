// hex7seg: 7-segment decoder for the DE2i-150 displays.
// Requirement: FR-11 (show the result without a PC).
// Board facts (manual p.33-34, Figure 3-11):
//   - common anode: a segment lights when its pin is 0;
//   - HEX*[0] is segment a (top), [1] b, [2] c, [3] d, [4] e, [5] f, [6] g (middle).
// So seg = {g, f, e, d, c, b, a}. Lecture 5 slide 28 lists the segments in the
// opposite order (a is the MSB there), so its table cannot be copied as is.
module hex7seg (
    input  wire [4:0] code,   // 0..15: hex digit, 16: '-', 17: 'P', 18: 'L', others: blank
    output reg  [6:0] seg
);

    localparam [4:0] CODE_DASH  = 5'd16,
                     CODE_P     = 5'd17,
                     CODE_L     = 5'd18,   // latency display in self-test mode
                     CODE_BLANK = 5'd31;

    always @(*) begin
        case (code)          //   gfedcba
            5'd0:      seg = 7'b1000000;
            5'd1:      seg = 7'b1111001;
            5'd2:      seg = 7'b0100100;
            5'd3:      seg = 7'b0110000;
            5'd4:      seg = 7'b0011001;
            5'd5:      seg = 7'b0010010;
            5'd6:      seg = 7'b0000010;
            5'd7:      seg = 7'b1111000;
            5'd8:      seg = 7'b0000000;
            5'd9:      seg = 7'b0010000;
            5'd10:     seg = 7'b0001000;   // A
            5'd11:     seg = 7'b0000011;   // b
            5'd12:     seg = 7'b1000110;   // C
            5'd13:     seg = 7'b0100001;   // d
            5'd14:     seg = 7'b0000110;   // E
            5'd15:     seg = 7'b0001110;   // F
            CODE_DASH: seg = 7'b0111111;   // -
            CODE_P:    seg = 7'b0001100;   // P
            CODE_L:    seg = 7'b1000111;   // L
            default:   seg = 7'b1111111;   // blank
        endcase
    end

endmodule
