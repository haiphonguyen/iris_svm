# GUI script for test argmax3. From the project root:  vsim -do sim/do/standard/argmax3.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/argmax3]} { vdel -lib build/sim/lib/argmax3 -all }
vlib build/sim/lib/argmax3
vlog -work build/sim/lib/argmax3 +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/argmax3.v tb/standard/tb_argmax3.v
vsim -voptargs=+acc -lib build/sim/lib/argmax3 tb_argmax3
add wave -r /tb_argmax3/*
run -all
wave zoom full
