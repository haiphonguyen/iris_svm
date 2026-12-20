# GUI script for test uart_rx. From the project root:  vsim -do sim/do/standard/uart_rx.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/uart_rx]} { vdel -lib build/sim/lib/uart_rx -all }
vlib build/sim/lib/uart_rx
vlog -work build/sim/lib/uart_rx +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/sync_2ff.v rtl/common/uart_rx.v tb/common/tb_uart_rx.v
vsim -voptargs=+acc -lib build/sim/lib/uart_rx tb_uart_rx
add wave -r /tb_uart_rx/*
run -all
wave zoom full
