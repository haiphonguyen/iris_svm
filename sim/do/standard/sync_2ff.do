# GUI script for test sync_2ff. From the project root:  vsim -do sim/do/standard/sync_2ff.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/sync_2ff]} { vdel -lib build/sim/lib/sync_2ff -all }
vlib build/sim/lib/sync_2ff
vlog -work build/sim/lib/sync_2ff +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/sync_2ff.v tb/common/tb_sync_2ff.v
vsim -voptargs=+acc -lib build/sim/lib/sync_2ff tb_sync_2ff
add wave -r /tb_sync_2ff/*
run -all
wave zoom full
