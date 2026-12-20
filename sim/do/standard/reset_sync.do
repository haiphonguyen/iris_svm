# GUI script for test reset_sync. From the project root:  vsim -do sim/do/standard/reset_sync.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/reset_sync]} { vdel -lib build/sim/lib/reset_sync -all }
vlib build/sim/lib/reset_sync
vlog -work build/sim/lib/reset_sync +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/reset_sync.v tb/common/tb_reset_sync.v
vsim -voptargs=+acc -lib build/sim/lib/reset_sync tb_reset_sync
add wave -r /tb_reset_sync/*
run -all
wave zoom full
