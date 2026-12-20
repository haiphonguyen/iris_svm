`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : uart_rx
// Description : 8N1 UART receiver with 2-FF synchronizer and mid-bit sampling.
// ============================================================================
module uart_rx #(
    parameter integer CLK_FREQ  = 50_000_000, // System clock frequency in Hz
    parameter integer BAUD_RATE = 115_200     // UART baud rate in bps
) (
    input  wire       clk,      // System clock
    input  wire       rst_n,    // Active-low asynchronous reset
    input  wire       rx_pin,   // Asynchronous UART RX input pin
    output reg  [7:0] rx_data,  // Received 8-bit byte
    output reg        rx_valid  // 1-cycle strobe when rx_data is valid
);
    localparam integer CLKS_PER_BIT = CLK_FREQ / BAUD_RATE; // Clock cycles per bit
    localparam integer HALF_BIT     = CLKS_PER_BIT / 2;     // Half bit period for center sampling

    // FSM states
    localparam [1:0] S_IDLE  = 2'd0, // Wait for falling edge (start bit)
                     S_START = 2'd1, // Sample middle of start bit
                     S_DATA  = 2'd2, // Sample 8 data bits LSB-first
                     S_STOP  = 2'd3; // Sample stop bit and emit rx_valid

    reg        rx_s1, rx_s2; // 2-FF metastability synchronizer for rx_pin
    reg [1:0]  state;        // Current FSM state
    reg [15:0] clk_cnt;      // Bit-timing clock counter
    reg [2:0]  bit_idx;      // Current data bit index (0..7)
    reg [7:0]  shift_reg;    // Shift register assembling incoming byte

    // Sequential UART RX state machine
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rx_s1     <= 1'b1;  // Idle UART line is high
            rx_s2     <= 1'b1;  // Idle UART line is high
            state     <= S_IDLE;// Start in IDLE state
            clk_cnt   <= 16'd0; // Reset bit counter
            bit_idx   <= 3'd0;  // Reset bit index
            shift_reg <= 8'd0;  // Clear shift register
            rx_data   <= 8'd0;  // Clear output byte
            rx_valid  <= 1'b0;  // Clear valid strobe
        end else begin
            rx_s1    <= rx_pin; // First synchronizer stage
            rx_s2    <= rx_s1;  // Second synchronizer stage
            rx_valid <= 1'b0;   // Default rx_valid low

            case (state)
                S_IDLE: begin
                    clk_cnt <= 16'd0;         // Keep counter cleared
                    bit_idx <= 3'd0;          // Keep bit index cleared
                    if (rx_s2 == 1'b0) begin  // Detect start bit (line goes low)
                        state <= S_START;     // Enter start-bit verification
                    end
                end

                S_START: begin
                    if (clk_cnt == HALF_BIT - 1) begin // Reached center of start bit
                        if (rx_s2 == 1'b0) begin       // Confirm valid start bit
                            clk_cnt <= 16'd0;          // Reset counter for data bits
                            state   <= S_DATA;         // Proceed to data reception
                        end else begin
                            state   <= S_IDLE;         // False glitch, return to IDLE
                        end
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;    // Count toward half-bit center
                    end
                end

                S_DATA: begin
                    if (clk_cnt == CLKS_PER_BIT - 1) begin // Reached center of data bit
                        clk_cnt            <= 16'd0;       // Reset bit timer
                        shift_reg[bit_idx] <= rx_s2;       // Sample data bit (LSB first)
                        if (bit_idx == 3'd7) begin         // All 8 bits captured
                            bit_idx <= 3'd0;               // Reset bit index
                            state   <= S_STOP;             // Proceed to stop bit
                        end else begin
                            bit_idx <= bit_idx + 3'd1;     // Advance to next bit
                        end
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;        // Count toward next bit center
                    end
                end

                S_STOP: begin
                    if (clk_cnt == CLKS_PER_BIT - 1) begin // Reached center of stop bit
                        clk_cnt <= 16'd0;                  // Reset counter
                        if (rx_s2 == 1'b1) begin           // Valid high stop bit
                            rx_data  <= shift_reg;         // Latch received byte
                            rx_valid <= 1'b1;              // Pulse rx_valid for 1 cycle
                        end
                        state <= S_IDLE;                   // Return to IDLE
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;        // Count toward stop bit center
                    end
                end

                default: state <= S_IDLE;                  // Safe fallback to IDLE
            endcase
        end
    end
endmodule
