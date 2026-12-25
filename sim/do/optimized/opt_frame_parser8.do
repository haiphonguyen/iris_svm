# GUI script for test opt_frame_parser8. From the project root:  vsim -do sim/do/optimized/opt_frame_parser8.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/opt_frame_parser8]} { vdel -lib build/sim/lib/opt_frame_parser8 -all }
vlib build/sim/lib/opt_frame_parser8
vlog -work build/sim/lib/opt_frame_parser8 +incdir+tb +incdir+rtl/generated/optimized/rom +incdir+rtl/generated/optimized rtl/optimized/frame_parser8.v tb/optimized/tb_frame_parser8.v
vsim -voptargs=+acc -lib build/sim/lib/opt_frame_parser8 tb_frame_parser8
add wave -r /tb_frame_parser8/*
run -all
wave zoom full
