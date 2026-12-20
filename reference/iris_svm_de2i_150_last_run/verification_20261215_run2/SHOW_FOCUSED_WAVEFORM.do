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
vsim -wlf verification_20261215_run2/top_parallel.wlf -voptargs=+acc -GARCH_SHARED=0 +VEC=tb/vectors/vectors_folded_q4_12.mem +VCD=verification_20261215_run2/top_parallel.vcd work_run2_top_parallel.tb_de2i_150_top

# Stop cleanly at $finish so the Questa GUI and Wave window remain open
onfinish stop
log -r /*

if {[batch_mode] == 0} {
    view wave
    add wave -label CLOCK_50 -radix binary /tb_de2i_150_top/CLOCK_50
    add wave -label UART_RXD -radix binary /tb_de2i_150_top/UART_RXD
    add wave -label rx_valid -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/rx_valid
    add wave -label rx_byte -radix hexadecimal /tb_de2i_150_top/u_top/u_iris_svm_system/rx_byte
    add wave -label valid_in -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/core_valid_in
    add wave -label ready_in -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/core_ready_in
    add wave -label valid_out -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/core_valid_out
    add wave -label pred_class -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/core_pred_class
    add wave -label lat_cnt -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/lat_cnt
    add wave -label resp_latency -radix unsigned /tb_de2i_150_top/u_top/u_iris_svm_system/resp_lat
    add wave -label tx_start -radix binary /tb_de2i_150_top/u_top/u_iris_svm_system/tx_start
    add wave -label tx_data -radix hexadecimal /tb_de2i_150_top/u_top/u_iris_svm_system/tx_data
    add wave -label UART_TXD -radix binary /tb_de2i_150_top/UART_TXD
    add wave -label inference_count -radix unsigned /tb_de2i_150_top/LEDR
    configure wave -namecolwidth 210
    configure wave -valuecolwidth 100
    configure wave -rowmargin 8
    configure wave -timelineunits ns
}

# Run complete self-checking testbench (8 ROM + bad checksum + 30 UART frames)
run -all

# Zoom waveform to fit the window in GUI mode or exit cleanly in batch mode
if {[batch_mode] == 0} {
    do verification_20261215_run2/FOCUS_UART_CORE.do
} else {
    quit -f
}
