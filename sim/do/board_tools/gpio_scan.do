# GUI script for test gpio_scan. From the project root:  vsim -do sim/do/board_tools/gpio_scan.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/gpio_scan]} { vdel -lib build/sim/lib/gpio_scan -all }
vlib build/sim/lib/gpio_scan
vlog -work build/sim/lib/gpio_scan +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/uart_tx.v rtl/board_tools/gpio_scan.v tb/board_tools/tb_gpio_scan.v
vsim -voptargs=+acc -lib build/sim/lib/gpio_scan tb_gpio_scan
add wave -r /tb_gpio_scan/*
run -all
wave zoom full
