# GUI script for test bist_rom. From the project root:  vsim -do sim/do/standard/bist_rom.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/bist_rom]} { vdel -lib build/sim/lib/bist_rom -all }
vlib build/sim/lib/bist_rom
vlog -work build/sim/lib/bist_rom +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/bist_rom.v tb/common/tb_bist_rom.v
vsim -voptargs=+acc -lib build/sim/lib/bist_rom tb_bist_rom
add wave -r /tb_bist_rom/*
run -all
wave zoom full
