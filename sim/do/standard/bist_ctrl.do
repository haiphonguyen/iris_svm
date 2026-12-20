# GUI script for test bist_ctrl. From the project root:  vsim -do sim/do/standard/bist_ctrl.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/bist_ctrl]} { vdel -lib build/sim/lib/bist_ctrl -all }
vlib build/sim/lib/bist_ctrl
vlog -work build/sim/lib/bist_ctrl +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/bist_ctrl.v tb/common/tb_bist_ctrl.v
vsim -voptargs=+acc -lib build/sim/lib/bist_ctrl tb_bist_ctrl
add wave -r /tb_bist_ctrl/*
run -all
wave zoom full
