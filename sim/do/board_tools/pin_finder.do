# GUI script for test pin_finder. From the project root:  vsim -do sim/do/board_tools/pin_finder.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/pin_finder]} { vdel -lib build/sim/lib/pin_finder -all }
vlib build/sim/lib/pin_finder
vlog -work build/sim/lib/pin_finder +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/uart_tx.v rtl/board_tools/pin_finder.v tb/board_tools/tb_pin_finder.v
vsim -voptargs=+acc -lib build/sim/lib/pin_finder tb_pin_finder
add wave -r /tb_pin_finder/*
run -all
wave zoom full
