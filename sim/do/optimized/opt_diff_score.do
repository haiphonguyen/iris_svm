# GUI script for test opt_diff_score. From the project root:  vsim -do sim/do/optimized/opt_diff_score.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/opt_diff_score]} { vdel -lib build/sim/lib/opt_diff_score -all }
vlib build/sim/lib/opt_diff_score
vlog -work build/sim/lib/opt_diff_score +incdir+tb +incdir+rtl/generated/optimized/rom +incdir+rtl/generated/optimized rtl/optimized/diff_score.v tb/optimized/tb_diff_score.v
vsim -voptargs=+acc -lib build/sim/lib/opt_diff_score tb_diff_score
add wave -r /tb_diff_score/*
run -all
wave zoom full
