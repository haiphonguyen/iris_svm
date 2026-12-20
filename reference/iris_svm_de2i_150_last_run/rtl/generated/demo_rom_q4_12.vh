// Auto-generated 8-sample held-out Iris test ROM for DE2-115 standalone demo (SW[3:1])
// Format: Q4_12 (DATA_W=16, FRAC_W=12)
always @(*) begin
    case (rom_idx)
        3'd0: begin // Iris#38 true=0 pred=0 x=[4.4, 3.0, 1.3, 0.2]
            rom_x0 = 16'sh4666;
            rom_x1 = 16'sh3000;
            rom_x2 = 16'sh14cd;
            rom_x3 = 16'sh0333;
        end
        3'd1: begin // Iris#42 true=0 pred=0 x=[4.4, 3.2, 1.3, 0.2]
            rom_x0 = 16'sh4666;
            rom_x1 = 16'sh3333;
            rom_x2 = 16'sh14cd;
            rom_x3 = 16'sh0333;
        end
        3'd2: begin // Iris#22 true=0 pred=0 x=[4.6, 3.6, 1.0, 0.2]
            rom_x0 = 16'sh499a;
            rom_x1 = 16'sh399a;
            rom_x2 = 16'sh1000;
            rom_x3 = 16'sh0333;
        end
        3'd3: begin // Iris#57 true=1 pred=1 x=[4.9, 2.4, 3.3, 1.0]
            rom_x0 = 16'sh4e66;
            rom_x1 = 16'sh2666;
            rom_x2 = 16'sh34cd;
            rom_x3 = 16'sh1000;
        end
        3'd4: begin // Iris#93 true=1 pred=1 x=[5.0, 2.3, 3.3, 1.0]
            rom_x0 = 16'sh5000;
            rom_x1 = 16'sh24cd;
            rom_x2 = 16'sh34cd;
            rom_x3 = 16'sh1000;
        end
        3'd5: begin // Iris#56 true=1 pred=2 x=[6.3, 3.3, 4.7, 1.6]
            rom_x0 = 16'sh64cd;
            rom_x1 = 16'sh34cd;
            rom_x2 = 16'sh4b33;
            rom_x3 = 16'sh199a;
        end
        3'd6: begin // Iris#127 true=2 pred=2 x=[6.1, 3.0, 4.9, 1.8]
            rom_x0 = 16'sh619a;
            rom_x1 = 16'sh3000;
            rom_x2 = 16'sh4e66;
            rom_x3 = 16'sh1ccd;
        end
        3'd7: begin // Iris#147 true=2 pred=2 x=[6.5, 3.0, 5.2, 2.0]
            rom_x0 = 16'sh6800;
            rom_x1 = 16'sh3000;
            rom_x2 = 16'sh5333;
            rom_x3 = 16'sh2000;
        end
        default: begin
            rom_x0 = 16'sd0; rom_x1 = 16'sd0; rom_x2 = 16'sd0; rom_x3 = 16'sd0;
        end
    endcase
end
