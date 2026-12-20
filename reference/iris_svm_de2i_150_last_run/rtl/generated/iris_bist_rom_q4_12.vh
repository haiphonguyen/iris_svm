// Auto-generated 150-sample UCI Iris + 30-test-index On-Chip BIST ROM
// Format: Q4_12 (DATA_W=16, FRAC_W=12)
// Combinational lookup mapping held-out test position (0..29) to Iris index (0..149)
always @(*) begin
    case (bist_pos[4:0])
        5'd 0: bist_test_mapped = 8'd38; // Test sample 0 -> Iris#38
        5'd 1: bist_test_mapped = 8'd127; // Test sample 1 -> Iris#127
        5'd 2: bist_test_mapped = 8'd57; // Test sample 2 -> Iris#57
        5'd 3: bist_test_mapped = 8'd93; // Test sample 3 -> Iris#93
        5'd 4: bist_test_mapped = 8'd42; // Test sample 4 -> Iris#42
        5'd 5: bist_test_mapped = 8'd56; // Test sample 5 -> Iris#56
        5'd 6: bist_test_mapped = 8'd22; // Test sample 6 -> Iris#22
        5'd 7: bist_test_mapped = 8'd20; // Test sample 7 -> Iris#20
        5'd 8: bist_test_mapped = 8'd147; // Test sample 8 -> Iris#147
        5'd 9: bist_test_mapped = 8'd84; // Test sample 9 -> Iris#84
        5'd10: bist_test_mapped = 8'd107; // Test sample 10 -> Iris#107
        5'd11: bist_test_mapped = 8'd141; // Test sample 11 -> Iris#141
        5'd12: bist_test_mapped = 8'd104; // Test sample 12 -> Iris#104
        5'd13: bist_test_mapped = 8'd51; // Test sample 13 -> Iris#51
        5'd14: bist_test_mapped = 8'd7; // Test sample 14 -> Iris#7
        5'd15: bist_test_mapped = 8'd49; // Test sample 15 -> Iris#49
        5'd16: bist_test_mapped = 8'd14; // Test sample 16 -> Iris#14
        5'd17: bist_test_mapped = 8'd69; // Test sample 17 -> Iris#69
        5'd18: bist_test_mapped = 8'd63; // Test sample 18 -> Iris#63
        5'd19: bist_test_mapped = 8'd138; // Test sample 19 -> Iris#138
        5'd20: bist_test_mapped = 8'd10; // Test sample 20 -> Iris#10
        5'd21: bist_test_mapped = 8'd140; // Test sample 21 -> Iris#140
        5'd22: bist_test_mapped = 8'd58; // Test sample 22 -> Iris#58
        5'd23: bist_test_mapped = 8'd134; // Test sample 23 -> Iris#134
        5'd24: bist_test_mapped = 8'd132; // Test sample 24 -> Iris#132
        5'd25: bist_test_mapped = 8'd77; // Test sample 25 -> Iris#77
        5'd26: bist_test_mapped = 8'd75; // Test sample 26 -> Iris#75
        5'd27: bist_test_mapped = 8'd18; // Test sample 27 -> Iris#18
        5'd28: bist_test_mapped = 8'd116; // Test sample 28 -> Iris#116
        5'd29: bist_test_mapped = 8'd28; // Test sample 29 -> Iris#28
        default: bist_test_mapped = 8'd0; // Safe fallback index
    endcase
end

