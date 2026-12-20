`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : hex7seg
// Description : Active-LOW common-anode 7-segment display decoder for DE2-115.
//               seg[6:0] maps to {g, f, e, d, c, b, a}; 0 = ON, 1 = OFF.
// ============================================================================
module hex7seg (
    input  wire [4:0] code, // 0..15 = hex 0..F, 16='-', 17='P', 18='L', others=blank
    output reg  [6:0] seg   // Active-low 7-segment outputs
);
    // Combinational lookup table for 7-segment patterns
    always @(*) begin
        case (code)
            5'd0:  seg = 7'b100_0000;   // Display '0'
            5'd1:  seg = 7'b111_1001;   // Display '1'
            5'd2:  seg = 7'b010_0100;   // Display '2'
            5'd3:  seg = 7'b011_0000;   // Display '3'
            5'd4:  seg = 7'b001_1001;   // Display '4'
            5'd5:  seg = 7'b001_0010;   // Display '5'
            5'd6:  seg = 7'b000_0010;   // Display '6'
            5'd7:  seg = 7'b111_1000;   // Display '7'
            5'd8:  seg = 7'b000_0000;   // Display '8'
            5'd9:  seg = 7'b001_0000;   // Display '9'
            5'd10: seg = 7'b000_1000;   // Display 'A'
            5'd11: seg = 7'b000_0011;   // Display 'b'
            5'd12: seg = 7'b100_0110;   // Display 'C'
            5'd13: seg = 7'b010_0001;   // Display 'd'
            5'd14: seg = 7'b000_0110;   // Display 'E'
            5'd15: seg = 7'b000_1110;   // Display 'F'
            5'd16: seg = 7'b011_1111;   // Display '-' (dash)
            5'd17: seg = 7'b000_1100;   // Display 'P' (BIST pass)
            5'd18: seg = 7'b100_0111;   // Display 'L' (latency display)
            default: seg = 7'b111_1111; // All segments OFF (blank)
        endcase
    end
endmodule
