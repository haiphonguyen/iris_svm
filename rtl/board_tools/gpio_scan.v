// gpio_scan: wiring check for the GPIO header JP3 (USB-to-UART adapter).
// Every header data pin GPIO[0], GPIO[2..35] is an input with the FPGA weak
// pull-up turned on (in the .qsf), so a pin that is left open reads 1. A pin that
// the adapter's GND wire is plugged into is held at 0. Every PERIOD cycles the
// image sends a 6-byte report over the UART (GPIO[1] = TX, 115200 8N1):
//   A5, mask[7:0], mask[15:8], mask[23:16], mask[31:24], {4'b0, mask[35:32]}
// mask[k] = 1: GPIO[k] was low at least once during the last period.
// mask[1] is always 0 (GPIO[1] is the UART output).
// Expected with the correct wiring (GND on JP3 pin 12 or 30): mask = 0.
// Used by board/diagnostics/gpio_scan_check.py; not part of the SVM design.
module gpio_scan #(
    parameter CLK_FREQ = 50_000_000,
    parameter BAUD     = 115_200,
    parameter PERIOD   = 5_000_000       // cycles between reports (100 ms)
) (
    input  wire        CLOCK_50,
    input  wire        KEY,              // KEY[0]: reset while pressed
    input  wire        UART_RXD,         // GPIO[0], JP3 pin 1 (adapter TXD)
    output wire        UART_TXD,         // GPIO[1], JP3 pin 2 (adapter RXD)
    input  wire [35:2] GPIO_IN           // GPIO[2..35]
);
    localparam [7:0] HEADER = 8'hA5;
    localparam       NBYTES = 6;

    // ---------------- reset and inputs ----------------
    wire rst_n;
    reset_sync u_rst (.clk(CLOCK_50), .rst_n_async(KEY), .rst_n_sync(rst_n));

    // GPIO[0] and GPIO[2..35] are asynchronous: 2 flip-flops each, idle level 1
    wire [34:0] pin_s;
    sync_2ff #(.WIDTH(35), .RESET_VAL({35{1'b1}})) u_pins (
        .clk(CLOCK_50), .rst_n(rst_n), .d_async({GPIO_IN, UART_RXD}), .q(pin_s)
    );
    wire [35:0] level = {pin_s[34:1], 1'b1, pin_s[0]};   // bit 1 = TX output, not read

    // ---------------- report timer ----------------
    reg [31:0] timer;
    wire       tick = (timer == PERIOD - 1);

    // ---------------- datapath registers ----------------
    reg [35:0] low_acc;          // pins seen low in the current period
    reg [35:0] mask;             // value being sent
    reg [2:0]  idx;              // byte number 0..5

    // FSM outputs
    reg load, start, next;

    wire       tx_busy, tx_done;
    reg  [7:0] tx_byte;
    uart_tx #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) u_tx (
        .clk(CLOCK_50), .rst_n(rst_n), .start(start), .din(tx_byte),
        .tx(UART_TXD), .busy(tx_busy), .done(tx_done)
    );

    always @(*) begin
        case (idx)
            3'd0:    tx_byte = HEADER;
            3'd1:    tx_byte = mask[7:0];
            3'd2:    tx_byte = mask[15:8];
            3'd3:    tx_byte = mask[23:16];
            3'd4:    tx_byte = mask[31:24];
            default: tx_byte = {4'b0000, mask[35:32]};
        endcase
    end

    // ---------------- FSM (L5.18): state register ----------------
    localparam [1:0] S_IDLE = 2'd0, S_SEND = 2'd1, S_WAIT = 2'd2;
    reg [1:0] state, state_nxt;

    always @(posedge CLOCK_50 or negedge rst_n)
        if (!rst_n) state <= S_IDLE;
        else        state <= state_nxt;

    // ---------------- FSM: next state and outputs ----------------
    always @(*) begin
        state_nxt = state;
        load      = 1'b0;
        start     = 1'b0;
        next      = 1'b0;
        case (state)
            S_IDLE: if (tick) begin
                        load      = 1'b1;          // latch the mask, restart the period
                        state_nxt = S_SEND;
                    end
            S_SEND: begin
                        start     = 1'b1;
                        state_nxt = S_WAIT;
                    end
            S_WAIT: if (tx_done) begin
                        if (idx == NBYTES - 1) state_nxt = S_IDLE;
                        else begin
                            next      = 1'b1;
                            state_nxt = S_SEND;
                        end
                    end
            default: state_nxt = S_IDLE;
        endcase
    end

    // ---------------- datapath ----------------
    always @(posedge CLOCK_50 or negedge rst_n) begin
        if (!rst_n) begin
            timer   <= 32'd0;
            low_acc <= 36'd0;
            mask    <= 36'd0;
            idx     <= 3'd0;
        end else begin
            timer <= tick ? 32'd0 : timer + 1'b1;
            if (load) begin
                mask    <= low_acc | ~level;     // include the current cycle
                low_acc <= 36'd0;
                idx     <= 3'd0;
            end else begin
                low_acc <= low_acc | ~level;
                if (next) idx <= idx + 1'b1;
            end
        end
    end
endmodule
