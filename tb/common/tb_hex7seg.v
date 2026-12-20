// tb_hex7seg: every code against a table written as segment LETTERS, not bits.
// Requirement: FR-11. The expected bit pattern is built from the letters using the
// board wiring (manual Figure 3-11: bit 0 = a ... bit 6 = g, lit when 0), so a
// table typed in the wrong bit order (e.g. copied from L5.28) fails here.
`timescale 1ns/1ps
module tb_hex7seg;
    reg  [4:0] code;
    wire [6:0] seg;

    `include "tb_util.vh"

    hex7seg dut (.code(code), .seg(seg));

    // Letters of the lit segments -> active-low pattern {g..a}
    function [6:0] pattern;
        input [8*7:1] letters;               // up to 7 characters, e.g. "abcdefg"
        integer i;
        reg [7:0] ch;
        begin
            pattern = 7'b1111111;
            for (i = 0; i < 7; i = i + 1) begin
                ch = letters[i*8+1 +: 8];   // the string is declared [56:1]
                if (ch >= "a" && ch <= "g")
                    pattern[ch - "a"] = 1'b0;
            end
        end
    endfunction

    function [8*7:1] lit;
        input [4:0] c;
        begin
            case (c)
                0: lit = "abcdef";   1: lit = "bc";      2: lit = "abdeg";   3: lit = "abcdg";
                4: lit = "bcfg";     5: lit = "acdfg";   6: lit = "acdefg";  7: lit = "abc";
                8: lit = "abcdefg";  9: lit = "abcdfg";  10: lit = "abcefg"; 11: lit = "cdefg";
                12: lit = "adef";    13: lit = "bcdeg";  14: lit = "adefg";  15: lit = "aefg";
                16: lit = "g";       17: lit = "abefg";  18: lit = "def";
                default: lit = "";
            endcase
        end
    endfunction

    integer c;
    initial begin
        for (c = 0; c < 32; c = c + 1) begin
            code = c;
            #1 check(seg, pattern(lit(c)), "segments");
        end
        report("tb_hex7seg");
        $finish;
    end
endmodule
