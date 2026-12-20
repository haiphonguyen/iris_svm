# GUI script for test controller_overlap0. From the project root:  vsim -do sim/do/standard/controller_overlap0.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/controller_overlap0]} { vdel -lib build/sim/lib/controller_overlap0 -all }
vlib build/sim/lib/controller_overlap0
vlog -work build/sim/lib/controller_overlap0 +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/controller.v tb/standard/tb_controller.v
vsim -voptargs=+acc -lib build/sim/lib/controller_overlap0 -GOVERLAP=0 tb_controller
add wave -r /tb_controller/*
run -all
wave zoom full
