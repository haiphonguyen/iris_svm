`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : uart_tx
// Description : 8N1 UART transmitter with start/busy handshake.
// ============================================================================
module uart_tx #(
    parameter integer CLK_FREQ  = 50_000_000, // System clock frequency in Hz
    parameter integer BAUD_RATE = 115_200     // UART baud rate in bps
) (
    input  wire       clk,      // System clock
    input  wire       rst_n,    // Active-low asynchronous reset
    input  wire       tx_start, // 1-cycle strobe to begin transmitting tx_data
    input  wire [7:0] tx_data,  // Byte to transmit
    output reg        tx_pin,   // UART TX output pin
    output wire       tx_busy   // High while transmission is in progress
);
    localparam integer CLKS_PER_BIT = CLK_FREQ / BAUD_RATE; // Clock cycles per bit

    // FSM states
    localparam [1:0] S_IDLE  = 2'd0, // Line idle high, waiting for tx_start
                     S_START = 2'd1, // Driving start bit (0)
                     S_DATA  = 2'd2, // Driving 8 data bits LSB-first
                     S_STOP  = 2'd3; // Driving stop bit (1)

    reg [1:0]  state;     // Current FSM state
    reg [15:0] clk_cnt;   // Bit-duration clock counter
    reg [2:0]  bit_idx;   // Current data bit index (0..7)
    reg [7:0]  shift_reg; // Latched byte being transmitted

    assign tx_busy = (state != S_IDLE); // Busy whenever not in IDLE

    // Sequential UART TX state machine
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state     <= S_IDLE; // Start in IDLE
            clk_cnt   <= 16'd0;  // Reset bit counter
            bit_idx   <= 3'd0;   // Reset bit index
            shift_reg <= 8'd0;   // Clear shift register
            tx_pin    <= 1'b1;   // UART idle line is high
        end else begin
            case (state)
                S_IDLE: begin
                    tx_pin  <= 1'b1;            // Hold line high while idle
                    clk_cnt <= 16'd0;           // Keep counter cleared
                    bit_idx <= 3'd0;            // Keep bit index cleared
                    if (tx_start) begin         // Start requested
                        shift_reg <= tx_data;   // Latch outgoing byte
                        tx_pin    <= 1'b0;      // Drive start bit low
                        state     <= S_START;   // Enter start-bit state
                    end
                end

                S_START: begin
                    tx_pin <= 1'b0;                        // Hold start bit low
                    if (clk_cnt == CLKS_PER_BIT - 1) begin // End of start bit
                        clk_cnt <= 16'd0;                  // Reset bit counter
                        tx_pin  <= shift_reg[0];           // Drive bit 0
                        state   <= S_DATA;                 // Enter data-bits state
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;        // Advance bit timer
                    end
                end

                S_DATA: begin
                    tx_pin <= shift_reg[bit_idx];          // Drive current data bit
                    if (clk_cnt == CLKS_PER_BIT - 1) begin // End of current data bit
                        clk_cnt <= 16'd0;                  // Reset bit counter
                        if (bit_idx == 3'd7) begin         // All 8 data bits sent
                            bit_idx <= 3'd0;               // Reset bit index
                            tx_pin  <= 1'b1;               // Drive stop bit high
                            state   <= S_STOP;             // Enter stop-bit state
                        end else begin
                            bit_idx <= bit_idx + 3'd1;     // Advance bit index
                            tx_pin  <= shift_reg[bit_idx + 3'd1]; // Drive next bit
                        end
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;        // Advance bit timer
                    end
                end

                S_STOP: begin
                    tx_pin <= 1'b1;                        // Hold stop bit high
                    if (clk_cnt == CLKS_PER_BIT - 1) begin // End of stop bit
                        clk_cnt <= 16'd0;                  // Reset bit counter
                        state   <= S_IDLE;                 // Return to IDLE
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;        // Advance bit timer
                    end
                end

                default: begin
                    tx_pin <= 1'b1;                        // Safe idle high
                    state  <= S_IDLE;                      // Safe return to IDLE
                end
            endcase
        end
    end
endmodule
