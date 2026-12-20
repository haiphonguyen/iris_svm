# GUI script for test opt_core. From the project root:  vsim -do sim/do/optimized/opt_core.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/opt_core]} { vdel -lib build/sim/lib/opt_core -all }
vlib build/sim/lib/opt_core
vlog -work build/sim/lib/opt_core +incdir+tb +incdir+rtl/generated/optimized/rom +incdir+rtl/generated/optimized rtl/optimized/diff_score.v rtl/optimized/decide3.v rtl/optimized/iris_svm_diff.v tb/optimized/tb_iris_svm_diff.v
vsim -voptargs=+acc -lib build/sim/lib/opt_core tb_iris_svm_diff
add wave -r /tb_iris_svm_diff/*
run -all
wave zoom full
