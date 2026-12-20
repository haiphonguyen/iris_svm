# GUI script for test coef_rom_q4_12. From the project root:  vsim -do sim/do/standard/coef_rom_q4_12.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/coef_rom_q4_12]} { vdel -lib build/sim/lib/coef_rom_q4_12 -all }
vlib build/sim/lib/coef_rom_q4_12
vlog -work build/sim/lib/coef_rom_q4_12 +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/coef_rom.v tb/standard/tb_coef_rom.v
vsim -voptargs=+acc -lib build/sim/lib/coef_rom_q4_12 -GDATA_W=16 +COEF=tb/vectors/standard/coef_q4_12.mem tb_coef_rom
add wave -r /tb_coef_rom/*
run -all
wave zoom full
