"""Mutation check: does each testbench catch a deliberate bug?

For every entry below the script copies the project to a temporary folder,
changes ONE line of RTL, runs the testbench that should notice it, and expects
FAIL. The real files are never modified.

Usage:  python sim/run_mutation.py            (all mutants)
        python sim/run_mutation.py uart       (only mutants whose name contains 'uart')
Result: results/verification/mutation_results.txt
"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in sim/)

# name, file, original text, mutated text, test to run, what the bug means
MUTANTS = [
    ("mul_unsigned_weight", "rtl/standard/mul_unit.v",
     "input  wire signed [DATA_W-1:0]   b,", "input  wire        [DATA_W-1:0]   b,",
     "mul_unit_w16", "weight treated as unsigned"),
    ("mul_ignores_enable", "rtl/standard/mul_unit.v",
     "else if (en)", "else", "mul_unit_w16", "product not held when en=0"),
    ("adder_zero_extend", "rtl/standard/adder_tree4.v",
     "{{EXT_W{p0[PROD_W-1]}}, p0}", "{{EXT_W{1'b0}}, p0}", "adder_tree4",
     "sign extension replaced by zero extension"),
    ("adder_no_bias", "rtl/standard/adder_tree4.v",
     "sum <= (s01 + s23) + bias;", "sum <= (s01 + s23);", "adder_tree4", "bias forgotten"),
    ("argmax_tie_rule", "rtl/standard/argmax3.v",
     "if ((s0 >= s1) && (s0 >= s2))", "if ((s0 > s1) && (s0 >= s2))", "argmax3",
     "tie s0 = s1 goes to class 1"),
    ("argmax_unsigned", "rtl/standard/argmax3.v",
     "input  wire signed [ACC_W-1:0] s0,", "input  wire        [ACC_W-1:0] s0,", "argmax3",
     "score 0 compared as unsigned"),
    ("coef_swapped_class", "rtl/standard/coef_rom.v",
     "2'd1: begin w0 = W1_0;", "2'd1: begin w0 = W2_0;", "coef_rom_q4_12",
     "class 1 uses a class 2 weight"),
    ("ctrl_overlap_inverted", "rtl/standard/controller.v",
     "if (OVERLAP != 0) begin", "if (OVERLAP == 0) begin", "controller_overlap1",
     "overlap logic inverted"),
    ("ctrl_wrong_class", "rtl/standard/controller.v",
     "cls       = 2'd1;", "cls       = 2'd0;", "controller_overlap1", "MUL1 selects class 0"),
    ("parallel_valid_skips_stage", "rtl/standard/iris_svm_parallel.v",
     "v2 <= v1;", "v2 <= accept;", "core_parallel_q4_12", "valid runs one stage ahead of data"),
    ("parallel_wrong_feature", "rtl/standard/class_score.v",
     ".a(x3), .b(w3)", ".a(x2), .b(w3)", "core_parallel_q4_12", "feature 3 replaced by feature 2"),
    ("shared_wrong_score_reg", "rtl/standard/iris_svm_shared.v",
     "if (a_valid && (a_cls == 2'd1)) s1_r <= sum;", "if (a_valid && (a_cls == 2'd0)) s1_r <= sum;",
     "core_shared_q4_12", "class 0 sum written into s1_r"),
    ("shared_bias_not_aligned", "rtl/standard/iris_svm_shared.v",
     ".bias(m_bias)", ".bias(bias)", "core_shared_q4_12",
     "bias taken from the ROM one cycle too late"),
    ("shared_overlap_breaks_ii", "rtl/standard/controller.v",
     "                if (OVERLAP != 0) begin\n                    ready = 1'b1;",
     "                if (OVERLAP == 2) begin\n                    ready = 1'b1;",
     "core_shared_q4_12", "overlap disabled: II becomes 4"),
    ("sync_one_stage", "rtl/common/sync_2ff.v",
     "q    <= meta;", "q    <= d_async;", "sync_2ff", "only one flip-flop"),
    ("reset_release_immediate", "rtl/common/reset_sync.v",
     "ff <= {ff[0], 1'b1};", "ff <= 2'b11;", "reset_sync", "reset released after one edge"),
    ("key_pulse_not_cleared", "rtl/common/key_press.v",
     "            press <= 1'b0;\n", "", "key_press",
     "pulse stays high after a press (level, not edge)"),
    ("key_no_debounce", "rtl/common/key_press.v",
     "end else if (cnt >= DEBOUNCE) begin", "end else if (1'b1) begin", "key_press_debounce",
     "debounce filter bypassed: glitches give pulses"),
    ("tx_msb_first", "rtl/common/uart_tx.v",
     "assign tx   = shreg[0];", "assign tx   = shreg[9];", "uart_tx", "wrong end of the frame drives the line"),
    ("tx_short_stop", "rtl/common/uart_tx.v",
     "if (bit_cnt == 4'd9) begin", "if (bit_cnt == 4'd8) begin", "uart_tx", "stop bit not sent"),
    ("rx_sample_at_edge", "rtl/common/uart_rx.v",
     "wire half_bit = (baud_cnt == HALF_BIT - 1);", "wire half_bit = (baud_cnt == 1);",
     "uart_rx", "bits sampled at their edge, not their middle"),
    ("rx_level_start", "rtl/common/uart_rx.v",
     "if (rx_prev && !rx)", "if (!rx)", "uart_rx", "start detected on low level"),
    ("rx_ignores_stop", "rtl/common/uart_rx.v",
     "if (rx)\n                        done = 1'b1;", "if (1'b1)\n                        done = 1'b1;",
     "uart_rx", "frame error not detected"),
    ("parser_no_checksum", "rtl/standard/frame_parser.v",
     "if (byte_in == chk)", "if (1'b1)", "frame_parser", "checksum ignored"),
    ("parser_no_timeout", "rtl/standard/frame_parser.v",
     "wire timeout = (idle_cnt == TIMEOUT_CYCLES - 1);", "wire timeout = 1'b0;", "frame_parser",
     "partial frame never dropped"),
    ("parser_byte_order", "rtl/standard/frame_parser.v",
     "x0 <= payload[63:48];", "x0 <= {payload[55:48], payload[63:56]};", "frame_parser",
     "little-endian instead of big-endian"),
    ("sender_bad_checksum", "rtl/common/resp_sender.v",
     "default: tx_data = cls_byte ^ lat_byte;", "default: tx_data = lat_byte;", "resp_sender",
     "answer checksum wrong"),
    ("ctrl_latency_off_by_one", "rtl/common/infer_ctrl.v",
     "res_lat   <= (lat_cnt == 8'hFF) ? 8'hFF : lat_cnt + 1'b1;", "res_lat   <= lat_cnt;",
     "infer_ctrl", "latency reported one cycle short"),
    ("ctrl_ignores_sender_busy", "rtl/common/infer_ctrl.v",
     "!sender_busy && !send_resp", "!send_resp", "infer_ctrl", "answers may overlap"),
    ("ctrl_send_too_early", "rtl/common/infer_ctrl.v",
     "    always @(posedge clk or negedge rst_n) begin\n        if (!rst_n)\n            send_resp <= 1'b0;\n"
     "        else\n            send_resp <= req_send;\n    end",
     "    always @(*) send_resp = req_send;",
     "top_parallel", "answer sent in the capture cycle: resp_sender latches the OLD class"),
    ("hex_slide_bit_order", "rtl/common/hex7seg.v",
     "5'd2:      seg = 7'b0100100;", "5'd2:      seg = 7'b0010010;", "hex7seg",
     "digit 2 copied in L5.28 bit order (a = MSB)"),
    ("rom_index_shifted", "rtl/common/demo_rom.v",
     "case (idx)", "case (idx + 3'd1)", "demo_rom", "SW[3:1] selects the next sample"),
    ("bist_rom_address_off", "rtl/common/bist_rom.v",
     "addr = pos;", "addr = pos + 8'd1;", "bist_rom", "self-test reads the next sample"),
    ("bist_skip_last", "rtl/common/bist_ctrl.v",
     "if (pos == last) begin", "if (pos == last - 1'b1) begin", "bist_ctrl",
     "sweep stops one sample early"),
    ("bist_mismatch_never", "rtl/common/bist_ctrl.v",
     "                    mismatch <= 1'b1;", "                    mismatch <= 1'b0;", "bist_ctrl",
     "a wrong answer never raises the mismatch flag"),
    ("bist_subset_not_latched", "rtl/common/bist_ctrl.v",
     "sub30    <= test30;", "sub30    <= 1'b0;", "bist_ctrl", "SW[5] (30-sample subset) ignored"),
    ("bin2dec_tens_boundary", "rtl/common/bin2dec.v",
     "if (rem >= 10 * k)", "if (rem > 10 * k)", "bin2dec", "10, 20, ... shown with the wrong tens digit"),
    ("ctrl_priority_lost_request", "rtl/common/infer_ctrl.v",
     "wire take_uart = take && !bist_pend && uart_pend;", "wire take_uart = take && uart_pend;",
     "infer_ctrl", "UART request dropped when a self-test request is taken"),
    ("ctrl_bist_counted", "rtl/common/infer_ctrl.v",
     "if (src == SRC_BIST) begin", "if (1'b0) begin", "infer_ctrl",
     "self-test results counted as user inferences"),
    ("top_demo_wrong_feature", "rtl/standard/de2i150_top.v",
     ".demo_x0(rom_x0)", ".demo_x0(rom_x1)", "top_parallel",
     "demo mode feeds the wrong feature (the bug the reference testbench missed)"),
    ("top_key_in_pc_mode", "rtl/standard/de2i150_top.v",
     ".demo_go(key1_press & rom_mode)", ".demo_go(key1_press)",
     "top_parallel", "KEY[1] works in PC mode"),
    ("top_frame_any_mode", "rtl/standard/de2i150_top.v",
     ".uart_go(frame_valid & pc_mode)", ".uart_go(frame_valid)",
     "top_parallel", "frames accepted outside PC mode"),
    ("top_digits_swapped", "rtl/standard/de2i150_top.v",
     "code1 = {1'b0, d_tens};\n                code0 = {1'b0, d_ones};",
     "code1 = {1'b0, d_ones};\n                code0 = {1'b0, d_tens};",
     "top_parallel", "self-test score shown as 124 instead of 142"),
    # optimized design and the unit test of class_score
    ("class_score_no_add_en", "rtl/standard/class_score.v",
     ".clk(clk), .rst_n(rst_n), .en(add_en),", ".clk(clk), .rst_n(rst_n), .en(1'b1),", "class_score_q4_12",
     "score not held when add_en=0"),
    ("class_score_wrong_weight", "rtl/standard/class_score.v",
     ".a(x1), .b(w1)", ".a(x1), .b(w2)", "class_score_q4_12", "feature 1 uses the weight of feature 2"),
    ("diff_wrong_weight_set", "rtl/optimized/diff_score.v",
     "c2 = (K == 0) ? D0_2 : D1_2;", "c2 = (K == 0) ? D1_2 : D1_2;", "opt_diff_score",
     "d0 uses a weight of d1"),
    ("diff_weight_unsigned", "rtl/optimized/diff_score.v",
     "wire signed [DIFF_W-1:0] c3 =", "wire        [DIFF_W-1:0] c3 =", "opt_diff_score",
     "difference weight treated as unsigned"),
    ("diff_no_bias", "rtl/optimized/diff_score.v",
     "d <= (e0 + e1) + (e2 + e3) + cb;", "d <= (e0 + e1) + (e2 + e3);", "opt_diff_score", "bias forgotten"),
    ("diff_ignores_mul_en", "rtl/optimized/diff_score.v",
     "end else if (mul_en) begin", "end else begin", "opt_diff_score", "products not held when mul_en=0"),
    ("decide_tie_rule", "rtl/optimized/decide3.v",
     "if ((d0 >= d1) && !d0[ACC_W-1])", "if ((d0 > d1) && !d0[ACC_W-1])", "opt_decide3_w17",
     "tie d0 = d1 goes to class 1"),
    ("decide_zero_not_class1", "rtl/optimized/decide3.v",
     "else if (!d1[ACC_W-1])", "else if (d1 > 0)", "opt_decide3_w5_exhaustive",
     "tie s1 = s2 goes to class 2"),
    ("parser8_no_checksum", "rtl/optimized/frame_parser8.v",
     "if (byte_in == chk)", "if (1'b1)", "opt_frame_parser8", "checksum ignored"),
    ("parser8_zero_extend", "rtl/optimized/frame_parser8.v",
     "x1 <= {{8{payload[23]}}, payload[23:16]};", "x1 <= {8'h00, payload[23:16]};", "opt_frame_parser8",
     "negative feature loses its sign"),
    ("parser8_no_timeout", "rtl/optimized/frame_parser8.v",
     "wire timeout = (idle_cnt == TIMEOUT_CYCLES - 1);", "wire timeout = 1'b0;", "opt_frame_parser8",
     "partial frame never dropped"),
    ("opt_valid_skips_stage", "rtl/optimized/iris_svm_diff.v",
     "v2 <= v1; ", "v2 <= accept; ", "opt_core", "valid runs one stage ahead of data"),
    ("opt_shared_bias_not_aligned", "rtl/optimized/iris_svm_diff_shared.v",
     "bias = m_k ? DB1 : DB0;", "bias = k ? DB1 : DB0;", "opt_shared_core", "bias not delayed with its products"),
    ("opt_shared_wrong_score_reg", "rtl/optimized/iris_svm_diff_shared.v",
     "else if (a_valid && !a_k)", "else if (a_valid && a_k)", "opt_shared_core", "d1 stored in place of d0"),
    ("lockstep_led6", "rtl/standard/de2i150_top.v",
     "assign LEDG[6] = bist_mode ? test30 : rx_toggle;", "assign LEDG[6] = rx_toggle;",
     "lockstep_ref_parallel", "LEDG[6] differs from the board-tested build in self-test mode"),
    ("lockstep_latency_byte", "rtl/common/infer_ctrl.v",
     "res_lat   <= (lat_cnt == 8'hFF) ? 8'hFF : lat_cnt + 1'b1;", "res_lat   <= lat_cnt;",
     "lockstep_ref_shared", "latency byte differs from the board-tested build"),
    ("io_led_shifted", "rtl/board_tools/board_io_test.v",
     "assign LEDR      = sw_s;", "assign LEDR      = {sw_s[16:0], 1'b0};", "board_io_test",
     "LEDs one position off"),
]


def run_mutant(m):
    """Return (caught, result line) for one mutant, using a private copy of the project."""
    name, f, old, new, test, meaning = m
    tmp = Path(tempfile.mkdtemp(prefix="mut_"))
    try:
        for d in ("rtl", "tb", "sim", "reference/iris_svm_de2i_150_last_run/rtl"):
            shutil.copytree(ROOT / d, tmp / d, ignore=shutil.ignore_patterns("lib", "logs", "do"))
        target = tmp / f
        text = target.read_text()
        if text.count(old) != 1:
            return False, "%-28s SETUP_ERROR (pattern found %d times)" % (name, text.count(old))
        target.write_text(text.replace(old, new))
        r = subprocess.run([sys.executable, "-I", str(tmp / "sim" / "run_all.py"), test],
                           capture_output=True, text=True)
        line = [l for l in r.stdout.splitlines() if l.startswith(test)]
        verdict = line[0][len(test):].strip() if line else "NO_OUTPUT"
        # only a FAIL verdict of the testbench counts: a compile error or a crash proves nothing
        caught = verdict.startswith("FAIL")
        return caught, "%-28s %-8s %-24s %s | %s" % (name, "CAUGHT" if caught else "MISSED",
                                                     test, meaning, verdict)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    sel = [m for m in MUTANTS if len(sys.argv) < 2 or any(a in m[0] for a in sys.argv[1:])]
    rows, missed = [], 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for caught, row in pool.map(run_mutant, sel):
            missed += 0 if caught else 1
            rows.append(row)
            print(row, flush=True)
    summary = "%d mutants, %d caught, %d missed" % (len(sel), len(sel) - missed, missed)
    print(summary)
    if len(sys.argv) < 2:
        (ROOT / "results" / "verification" / "mutation_results.txt").write_text("\n".join(rows + [summary]) + "\n")


if __name__ == "__main__":
    main()
