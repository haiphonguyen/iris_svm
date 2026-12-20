# Timing constraints for Terasic DE2i-150 Iris SVM Top (50 MHz)
create_clock -name CLOCK_50 -period 20.000 [get_ports {CLOCK_50}] ; # Define 50 MHz (20 ns) board clock
derive_pll_clocks ; # Derive any PLL-generated clocks
derive_clock_uncertainty ; # Add clock jitter/uncertainty margins

# Constrain all input ports relative to CLOCK_50 (zero unconstrained inputs)
set_input_delay  -clock CLOCK_50 -max 2.000 [get_ports {KEY[*] SW[*] UART_RXD}] ; # Max input arrival delay
set_input_delay  -clock CLOCK_50 -min 0.500 [get_ports {KEY[*] SW[*] UART_RXD}] ; # Min input arrival delay

# Constrain all output ports relative to CLOCK_50 (zero unconstrained outputs)
set_output_delay -clock CLOCK_50 -max 2.000 [get_ports {UART_TXD LEDG[*] LEDR[*] HEX0[*] HEX1[*] HEX2[*] HEX3[*]}] ; # Max output delay
set_output_delay -clock CLOCK_50 -min 0.500 [get_ports {UART_TXD LEDG[*] LEDR[*] HEX0[*] HEX1[*] HEX2[*] HEX3[*]}] ; # Min output delay
