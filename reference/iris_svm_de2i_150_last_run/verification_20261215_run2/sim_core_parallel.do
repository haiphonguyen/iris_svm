# ============================================================================
# Questa GUI Macro: SVM Core Simulation (Parallel 12-MAC, 16-bit Q4.12)
# Usage in Questa GUI:
#   1. File -> Change Directory... -> select the extracted project root folder
#   2. Tools -> Tcl -> Execute Macro... -> select sim/sim_core_parallel.do
# ============================================================================

# Close any previous simulation session cleanly
quit -sim

# Recreate a clean local work_run2_core_parallel library
if {[file exists work_run2_core_parallel]} {
    vdel -lib work_run2_core_parallel -all
}
vlib work_run2_core_parallel

# Compile SVM core RTL modules and self-checking core testbench
vlog -work work_run2_core_parallel +incdir+rtl +incdir+rtl/generated +incdir+tb \
    rtl/iris_svm_parallel.v \
    rtl/iris_svm_shared4.v \
    rtl/iris_svm_unfolded.v \
    tb/tb_iris_svm_core.v

# Launch simulation for Parallel 12-MAC (ARCH_MODE=0) at 16-bit Q4.12 (BIT_WIDTH=16)
vsim -voptargs=+acc -GARCH_MODE=0 -GBIT_WIDTH=16 +VEC=tb/vectors/vectors_folded_q4_12.mem work_run2_core_parallel.tb_iris_svm_core

# Stop cleanly at $finish so the Questa GUI and Wave window remain open
onfinish stop

# Populate grouped waveforms when running inside Questa GUI
if {[batch_mode] == 0} {
    view wave
    add wave -divider "Clock & Handshake"
    add wave /tb_iris_svm_core/clk
    add wave /tb_iris_svm_core/rst_n
    add wave /tb_iris_svm_core/valid_in
    add wave /tb_iris_svm_core/ready_in
    add wave /tb_iris_svm_core/valid_out
    add wave -divider "Input Features (Q4.12)"
    add wave -radix decimal /tb_iris_svm_core/x0
    add wave -radix decimal /tb_iris_svm_core/x1
    add wave -radix decimal /tb_iris_svm_core/x2
    add wave -radix decimal /tb_iris_svm_core/x3
    add wave -divider "Predicted Class & Scores"
    add wave -radix unsigned /tb_iris_svm_core/pred_class
    add wave -radix decimal /tb_iris_svm_core/score0
    add wave -radix decimal /tb_iris_svm_core/score1
    add wave -radix decimal /tb_iris_svm_core/score2
}

# Run all 181 checked vectors (150 Iris + 16 directed + 15 post-reset + tie-breaks)
run -all

# Zoom waveform to fit the full simulation window in GUI mode
if {[batch_mode] == 0} {
    wave zoom full
} else {
    quit -f
}
