# GUI script for test adder_tree4. From the project root:  vsim -do sim/do/standard/adder_tree4.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/adder_tree4]} { vdel -lib build/sim/lib/adder_tree4 -all }
vlib build/sim/lib/adder_tree4
vlog -work build/sim/lib/adder_tree4 +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/adder_tree4.v tb/standard/tb_adder_tree4.v
vsim -voptargs=+acc -lib build/sim/lib/adder_tree4 tb_adder_tree4
add wave -r /tb_adder_tree4/*
run -all
wave zoom full
