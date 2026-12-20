# GUI script for test bin2dec. From the project root:  vsim -do sim/do/standard/bin2dec.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/bin2dec]} { vdel -lib build/sim/lib/bin2dec -all }
vlib build/sim/lib/bin2dec
vlog -work build/sim/lib/bin2dec +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/bin2dec.v tb/common/tb_bin2dec.v
vsim -voptargs=+acc -lib build/sim/lib/bin2dec tb_bin2dec
add wave -r /tb_bin2dec/*
run -all
wave zoom full
