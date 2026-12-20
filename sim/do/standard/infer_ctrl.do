# GUI script for test infer_ctrl. From the project root:  vsim -do sim/do/standard/infer_ctrl.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/infer_ctrl]} { vdel -lib build/sim/lib/infer_ctrl -all }
vlib build/sim/lib/infer_ctrl
vlog -work build/sim/lib/infer_ctrl +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/infer_ctrl.v tb/common/tb_infer_ctrl.v
vsim -voptargs=+acc -lib build/sim/lib/infer_ctrl tb_infer_ctrl
add wave -r /tb_infer_ctrl/*
run -all
wave zoom full
