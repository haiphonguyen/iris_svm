# GUI script for test resp_sender. From the project root:  vsim -do sim/do/standard/resp_sender.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/resp_sender]} { vdel -lib build/sim/lib/resp_sender -all }
vlib build/sim/lib/resp_sender
vlog -work build/sim/lib/resp_sender +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/resp_sender.v rtl/common/uart_tx.v tb/common/tb_resp_sender.v
vsim -voptargs=+acc -lib build/sim/lib/resp_sender tb_resp_sender
add wave -r /tb_resp_sender/*
run -all
wave zoom full
