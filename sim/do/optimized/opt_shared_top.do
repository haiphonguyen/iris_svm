# GUI script for test opt_shared_top. From the project root:  vsim -do sim/do/optimized/opt_shared_top.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/opt_shared_top]} { vdel -lib build/sim/lib/opt_shared_top -all }
vlib build/sim/lib/opt_shared_top
vlog -work build/sim/lib/opt_shared_top +incdir+tb +incdir+rtl/generated/optimized/rom +incdir+rtl/generated/optimized rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/key_press.v rtl/common/uart_rx.v rtl/common/uart_tx.v rtl/common/resp_sender.v rtl/common/infer_ctrl.v rtl/common/demo_rom.v rtl/common/bist_rom.v rtl/common/bist_ctrl.v rtl/common/bin2dec.v rtl/common/hex7seg.v rtl/optimized/frame_parser8.v rtl/optimized/diff_score.v rtl/optimized/decide3.v rtl/optimized/iris_svm_diff.v rtl/optimized/iris_svm_diff_shared.v rtl/optimized/de2i150_top_opt.v tb/optimized/tb_de2i150_top_opt.v
vsim -voptargs=+acc -lib build/sim/lib/opt_shared_top -GARCH=1 -GEXP_LAT=5 tb_de2i150_top_opt
add wave -r /tb_de2i150_top_opt/*
run -all
wave zoom full
