# ModelSim/Questa macro for the optimized design. From the project root:
#   vsim -c -do "do sim/do/optimized/run_opt.do; quit -f"        (batch)
#   in the GUI transcript:  do sim/do/optimized/run_opt.do
# Runs: core testbench, top testbench, self-test cycle count (standard + optimized).
if {[file exists build/sim/lib/work_opt]} { vdel -lib build/sim/lib/work_opt -all }
file mkdir build/sim/lib
vlib build/sim/lib/work_opt
set S "rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/key_press.v rtl/common/uart_rx.v rtl/common/uart_tx.v rtl/common/resp_sender.v rtl/common/infer_ctrl.v rtl/common/demo_rom.v rtl/common/hex7seg.v rtl/common/bist_rom.v rtl/common/bist_ctrl.v rtl/common/bin2dec.v"
set O "rtl/optimized/frame_parser8.v rtl/optimized/diff_score.v rtl/optimized/decide3.v rtl/optimized/iris_svm_diff.v rtl/optimized/iris_svm_diff_shared.v rtl/optimized/de2i150_top_opt.v"
eval vlog -work build/sim/lib/work_opt +incdir+rtl/generated/optimized/rom +incdir+rtl/generated/optimized +incdir+tb $S $O tb/optimized/tb_iris_svm_diff.v tb/optimized/tb_iris_svm_diff_shared.v tb/optimized/tb_de2i150_top_opt.v tb/optimized/tb_bist_cycles.v
vsim -c -onfinish stop -lib build/sim/lib/work_opt tb_iris_svm_diff
run -all
quit -sim
vsim -c -onfinish stop -lib build/sim/lib/work_opt tb_de2i150_top_opt
run -all
quit -sim
vsim -c -onfinish stop -lib build/sim/lib/work_opt -GOPT=1 tb_bist_cycles
run -all
quit -sim
# shared version of the optimized core (ARCH = 1)
vsim -c -onfinish stop -lib build/sim/lib/work_opt tb_iris_svm_diff_shared
run -all
quit -sim
vsim -c -onfinish stop -lib build/sim/lib/work_opt -GARCH=1 -GEXP_LAT=5 tb_de2i150_top_opt
run -all
quit -sim
vsim -c -onfinish stop -lib build/sim/lib/work_opt -GOPT=1 -GARCH=1 tb_bist_cycles
run -all
quit -sim
