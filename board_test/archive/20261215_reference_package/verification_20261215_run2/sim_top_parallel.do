# ============================================================================
# Questa GUI Macro: DE2i-150 Top-Level Simulation (Parallel 12-MAC, Q4.12)
# Usage in Questa GUI:
#   1. File -> Change Directory... -> select the extracted project root folder
#   2. Tools -> Tcl -> Execute Macro... -> select sim/sim_de2i_150_top_parallel.do
# ============================================================================

# Close any active simulation cleanly
quit -sim

# Recreate a clean local work_run2_top_parallel library
if {[file exists work_run2_top_parallel]} {
    vdel -lib work_run2_top_parallel -all
}
vlib work_run2_top_parallel

# Compile DE2i-150 RTL modules and top-level testbench
vlog -work work_run2_top_parallel +incdir+rtl +incdir+rtl/generated +incdir+tb \
    rtl/iris_svm_parallel.v \
    rtl/iris_svm_shared4.v \
    rtl/uart_rx.v \
    rtl/uart_tx.v \
    rtl/hex7seg.v \
    rtl/de2_115_top.v \
    rtl/de2i_150_top.v \
    tb/tb_de2i_150_top.v

# Launch simulation with full visibility (+acc) for Parallel core (ARCH_SHARED=0)
vsim -voptargs=+acc -GARCH_SHARED=0 +VEC=tb/vectors/vectors_folded_q4_12.mem work_run2_top_parallel.tb_de2i_150_top

# Stop cleanly at $finish so the Questa GUI and Wave window remain open
onfinish stop

# Populate grouped waveforms when running inside Questa GUI
if {[batch_mode] == 0} {
    view wave
    add wave -divider "Clock & Controls"
    add wave /tb_de2i_150_top/CLOCK_50
    add wave -radix binary /tb_de2i_150_top/KEY
    add wave -radix binary /tb_de2i_150_top/SW
    add wave -divider "UART Link"
    add wave /tb_de2i_150_top/UART_RXD
    add wave /tb_de2i_150_top/UART_TXD
    add wave -divider "DE2i-150 LEDs & 7-Segment"
    add wave -radix binary /tb_de2i_150_top/LEDG
    add wave -radix unsigned /tb_de2i_150_top/LEDR
    add wave -radix binary /tb_de2i_150_top/HEX3
    add wave -radix binary /tb_de2i_150_top/HEX2
    add wave -radix binary /tb_de2i_150_top/HEX1
    add wave -radix binary /tb_de2i_150_top/HEX0
    add wave -divider "Internal SVM Core"
    add wave /tb_de2i_150_top/u_top/u_iris_svm_system/core_valid_in
    add wave /tb_de2i_150_top/u_top/u_iris_svm_system/core_ready_in
    add wave /tb_de2i_150_top/u_top/u_iris_svm_system/core_valid_out
    add wave -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/core_pred_class
}

# Run complete self-checking testbench (8 ROM + bad checksum + 30 UART frames)
run -all

# Zoom waveform to fit the window in GUI mode or exit cleanly in batch mode
if {[batch_mode] == 0} {
    wave zoom full
} else {
    quit -f
}
