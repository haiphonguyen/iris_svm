`timescale 1ns / 1ps // Simulation time unit = 1 ns, precision = 1 ps
// ============================================================================
// Module      : de2i_150_top
// Description : Top-level Terasic DE2i-150 (Cyclone IV GX EP4CGX150DF31C7)
//               wrapper for the Iris LinearSVC/OvR Classifier (Q4.12 folded).
//               All board peripherals (50 MHz clock, active-low KEY[1:0],
//               active-high SW[3:0]/LEDG/LEDR, active-low HEX0..HEX2, and
//               ZT3232 RS-232 UART) share identical logic polarities with
//               DE2-115; board-specific pins are mapped in de2i_150_iris_svm.qsf.
// ============================================================================
module de2i_150_top #(
    parameter integer ARCH_SHARED     = 0,          // 0 = Parallel (12 MAC), 1 = Shared (4 MAC)
    parameter integer CLK_FREQ        = 50_000_000, // Board 50 MHz oscillator frequency (PIN_AJ16)
    parameter integer BAUD_RATE       = 115_200,    // RS-232 ZT3232 UART baud rate in bps
    parameter integer DEBOUNCE_CYCLES = 500_000     // 10 ms KEY[1] debounce at 50 MHz
) (
    input  wire       CLOCK_50, // 50 MHz oscillator input (PIN_AJ16, 3.3-V LVTTL)
    input  wire [1:0] KEY,      // Active-low push-buttons: KEY[0]=reset, KEY[1]=demo/BIST trigger
    input  wire [5:0] SW,       // SW[0]=UART/ROM, SW[3:1]=idx/lat, SW[4]=BIST, SW[5]=30/150
    input  wire       UART_RXD, // RS-232 RX input from PC (PIN_B27, 3.3-V LVTTL)
    output wire       UART_TXD, // RS-232 TX output to PC (PIN_H24, 3.3-V LVTTL)
    output wire [7:0] LEDG,     // Green status & one-hot class / BIST LEDs (2.5 V)
    output wire [7:0] LEDR,     // Red inference counter / BIST total LEDs (2.5 V)
    output wire [6:0] HEX0,     // Active-low 7-segment digit 0 (2.5 V)
    output wire [6:0] HEX1,     // Active-low 7-segment digit 1 (2.5 V)
    output wire [6:0] HEX2,     // Active-low 7-segment digit 2 (2.5 V)
    output wire [6:0] HEX3      // Active-low 7-segment digit 3: BIST 'P'/'E'/'L' (2.5 V)
);
    // Instantiate the verified SVM + UART + Standalone ROM + 150-sample BIST system
    de2_115_top #(
        .ARCH_SHARED    (ARCH_SHARED),     // Select Parallel (0) or Shared-4 (1) core
        .CLK_FREQ       (CLK_FREQ),        // Pass 50 MHz clock frequency
        .BAUD_RATE      (BAUD_RATE),       // Pass 115200 bps UART baud rate
        .DEBOUNCE_CYCLES(DEBOUNCE_CYCLES)  // Pass button debounce cycles
    ) u_iris_svm_system (
        .CLOCK_50(CLOCK_50),               // Connect DE2i-150 50 MHz clock
        .KEY     (KEY),                    // Connect DE2i-150 KEY[1:0]
        .SW      (SW),                     // Connect DE2i-150 SW[5:0]
        .UART_RXD(UART_RXD),               // Connect DE2i-150 RS-232 RX
        .UART_TXD(UART_TXD),               // Connect DE2i-150 RS-232 TX
        .LEDG    (LEDG),                   // Connect DE2i-150 LEDG[7:0]
        .LEDR    (LEDR),                   // Connect DE2i-150 LEDR[7:0]
        .HEX0    (HEX0),                   // Connect DE2i-150 HEX0[6:0]
        .HEX1    (HEX1),                   // Connect DE2i-150 HEX1[6:0]
        .HEX2    (HEX2),                   // Connect DE2i-150 HEX2[6:0]
        .HEX3    (HEX3)                    // Connect DE2i-150 HEX3[6:0]
    );
endmodule
