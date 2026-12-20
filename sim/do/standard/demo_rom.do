# GUI script for test demo_rom. From the project root:  vsim -do sim/do/standard/demo_rom.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/demo_rom]} { vdel -lib build/sim/lib/demo_rom -all }
vlib build/sim/lib/demo_rom
vlog -work build/sim/lib/demo_rom +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/demo_rom.v tb/common/tb_demo_rom.v
vsim -voptargs=+acc -lib build/sim/lib/demo_rom tb_demo_rom
add wave -r /tb_demo_rom/*
run -all
wave zoom full
