# GUI script for test hex7seg. From the project root:  vsim -do sim/do/standard/hex7seg.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/hex7seg]} { vdel -lib build/sim/lib/hex7seg -all }
vlib build/sim/lib/hex7seg
vlog -work build/sim/lib/hex7seg +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/hex7seg.v tb/common/tb_hex7seg.v
vsim -voptargs=+acc -lib build/sim/lib/hex7seg tb_hex7seg
add wave -r /tb_hex7seg/*
run -all
wave zoom full
