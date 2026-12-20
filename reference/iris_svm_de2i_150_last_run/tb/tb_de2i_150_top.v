`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Testbench   : tb_de2i_150_top
// Description : End-to-end self-checking verification of de2i_150_top covering:
//                 1) Standalone ROM demo mode (SW[0]=1, SW[3:1]=0..7, KEY[1])
//                 2) Corrupted UART checksum frame rejection (LEDG[7]=1)
//                 3) 30 UART Iris inference frames checking class, checksum,
//                    core latency cycles, LEDG, and HEX0..HEX2.
// ============================================================================
module tb_de2i_150_top;
    parameter integer ARCH_SHARED = 0; // 0=parallel (lat=3), 1=shared4 (lat=6)

    localparam integer CLK_FREQ     = 50_000_000;            // 50 MHz clock
    localparam integer BAUD_RATE    = 2_500_000;             // Fast sim baud (20 clks/bit)
    localparam integer CLKS_PER_BIT = CLK_FREQ / BAUD_RATE;  // Cycles per UART bit
    localparam integer EXP_LAT      = (ARCH_SHARED == 0) ? 3 : 6; // Expected core latency
    localparam integer NUM_VECS     = 166;                   // Total vectors in .mem

    reg        CLOCK_50; // 50 MHz board clock
    reg  [1:0] KEY;      // Push-buttons KEY[1:0]
    reg  [5:0] SW;       // Slide switches SW[5:0]
    reg        UART_RXD; // UART RX line driven by testbench
    wire       UART_TXD; // UART TX line driven by DUT
    wire [7:0] LEDG;     // Green LEDs
    wire [7:0] LEDR;     // Red LEDs
    wire [6:0] HEX0, HEX1, HEX2, HEX3; // 7-segment display outputs

    // Generate 50 MHz clock
    initial CLOCK_50 = 1'b0;
    always #10 CLOCK_50 = ~CLOCK_50;

    // Instantiate DE2i-150 top-level design with short debounce for fast simulation
    de2i_150_top #(
        .ARCH_SHARED    (ARCH_SHARED),
        .CLK_FREQ       (CLK_FREQ),
        .BAUD_RATE      (BAUD_RATE),
        .DEBOUNCE_CYCLES(4)
    ) u_top (
        .CLOCK_50(CLOCK_50), // Board clock
        .KEY     (KEY),      // Push-buttons
        .SW      (SW),       // Slide switches
        .UART_RXD(UART_RXD), // UART RX
        .UART_TXD(UART_TXD), // UART TX
        .LEDG    (LEDG),     // Green LEDs
        .LEDR    (LEDR),     // Red LEDs
        .HEX0    (HEX0),     // 7-seg digit 0
        .HEX1    (HEX1),     // 7-seg digit 1
        .HEX2    (HEX2),     // 7-seg digit 2
        .HEX3    (HEX3)      // 7-seg digit 3 (BIST status)
    );

    // Vector storage for Q4.12 folded test vectors
    reg signed [15:0] vec_x0 [0:NUM_VECS-1]; // Feature 0
    reg signed [15:0] vec_x1 [0:NUM_VECS-1]; // Feature 1
    reg signed [15:0] vec_x2 [0:NUM_VECS-1]; // Feature 2
    reg signed [15:0] vec_x3 [0:NUM_VECS-1]; // Feature 3
    reg signed [35:0] vec_s0 [0:NUM_VECS-1]; // Expected score 0
    reg signed [35:0] vec_s1 [0:NUM_VECS-1]; // Expected score 1
    reg signed [35:0] vec_s2 [0:NUM_VECS-1]; // Expected score 2
    reg [1:0]         vec_cl [0:NUM_VECS-1]; // Expected class

    // Bit-bang 1 byte (8N1) onto UART_RXD
    task uart_send_byte;
        input [7:0] b;                       // Byte to send
        integer bi;                          // Bit index
        begin
            UART_RXD = 1'b0;                 // Drive start bit
            repeat (CLKS_PER_BIT) @(posedge CLOCK_50);
            for (bi = 0; bi < 8; bi = bi + 1) begin // Drive 8 data bits LSB-first
                UART_RXD = b[bi];
                repeat (CLKS_PER_BIT) @(posedge CLOCK_50);
            end
            UART_RXD = 1'b1;                 // Drive stop bit
            repeat (CLKS_PER_BIT) @(posedge CLOCK_50);
        end
    endtask

    // Receive 1 byte (8N1) from UART_TXD
    task uart_recv_byte;
        output [7:0] b;                      // Received byte
        integer bi, timeout;                 // Bit index & timeout counter
        begin
            timeout = 0;
            while (UART_TXD === 1'b1 && timeout < CLKS_PER_BIT * 200) begin // Wait for start bit
                @(posedge CLOCK_50);
                timeout = timeout + 1;
            end
            if (UART_TXD !== 1'b0) begin
                $display("ERROR: UART TX receive timeout!");
                b = 8'hFF;
            end else begin
                repeat (CLKS_PER_BIT / 2) @(posedge CLOCK_50); // Center of start bit
                for (bi = 0; bi < 8; bi = bi + 1) begin       // Sample 8 data bits
                    repeat (CLKS_PER_BIT) @(posedge CLOCK_50);
                    b[bi] = UART_TXD;
                end
                repeat (CLKS_PER_BIT) @(posedge CLOCK_50);     // Wait stop bit
            end
        end
    endtask

    // Compute expected active-low 7-segment pattern for class 0, 1, or 2
    function [6:0] expected_hex_digit;
        input [1:0] cls;
        begin
            case (cls)
                2'd0: expected_hex_digit = 7'b100_0000; // '0'
                2'd1: expected_hex_digit = 7'b111_1001; // '1'
                2'd2: expected_hex_digit = 7'b010_0100; // '2'
                default: expected_hex_digit = 7'b111_1111; // Blank
            endcase
        end
    endfunction

    integer fd, rc, idx, slot, errors;       // File & test counters
    reg [3:0] tmp_cl;                        // Temp class nibble
    reg [7:0] chk, r0, r1, r2, r3;           // UART checksum & response bytes
    reg [15:0] ux0, ux1, ux2, ux3;           // Unsigned 16-bit feature holders
    reg [1023:0] vec_path;                   // Vector file path
    reg [1023:0] vcd_path;                   // VCD dump path
    integer rom_checked;                     // Standalone ROM test count
    integer uart_checked;                    // UART inference test count

    // Main verification sequence
    initial begin
        if ($value$plusargs("VCD=%s", vcd_path)) begin // Enable VCD if requested
            $dumpfile(vcd_path);
            $dumpvars(0, tb_de2i_150_top);
        end
        if (!$value$plusargs("VEC=%s", vec_path))
            vec_path = "vectors/vectors_folded_q4_12.mem";

        fd = $fopen(vec_path, "r");          // Load Q4.12 vectors
        if (fd == 0) begin
            $display("FATAL: Cannot open %0s", vec_path);
            $finish;
        end
        for (idx = 0; idx < NUM_VECS; idx = idx + 1) begin
            rc = $fscanf(fd, "%h %h %h %h %h %h %h %h\n",
                         vec_x0[idx], vec_x1[idx], vec_x2[idx], vec_x3[idx],
                         vec_s0[idx], vec_s1[idx], vec_s2[idx], tmp_cl);
            vec_cl[idx] = tmp_cl[1:0];
        end
        $fclose(fd);

        errors       = 0;
        rom_checked  = 0;
        uart_checked = 0;

        KEY      = 2'b10;                    // Assert KEY[0]=0 reset, KEY[1]=1 idle
        SW       = 6'b000000;                // Default UART mode
        UART_RXD = 1'b1;                     // Idle UART RX high

        repeat (10) @(posedge CLOCK_50);
        KEY[0] = 1'b1;                       // Release reset
        repeat (10) @(posedge CLOCK_50);

        // Verify idle display shows "- - -" and LEDR == 0
        if (HEX2 !== 7'b011_1111 || HEX1 !== 7'b011_1111 || HEX0 !== 7'b011_1111 || LEDR !== 8'd0) begin
            $display("ERROR: Idle display/counter wrong after reset (HEX=%b,%b,%b LEDR=%0d)", HEX2, HEX1, HEX0, LEDR);
            errors = errors + 1;
        end

        // TEST 1: Standalone ROM Demo Mode (SW[4]=0, SW[0]=1, SW[3:1]=0..7, press KEY[1])
        for (slot = 0; slot < 8; slot = slot + 1) begin
            SW = {2'b00, slot[2:0], 1'b1};   // Select ROM slot and standalone mode
            repeat (10) @(posedge CLOCK_50);
            KEY[1] = 1'b0;                   // Press KEY[1]
            repeat (12) @(posedge CLOCK_50);
            KEY[1] = 1'b1;                   // Release KEY[1]
            repeat (30) @(posedge CLOCK_50);

            if (LEDR !== (slot + 1)) begin   // Verify inference counter incremented
                $display("ERROR: ROM slot %0d LEDR=%0d expected %0d", slot, LEDR, slot + 1);
                errors = errors + 1;
            end
            if (HEX2 !== 7'b100_0110 || HEX1 !== 7'b011_1111 || LEDG[3] !== 1'b1) begin
                $display("ERROR: ROM slot %0d HEX2/HEX1/LEDG[3] invalid", slot);
                errors = errors + 1;
            end
            rom_checked = rom_checked + 1;
        end

        // Reset before UART tests
        KEY[0] = 1'b0;
        SW     = 6'b000000;                  // Switch to PC UART mode
        repeat (10) @(posedge CLOCK_50);
        KEY[0] = 1'b1;
        repeat (10) @(posedge CLOCK_50);

        // TEST 2: Corrupted UART checksum frame must be rejected (LEDG[7]=1, LEDR=0)
        uart_send_byte(8'hAA);
        uart_send_byte(8'h12); uart_send_byte(8'h34);
        uart_send_byte(8'h56); uart_send_byte(8'h78);
        uart_send_byte(8'h9A); uart_send_byte(8'hBC);
        uart_send_byte(8'hDE); uart_send_byte(8'hF0);
        uart_send_byte(8'hFF);               // Wrong checksum byte
        repeat (40) @(posedge CLOCK_50);
        if (LEDG[7] !== 1'b1 || LEDR !== 8'd0) begin
            $display("ERROR: Bad checksum not flagged or triggered inference (LEDG[7]=%b LEDR=%0d)", LEDG[7], LEDR);
            errors = errors + 1;
        end

        // TEST 3: End-to-end UART inference across 30 diverse Iris samples
        for (idx = 0; idx < 150; idx = idx + 5) begin
            ux0 = vec_x0[idx]; ux1 = vec_x1[idx]; ux2 = vec_x2[idx]; ux3 = vec_x3[idx];
            chk = ux0[15:8] ^ ux0[7:0] ^ ux1[15:8] ^ ux1[7:0] ^
                  ux2[15:8] ^ ux2[7:0] ^ ux3[15:8] ^ ux3[7:0]; // XOR checksum

            uart_send_byte(8'hAA);           // Header byte
            uart_send_byte(ux0[15:8]); uart_send_byte(ux0[7:0]); // Feature 0
            uart_send_byte(ux1[15:8]); uart_send_byte(ux1[7:0]); // Feature 1
            uart_send_byte(ux2[15:8]); uart_send_byte(ux2[7:0]); // Feature 2
            uart_send_byte(ux3[15:8]); uart_send_byte(ux3[7:0]); // Feature 3
            uart_send_byte(chk);             // Checksum byte

            uart_recv_byte(r0);              // Receive response header (0x55)
            uart_recv_byte(r1);              // Receive predicted class
            uart_recv_byte(r2);              // Receive measured core latency cycles
            uart_recv_byte(r3);              // Receive response XOR checksum

            if (r0 !== 8'h55) begin
                $display("ERROR [sample %0d]: UART resp header=0x%02x expected 0x55", idx, r0);
                errors = errors + 1;
            end
            if (r1[1:0] !== vec_cl[idx]) begin
                $display("ERROR [sample %0d]: UART pred=%0d expected %0d", idx, r1[1:0], vec_cl[idx]);
                errors = errors + 1;
            end
            if (r2 !== EXP_LAT[7:0]) begin
                $display("ERROR [sample %0d]: UART reported latency=%0d expected %0d", idx, r2, EXP_LAT);
                errors = errors + 1;
            end
            if (r3 !== (r1 ^ r2)) begin
                $display("ERROR [sample %0d]: UART resp checksum=0x%02x expected 0x%02x", idx, r3, (r1 ^ r2));
                errors = errors + 1;
            end
            if (HEX0 !== expected_hex_digit(vec_cl[idx])) begin
                $display("ERROR [sample %0d]: HEX0=%b mismatch for class %0d", idx, HEX0, vec_cl[idx]);
                errors = errors + 1;
            end
            if (LEDG[2:0] !== (3'b001 << vec_cl[idx])) begin
                $display("ERROR [sample %0d]: LEDG[2:0]=%b mismatch for class %0d", idx, LEDG[2:0], vec_cl[idx]);
                errors = errors + 1;
            end
            uart_checked = uart_checked + 1;
        end

        // TEST 4: Zero-Cable On-Chip BIST — Full 150 UCI Iris Dataset (SW[4]=1, SW[5]=0)
        SW = 6'b010000;                      // Select BIST Full-150 mode
        repeat (10) @(posedge CLOCK_50);
        KEY[1] = 1'b0;                       // Press KEY[1] to launch 150-sample sweep
        repeat (12) @(posedge CLOCK_50);
        KEY[1] = 1'b1;                       // Release KEY[1]
        repeat (1600) @(posedge CLOCK_50);   // Allow ample cycles for all 150 inferences

        if (LEDG[3] !== 1'b1 || LEDG[0] !== 1'b1 || LEDR !== 8'd150) begin
            $display("ERROR [BIST-150]: LEDG[3]=%b LEDG[0]=%b LEDR=%0d (expected 1, 1, 150)", LEDG[3], LEDG[0], LEDR);
            errors = errors + 1;
        end
        // Expect HEX3..HEX0 = "P 1 4 2" (142/150 = 94.67%, 0 RTL mismatches)
        if (HEX3 !== 7'b000_1100 || HEX2 !== 7'b111_1001 || HEX1 !== 7'b001_1001 || HEX0 !== 7'b010_0100) begin
            $display("ERROR [BIST-150]: HEX3..0=%b_%b_%b_%b expected P 1 4 2", HEX3, HEX2, HEX1, HEX0);
            errors = errors + 1;
        end
        // Verify hardware latency display view (SW[3]=1 -> "L - 0 3" or "L - 0 6")
        SW = 6'b011000;                      // Enable BIST latency view
        repeat (6) @(posedge CLOCK_50);
        if (HEX3 !== 7'b100_0111 || HEX2 !== 7'b011_1111 || HEX1 !== 7'b100_0000 ||
            HEX0 !== ((ARCH_SHARED == 0) ? 7'b011_0000 : 7'b000_0010)) begin
            $display("ERROR [BIST-LAT]: HEX3..0=%b_%b_%b_%b expected L - 0 %0d", HEX3, HEX2, HEX1, HEX0, EXP_LAT);
            errors = errors + 1;
        end

        // TEST 5: Zero-Cable On-Chip BIST — Held-Out 30 Test Set (SW[4]=1, SW[5]=1)
        SW = 6'b110000;                      // Select BIST Test-30 mode
        repeat (10) @(posedge CLOCK_50);
        KEY[1] = 1'b0;                       // Press KEY[1] to launch 30-sample sweep
        repeat (12) @(posedge CLOCK_50);
        KEY[1] = 1'b1;                       // Release KEY[1]
        repeat (400) @(posedge CLOCK_50);    // Allow ample cycles for all 30 inferences

        if (LEDG[3] !== 1'b1 || LEDG[0] !== 1'b1 || LEDR !== 8'd30) begin
            $display("ERROR [BIST-30]: LEDG[3]=%b LEDG[0]=%b LEDR=%0d (expected 1, 1, 30)", LEDG[3], LEDG[0], LEDR);
            errors = errors + 1;
        end
        // Expect HEX3..HEX0 = "P 0 2 7" (27/30 = 90.00%, 0 RTL mismatches)
        if (HEX3 !== 7'b000_1100 || HEX2 !== 7'b100_0000 || HEX1 !== 7'b010_0100 || HEX0 !== 7'b111_1000) begin
            $display("ERROR [BIST-30]: HEX3..0=%b_%b_%b_%b expected P 0 2 7", HEX3, HEX2, HEX1, HEX0);
            errors = errors + 1;
        end

        // Print final top-level verdict
        $display("================================================================");
        $display("de2i_150_top ARCH_SHARED=%0d | ROM_CHECKED=%0d | UART_CHECKED=%0d | BIST=150+30 | EXP_LAT=%0d | ERRORS=%0d",
                 ARCH_SHARED, rom_checked, uart_checked, EXP_LAT, errors);
        if (errors == 0 && rom_checked == 8 && uart_checked == 30)
            $display("TB_TOP_VERDICT: PASS");
        else
            $display("TB_TOP_VERDICT: FAIL");
        $display("================================================================");
        $finish;
    end
endmodule
