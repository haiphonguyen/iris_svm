# GUI script for test key_press_debounce. From the project root:  vsim -do sim/do/standard/key_press_debounce.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/key_press_debounce]} { vdel -lib build/sim/lib/key_press_debounce -all }
vlib build/sim/lib/key_press_debounce
vlog -work build/sim/lib/key_press_debounce +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/sync_2ff.v rtl/common/key_press.v tb/common/tb_key_press.v
vsim -voptargs=+acc -lib build/sim/lib/key_press_debounce -GDEBOUNCE=20 tb_key_press
add wave -r /tb_key_press/*
run -all
wave zoom full
