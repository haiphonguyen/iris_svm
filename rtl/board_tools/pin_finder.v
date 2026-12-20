// pin_finder: board diagnostic. Reads N FPGA pins as inputs (weak pull-up on in the .qsf,
// nothing is driven except the UART output) and sends their levels to the PC every PERIOD
// cycles: A5, then (N+7)/8 bytes with pin 0 in bit 0 of the first byte.
// Used by board/diagnostics/pin_finder.py to find which pin a switch is really wired to.
// Not part of the SVM design.
module pin_finder #(
    parameter N        = 16,
    parameter CLK_FREQ = 50_000_000,
    parameter BAUD     = 115_200,
    parameter PERIOD   = 5_000_000     // 100 ms
) (
    input  wire         CLOCK_50,
    input  wire         KEY,           // KEY[0]: reset while pressed
    output wire         UART_TXD,
    input  wire [N-1:0] P
);
    localparam NB = (N + 7) / 8;

    wire rst_n;
    reset_sync u_rst (.clk(CLOCK_50), .rst_n_async(KEY), .rst_n_sync(rst_n));

    wire [N-1:0] p_s;
    sync_2ff #(.WIDTH(N), .RESET_VAL({N{1'b1}})) u_sync (
        .clk(CLOCK_50), .rst_n(rst_n), .d_async(P), .q(p_s)
    );

    reg [31:0]     timer;
    wire           tick = (timer == PERIOD - 1);
    reg [8*NB-1:0] snap;               // levels being sent, lowest byte first
    reg [15:0]     idx;                // 0 = header, 1..NB = data bytes
    reg            load, start, next;

    wire tx_busy, tx_done;
    wire [7:0] tx_byte = (idx == 16'd0) ? 8'hA5 : snap[7:0];
    uart_tx #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) u_tx (
        .clk(CLOCK_50), .rst_n(rst_n), .start(start), .din(tx_byte),
        .tx(UART_TXD), .busy(tx_busy), .done(tx_done)
    );

    // FSM (L5.18): state register
    localparam [1:0] S_IDLE = 2'd0, S_SEND = 2'd1, S_WAIT = 2'd2;
    reg [1:0] state, state_nxt;
    always @(posedge CLOCK_50 or negedge rst_n)
        if (!rst_n) state <= S_IDLE;
        else        state <= state_nxt;

    // FSM: next state and outputs
    always @(*) begin
        state_nxt = state;
        load = 1'b0; start = 1'b0; next = 1'b0;
        case (state)
            S_IDLE: if (tick) begin load = 1'b1; state_nxt = S_SEND; end
            S_SEND: begin start = 1'b1; state_nxt = S_WAIT; end
            S_WAIT: if (tx_done) begin
                        if (idx == NB) state_nxt = S_IDLE;
                        else begin next = 1'b1; state_nxt = S_SEND; end
                    end
            default: state_nxt = S_IDLE;
        endcase
    end

    // datapath
    always @(posedge CLOCK_50 or negedge rst_n) begin
        if (!rst_n) begin
            timer <= 32'd0;
            snap  <= {8*NB{1'b0}};
            idx   <= 16'd0;
        end else begin
            timer <= tick ? 32'd0 : timer + 1'b1;
            if (load) begin
                snap <= {{(8*NB-N){1'b0}}, p_s};
                idx  <= 16'd0;
            end else if (next) begin
                if (idx != 16'd0)
                    snap <= snap >> 8;         // the byte just sent leaves
                idx <= idx + 1'b1;
            end
        end
    end
endmodule
