# Report section: RTL design and hardware results (author: Nguyễn Hải Phong)

Text for the group report, in English. The Vietnamese explanation of every point is in `03_architecture.md` and `06_results.md`. Numbers come from `results/verification/results.txt`, `results/verification/mutation_results.txt` and `results/fpga/standard/results_summary.md`; recheck them after the final coefficients from the Python model arrive. Items marked TEMPORARY depend on team decisions (`09_team_interface.md`).

## 1. Scope of this part
This section covers the Verilog-2001 RTL of the inference core in two architectures, the system logic for the Terasic DE2i-150 board (EP4CGX150DF31C7), their verification and the implementation results. The model, coefficients and PC program (Vũ) and the official top-level testbench, constraints sign-off and board measurements (Khang) are described in their own sections.

## 2. Arithmetic
Features and weights use signed fixed point Q4.12 (16 bits) on the board; Q4.8 (12 bits) and Q4.4 (8 bits) are evaluated at core level. Standardization is folded into the coefficients offline. Products keep their full 2N-bit width (Q8.24 for Q4.12), the bias is stored at the product scale (24 fractional bits), and scores are 2N+4 bits wide (36 bits). The datapath therefore performs no rounding, truncation or saturation; the only quantization step is the conversion of features to Q4.12, done on the PC (round half up, then saturate). Ties between scores go to the lowest class index. TEMPORARY: coefficients and the Q format are taken from the reference package and cross-checked with an independent integer model (166/166 vectors identical for each format).

## 3. Architectures
Both cores share one interface: a sample is accepted when `valid_in` and `ready_in` are both high, and `valid_out` is a one-cycle pulse that accompanies the predicted class and the three scores.

- **Parallel:** three `class_score` blocks (each: coefficient ROM, four registered multipliers, a two-level registered adder tree) followed by a registered `argmax3`. Latency 3 cycles, initiation interval (II) 1.
- **Shared:** four multipliers and one adder tree are reused for classes 0, 1 and 2 under a four-state controller (IDLE, MUL0, MUL1, MUL2) written in the two-process style of Lecture 5, slide 18. Class tags and the bias travel with the products; scores 0 and 1 are stored, score 2 goes straight to `argmax3`. Latency 6 cycles. With the parameter `OVERLAP = 1` the controller accepts the next sample while class 2 of the current one is being multiplied, giving II = 3 instead of 4; a cycle-level argument and a 250-sample back-to-back test show that consecutive samples never mix.

The design is split into 8 core modules and 10 system modules (2-FF synchronizers, reset synchronizer, key edge detector, UART receiver and transmitter, frame parser with checksum and timeout, response sender, inference controller, demo ROM, 7-segment decoder). All six finite-state machines follow the same two-process style.

## 4. Verification
Every module has a self-checking testbench (18 testbenches, 29 configurations including the three number formats and both architectures). Expected values are produced independently of the RTL: integer arithmetic for the multiplier, 64-bit sums for the adder tree, a reference scan for the argmax, segment names for the 7-segment decoder, and an integer Python model for the cores. The core testbench uses a scoreboard queue and checks all three scores and the label of 150 Iris samples, 16 edge vectors and 84 random vectors, with back-to-back and randomly gapped handshakes and a reset in the middle of a stream. Result: 29/29 configurations pass with zero score or label mismatches. The UART receiver is tested at 115200 baud with a ±3 % baud-rate error, glitches, framing errors and a 30-bit break. Testbench strength was checked by mutation: deliberate one-line RTL bugs, each of which must make the matching testbench fail (results in `results/verification/mutation_results.txt`).

## 5. Implementation results (Quartus Prime 20.1.1 Lite, EP4CGX150DF31C7, 50 MHz constraint)
Core-level comparison (each core wrapped with input/output registers, all data ports as virtual pins, same constraint):

| Core | Format | LE | Registers | 9-bit multiplier elements | Fmax (Slow 1200 mV 85 °C) | Throughput at 50 MHz |
|---|---|---|---|---|---|---|
| Parallel | Q4.12 | 1,739 | 700 | 0 | 88.2 MHz | 50.0 M samples/s |
| Shared, II 3 | Q4.12 | 670 | 465 | 8 | 100.9 MHz | 16.7 M samples/s |
| Shared, II 4 | Q4.12 | 670 | 465 | 8 | 95.5 MHz | 12.5 M samples/s |
| Parallel | Q4.8 / Q4.4 | 1,037 / 532 | 512 / 326 | 0 / 0 | 107.8 / 94.4 MHz | 50.0 M samples/s |
| Shared, II 3 | Q4.8 / Q4.4 | 501 / 384 | 360 / 267 | 8 / 3 | 104.7 / 136.2 MHz | 16.7 M samples/s |

Board images: both full designs meet timing at 50 MHz with positive setup and hold slack, all 108 used pins are assigned from the DE2i-150 manual, and there are no critical warnings (details in `results/fpga/standard/results_summary.md`).

Observations:
1. The parallel core uses **no** embedded multiplier: each of its twelve products has a constant weight, so synthesis implements it with shifts and adds in logic elements. The shared core multiplies by a weight that changes every cycle and uses four 18×18 multipliers (eight 9-bit elements). The comparison is therefore "twelve constant multipliers in logic, II 1" versus "four embedded multipliers, II 3", not "twelve versus four multipliers".
2. The shared core needs 2.6× fewer logic elements than the parallel core at Q4.12, at one third of the throughput.
3. Overlapping samples in the shared core raises throughput by 33 % (II 4 → 3) with no change in logic elements or registers.
4. Logic elements of the parallel core grow roughly with the square of the word length (532, 1,037, 1,739 for 8, 12, 16 bits), as expected for multipliers built from logic.
5. Power figures from the Power Analyzer are vectorless estimates with default toggle rates and are reported only as tool estimates.

Board results: pending (board not yet available).
