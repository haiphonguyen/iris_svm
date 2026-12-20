# GUI script for test lockstep_ref_parallel. From the project root:  vsim -do sim/do/standard/lockstep_ref_parallel.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/lockstep_ref_parallel]} { vdel -lib build/sim/lib/lockstep_ref_parallel -all }
vlib build/sim/lib/lockstep_ref_parallel
# build/sim/ref_copy/ is written by: python sim/run_all.py --do-only
vlog -work build/sim/lib/lockstep_ref_parallel +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom +incdir+reference/iris_svm_de2i_150_last_run/rtl/ build/sim/ref_copy/iris_svm_parallel.v build/sim/ref_copy/iris_svm_shared4.v build/sim/ref_copy/uart_rx.v build/sim/ref_copy/uart_tx.v build/sim/ref_copy/hex7seg.v build/sim/ref_copy/de2_115_top.v build/sim/ref_copy/de2i_150_top.v rtl/standard/mul_unit.v rtl/standard/adder_tree4.v rtl/standard/argmax3.v rtl/standard/coef_rom.v rtl/standard/class_score.v rtl/standard/controller.v rtl/standard/iris_svm_parallel.v rtl/standard/iris_svm_shared.v rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/key_press.v rtl/common/uart_rx.v rtl/common/uart_tx.v rtl/standard/frame_parser.v rtl/common/resp_sender.v rtl/common/infer_ctrl.v rtl/common/demo_rom.v rtl/common/bist_rom.v rtl/common/bist_ctrl.v rtl/common/bin2dec.v rtl/common/hex7seg.v rtl/standard/de2i150_top.v tb/standard/tb_lockstep_ref.v
vsim -voptargs=+acc -lib build/sim/lib/lockstep_ref_parallel -GARCH=0 tb_lockstep_ref
add wave -r /tb_lockstep_ref/*
run -all
wave zoom full
