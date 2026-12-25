# GUI script for test opt_decide3_w5_exhaustive. From the project root:  vsim -do sim/do/optimized/opt_decide3_w5_exhaustive.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/opt_decide3_w5_exhaustive]} { vdel -lib build/sim/lib/opt_decide3_w5_exhaustive -all }
vlib build/sim/lib/opt_decide3_w5_exhaustive
vlog -work build/sim/lib/opt_decide3_w5_exhaustive +incdir+tb +incdir+rtl/generated/optimized/rom +incdir+rtl/generated/optimized rtl/optimized/decide3.v tb/optimized/tb_decide3.v
vsim -voptargs=+acc -lib build/sim/lib/opt_decide3_w5_exhaustive -GACC_W=5 tb_decide3
add wave -r /tb_decide3/*
run -all
wave zoom full
