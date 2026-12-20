`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : de2_115_top
// Description : Top-level Terasic DE2-115 (EP4CE115F29C7) integration for the
//               Iris LinearSVC/OvR Classifier (Q4.12, 16-bit folded).
//               Supports PC UART mode (SW[0]=0) and Standalone ROM demo (SW[0]=1).
// ============================================================================
module de2_115_top #(
    parameter integer ARCH_SHARED     = 0,          // 0 = Parallel (12 MAC), 1 = Shared (4 MAC)
    parameter integer CLK_FREQ        = 50_000_000, // Board clock frequency in Hz
    parameter integer BAUD_RATE       = 115_200,    // RS-232 UART baud rate in bps
    parameter integer DEBOUNCE_CYCLES = 500_000     // 10 ms debounce at 50 MHz
) (
    input  wire       CLOCK_50, // 50 MHz oscillator input (PIN_Y2)
    input  wire [1:0] KEY,      // KEY[0] = active-low reset, KEY[1] = demo/BIST trigger
    input  wire [5:0] SW,       // SW[0]=UART/ROM, SW[3:1]=idx/lat, SW[4]=BIST, SW[5]=30/150
    input  wire       UART_RXD, // RS-232 RX input from PC
    output wire       UART_TXD, // RS-232 TX output to PC
    output wire [7:0] LEDG,     // Green status & one-hot class / BIST LEDs
    output wire [7:0] LEDR,     // Red LEDs showing inference count or BIST evaluated total
    output wire [6:0] HEX0,     // 7-segment digit 0 (class 0/1/2 or BIST ones digit)
    output wire [6:0] HEX1,     // 7-segment digit 1 ('-' or BIST tens digit)
    output wire [6:0] HEX2,     // 7-segment digit 2 ('C' or BIST hundreds digit)
    output wire [6:0] HEX3      // 7-segment digit 3 (blank or 'P'/'E'/'L' in BIST mode)
);
    `include "generated/coeffs_folded_q4_12.vh" // Include auto-generated Q4.12 weights/biases

    localparam integer DATA_W = COEFF_DATA_W;             // Feature/weight bit width (16)
    localparam integer ACC_W  = COEFF_ACC_W;              // Accumulator/score bit width (36)
    localparam integer RX_TIMEOUT_CYCLES = CLK_FREQ / 50; // 20 ms partial-frame timeout

    // ------------------------------------------------------------------------
    // Reset synchronizer (async assert on KEY[0]=0, synchronous release)
    // ------------------------------------------------------------------------
    reg [1:0] rst_sync;                                 // 2-stage reset synchronizer
    always @(posedge CLOCK_50 or negedge KEY[0]) begin
        if (!KEY[0])
            rst_sync <= 2'b00;                          // Assert active-low reset immediately
        else
            rst_sync <= {rst_sync[0], 1'b1};            // Release reset synchronously
    end
    wire rst_n = rst_sync[1];                           // Synchronized active-low reset

    // ------------------------------------------------------------------------
    // Input synchronizers for SW[5:0] and KEY[1] + KEY[1] debouncer
    // ------------------------------------------------------------------------
    reg [5:0]  sw_s1, sw_s2;                            // 2-FF synchronizer for switches
    reg        key1_s1, key1_s2;                        // 2-FF synchronizer for KEY[1]
    reg [19:0] deb_cnt;                                 // Debounce counter
    reg        key1_deb, key1_deb_prev;                 // Debounced KEY[1] and edge-detect reg

    always @(posedge CLOCK_50 or negedge rst_n) begin
        if (!rst_n) begin
            sw_s1         <= 6'd0;                      // Clear switch sync stage 1
            sw_s2         <= 6'd0;                      // Clear switch sync stage 2
            key1_s1       <= 1'b1;                      // Push-button idle state is high
            key1_s2       <= 1'b1;                      // Push-button idle state is high
            deb_cnt       <= 20'd0;                     // Clear debounce counter
            key1_deb      <= 1'b1;                      // Debounced KEY[1] idle high
            key1_deb_prev <= 1'b1;                      // Previous KEY[1] state idle high
        end else begin
            sw_s1   <= SW;                              // Sync switches stage 1
            sw_s2   <= sw_s1;                           // Sync switches stage 2
            key1_s1 <= KEY[1];                          // Sync KEY[1] stage 1
            key1_s2 <= key1_s1;                         // Sync KEY[1] stage 2

            if (key1_s2 == key1_deb) begin              // Input matches stable state
                deb_cnt <= 20'd0;                       // Reset debounce timer
            end else if (deb_cnt >= DEBOUNCE_CYCLES - 1) begin // Input stable long enough
                key1_deb <= key1_s2;                    // Update debounced state
                deb_cnt  <= 20'd0;                      // Reset debounce timer
            end else begin
                deb_cnt <= deb_cnt + 20'd1;             // Increment debounce timer
            end
            key1_deb_prev <= key1_deb;                  // Save previous state for falling-edge detect
        end
    end

    wire standalone_mode = sw_s2[0];                    // 1 = 8-sample ROM, 0 = PC UART (when SW[4]=0)
    wire [2:0] rom_idx   = sw_s2[3:1];                  // Selects 1 of 8 held-out test samples
    wire bist_show_lat   = sw_s2[3];                    // In BIST mode: 1 shows measured core latency
    wire bist_mode       = sw_s2[4];                    // 1 = On-chip BIST (zero UART cable needed)
    wire bist_test30     = sw_s2[5];                    // BIST subset: 0 = Full 150 Iris, 1 = Test 30
    wire key1_press      = (key1_deb_prev == 1'b1) && (key1_deb == 1'b0); // Falling-edge pulse

    // ------------------------------------------------------------------------
    // Standalone 8-sample held-out Iris test ROM (auto-generated)
    // ------------------------------------------------------------------------
    reg signed [DATA_W-1:0] rom_x0, rom_x1, rom_x2, rom_x3; // ROM-selected feature outputs
    `include "generated/demo_rom_q4_12.vh"              // Combinational 8-sample ROM

    // ------------------------------------------------------------------------
    // On-Chip 150-Sample / 30-Test Built-In Self-Test (BIST) ROM (M9K inferred)
    // ------------------------------------------------------------------------
    localparam [1:0] BIST_IDLE = 2'd0,                  // Waiting for KEY[1] in BIST mode
                     BIST_READ = 2'd1,                  // 1-cycle synchronous M9K ROM read
                     BIST_SEND = 2'd2,                  // Dispatch sample to real SVM core
                     BIST_WAIT = 2'd3;                  // Wait for core_valid_out and tally

    reg [1:0]  bist_state;                              // BIST FSM state
    reg [7:0]  bist_pos;                                // Current BIST sample counter (0..149 or 0..29)
    reg [7:0]  bist_limit;                              // Last sample index (149 or 29)
    reg [7:0]  bist_test_mapped;                        // Mapped Iris index for 30-sample test subset
    wire [7:0] bist_rom_addr = bist_test30 ? bist_test_mapped : bist_pos; // Active ROM address
    reg [67:0] bist_rom_word;                           // {x0, x1, x2, x3, true_lbl[1:0], ref_lbl[1:0]}
    reg [1:0]  bist_cur_true;                           // Ground-truth label of in-flight BIST sample
    reg [1:0]  bist_cur_ref;                            // Golden Q4.12 label of in-flight BIST sample
    reg [7:0]  bist_correct;                            // Running count of accurate predictions (142 or 27)
    reg [7:0]  bist_done_cnt;                           // Running count of evaluated samples (150 or 30)
    reg [7:0]  bist_lat_cycles;                         // Measured on-chip core latency (3 or 6 cycles)
    reg        bist_mismatch;                           // High if any FPGA output differs from Q4.12 ref
    reg        bist_valid;                              // High once a BIST sweep has completed
    reg        inflight_from_bist;                      // High when active core job came from BIST

    `include "generated/iris_bist_rom_q4_12.vh"         // 150-entry sync ROM + 30-entry test index map

    // ------------------------------------------------------------------------
    // UART RX & TX instances
    // ------------------------------------------------------------------------
    wire [7:0] rx_byte;                                 // Received UART byte
    wire       rx_valid;                                // 1-cycle strobe per received byte

    uart_rx #(
        .CLK_FREQ (CLK_FREQ),
        .BAUD_RATE(BAUD_RATE)
    ) u_uart_rx (
        .clk     (CLOCK_50),                            // 50 MHz system clock
        .rst_n   (rst_n),                               // Synchronized reset
        .rx_pin  (UART_RXD),                            // Board RS-232 RX pin
        .rx_data (rx_byte),                             // Output byte
        .rx_valid(rx_valid)                             // Output valid strobe
    );

    reg        tx_start;                                // 1-cycle strobe to transmit byte
    reg  [7:0] tx_data;                                 // Outgoing UART byte
    wire       tx_busy;                                 // High while UART TX is active

    uart_tx #(
        .CLK_FREQ (CLK_FREQ),
        .BAUD_RATE(BAUD_RATE)
    ) u_uart_tx (
        .clk     (CLOCK_50),                            // 50 MHz system clock
        .rst_n   (rst_n),                               // Synchronized reset
        .tx_start(tx_start),                            // Start transmit strobe
        .tx_data (tx_data),                             // Byte to send
        .tx_pin  (UART_TXD),                            // Board RS-232 TX pin
        .tx_busy (tx_busy)                              // Busy status
    );

    // ------------------------------------------------------------------------
    // UART Packet Receiver FSM (10-byte frame: 0xAA + 8 payload bytes + XOR)
    // ------------------------------------------------------------------------
    localparam [1:0] RX_WAIT_HDR = 2'd0,                // Wait for 0xAA start-of-frame header
                     RX_PAYLOAD  = 2'd1,                // Collect 8 payload bytes (4x int16)
                     RX_CHK      = 2'd2;                // Verify XOR checksum byte

    reg [1:0]  rx_state;                                // UART RX packet parser state
    reg [2:0]  rx_idx;                                  // Payload byte counter (0..7)
    reg [7:0]  rx_buf [0:7];                            // Payload byte buffer
    reg [7:0]  rx_chk_acc;                              // Running XOR checksum
    reg [23:0] rx_timeout_cnt;                          // Partial-frame timeout counter
    reg        rx_activity_led;                         // Toggles on every received byte
    reg        chk_err_flag;                            // High if last frame failed checksum

    reg                     uart_req_pending;           // Pending inference request from UART
    reg signed [DATA_W-1:0] uart_x0, uart_x1, uart_x2, uart_x3; // Unpacked UART features
    reg                     rom_req_pending;            // Pending inference request from KEY[1]

    wire                    core_ready_in;              // SVM core ready handshake
    reg                     core_valid_in;              // SVM core valid_in strobe
    reg signed [DATA_W-1:0] core_x0, core_x1, core_x2, core_x3; // Features driven to SVM core
    wire                    core_valid_out;             // SVM core valid_out strobe
    wire [1:0]              core_pred_class;            // SVM core predicted class
    wire signed [ACC_W-1:0] core_score0, core_score1, core_score2; // SVM core scores

    // ------------------------------------------------------------------------
    // Core instantiation (Parallel 12-MAC or Shared 4-MAC via ARCH_SHARED)
    // ------------------------------------------------------------------------
    generate
        if (ARCH_SHARED == 0) begin : gen_parallel      // Instantiate 12-MAC parallel core
            iris_svm_parallel #(
                .DATA_W(DATA_W), .ACC_W(ACC_W),
                .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
            ) u_core (
                .clk       (CLOCK_50),                  // System clock
                .rst_n     (rst_n),                     // Active-low reset
                .valid_in  (core_valid_in),             // Input valid
                .ready_in  (core_ready_in),             // Output ready
                .x0        (core_x0),                   // Feature 0
                .x1        (core_x1),                   // Feature 1
                .x2        (core_x2),                   // Feature 2
                .x3        (core_x3),                   // Feature 3
                .valid_out (core_valid_out),            // Output valid
                .pred_class(core_pred_class),           // Predicted class
                .score0    (core_score0),               // Class 0 score
                .score1    (core_score1),               // Class 1 score
                .score2    (core_score2)                // Class 2 score
            );
        end else begin : gen_shared4                    // Instantiate 4-MAC shared core
            iris_svm_shared4 #(
                .DATA_W(DATA_W), .ACC_W(ACC_W),
                .W0_0(W0_0), .W0_1(W0_1), .W0_2(W0_2), .W0_3(W0_3), .B0(B0),
                .W1_0(W1_0), .W1_1(W1_1), .W1_2(W1_2), .W1_3(W1_3), .B1(B1),
                .W2_0(W2_0), .W2_1(W2_1), .W2_2(W2_2), .W2_3(W2_3), .B2(B2)
            ) u_core (
                .clk       (CLOCK_50),                  // System clock
                .rst_n     (rst_n),                     // Active-low reset
                .valid_in  (core_valid_in),             // Input valid
                .ready_in  (core_ready_in),             // Output ready
                .x0        (core_x0),                   // Feature 0
                .x1        (core_x1),                   // Feature 1
                .x2        (core_x2),                   // Feature 2
                .x3        (core_x3),                   // Feature 3
                .valid_out (core_valid_out),            // Output valid
                .pred_class(core_pred_class),           // Predicted class
                .score0    (core_score0),               // Class 0 score
                .score1    (core_score1),               // Class 1 score
                .score2    (core_score2)                // Class 2 score
            );
        end
    endgenerate

    // ------------------------------------------------------------------------
    // Inference control, latency counter, and UART TX response FSM
    // ------------------------------------------------------------------------
    reg       core_inflight;                            // High while core is computing a sample
    reg       inflight_from_uart;                       // High if current sample came from UART
    reg [7:0] lat_cnt;                                  // Counts exact core cycles to valid_out

    reg [1:0] last_class;                               // Last predicted class for LED/HEX
    reg       has_result;                               // High after first completed inference
    reg [7:0] infer_count;                              // Total completed inferences (mod 256)

    // UART TX response states (4-byte frame: 0x55, class, latency, XOR)
    localparam [2:0] TX_IDLE  = 3'd0,                   // Idle, waiting for inference result
                     TX_BYTE0 = 3'd1,                   // Send header 0x55
                     TX_BYTE1 = 3'd2,                   // Send predicted class
                     TX_BYTE2 = 3'd3,                   // Send core latency cycle count
                     TX_BYTE3 = 3'd4,                   // Send XOR checksum
                     TX_WAIT  = 3'd5;                   // Wait for final byte TX completion

    reg [2:0] tx_state;                                 // Current UART TX FSM state
    reg [7:0] resp_class;                               // Latched class byte for TX
    reg [7:0] resp_lat;                                 // Latched latency byte for TX
    reg [7:0] resp_chk;                                 // Latched checksum byte for TX

    integer k;                                          // Loop index for buffer reset

    // Main synchronous control logic
    always @(posedge CLOCK_50 or negedge rst_n) begin
        if (!rst_n) begin
            rx_state         <= RX_WAIT_HDR;            // Reset RX parser
            rx_idx           <= 3'd0;                   // Clear payload index
            rx_chk_acc       <= 8'd0;                   // Clear XOR checksum
            rx_timeout_cnt   <= 24'd0;                  // Clear timeout counter
            rx_activity_led  <= 1'b0;                   // Turn off RX activity LED
            chk_err_flag     <= 1'b0;                   // Clear checksum error flag
            for (k = 0; k < 8; k = k + 1) rx_buf[k] <= 8'd0; // Clear RX payload buffer

            uart_req_pending <= 1'b0;                   // Clear UART request
            uart_x0          <= 0; uart_x1 <= 0; uart_x2 <= 0; uart_x3 <= 0; // Clear UART features
            rom_req_pending  <= 1'b0;                   // Clear ROM request

            core_valid_in      <= 1'b0;                 // Clear core valid_in
            core_x0            <= 0; core_x1 <= 0; core_x2 <= 0; core_x3 <= 0; // Clear core inputs
            core_inflight      <= 1'b0;                 // Clear in-flight flag
            inflight_from_uart <= 1'b0;                 // Clear UART source flag
            inflight_from_bist <= 1'b0;                 // Clear BIST source flag
            lat_cnt            <= 8'd0;                 // Clear latency counter

            bist_state      <= BIST_IDLE;               // Reset BIST FSM
            bist_pos        <= 8'd0;                    // Clear BIST sample pointer
            bist_limit      <= 8'd149;                  // Default limit = 150 samples
            bist_cur_true   <= 2'd0;                    // Clear latched true label
            bist_cur_ref    <= 2'd0;                    // Clear latched ref label
            bist_correct    <= 8'd0;                    // Clear accurate prediction counter
            bist_done_cnt   <= 8'd0;                    // Clear evaluated sample counter
            bist_lat_cycles <= 8'd0;                    // Clear measured BIST core latency
            bist_mismatch   <= 1'b0;                    // Clear RTL mismatch flag
            bist_valid      <= 1'b0;                    // Clear BIST done flag

            last_class  <= 2'd0;                        // Reset displayed class
            has_result  <= 1'b0;                        // No result yet
            infer_count <= 8'd0;                        // Reset inference counter

            tx_state   <= TX_IDLE;                      // Reset TX FSM
            tx_start   <= 1'b0;                         // Clear TX start strobe
            tx_data    <= 8'd0;                         // Clear TX data
            resp_class <= 8'd0;                         // Clear TX class byte
            resp_lat   <= 8'd0;                         // Clear TX latency byte
            resp_chk   <= 8'd0;                         // Clear TX checksum byte
        end else begin
            core_valid_in <= 1'b0;                      // Default 1-cycle strobe low
            tx_start      <= 1'b0;                      // Default 1-cycle strobe low

            // --- UART RX packet parser ---
            if (rx_valid) begin
                rx_activity_led <= ~rx_activity_led;    // Toggle activity LED on each byte
                rx_timeout_cnt  <= 24'd0;               // Reset inter-byte timeout
                case (rx_state)
                    RX_WAIT_HDR: begin
                        if (rx_byte == 8'hAA) begin     // Found frame header 0xAA
                            rx_idx     <= 3'd0;         // Start at payload byte 0
                            rx_chk_acc <= 8'd0;         // Reset XOR accumulator
                            rx_state   <= RX_PAYLOAD;   // Advance to payload state
                        end
                    end

                    RX_PAYLOAD: begin
                        rx_buf[rx_idx] <= rx_byte;      // Store payload byte
                        rx_chk_acc     <= rx_chk_acc ^ rx_byte; // Update XOR checksum
                        if (rx_idx == 3'd7) begin       // Collected all 8 payload bytes
                            rx_state <= RX_CHK;         // Next byte is checksum
                        end else begin
                            rx_idx <= rx_idx + 3'd1;    // Advance payload index
                        end
                    end

                    RX_CHK: begin
                        if (rx_byte == rx_chk_acc) begin // Checksum matches
                            uart_x0          <= {rx_buf[0], rx_buf[1]}; // Unpack big-endian x0
                            uart_x1          <= {rx_buf[2], rx_buf[3]}; // Unpack big-endian x1
                            uart_x2          <= {rx_buf[4], rx_buf[5]}; // Unpack big-endian x2
                            uart_x3          <= {rx_buf[6], rx_buf[7]}; // Unpack big-endian x3
                            uart_req_pending <= 1'b1;   // Flag pending UART inference
                            chk_err_flag     <= 1'b0;   // Clear error flag
                        end else begin
                            chk_err_flag <= 1'b1;       // Flag bad checksum on LEDG[7]
                        end
                        rx_state <= RX_WAIT_HDR;        // Return to header search
                    end

                    default: rx_state <= RX_WAIT_HDR;   // Safe recovery
                endcase
            end else if (rx_state != RX_WAIT_HDR) begin
                if (rx_timeout_cnt >= RX_TIMEOUT_CYCLES - 1) begin // Abort stale partial frame
                    rx_state       <= RX_WAIT_HDR;      // Reset parser to IDLE
                    rx_timeout_cnt <= 24'd0;            // Reset timeout counter
                end else begin
                    rx_timeout_cnt <= rx_timeout_cnt + 24'd1; // Increment timeout counter
                end
            end

            // Capture KEY[1] trigger in 8-sample standalone ROM mode (only when BIST is off)
            if (!bist_mode && standalone_mode && key1_press) begin
                rom_req_pending <= 1'b1;                // Flag pending 8-ROM inference
            end

            // --- On-Chip 150-Sample / 30-Test BIST Controller (SW[4] = 1) ---
            case (bist_state)
                BIST_IDLE: begin
                    if (bist_mode && key1_press && !core_inflight) begin // Start full BIST sweep
                        bist_pos        <= 8'd0;        // Start at sample 0
                        bist_limit      <= bist_test30 ? 8'd29 : 8'd149; // 30 test or 150 full Iris
                        bist_correct    <= 8'd0;        // Zero accuracy counter
                        bist_done_cnt   <= 8'd0;        // Zero evaluated sample counter
                        bist_mismatch   <= 1'b0;        // Clear mismatch flag
                        bist_valid      <= 1'b0;        // Mark sweep in progress
                        bist_state      <= BIST_READ;   // Read entry 0 from M9K ROM
                    end
                end
                BIST_READ: begin
                    bist_state <= BIST_SEND;            // Synchronous ROM word is valid next cycle
                end
                BIST_SEND: begin
                    if (!core_inflight && core_ready_in && !core_valid_in) begin
                        core_x0            <= bist_rom_word[67:52]; // Drive BIST feature 0 (Q4.12)
                        core_x1            <= bist_rom_word[51:36]; // Drive BIST feature 1 (Q4.12)
                        core_x2            <= bist_rom_word[35:20]; // Drive BIST feature 2 (Q4.12)
                        core_x3            <= bist_rom_word[19:4];  // Drive BIST feature 3 (Q4.12)
                        bist_cur_true      <= bist_rom_word[3:2];   // Latch ground-truth label
                        bist_cur_ref       <= bist_rom_word[1:0];   // Latch golden Q4.12 label
                        core_valid_in      <= 1'b1;                 // Pulse SVM core valid_in
                        core_inflight      <= 1'b1;                 // Mark SVM core busy
                        inflight_from_uart <= 1'b0;                 // Source is BIST, not UART
                        inflight_from_bist <= 1'b1;                 // Tag result for BIST tally
                        lat_cnt            <= 8'd0;                 // Start hardware cycle timer
                        bist_state         <= BIST_WAIT;            // Wait for core_valid_out
                    end
                end
                BIST_WAIT: begin
                    // Transition handled when core_valid_out asserts below
                end
                default: bist_state <= BIST_IDLE;       // Safe FSM recovery
            endcase

            // --- Dispatch one normal request (UART or 8-ROM) when BIST is idle ---
            if (!bist_mode && (bist_state == BIST_IDLE) && !core_inflight && core_ready_in && !core_valid_in) begin
                if (!standalone_mode && uart_req_pending && (tx_state == TX_IDLE)) begin
                    core_x0            <= uart_x0;      // Drive UART feature 0
                    core_x1            <= uart_x1;      // Drive UART feature 1
                    core_x2            <= uart_x2;      // Drive UART feature 2
                    core_x3            <= uart_x3;      // Drive UART feature 3
                    core_valid_in      <= 1'b1;         // Pulse valid_in
                    uart_req_pending   <= 1'b0;         // Clear pending flag
                    core_inflight      <= 1'b1;         // Mark core busy
                    inflight_from_uart <= 1'b1;         // Remember response goes to UART
                    inflight_from_bist <= 1'b0;         // Not from BIST
                    lat_cnt            <= 8'd0;         // Start cycle counter
                end else if (standalone_mode && rom_req_pending) begin
                    core_x0            <= rom_x0;       // Drive ROM feature 0
                    core_x1            <= rom_x1;       // Drive ROM feature 1
                    core_x2            <= rom_x2;       // Drive ROM feature 2
                    core_x3            <= rom_x3;       // Drive ROM feature 3
                    core_valid_in      <= 1'b1;         // Pulse valid_in
                    rom_req_pending    <= 1'b0;         // Clear pending flag
                    core_inflight      <= 1'b1;         // Mark core busy
                    inflight_from_uart <= 1'b0;         // No UART reply in standalone mode
                    inflight_from_bist <= 1'b0;         // Not from BIST
                    lat_cnt            <= 8'd0;         // Start cycle counter
                end
            end

            // --- Measure core latency and latch result ---
            if (core_inflight) begin
                if (core_valid_out) begin               // Core finished inference
                    core_inflight <= 1'b0;              // Core is now free
                    last_class    <= core_pred_class;   // Save predicted class for display

                    if (inflight_from_bist) begin       // Tally On-Chip BIST sample
                        inflight_from_bist <= 1'b0;     // Clear BIST in-flight flag
                        bist_lat_cycles    <= lat_cnt;  // Save exact on-chip core cycle count
                        bist_done_cnt      <= bist_done_cnt + 8'd1; // Count evaluated samples
                        if (core_pred_class == bist_cur_true) begin
                            bist_correct <= bist_correct + 8'd1;    // Count correct classifications
                        end
                        if (core_pred_class != bist_cur_ref) begin
                            bist_mismatch <= 1'b1;                  // Flag any Q4.12 RTL mismatch
                        end
                        if (bist_pos == bist_limit) begin           // Sweep finished
                            bist_valid <= 1'b1;                     // Enable BIST display
                            bist_state <= BIST_IDLE;                // Return to idle
                        end else begin
                            bist_pos   <= bist_pos + 8'd1;          // Advance to next sample
                            bist_state <= BIST_READ;                // Fetch next M9K ROM word
                        end
                    end else begin                      // Normal UART or 8-ROM completion
                        has_result  <= 1'b1;            // Mark valid result available
                        infer_count <= infer_count + 8'd1; // Increment completed counter
                        if (inflight_from_uart) begin   // Trigger 4-byte UART response
                            resp_class <= {6'd0, core_pred_class}; // Zero-extend class to 8 bits
                            resp_lat   <= lat_cnt;      // Capture exact core cycle count
                            resp_chk   <= {6'd0, core_pred_class} ^ lat_cnt; // Compute XOR checksum
                            tx_state   <= TX_BYTE0;     // Start TX sequence
                        end
                    end
                end else if (lat_cnt < 8'hFF) begin     // Saturate counter at 255
                    lat_cnt <= lat_cnt + 8'd1;          // Increment cycle counter
                end
            end

            // --- UART TX 4-byte response FSM ---
            case (tx_state)
                TX_IDLE: begin
                    // Wait for next inference response
                end
                TX_BYTE0: begin
                    if (!tx_busy && !tx_start) begin
                        tx_data  <= 8'h55;              // Send response header 0x55
                        tx_start <= 1'b1;               // Trigger UART TX
                        tx_state <= TX_BYTE1;           // Advance to class byte
                    end
                end
                TX_BYTE1: begin
                    if (!tx_busy && !tx_start) begin
                        tx_data  <= resp_class;         // Send predicted class byte
                        tx_start <= 1'b1;               // Trigger UART TX
                        tx_state <= TX_BYTE2;           // Advance to latency byte
                    end
                end
                TX_BYTE2: begin
                    if (!tx_busy && !tx_start) begin
                        tx_data  <= resp_lat;           // Send core latency cycles byte
                        tx_start <= 1'b1;               // Trigger UART TX
                        tx_state <= TX_BYTE3;           // Advance to checksum byte
                    end
                end
                TX_BYTE3: begin
                    if (!tx_busy && !tx_start) begin
                        tx_data  <= resp_chk;           // Send XOR checksum byte
                        tx_start <= 1'b1;               // Trigger UART TX
                        tx_state <= TX_WAIT;            // Wait for TX completion
                    end
                end
                TX_WAIT: begin
                    if (!tx_busy && !tx_start) begin
                        tx_state <= TX_IDLE;            // Response complete
                    end
                end
                default: tx_state <= TX_IDLE;           // Safe recovery
            endcase
        end
    end

    // ------------------------------------------------------------------------
    // Binary-to-Decimal splitter for bist_correct (0..150 -> hundreds/tens/ones)
    // ------------------------------------------------------------------------
    wire [4:0] bist_hundreds = (bist_correct >= 8'd100) ? 5'd1 : 5'd0; // Hundreds digit (0 or 1)
    wire [7:0] bist_rem100   = (bist_correct >= 8'd100) ? (bist_correct - 8'd100) : bist_correct;
    reg  [4:0] bist_tens;                               // Tens digit (0..9)
    reg  [4:0] bist_ones;                               // Ones digit (0..9)
    always @(*) begin
        if      (bist_rem100 >= 8'd90) begin bist_tens = 5'd9; bist_ones = bist_rem100 - 8'd90; end
        else if (bist_rem100 >= 8'd80) begin bist_tens = 5'd8; bist_ones = bist_rem100 - 8'd80; end
        else if (bist_rem100 >= 8'd70) begin bist_tens = 5'd7; bist_ones = bist_rem100 - 8'd70; end
        else if (bist_rem100 >= 8'd60) begin bist_tens = 5'd6; bist_ones = bist_rem100 - 8'd60; end
        else if (bist_rem100 >= 8'd50) begin bist_tens = 5'd5; bist_ones = bist_rem100 - 8'd50; end
        else if (bist_rem100 >= 8'd40) begin bist_tens = 5'd4; bist_ones = bist_rem100 - 8'd40; end
        else if (bist_rem100 >= 8'd30) begin bist_tens = 5'd3; bist_ones = bist_rem100 - 8'd30; end
        else if (bist_rem100 >= 8'd20) begin bist_tens = 5'd2; bist_ones = bist_rem100 - 8'd20; end
        else if (bist_rem100 >= 8'd10) begin bist_tens = 5'd1; bist_ones = bist_rem100 - 8'd10; end
        else                           begin bist_tens = 5'd0; bist_ones = bist_rem100[4:0];    end
    end

    // ------------------------------------------------------------------------
    // Board Local Display Outputs (LEDG, LEDR, HEX3..HEX0)
    // ------------------------------------------------------------------------
    assign LEDG[0] = bist_mode ? (bist_valid && !bist_mismatch) : (has_result && (last_class == 2'd0));
    assign LEDG[1] = bist_mode ? (bist_valid &&  bist_mismatch) : (has_result && (last_class == 2'd1));
    assign LEDG[2] = bist_mode ? (bist_state != BIST_IDLE)      : (has_result && (last_class == 2'd2));
    assign LEDG[3] = bist_mode ? bist_valid                     : has_result;
    assign LEDG[4] = (ARCH_SHARED != 0);                         // 1 = Shared-4 core, 0 = Parallel
    assign LEDG[5] = bist_mode ? 1'b1 : standalone_mode;         // 1 = BIST or Standalone ROM
    assign LEDG[6] = bist_mode ? bist_test30 : rx_activity_led;  // BIST 30/150 flag or UART RX toggle
    assign LEDG[7] = chk_err_flag;                               // UART checksum error indicator

    assign LEDR    = bist_mode ? bist_done_cnt : infer_count;    // 150/30 in BIST or inference count

    // Drive HEX3..HEX0:
    //   Normal mode (SW[4]=0): "  C - 0/1/2" (valid) or "  - - -" (idle)
    //   BIST mode   (SW[4]=1): "P 1 4 2" (150) / "P 0 2 7" (30), or "L - 0 3/6" when SW[3]=1
    reg [4:0] hex3_code, hex2_code, hex1_code, hex0_code;
    always @(*) begin
        if (bist_mode) begin
            if (!bist_valid) begin
                hex3_code = 5'd16;                               // '-' (idle BIST)
                hex2_code = 5'd16;                               // '-'
                hex1_code = 5'd16;                               // '-'
                hex0_code = 5'd16;                               // '-'
            end else if (bist_show_lat) begin
                hex3_code = 5'd18;                               // 'L' (measured hardware latency)
                hex2_code = 5'd16;                               // '-'
                hex1_code = 5'd0;                                // '0'
                hex0_code = {1'b0, bist_lat_cycles[3:0]};        // '3' (Parallel) or '6' (Shared-4)
            end else begin
                hex3_code = bist_mismatch ? 5'd14 : 5'd17;       // 'P' (0 RTL mismatches) or 'E'
                hex2_code = bist_hundreds;                       // Hundreds digit (1 or 0)
                hex1_code = bist_tens;                           // Tens digit (4 or 2)
                hex0_code = bist_ones;                           // Ones digit (2 or 7)
            end
        end else begin
            hex3_code = 5'd31;                                   // Blank in normal mode
            hex2_code = has_result ? 5'd12 : 5'd16;              // 'C' or '-'
            hex1_code = 5'd16;                                   // '-'
            hex0_code = has_result ? {3'd0, last_class} : 5'd16; // Class digit 0/1/2 or '-'
        end
    end

    hex7seg u_hex0 (.code(hex0_code), .seg(HEX0));               // 7-seg decoder for HEX0
    hex7seg u_hex1 (.code(hex1_code), .seg(HEX1));               // 7-seg decoder for HEX1
    hex7seg u_hex2 (.code(hex2_code), .seg(HEX2));               // 7-seg decoder for HEX2
    hex7seg u_hex3 (.code(hex3_code), .seg(HEX3));               // 7-seg decoder for HEX3
endmodule
