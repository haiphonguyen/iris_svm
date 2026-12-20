// board_io_test: first image to load on the borrowed DE2i-150, before the SVM.
// It checks every input and output the project uses, one by one
// (see board/board_test_plan.md, steps 2-6).
// Requirement: board readiness item 4 in CLAUDE.md.
//   SW[17:0] -> LEDR[17:0]        each switch lights the red LED above it
//   KEY[3:0] -> LEDG[3:0]         a pressed key lights its green LED (KEY[0] also resets HEX7-5)
//   LEDG[8]                       blinks at 1 Hz: the clock and the .sof are alive
//   HEX4..HEX0                    SW[17:0] in hexadecimal (HEX4 shows SW[17:16])
//   HEX7..HEX5                    a counter that steps every 0.5 s: all segments get used
//   UART                          every byte received is sent back (echo), LEDG[7] toggles
module board_io_test #(
    parameter CLK_FREQ = 50_000_000,
    parameter BAUD     = 115_200
) (
    input  wire        CLOCK_50,
    input  wire [3:0]  KEY,
    input  wire [17:0] SW,
    input  wire        UART_RXD,
    output wire        UART_TXD,
    output wire [17:0] LEDR,
    output wire [8:0]  LEDG,
    output wire [6:0]  HEX0,
    output wire [6:0]  HEX1,
    output wire [6:0]  HEX2,
    output wire [6:0]  HEX3,
    output wire [6:0]  HEX4,
    output wire [6:0]  HEX5,
    output wire [6:0]  HEX6,
    output wire [6:0]  HEX7
);

    wire rst_n;
    reset_sync u_rst (.clk(CLOCK_50), .rst_n_async(KEY[0]), .rst_n_sync(rst_n));

    wire [17:0] sw_s;
    wire [3:0]  key_s;
    sync_2ff #(.WIDTH(18)) u_sw  (.clk(CLOCK_50), .rst_n(1'b1), .d_async(SW),  .q(sw_s));
    sync_2ff #(.WIDTH(4), .RESET_VAL(4'hF)) u_key (.clk(CLOCK_50), .rst_n(1'b1), .d_async(KEY), .q(key_s));

    // Half-second tick: 25e6 cycles at 50 MHz
    localparam HALF_SEC = CLK_FREQ / 2;
    reg [25:0] tick_cnt;
    reg        blink;
    reg [11:0] count;
    always @(posedge CLOCK_50 or negedge rst_n) begin
        if (!rst_n) begin
            tick_cnt <= 26'd0;
            blink    <= 1'b0;
            count    <= 12'd0;
        end else if (tick_cnt == HALF_SEC - 1) begin
            tick_cnt <= 26'd0;
            blink    <= ~blink;
            count    <= count + 1'b1;
        end else begin
            tick_cnt <= tick_cnt + 1'b1;
        end
    end

    // UART echo
    wire [7:0] rx_byte;
    wire       rx_valid, rx_ferr, tx_busy, tx_done;
    reg        rx_toggle;
    uart_rx #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) u_rx (
        .clk(CLOCK_50), .rst_n(rst_n), .rx_async(UART_RXD),
        .data(rx_byte), .valid(rx_valid), .frame_err(rx_ferr)
    );
    uart_tx #(.CLK_FREQ(CLK_FREQ), .BAUD(BAUD)) u_tx (
        .clk(CLOCK_50), .rst_n(rst_n), .start(rx_valid), .din(rx_byte),
        .tx(UART_TXD), .busy(tx_busy), .done(tx_done)
    );
    always @(posedge CLOCK_50 or negedge rst_n) begin
        if (!rst_n)
            rx_toggle <= 1'b0;
        else if (rx_valid)
            rx_toggle <= ~rx_toggle;
    end

    assign LEDR      = sw_s;
    assign LEDG[3:0] = ~key_s;
    assign LEDG[6:4] = 3'd0;
    assign LEDG[7]   = rx_toggle;
    assign LEDG[8]   = blink;

    hex7seg u_h0 (.code({1'b0, sw_s[3:0]}),   .seg(HEX0));
    hex7seg u_h1 (.code({1'b0, sw_s[7:4]}),   .seg(HEX1));
    hex7seg u_h2 (.code({1'b0, sw_s[11:8]}),  .seg(HEX2));
    hex7seg u_h3 (.code({1'b0, sw_s[15:12]}), .seg(HEX3));
    hex7seg u_h4 (.code({3'd0, sw_s[17:16]}), .seg(HEX4));
    hex7seg u_h5 (.code({1'b0, count[3:0]}),  .seg(HEX5));
    hex7seg u_h6 (.code({1'b0, count[7:4]}),  .seg(HEX6));
    hex7seg u_h7 (.code({1'b0, count[11:8]}), .seg(HEX7));

endmodule