// Synchronous 150-entry ROM (inferred cleanly into Cyclone IV M9K memory blocks)
always @(posedge CLOCK_50) begin
    case (bist_rom_addr)
        8'd  0: bist_rom_word <= {16'sh519a, 16'sh3800, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#0 true=0 ref=0
        8'd  1: bist_rom_word <= {16'sh4e66, 16'sh3000, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#1 true=0 ref=0
        8'd  2: bist_rom_word <= {16'sh4b33, 16'sh3333, 16'sh14cd, 16'sh0333, 2'd0, 2'd0}; // Iris#2 true=0 ref=0
        8'd  3: bist_rom_word <= {16'sh499a, 16'sh319a, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#3 true=0 ref=0
        8'd  4: bist_rom_word <= {16'sh5000, 16'sh399a, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#4 true=0 ref=0
        8'd  5: bist_rom_word <= {16'sh5666, 16'sh3e66, 16'sh1b33, 16'sh0666, 2'd0, 2'd0}; // Iris#5 true=0 ref=0
        8'd  6: bist_rom_word <= {16'sh499a, 16'sh3666, 16'sh1666, 16'sh04cd, 2'd0, 2'd0}; // Iris#6 true=0 ref=0
        8'd  7: bist_rom_word <= {16'sh5000, 16'sh3666, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#7 true=0 ref=0
        8'd  8: bist_rom_word <= {16'sh4666, 16'sh2e66, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#8 true=0 ref=0
        8'd  9: bist_rom_word <= {16'sh4e66, 16'sh319a, 16'sh1800, 16'sh019a, 2'd0, 2'd0}; // Iris#9 true=0 ref=0
        8'd 10: bist_rom_word <= {16'sh5666, 16'sh3b33, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#10 true=0 ref=0
        8'd 11: bist_rom_word <= {16'sh4ccd, 16'sh3666, 16'sh199a, 16'sh0333, 2'd0, 2'd0}; // Iris#11 true=0 ref=0
        8'd 12: bist_rom_word <= {16'sh4ccd, 16'sh3000, 16'sh1666, 16'sh019a, 2'd0, 2'd0}; // Iris#12 true=0 ref=0
        8'd 13: bist_rom_word <= {16'sh44cd, 16'sh3000, 16'sh119a, 16'sh019a, 2'd0, 2'd0}; // Iris#13 true=0 ref=0
        8'd 14: bist_rom_word <= {16'sh5ccd, 16'sh4000, 16'sh1333, 16'sh0333, 2'd0, 2'd0}; // Iris#14 true=0 ref=0
        8'd 15: bist_rom_word <= {16'sh5b33, 16'sh4666, 16'sh1800, 16'sh0666, 2'd0, 2'd0}; // Iris#15 true=0 ref=0
        8'd 16: bist_rom_word <= {16'sh5666, 16'sh3e66, 16'sh14cd, 16'sh0666, 2'd0, 2'd0}; // Iris#16 true=0 ref=0
        8'd 17: bist_rom_word <= {16'sh519a, 16'sh3800, 16'sh1666, 16'sh04cd, 2'd0, 2'd0}; // Iris#17 true=0 ref=0
        8'd 18: bist_rom_word <= {16'sh5b33, 16'sh3ccd, 16'sh1b33, 16'sh04cd, 2'd0, 2'd0}; // Iris#18 true=0 ref=0
        8'd 19: bist_rom_word <= {16'sh519a, 16'sh3ccd, 16'sh1800, 16'sh04cd, 2'd0, 2'd0}; // Iris#19 true=0 ref=0
        8'd 20: bist_rom_word <= {16'sh5666, 16'sh3666, 16'sh1b33, 16'sh0333, 2'd0, 2'd0}; // Iris#20 true=0 ref=0
        8'd 21: bist_rom_word <= {16'sh519a, 16'sh3b33, 16'sh1800, 16'sh0666, 2'd0, 2'd0}; // Iris#21 true=0 ref=0
        8'd 22: bist_rom_word <= {16'sh499a, 16'sh399a, 16'sh1000, 16'sh0333, 2'd0, 2'd0}; // Iris#22 true=0 ref=0
        8'd 23: bist_rom_word <= {16'sh519a, 16'sh34cd, 16'sh1b33, 16'sh0800, 2'd0, 2'd0}; // Iris#23 true=0 ref=0
        8'd 24: bist_rom_word <= {16'sh4ccd, 16'sh3666, 16'sh1e66, 16'sh0333, 2'd0, 2'd0}; // Iris#24 true=0 ref=0
        8'd 25: bist_rom_word <= {16'sh5000, 16'sh3000, 16'sh199a, 16'sh0333, 2'd0, 2'd0}; // Iris#25 true=0 ref=0
        8'd 26: bist_rom_word <= {16'sh5000, 16'sh3666, 16'sh199a, 16'sh0666, 2'd0, 2'd0}; // Iris#26 true=0 ref=0
        8'd 27: bist_rom_word <= {16'sh5333, 16'sh3800, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#27 true=0 ref=0
        8'd 28: bist_rom_word <= {16'sh5333, 16'sh3666, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#28 true=0 ref=0
        8'd 29: bist_rom_word <= {16'sh4b33, 16'sh3333, 16'sh199a, 16'sh0333, 2'd0, 2'd0}; // Iris#29 true=0 ref=0
        8'd 30: bist_rom_word <= {16'sh4ccd, 16'sh319a, 16'sh199a, 16'sh0333, 2'd0, 2'd0}; // Iris#30 true=0 ref=0
        8'd 31: bist_rom_word <= {16'sh5666, 16'sh3666, 16'sh1800, 16'sh0666, 2'd0, 2'd0}; // Iris#31 true=0 ref=0
        8'd 32: bist_rom_word <= {16'sh5333, 16'sh419a, 16'sh1800, 16'sh019a, 2'd0, 2'd0}; // Iris#32 true=0 ref=0
        8'd 33: bist_rom_word <= {16'sh5800, 16'sh4333, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#33 true=0 ref=0
        8'd 34: bist_rom_word <= {16'sh4e66, 16'sh319a, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#34 true=0 ref=0
        8'd 35: bist_rom_word <= {16'sh5000, 16'sh3333, 16'sh1333, 16'sh0333, 2'd0, 2'd0}; // Iris#35 true=0 ref=0
        8'd 36: bist_rom_word <= {16'sh5800, 16'sh3800, 16'sh14cd, 16'sh0333, 2'd0, 2'd0}; // Iris#36 true=0 ref=0
        8'd 37: bist_rom_word <= {16'sh4e66, 16'sh399a, 16'sh1666, 16'sh019a, 2'd0, 2'd0}; // Iris#37 true=0 ref=0
        8'd 38: bist_rom_word <= {16'sh4666, 16'sh3000, 16'sh14cd, 16'sh0333, 2'd0, 2'd0}; // Iris#38 true=0 ref=0
        8'd 39: bist_rom_word <= {16'sh519a, 16'sh3666, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#39 true=0 ref=0
        8'd 40: bist_rom_word <= {16'sh5000, 16'sh3800, 16'sh14cd, 16'sh04cd, 2'd0, 2'd0}; // Iris#40 true=0 ref=0
        8'd 41: bist_rom_word <= {16'sh4800, 16'sh24cd, 16'sh14cd, 16'sh04cd, 2'd0, 2'd0}; // Iris#41 true=0 ref=0
        8'd 42: bist_rom_word <= {16'sh4666, 16'sh3333, 16'sh14cd, 16'sh0333, 2'd0, 2'd0}; // Iris#42 true=0 ref=0
        8'd 43: bist_rom_word <= {16'sh5000, 16'sh3800, 16'sh199a, 16'sh099a, 2'd0, 2'd0}; // Iris#43 true=0 ref=0
        8'd 44: bist_rom_word <= {16'sh519a, 16'sh3ccd, 16'sh1e66, 16'sh0666, 2'd0, 2'd0}; // Iris#44 true=0 ref=0
        8'd 45: bist_rom_word <= {16'sh4ccd, 16'sh3000, 16'sh1666, 16'sh04cd, 2'd0, 2'd0}; // Iris#45 true=0 ref=0
        8'd 46: bist_rom_word <= {16'sh519a, 16'sh3ccd, 16'sh199a, 16'sh0333, 2'd0, 2'd0}; // Iris#46 true=0 ref=0
        8'd 47: bist_rom_word <= {16'sh499a, 16'sh3333, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#47 true=0 ref=0
        8'd 48: bist_rom_word <= {16'sh54cd, 16'sh3b33, 16'sh1800, 16'sh0333, 2'd0, 2'd0}; // Iris#48 true=0 ref=0
        8'd 49: bist_rom_word <= {16'sh5000, 16'sh34cd, 16'sh1666, 16'sh0333, 2'd0, 2'd0}; // Iris#49 true=0 ref=0
        8'd 50: bist_rom_word <= {16'sh7000, 16'sh3333, 16'sh4b33, 16'sh1666, 2'd1, 2'd1}; // Iris#50 true=1 ref=1
        8'd 51: bist_rom_word <= {16'sh6666, 16'sh3333, 16'sh4800, 16'sh1800, 2'd1, 2'd1}; // Iris#51 true=1 ref=1
        8'd 52: bist_rom_word <= {16'sh6e66, 16'sh319a, 16'sh4e66, 16'sh1800, 2'd1, 2'd1}; // Iris#52 true=1 ref=1
        8'd 53: bist_rom_word <= {16'sh5800, 16'sh24cd, 16'sh4000, 16'sh14cd, 2'd1, 2'd1}; // Iris#53 true=1 ref=1
        8'd 54: bist_rom_word <= {16'sh6800, 16'sh2ccd, 16'sh499a, 16'sh1800, 2'd1, 2'd1}; // Iris#54 true=1 ref=1
        8'd 55: bist_rom_word <= {16'sh5b33, 16'sh2ccd, 16'sh4800, 16'sh14cd, 2'd1, 2'd1}; // Iris#55 true=1 ref=1
        8'd 56: bist_rom_word <= {16'sh64cd, 16'sh34cd, 16'sh4b33, 16'sh199a, 2'd1, 2'd2}; // Iris#56 true=1 ref=2
        8'd 57: bist_rom_word <= {16'sh4e66, 16'sh2666, 16'sh34cd, 16'sh1000, 2'd1, 2'd1}; // Iris#57 true=1 ref=1
        8'd 58: bist_rom_word <= {16'sh699a, 16'sh2e66, 16'sh499a, 16'sh14cd, 2'd1, 2'd1}; // Iris#58 true=1 ref=1
        8'd 59: bist_rom_word <= {16'sh5333, 16'sh2b33, 16'sh3e66, 16'sh1666, 2'd1, 2'd1}; // Iris#59 true=1 ref=1
        8'd 60: bist_rom_word <= {16'sh5000, 16'sh2000, 16'sh3800, 16'sh1000, 2'd1, 2'd1}; // Iris#60 true=1 ref=1
        8'd 61: bist_rom_word <= {16'sh5e66, 16'sh3000, 16'sh4333, 16'sh1800, 2'd1, 2'd1}; // Iris#61 true=1 ref=1
        8'd 62: bist_rom_word <= {16'sh6000, 16'sh2333, 16'sh4000, 16'sh1000, 2'd1, 2'd1}; // Iris#62 true=1 ref=1
        8'd 63: bist_rom_word <= {16'sh619a, 16'sh2e66, 16'sh4b33, 16'sh1666, 2'd1, 2'd1}; // Iris#63 true=1 ref=1
        8'd 64: bist_rom_word <= {16'sh599a, 16'sh2e66, 16'sh399a, 16'sh14cd, 2'd1, 2'd1}; // Iris#64 true=1 ref=1
        8'd 65: bist_rom_word <= {16'sh6b33, 16'sh319a, 16'sh4666, 16'sh1666, 2'd1, 2'd1}; // Iris#65 true=1 ref=1
        8'd 66: bist_rom_word <= {16'sh599a, 16'sh3000, 16'sh4800, 16'sh1800, 2'd1, 2'd1}; // Iris#66 true=1 ref=1
        8'd 67: bist_rom_word <= {16'sh5ccd, 16'sh2b33, 16'sh419a, 16'sh1000, 2'd1, 2'd1}; // Iris#67 true=1 ref=1
        8'd 68: bist_rom_word <= {16'sh6333, 16'sh2333, 16'sh4800, 16'sh1800, 2'd1, 2'd1}; // Iris#68 true=1 ref=1
        8'd 69: bist_rom_word <= {16'sh599a, 16'sh2800, 16'sh3e66, 16'sh119a, 2'd1, 2'd1}; // Iris#69 true=1 ref=1
        8'd 70: bist_rom_word <= {16'sh5e66, 16'sh3333, 16'sh4ccd, 16'sh1ccd, 2'd1, 2'd2}; // Iris#70 true=1 ref=2
        8'd 71: bist_rom_word <= {16'sh619a, 16'sh2ccd, 16'sh4000, 16'sh14cd, 2'd1, 2'd1}; // Iris#71 true=1 ref=1
        8'd 72: bist_rom_word <= {16'sh64cd, 16'sh2800, 16'sh4e66, 16'sh1800, 2'd1, 2'd1}; // Iris#72 true=1 ref=1
        8'd 73: bist_rom_word <= {16'sh619a, 16'sh2ccd, 16'sh4b33, 16'sh1333, 2'd1, 2'd1}; // Iris#73 true=1 ref=1
        8'd 74: bist_rom_word <= {16'sh6666, 16'sh2e66, 16'sh44cd, 16'sh14cd, 2'd1, 2'd1}; // Iris#74 true=1 ref=1
        8'd 75: bist_rom_word <= {16'sh699a, 16'sh3000, 16'sh4666, 16'sh1666, 2'd1, 2'd1}; // Iris#75 true=1 ref=1
        8'd 76: bist_rom_word <= {16'sh6ccd, 16'sh2ccd, 16'sh4ccd, 16'sh1666, 2'd1, 2'd1}; // Iris#76 true=1 ref=1
        8'd 77: bist_rom_word <= {16'sh6b33, 16'sh3000, 16'sh5000, 16'sh1b33, 2'd1, 2'd2}; // Iris#77 true=1 ref=2
        8'd 78: bist_rom_word <= {16'sh6000, 16'sh2e66, 16'sh4800, 16'sh1800, 2'd1, 2'd1}; // Iris#78 true=1 ref=1
        8'd 79: bist_rom_word <= {16'sh5b33, 16'sh299a, 16'sh3800, 16'sh1000, 2'd1, 2'd1}; // Iris#79 true=1 ref=1
        8'd 80: bist_rom_word <= {16'sh5800, 16'sh2666, 16'sh3ccd, 16'sh119a, 2'd1, 2'd1}; // Iris#80 true=1 ref=1
        8'd 81: bist_rom_word <= {16'sh5800, 16'sh2666, 16'sh3b33, 16'sh1000, 2'd1, 2'd1}; // Iris#81 true=1 ref=1
        8'd 82: bist_rom_word <= {16'sh5ccd, 16'sh2b33, 16'sh3e66, 16'sh1333, 2'd1, 2'd1}; // Iris#82 true=1 ref=1
        8'd 83: bist_rom_word <= {16'sh6000, 16'sh2b33, 16'sh519a, 16'sh199a, 2'd1, 2'd2}; // Iris#83 true=1 ref=2
        8'd 84: bist_rom_word <= {16'sh5666, 16'sh3000, 16'sh4800, 16'sh1800, 2'd1, 2'd1}; // Iris#84 true=1 ref=1
        8'd 85: bist_rom_word <= {16'sh6000, 16'sh3666, 16'sh4800, 16'sh199a, 2'd1, 2'd2}; // Iris#85 true=1 ref=2
        8'd 86: bist_rom_word <= {16'sh6b33, 16'sh319a, 16'sh4b33, 16'sh1800, 2'd1, 2'd1}; // Iris#86 true=1 ref=1
        8'd 87: bist_rom_word <= {16'sh64cd, 16'sh24cd, 16'sh4666, 16'sh14cd, 2'd1, 2'd1}; // Iris#87 true=1 ref=1
        8'd 88: bist_rom_word <= {16'sh599a, 16'sh3000, 16'sh419a, 16'sh14cd, 2'd1, 2'd1}; // Iris#88 true=1 ref=1
        8'd 89: bist_rom_word <= {16'sh5800, 16'sh2800, 16'sh4000, 16'sh14cd, 2'd1, 2'd1}; // Iris#89 true=1 ref=1
        8'd 90: bist_rom_word <= {16'sh5800, 16'sh299a, 16'sh4666, 16'sh1333, 2'd1, 2'd1}; // Iris#90 true=1 ref=1
        8'd 91: bist_rom_word <= {16'sh619a, 16'sh3000, 16'sh499a, 16'sh1666, 2'd1, 2'd1}; // Iris#91 true=1 ref=1
        8'd 92: bist_rom_word <= {16'sh5ccd, 16'sh299a, 16'sh4000, 16'sh1333, 2'd1, 2'd1}; // Iris#92 true=1 ref=1
        8'd 93: bist_rom_word <= {16'sh5000, 16'sh24cd, 16'sh34cd, 16'sh1000, 2'd1, 2'd1}; // Iris#93 true=1 ref=1
        8'd 94: bist_rom_word <= {16'sh599a, 16'sh2b33, 16'sh4333, 16'sh14cd, 2'd1, 2'd1}; // Iris#94 true=1 ref=1
        8'd 95: bist_rom_word <= {16'sh5b33, 16'sh3000, 16'sh4333, 16'sh1333, 2'd1, 2'd1}; // Iris#95 true=1 ref=1
        8'd 96: bist_rom_word <= {16'sh5b33, 16'sh2e66, 16'sh4333, 16'sh14cd, 2'd1, 2'd1}; // Iris#96 true=1 ref=1
        8'd 97: bist_rom_word <= {16'sh6333, 16'sh2e66, 16'sh44cd, 16'sh14cd, 2'd1, 2'd1}; // Iris#97 true=1 ref=1
        8'd 98: bist_rom_word <= {16'sh519a, 16'sh2800, 16'sh3000, 16'sh119a, 2'd1, 2'd1}; // Iris#98 true=1 ref=1
        8'd 99: bist_rom_word <= {16'sh5b33, 16'sh2ccd, 16'sh419a, 16'sh14cd, 2'd1, 2'd1}; // Iris#99 true=1 ref=1
        8'd100: bist_rom_word <= {16'sh64cd, 16'sh34cd, 16'sh6000, 16'sh2800, 2'd2, 2'd2}; // Iris#100 true=2 ref=2
        8'd101: bist_rom_word <= {16'sh5ccd, 16'sh2b33, 16'sh519a, 16'sh1e66, 2'd2, 2'd2}; // Iris#101 true=2 ref=2
        8'd102: bist_rom_word <= {16'sh719a, 16'sh3000, 16'sh5e66, 16'sh219a, 2'd2, 2'd2}; // Iris#102 true=2 ref=2
        8'd103: bist_rom_word <= {16'sh64cd, 16'sh2e66, 16'sh599a, 16'sh1ccd, 2'd2, 2'd2}; // Iris#103 true=2 ref=2
        8'd104: bist_rom_word <= {16'sh6800, 16'sh3000, 16'sh5ccd, 16'sh2333, 2'd2, 2'd2}; // Iris#104 true=2 ref=2
        8'd105: bist_rom_word <= {16'sh799a, 16'sh3000, 16'sh699a, 16'sh219a, 2'd2, 2'd2}; // Iris#105 true=2 ref=2
        8'd106: bist_rom_word <= {16'sh4e66, 16'sh2800, 16'sh4800, 16'sh1b33, 2'd2, 2'd2}; // Iris#106 true=2 ref=2
        8'd107: bist_rom_word <= {16'sh74cd, 16'sh2e66, 16'sh64cd, 16'sh1ccd, 2'd2, 2'd2}; // Iris#107 true=2 ref=2
        8'd108: bist_rom_word <= {16'sh6b33, 16'sh2800, 16'sh5ccd, 16'sh1ccd, 2'd2, 2'd2}; // Iris#108 true=2 ref=2
        8'd109: bist_rom_word <= {16'sh7333, 16'sh399a, 16'sh619a, 16'sh2800, 2'd2, 2'd2}; // Iris#109 true=2 ref=2
        8'd110: bist_rom_word <= {16'sh6800, 16'sh3333, 16'sh519a, 16'sh2000, 2'd2, 2'd2}; // Iris#110 true=2 ref=2
        8'd111: bist_rom_word <= {16'sh6666, 16'sh2b33, 16'sh54cd, 16'sh1e66, 2'd2, 2'd2}; // Iris#111 true=2 ref=2
        8'd112: bist_rom_word <= {16'sh6ccd, 16'sh3000, 16'sh5800, 16'sh219a, 2'd2, 2'd2}; // Iris#112 true=2 ref=2
        8'd113: bist_rom_word <= {16'sh5b33, 16'sh2800, 16'sh5000, 16'sh2000, 2'd2, 2'd2}; // Iris#113 true=2 ref=2
        8'd114: bist_rom_word <= {16'sh5ccd, 16'sh2ccd, 16'sh519a, 16'sh2666, 2'd2, 2'd2}; // Iris#114 true=2 ref=2
        8'd115: bist_rom_word <= {16'sh6666, 16'sh3333, 16'sh54cd, 16'sh24cd, 2'd2, 2'd2}; // Iris#115 true=2 ref=2
        8'd116: bist_rom_word <= {16'sh6800, 16'sh3000, 16'sh5800, 16'sh1ccd, 2'd2, 2'd2}; // Iris#116 true=2 ref=2
        8'd117: bist_rom_word <= {16'sh7b33, 16'sh3ccd, 16'sh6b33, 16'sh2333, 2'd2, 2'd2}; // Iris#117 true=2 ref=2
        8'd118: bist_rom_word <= {16'sh7b33, 16'sh299a, 16'sh6e66, 16'sh24cd, 2'd2, 2'd2}; // Iris#118 true=2 ref=2
        8'd119: bist_rom_word <= {16'sh6000, 16'sh2333, 16'sh5000, 16'sh1800, 2'd2, 2'd1}; // Iris#119 true=2 ref=1
        8'd120: bist_rom_word <= {16'sh6e66, 16'sh3333, 16'sh5b33, 16'sh24cd, 2'd2, 2'd2}; // Iris#120 true=2 ref=2
        8'd121: bist_rom_word <= {16'sh599a, 16'sh2ccd, 16'sh4e66, 16'sh2000, 2'd2, 2'd2}; // Iris#121 true=2 ref=2
        8'd122: bist_rom_word <= {16'sh7b33, 16'sh2ccd, 16'sh6b33, 16'sh2000, 2'd2, 2'd2}; // Iris#122 true=2 ref=2
        8'd123: bist_rom_word <= {16'sh64cd, 16'sh2b33, 16'sh4e66, 16'sh1ccd, 2'd2, 2'd2}; // Iris#123 true=2 ref=2
        8'd124: bist_rom_word <= {16'sh6b33, 16'sh34cd, 16'sh5b33, 16'sh219a, 2'd2, 2'd2}; // Iris#124 true=2 ref=2
        8'd125: bist_rom_word <= {16'sh7333, 16'sh3333, 16'sh6000, 16'sh1ccd, 2'd2, 2'd2}; // Iris#125 true=2 ref=2
        8'd126: bist_rom_word <= {16'sh6333, 16'sh2ccd, 16'sh4ccd, 16'sh1ccd, 2'd2, 2'd2}; // Iris#126 true=2 ref=2
        8'd127: bist_rom_word <= {16'sh619a, 16'sh3000, 16'sh4e66, 16'sh1ccd, 2'd2, 2'd2}; // Iris#127 true=2 ref=2
        8'd128: bist_rom_word <= {16'sh6666, 16'sh2ccd, 16'sh599a, 16'sh219a, 2'd2, 2'd2}; // Iris#128 true=2 ref=2
        8'd129: bist_rom_word <= {16'sh7333, 16'sh3000, 16'sh5ccd, 16'sh199a, 2'd2, 2'd2}; // Iris#129 true=2 ref=2
        8'd130: bist_rom_word <= {16'sh7666, 16'sh2ccd, 16'sh619a, 16'sh1e66, 2'd2, 2'd2}; // Iris#130 true=2 ref=2
        8'd131: bist_rom_word <= {16'sh7e66, 16'sh3ccd, 16'sh6666, 16'sh2000, 2'd2, 2'd2}; // Iris#131 true=2 ref=2
        8'd132: bist_rom_word <= {16'sh6666, 16'sh2ccd, 16'sh599a, 16'sh2333, 2'd2, 2'd2}; // Iris#132 true=2 ref=2
        8'd133: bist_rom_word <= {16'sh64cd, 16'sh2ccd, 16'sh519a, 16'sh1800, 2'd2, 2'd1}; // Iris#133 true=2 ref=1
        8'd134: bist_rom_word <= {16'sh619a, 16'sh299a, 16'sh599a, 16'sh1666, 2'd2, 2'd1}; // Iris#134 true=2 ref=1
        8'd135: bist_rom_word <= {16'sh7b33, 16'sh3000, 16'sh619a, 16'sh24cd, 2'd2, 2'd2}; // Iris#135 true=2 ref=2
        8'd136: bist_rom_word <= {16'sh64cd, 16'sh3666, 16'sh599a, 16'sh2666, 2'd2, 2'd2}; // Iris#136 true=2 ref=2
        8'd137: bist_rom_word <= {16'sh6666, 16'sh319a, 16'sh5800, 16'sh1ccd, 2'd2, 2'd2}; // Iris#137 true=2 ref=2
        8'd138: bist_rom_word <= {16'sh6000, 16'sh3000, 16'sh4ccd, 16'sh1ccd, 2'd2, 2'd2}; // Iris#138 true=2 ref=2
        8'd139: bist_rom_word <= {16'sh6e66, 16'sh319a, 16'sh5666, 16'sh219a, 2'd2, 2'd2}; // Iris#139 true=2 ref=2
        8'd140: bist_rom_word <= {16'sh6b33, 16'sh319a, 16'sh599a, 16'sh2666, 2'd2, 2'd2}; // Iris#140 true=2 ref=2
        8'd141: bist_rom_word <= {16'sh6e66, 16'sh319a, 16'sh519a, 16'sh24cd, 2'd2, 2'd2}; // Iris#141 true=2 ref=2
        8'd142: bist_rom_word <= {16'sh5ccd, 16'sh2b33, 16'sh519a, 16'sh1e66, 2'd2, 2'd2}; // Iris#142 true=2 ref=2
        8'd143: bist_rom_word <= {16'sh6ccd, 16'sh3333, 16'sh5e66, 16'sh24cd, 2'd2, 2'd2}; // Iris#143 true=2 ref=2
        8'd144: bist_rom_word <= {16'sh6b33, 16'sh34cd, 16'sh5b33, 16'sh2800, 2'd2, 2'd2}; // Iris#144 true=2 ref=2
        8'd145: bist_rom_word <= {16'sh6b33, 16'sh3000, 16'sh5333, 16'sh24cd, 2'd2, 2'd2}; // Iris#145 true=2 ref=2
        8'd146: bist_rom_word <= {16'sh64cd, 16'sh2800, 16'sh5000, 16'sh1e66, 2'd2, 2'd2}; // Iris#146 true=2 ref=2
        8'd147: bist_rom_word <= {16'sh6800, 16'sh3000, 16'sh5333, 16'sh2000, 2'd2, 2'd2}; // Iris#147 true=2 ref=2
        8'd148: bist_rom_word <= {16'sh6333, 16'sh3666, 16'sh5666, 16'sh24cd, 2'd2, 2'd2}; // Iris#148 true=2 ref=2
        8'd149: bist_rom_word <= {16'sh5e66, 16'sh3000, 16'sh519a, 16'sh1ccd, 2'd2, 2'd2}; // Iris#149 true=2 ref=2
        default: bist_rom_word <= 68'd0; // Zero default word
    endcase
end
