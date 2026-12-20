# GUI script for test mul_unit_w4_exhaustive. From the project root:  vsim -do sim/do/standard/mul_unit_w4_exhaustive.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/mul_unit_w4_exhaustive]} { vdel -lib build/sim/lib/mul_unit_w4_exhaustive -all }
vlib build/sim/lib/mul_unit_w4_exhaustive
vlog -work build/sim/lib/mul_unit_w4_exhaustive +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/mul_unit.v tb/standard/tb_mul_unit.v
vsim -voptargs=+acc -lib build/sim/lib/mul_unit_w4_exhaustive -GDATA_W=4 tb_mul_unit
add wave -r /tb_mul_unit/*
run -all
wave zoom full
