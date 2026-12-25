# GUI script for test class_score_q4_12. From the project root:  vsim -do sim/do/standard/class_score_q4_12.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/class_score_q4_12]} { vdel -lib build/sim/lib/class_score_q4_12 -all }
vlib build/sim/lib/class_score_q4_12
vlog -work build/sim/lib/class_score_q4_12 +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/mul_unit.v rtl/standard/adder_tree4.v rtl/standard/coef_rom.v rtl/standard/class_score.v tb/standard/tb_class_score.v
vsim -voptargs=+acc -lib build/sim/lib/class_score_q4_12 -GDATA_W=16 +VEC=tb/vectors/standard/vectors_q4_12.mem tb_class_score
add wave -r /tb_class_score/*
run -all
wave zoom full
