// resp_sender: sends the 4-byte answer to the PC through uart_tx.
// Requirement: FR-12. Frame (TEMPORARY, same as the reference PC program):
//   0x55, class, latency_cycles, class XOR latency_cycles
module resp_sender (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       send,        // 1 cycle: start a response (only when !busy)
    input  wire [1:0] cls,
    input  wire [7:0] lat,
    output reg        tx_start,    // to uart_tx.start
    output reg  [7:0] tx_data,     // to uart_tx.din
    input  wire       tx_done,     // from uart_tx.done
    output wire       busy
);

    localparam [7:0] HEADER = 8'h55;

    localparam [1:0] IDLE = 2'd0,
                     LOAD = 2'd1,  // hand one byte to uart_tx
                     WAIT = 2'd2;  // wait until uart_tx has sent it

    reg [1:0] state, nxt_state;
    reg [1:0] idx;                 // which of the 4 bytes
    reg [7:0] cls_byte, lat_byte;

    // FSM outputs
    reg latch, inc_idx;

    // State register
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            state <= IDLE;
        else
            state <= nxt_state;
    end

    // Next state and outputs
    always @(*) begin
        nxt_state = state;
        latch     = 1'b0;
        inc_idx   = 1'b0;
        tx_start  = 1'b0;
        case (state)
            IDLE: begin
                if (send) begin
                    latch     = 1'b1;
                    nxt_state = LOAD;
                end
            end
            LOAD: begin
                tx_start  = 1'b1;
                nxt_state = WAIT;
            end
            WAIT: begin
                if (tx_done) begin
                    if (idx == 2'd3) begin
                        nxt_state = IDLE;
                    end else begin
                        inc_idx   = 1'b1;
                        nxt_state = LOAD;
                    end
                end
            end
            default: nxt_state = IDLE;
        endcase
    end

    // Byte selector (combinational mux, L5.25)
    always @(*) begin
        case (idx)
            2'd0:    tx_data = HEADER;
            2'd1:    tx_data = cls_byte;
            2'd2:    tx_data = lat_byte;
            default: tx_data = cls_byte ^ lat_byte;
        endcase
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            idx      <= 2'd0;
            cls_byte <= 8'd0;
            lat_byte <= 8'd0;
        end else if (latch) begin
            idx      <= 2'd0;
            cls_byte <= {6'd0, cls};
            lat_byte <= lat;
        end else if (inc_idx) begin
            idx      <= idx + 1'b1;
        end
    end

    assign busy = (state != IDLE);

endmodule
