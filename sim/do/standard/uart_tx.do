# GUI script for test uart_tx. From the project root:  vsim -do sim/do/standard/uart_tx.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/uart_tx]} { vdel -lib build/sim/lib/uart_tx -all }
vlib build/sim/lib/uart_tx
vlog -work build/sim/lib/uart_tx +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/uart_tx.v tb/common/tb_uart_tx.v
vsim -voptargs=+acc -lib build/sim/lib/uart_tx tb_uart_tx
add wave -r /tb_uart_tx/*
run -all
wave zoom full
