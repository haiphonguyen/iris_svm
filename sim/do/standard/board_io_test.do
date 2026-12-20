# GUI script for test board_io_test. From the project root:  vsim -do sim/do/standard/board_io_test.do
# To change a parameter, edit the -G option on the vsim line (for example -GDATA_W=8).
if {[file exists build/sim/lib/board_io_test]} { vdel -lib build/sim/lib/board_io_test -all }
vlib build/sim/lib/board_io_test
vlog -work build/sim/lib/board_io_test +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/key_press.v rtl/common/uart_rx.v rtl/common/uart_tx.v rtl/standard/frame_parser.v rtl/common/resp_sender.v rtl/common/infer_ctrl.v rtl/common/demo_rom.v rtl/common/bist_rom.v rtl/common/bist_ctrl.v rtl/common/bin2dec.v rtl/common/hex7seg.v rtl/board_tools/board_io_test.v tb/board_tools/tb_board_io_test.v
vsim -voptargs=+acc -lib build/sim/lib/board_io_test tb_board_io_test
add wave -r /tb_board_io_test/*
run -all
wave zoom full
