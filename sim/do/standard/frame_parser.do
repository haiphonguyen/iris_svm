# GUI script for test frame_parser. From the project root:  vsim -do sim/do/standard/frame_parser.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/frame_parser]} { vdel -lib build/sim/lib/frame_parser -all }
vlib build/sim/lib/frame_parser
vlog -work build/sim/lib/frame_parser +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/frame_parser.v tb/standard/tb_frame_parser.v
vsim -voptargs=+acc -lib build/sim/lib/frame_parser tb_frame_parser
add wave -r /tb_frame_parser/*
run -all
wave zoom full
