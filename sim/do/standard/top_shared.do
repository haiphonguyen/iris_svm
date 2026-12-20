# GUI script for test top_shared. From the project root:  vsim -do sim/do/standard/top_shared.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/top_shared]} { vdel -lib build/sim/lib/top_shared -all }
vlib build/sim/lib/top_shared
vlog -work build/sim/lib/top_shared +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/standard/mul_unit.v rtl/standard/adder_tree4.v rtl/standard/argmax3.v rtl/standard/coef_rom.v rtl/standard/class_score.v rtl/standard/controller.v rtl/standard/iris_svm_parallel.v rtl/standard/iris_svm_shared.v rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/key_press.v rtl/common/uart_rx.v rtl/common/uart_tx.v rtl/standard/frame_parser.v rtl/common/resp_sender.v rtl/common/infer_ctrl.v rtl/common/demo_rom.v rtl/common/bist_rom.v rtl/common/bist_ctrl.v rtl/common/bin2dec.v rtl/common/hex7seg.v rtl/standard/de2i150_top.v tb/standard/tb_de2i150_top.v
vsim -voptargs=+acc -lib build/sim/lib/top_shared -GARCH=1 -GEXP_LAT=6 tb_de2i150_top
add wave -r /tb_de2i150_top/*
run -all
wave zoom full
