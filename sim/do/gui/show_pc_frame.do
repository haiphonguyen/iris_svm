# show_pc_frame.do: simulate the board top (de2i150_top) and zoom the Wave window on
# the first PC-mode request: last UART byte in, core handshake, 4-byte answer out.
# Two cursors mark valid_in and valid_out of the core; their distance is the core
# latency (60 ns = 3 cycles for the parallel core, 120 ns = 6 cycles for the shared core).
#
# Run from the project root (ModelSim 2020.1 or Questa 2025.2):
#   vsim -do sim/do/gui/show_pc_frame.do            parallel core (ARCH = 0)
#   vsim -do "do sim/do/gui/show_pc_frame.do 1"     shared core   (ARCH = 1)
# In an open ModelSim/Questa window: File > Change Directory... (project root), then
#   do sim/do/gui/show_pc_frame.do      or      do sim/do/gui/show_pc_frame.do 1
#
# The testbench runs the UART at 3.125 Mbaud (16 clocks per bit) to keep the run short;
# the board uses 115200 baud. Everything else is the RTL that goes into the .sof.

set arch 0
if {$argc >= 1} { set arch $1 }
if {$arch == 0} { set exp_lat 3 } else { set exp_lat 6 }
set lib build/sim/lib/show_pc_frame_$arch

quietly catch { quit -sim }
if {[file exists $lib]} { vdel -lib $lib -all }
vlib $lib
vlog -work $lib +incdir+tb +incdir+rtl/generated/standard/q4_12 +incdir+rtl/generated/standard/rom \
    rtl/standard/mul_unit.v rtl/standard/adder_tree4.v rtl/standard/argmax3.v rtl/standard/coef_rom.v \
    rtl/standard/class_score.v rtl/standard/controller.v rtl/standard/iris_svm_parallel.v rtl/standard/iris_svm_shared.v \
    rtl/common/sync_2ff.v rtl/common/reset_sync.v rtl/common/key_press.v rtl/common/uart_rx.v rtl/common/uart_tx.v \
    rtl/standard/frame_parser.v rtl/common/resp_sender.v rtl/common/infer_ctrl.v rtl/common/demo_rom.v \
    rtl/common/bist_rom.v rtl/common/bist_ctrl.v rtl/common/bin2dec.v rtl/common/hex7seg.v \
    rtl/standard/de2i150_top.v tb/standard/tb_de2i150_top.v
vsim -onfinish stop -voptargs=+acc -lib $lib -GARCH=$arch -GEXP_LAT=$exp_lat tb_de2i150_top

# Signals, in the order of the data flow
set tb /tb_de2i150_top
set d  $tb/dut
add wave -label CLOCK_50        $tb/clk
add wave -label UART_RXD        $tb/rxd
add wave -label rx_valid        $d/rx_valid
add wave -label rx_byte  -hex   $d/rx_byte
add wave -label frame_valid     $d/frame_valid
add wave -label valid_in        $d/core_valid
add wave -label ready_in        $d/core_ready
add wave -label valid_out       $d/core_valid_out
add wave -label pred_class -unsigned $d/core_class
add wave -label lat_cnt  -unsigned $d/u_ctrl/lat_cnt
add wave -label res_lat  -unsigned $d/res_lat
add wave -label send_resp       $d/send_resp
add wave -label tx_start        $d/tx_start
add wave -label tx_data  -hex   $d/tx_data
add wave -label UART_TXD        $tb/txd
add wave -label infer_cnt -unsigned $d/infer_cnt
configure wave -namecolwidth 140 -valuecolwidth 70 -timelineunits ns

# Record the first PC frame (frame_valid), the core input after it and the core output.
set ::t_frame ""
set ::t_in ""
set ::t_out ""
when -label pc_frame "$d/frame_valid'event and $d/frame_valid == 1" {
    if {$::t_frame eq ""} { set ::t_frame $now }
}
when -label core_in "$d/core_valid'event and $d/core_valid == 1" {
    if {$::t_frame ne "" && $::t_in eq ""} { set ::t_in $now }
}
when -label core_out "$d/core_valid_out'event and $d/core_valid_out == 1" {
    if {$::t_in ne "" && $::t_out eq ""} { set ::t_out $now }
}

run -all

# $now is in ps (timescale 1ns/1ps); convert to ns
set f_ns   [expr {$::t_frame / 1000}]
set in_ns  [expr {$::t_in / 1000}]
set out_ns [expr {$::t_out / 1000}]
set z0 [expr {$f_ns - 300}]
set z1 [expr {$out_ns + 400}]
wave cursor add -time ${in_ns}ns  -name valid_in
wave cursor add -time ${out_ns}ns -name valid_out
wave zoom range ${z0}ns ${z1}ns
echo "PC frame accepted at $f_ns ns; valid_in at $in_ns ns; valid_out at $out_ns ns"
echo "Core latency = [expr {$out_ns - $in_ns}] ns = [expr {($out_ns - $in_ns) / 20}] clock cycles (expected $exp_lat)"
