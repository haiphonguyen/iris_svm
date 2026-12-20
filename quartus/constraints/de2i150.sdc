# Timing constraints for de2i150_top and board_io_test (DE2i-150, 50 MHz).
# Also used, unchanged, to compile the board-tested reference RTL for a same-tool comparison.
# Requirement: NFR-04 (timing met at 50 MHz). Concepts: create_clock (L7.5),
# input/output delay (L7.6-7). Lecture 7 uses Design Compiler; the commands here
# are the Quartus Timing Analyzer (SDC) versions of the same ideas.

# 50 MHz board oscillator on CLOCK_50 (PIN_AJ16): period 20 ns.
create_clock -name CLOCK_50 -period 20.000 [get_ports {CLOCK_50}]
derive_clock_uncertainty

# Inputs: KEY, SW and UART_RXD have no timing relation to CLOCK_50 (a person or a
# PC changes them at any moment). Every one of them enters through a 2-FF
# synchronizer (sync_2ff / reset_sync), which is the real protection, so the
# path from the pin to the first flip-flop is cut instead of given a made-up
# set_input_delay.
set_false_path -from [get_ports {KEY[*] SW[*] UART_RXD}]

# Outputs: LEDs and 7-segment digits are read by a person, and UART_TXD is a
# 115200-baud line sampled by the PC about 434 clock cycles later. No external
# device captures them with CLOCK_50, so there is no output delay to meet.
# HEX*[*] matches the HEX digits each top really has (4 in de2i150_top, 8 in board_io_test).
set_false_path -to [get_ports {LEDR[*] LEDG[*] HEX*[*] UART_TXD}]
