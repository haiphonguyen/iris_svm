"""Build the project report: report/project_report/iris_svm_fpga_report.docx

Frame: reference/report/Template.docx (cover page, styles, page size are kept).
Structure and style follow the sample report reference/report/Full/Report_Final.tex: task assignment,
preface, abstract, contents, I. Introduction, II. Theoretical background, III. Specifications,
IV. System design, V. Experimental setup, VI. Verification and results, conclusion, references.
Every number comes from files written by real runs (report_data.py, report_board.py). The text names no
local file and uses no project-internal label, so the report can be read on its own.
Known gaps of the report are listed in report/project_report/known_gaps.md (written by this script).
Page numbers of the contents and of the lists of figures/tables come from a LibreOffice layout pass.

Usage:  python report/project_report/make_report_figures.py   (once, or after new results)
        python report/project_report/build_report.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_data as D
import report_board as RB
from docx_writer import Doc, run, escape, inline

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in report/project_report/)
TEMPLATE = ROOT / "reference" / "report" / "Template.docx"
FIG = ROOT / "report" / "project_report" / "figures"
OUT = ROOT / "report" / "project_report" / "iris_svm_fpga_report.docx"

TITLE = "IRIS FLOWER CLASSIFIER USING A LINEAR SUPPORT VECTOR MACHINE (SVM) ON FPGA"
MEMBERS = [("Phan Trường Khang", "20233912"), ("Đào Nguyên Minh Vũ", "20233948"), ("Nguyễn Hải Phong", "20233928")]
CLS = ["setosa", "versicolor", "virginica"]

# Tests of tools that only check the board wiring, and the comparison with a design that is not part
# of this report, are not reported.
NOT_REPORTED_TESTS = ("lockstep_ref_parallel", "lockstep_ref_shared", "board_io_test", "gpio_scan", "pin_finder")
NOT_REPORTED_MUTANTS = ("lockstep_led6", "lockstep_latency_byte", "io_led_shifted")


# ------------------------------------------------------------------ cover page from the template
def cover_xml():
    import zipfile
    x = zipfile.ZipFile(TEMPLATE).read("word/document.xml").decode("utf-8-sig")
    body = x[x.index("<w:body>") + 8:]
    paras = re.findall(r"<w:p[ >].*?</w:p>", body, flags=re.S)
    out = []
    members = list(MEMBERS)

    def retext(p, new, bold=None, size=None):
        ppr = re.search(r"<w:pPr>.*?</w:pPr>", p, flags=re.S)
        rpr = re.search(r"<w:r[ >].*?(<w:rPr>.*?</w:rPr>)", p, flags=re.S)
        rp = rpr.group(1) if rpr else ""
        if size:
            rp = re.sub(r'<w:sz w:val="\d+" />', '<w:sz w:val="%d" />' % size, rp)
            rp = re.sub(r'<w:szCs w:val="\d+" />', '<w:szCs w:val="%d" />' % size, rp)
        if bold is not None:
            rp = re.sub(r'<w:b w:val="\d" />', '<w:b w:val="%d" />' % int(bold), rp)
            rp = re.sub(r'<w:bCs w:val="\d" />', '<w:bCs w:val="%d" />' % int(bold), rp)
        return "<w:p>%s<w:r>%s<w:t xml:space=\"preserve\">%s</w:t></w:r></w:p>" % (
            ppr.group(0) if ppr else "", rp, escape(new))

    for p in paras:
        text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
        if "TABLE OF CONTENTS" in text:
            break
        if "[Project Title]" in text:
            out.append(retext(p, TITLE, bold=True, size=30))
        elif "[Instructor Name]" in text:
            out.append(p.replace("[Instructor Name]", "Dr. Võ Lê Cường"))
        elif "[Full Name]" in text:
            name, sid = members.pop(0)
            out.append(p.replace("[Full Name]", name, 1).replace("[Student ID]", sid, 1))
            if not members:
                out.append(retext(p, "Class ID: 175826"))
        elif "[MM/YYYY]" in text:
            out.append(p.replace("[MM/YYYY]", "12/2026"))
        else:
            out.append(p.replace("SCHOOL OF ELECTRONIC AND ELECTRICAL ENGINEERING",
                                 "SCHOOL OF ELECTRICAL AND ELECTRONIC ENGINEERING"))
    return "".join(out)


def pct(a, b):
    return 100.0 * (a / b - 1.0)


def build(pages=None):
    d = Doc(TEMPLATE)
    q = D.quartus_rows()
    sim_rows, _ = D.sim_results()
    mut_rows, _ = D.mutation_results()
    hp, hs = D.hierarchy("iris_parallel"), D.hierarchy("iris_shared")
    cp_p, cp_s = D.critical_path("iris_parallel"), D.critical_path("iris_shared")
    ml = D.ml_data()
    M = RB.load()
    R = M["run"]
    SEL, OQ, QO, PW, CMP = M["SEL"], M["OQ"], M["QO"], M["PW"], M["CMP"]
    LM = RB.jl(ROOT / "results" / "model" / "optimized" / "opt_model.json")
    # Optimized design with the shared core: SO["board"] is False until it has been measured on the board.
    SO, fsh = RB.shared_opt(), QO[RB.SHARED_OPT]
    SEED = RB.jl(ROOT / "results" / "fpga" / "optimized" / "seed_study.json")
    KSH = "Optimized, shared"

    def seeds(kind, arch, key):
        v = [r["power_mw"]["vectorless"]["core_dyn"] if key == "dyn" else RB.num(r[key])
             for r in SEED if r["kind"] == kind and r["arch"] == arch]
        assert len(v) == 3 and all(r["exit"] == 0 for r in SEED)
        return min(v), sum(v) / 3, max(v)
    T = SEL["table"]
    BASE, LDA = "std: OvR SVM 4f C=1", "LDA 4f"
    fin = QO[RB.OPT]
    TL = {k: RB.tally(R[k]["results"]) for k in R}
    ER = {k: RB.errors(R[k]["results"]) for k in R}
    rep_rows = [r for r in sim_rows if r["name"] not in NOT_REPORTED_TESTS]
    total_checks = sum(r["checks"] for r in rep_rows)
    mut = [m for m in mut_rows if m["name"] not in NOT_REPORTED_MUTANTS]
    n_mut, n_caught = len(mut), sum(1 for m in mut if m["status"] == "CAUGHT")
    fo, fs = CMP["fmax_spread"]["opt"], CMP["fmax_spread"]["std"]
    le_std, le_opt = RB.num(q["iris_parallel"]["le"]), RB.num(fin["le"])
    x_par, x_opt = R["parallel"]["stress"]["samples_per_s"], R["optimized"]["stress"]["samples_per_s"]
    rtt = {k: R[k]["link"]["rtt"] for k in R}
    first = {k: R[k]["results"]["T2"]["passes"][0] for k in R}
    held = {k: R[k]["results"]["T1"]["correct"] for k in R}

    def child(h, name):
        for c in h["__children__"]:
            if c["name"] == name:
                return c
        raise KeyError(name)

    # ============================================================ front matter
    d.section_break(fmt=None, footer=False)            # ends the cover section
    d.front_heading("TASK ASSIGNMENT")
    d.p("**Milestone**", indent_first=False)
    d.bullets([
        "**Week 1-2: Foundation phase**\nSurvey of papers, code repositories and FPGA platforms; project scope and "
        "specification.",
        "**Week 3: Model and number formats**\nData split, training, fixed-point model, coefficient and test-vector "
        "export; numerical and interface specification.",
        "**Week 4-5: Hardware design (RTL)**\nParallel and shared cores, system modules and their testbenches.",
        "**Week 6: Integration**\nPC link, board design, synthesis, timing closure and system simulation.",
        "**Week 7: Hardware deployment**\nProgramming and measurements on the FPGA board.",
        "**Week 8: Optimization and report**\nModel selection, difference datapath, link study and final reporting.",
    ], align="left")
    d.p("**Task assignment table**", indent_first=False)
    d.table([
        ["Week", "Task", "Output", "Member"],
        ["1-2", "Survey: papers 1-4, repositories 1-3, platforms 1-3", "Survey tables", "Vũ"],
        ["", "Survey: papers 5-7, repositories 4-7, platforms 4-6", "Survey tables", "Phong"],
        ["", "Survey: papers 8-10, repositories 8-10, platforms 7-10", "Survey tables", "Khang"],
        ["", "Scope and requirements", "Specification", "All"],
        ["3", "Data split, training, quantization, coefficient export", "Coefficients, test vectors", "Vũ"],
        ["", "Number formats, core interface", "Numerical and interface specification", "Phong"],
        ["", "Quartus project, pin and timing constraints", "Constraint files", "Khang"],
        ["4", "Multipliers, adder tree, argmax, parallel core", "Parallel core", "Phong"],
        ["", "Testbenches, scoreboard", "Self-checking testbenches", "Khang"],
        ["5", "Shared core and its controller", "Shared core", "Phong"],
        ["", "Regression in three word lengths", "Regression results", "Khang"],
        ["", "PC program", "PC application", "Vũ"],
        ["6", "UART, frame parser, controllers, top level", "Board design", "Phong"],
        ["", "Synthesis, timing analysis, programming", "Resource and timing reports", "Khang"],
        ["7", "On-board measurements", "Board results", "Khang"],
        ["", "Comparison of the board answers with the model", "Accuracy analysis", "Vũ"],
        ["8", "Linear models at the hardware word length", "Optimized coefficients", "Vũ"],
        ["", "Difference datapath, 8-bit board design", "Optimized core", "Phong"],
        ["", "Frame size and baud-rate measurements", "Link results", "Khang"],
        ["", "Report", "", "All"],
    ], [0.6, 3.6, 2.6, 0.9], caption="Task assignment", font_size=18, label="tasks")

    d.front_heading("PREFACE")
    d.p("Conducting engineering research and hardware implementation is a rigorous and challenging endeavor, "
        "requiring not only perseverance and high concentration but also a strong spirit of collaboration. With the "
        "dedicated support of our instructor and the tireless efforts of all group members, we are proud to have "
        "completed this project—Iris Flower Classifier Using a Linear Support Vector Machine (SVM) on FPGA—for the "
        "course Digital System Design with Verilog HDL within the allotted time.")
    d.p("We would like to express our sincere gratitude to all the lecturers in the School of Electrical and "
        "Electronic Engineering (SEEE), Hanoi University of Science and Technology. Your dedication to teaching has "
        "provided us with the essential foundational knowledge in digital design and embedded systems that made "
        "this work possible.")
    d.p("We would like to extend a special and heartfelt thank you to our course instructor, Dr. Võ Lê Cường. His "
        "guidance, encouragement, and constructive feedback throughout the semester were instrumental to our "
        "success; he was always available to steer us in the right direction whenever we faced technical "
        "obstacles, and his mentorship went far beyond routine classroom instruction. We are also deeply grateful "
        "to SigM Lab for generously providing the Terasic DE2i-150 FPGA board, which enabled us to carry out "
        "hands-on hardware implementation, live UART communication, and real-board verification.")
    d.p("Because combining machine learning algorithms with fixed-point FPGA hardware design in Verilog HDL "
        "involves demanding trade-offs across quantization, pipelining, timing closure, and verification, we "
        "encountered significant challenges along the way. Despite our best efforts to research, verify, and "
        "refine every component, unavoidable shortcomings or errors in our analysis and explanation may still "
        "remain. We sincerely hope to receive understanding and constructive feedback from our teachers and peers "
        "to help us improve in future work.")
    d.p("Finally, we wish all of our teachers good health, happiness, and continued success in their careers. We "
        "also wish our fellow students the determination to strive for excellence and achieve great success in "
        "their studies.")

    d.h(1, "ABSTRACT")
    d.p("This work implements a three-class linear classifier for the Iris flower dataset in Verilog RTL on the "
        "Cyclone IV GX FPGA of a Terasic DE2i-150 board. Feature standardization is folded into the coefficients, "
        "so the hardware evaluates the class scores in exact signed fixed-point arithmetic without rounding inside "
        "the datapath. A standard one-vs-rest linear SVM is implemented as a parallel core (latency 3 cycles, one "
        "sample per cycle) and as a resource-shared core with four multipliers (latency 6 cycles, one sample "
        "every 3 cycles), both integrated with a UART link to a PC, a standalone demonstration and an on-chip "
        "self-test. Every module is verified by self-checking testbenches against a bit-exact golden model. "
        "Measurements on the board show that the accuracy of the standard design is limited by the training "
        "method and its throughput by the serial link, not by the hardware. An optimized design therefore "
        "replaces the SVM with linear discriminant analysis at 8 bits, computes two score differences instead "
        "of three scores and uses a shorter request frame on a faster link. On the board, the standard design "
        "classifies %d/30 held-out and %d/150 samples correctly and the optimized design %d/30 and %d/150, with "
        "every answer identical to the golden model. The optimized design uses %.0f %% fewer logic elements, "
        "raises Fmax by about 60 %% and sustains %s classifications per second, %.1f times the standard design. A "
        "resource-shared version of the optimized core gives the same answers and saves a further "
        "%.0f %% of the logic elements at half the core throughput."
        % (held["parallel"], first["parallel"]["correct"], held["optimized"], first["optimized"]["correct"],
           -pct(le_opt, le_std), f"{x_opt:,.0f}", x_opt / x_par, -pct(RB.num(fsh["le"]), le_opt)))

    d.front_heading("CONTENTS")
    d.toc_placeholder("TOC")
    d.front_heading("LIST OF FIGURES")
    d.toc_placeholder("LOF")
    d.front_heading("LIST OF TABLES")
    d.toc_placeholder("LOT")
    d.section_break(fmt="lowerRoman", start=1)         # ends the front-matter section

    # ============================================================ I. INTRODUCTION
    d.h(1, "I. INTRODUCTION")
    d.p("Machine-learning classifiers are increasingly placed next to the sensors that feed them: an industrial "
        "monitor flags a bearing fault from vibration features, a wearable device detects stress or a seizure "
        "from physiological signals, and a radar interface recognizes a hand gesture [5], [8], [10], [11]. Such "
        "systems must turn a few measurements into a decision within a bounded time and with limited hardware. "
        "Software on a processor is flexible, while dedicated hardware on an FPGA computes all products of a "
        "decision in parallel with a latency fixed to the clock cycle.")
    d.p("Moving a trained classifier into hardware raises practical questions. The floating-point model must be "
        "converted to fixed-point arithmetic without changing its decisions; the number of multipliers trades "
        "area against speed; every score and label of the RTL must be checked against a reference model; and the "
        "end-to-end throughput depends on the link that delivers the samples as much as on the datapath that "
        "classifies them. A small, well-known problem lets each of these effects be measured in isolation.")
    d.p("In this project, we implement the inference of a linear classifier for the Iris dataset [2], [29] on "
        "the FPGA of a Terasic DE2i-150 board [1]. Each sample has four measurements in centimeters (sepal length "
        "and width, petal length and width) and belongs to one of three species: *setosa*, *versicolor* or "
        "*virginica*. Training runs on a PC; the FPGA receives the measurements and returns the class. This work "
        "targets the following objectives:")
    d.bullets([
        "Train a linear classifier on a reproducible split of the Iris dataset, fold the standardization into "
        "the coefficients, choose a fixed-point format that keeps the decisions of the floating-point model, and "
        "export coefficients and test vectors for the hardware automatically.",
        "Implement the inference in synthesizable Verilog-2001 as small modules, with two architectures behind "
        "one valid/ready interface: a parallel core and a resource-shared core.",
        "Integrate the core with a UART link to a PC program, a standalone demonstration and an on-chip "
        "self-test, and validate the complete design on the FPGA board.",
        "Verify every module with a self-checking testbench against a bit-exact golden model.",
        "Identify what limits accuracy, area and throughput, and evaluate an optimized design with measurements "
        "before and after on the same board.",
    ])

    d.p("The report follows the design flow. Chapter II gives the theory the design relies on and surveys related "
        "work. Chapter III specifies the system, Chapter IV describes the standard hardware design and Chapter V "
        "the model, the number formats and the measurement setup. Chapter VI verifies the standard design and "
        "reports its implementation and on-board results. Chapter VII analyzes what limits the standard design, "
        "derives the optimized design from that analysis and compares the two designs on the same board.")

    # ============================================================ II. THEORETICAL BACKGROUND
    d.h(1, "II. THEORETICAL BACKGROUND")
    d.h(2, "1. Linear Classifiers")
    d.p("**Input/Output:** The input is a feature vector **x** = (x_{0}, x_{1}, x_{2}, x_{3}) of four "
        "measurements in centimeters. The output is a class ĉ ∈ {0, 1, 2}, with 0 = setosa, 1 = versicolor and "
        "2 = virginica.")
    d.p("**Linear scores:** A linear classifier computes one score per class,")
    d.equation("s_{k} = w_{k,0}·x_{0} + w_{k,1}·x_{1} + w_{k,2}·x_{2} + w_{k,3}·x_{3} + b_{k} ,     k = 0, 1, 2")
    d.p("and predicts the class with the largest score, ĉ = argmax_{k} s_{k}. When two scores are equal, the "
        "hardware returns the lowest class index. The classifier stores only 12 weights and 3 biases, and its "
        "cost per decision is fixed: 12 multiplications, 12 additions and the comparisons of the argmax.")
    d.p("**Linear SVM (one-vs-rest):** A linear Support Vector Machine learns, for each class k, a hyperplane "
        "that separates class k from the other two classes (one-vs-rest) [3]. With labels y_{i} ∈ {−1, +1} "
        "and the squared hinge loss, each binary classifier solves")
    d.equation("min_{w,b}  ½‖w‖^{2} + C · Σ_{i} max(0, 1 − y_{i}(w·x_{i} + b))^{2}")
    d.p("where C balances a wide margin against training errors. The three resulting score functions are "
        "evaluated together and the argmax gives the class.")
    d.p("**Linear discriminant analysis (LDA):** LDA models each class as a Gaussian distribution with mean "
        "μ_{k} and a covariance matrix Σ shared by all classes [29], [30]. The logarithm of the posterior "
        "probability then differs between classes only by a linear function of **x**:")
    d.equation("s_{k} = μ_{k}^{T} Σ^{−1} x − ½ μ_{k}^{T} Σ^{−1} μ_{k} + log π_{k}")
    d.p("where π_{k} is the prior probability of class k. LDA has the same form as the linear SVM scores, so the "
        "same datapath evaluates either model; only the coefficients change.")
    d.h(2, "2. Standardization Folding")
    d.p("The models are trained on standardized features z_{i} = (x_{i} − μ_{i}) / σ_{i}, where μ_{i} and "
        "σ_{i} are the mean and standard deviation of feature i over the training set. Substituting z into the "
        "score gives an equivalent model on the raw measurements:")
    d.equation("w'_{k,i} = w_{k,i} / σ_{i} ,          b'_{k} = b_{k} − Σ_{i} w_{k,i}·μ_{i} / σ_{i}")
    d.p("The FPGA therefore receives the measurements in centimeters and needs no subtraction or division.")
    d.h(2, "3. Fixed-Point Arithmetic")
    d.p("**Fixed-point quantization (Qm.n):** A signed Qm.n number has m integer bits including the sign and n "
        "fractional bits, so a stored integer q represents q·2^{−n}. A real value x is converted by")
    d.equation("q = sat( round( x · 2^{n} ) ) ,          x̂ = q · 2^{−n}")
    d.p("where sat(·) saturates to the signed (m+n)-bit range. The step is Δ = 2^{−n} and the representable "
        "range is [−2^{m−1}, 2^{m−1} − 2^{−n}].")
    d.p("**Exact datapath:** The product of two signed N-bit numbers needs 2N bits; the sum of four products "
        "needs two more bits and adding the bias one more, so 2N + 3 bits are enough. The standard design uses an "
        "accumulator of 2N + 4 bits and stores the bias with 2n fractional bits, the scale of the products. "
        "The datapath then never shifts, rounds or saturates, and the only quantization is that of the inputs "
        "and coefficients, which makes the hardware reproducible bit for bit by an integer model.")
    d.h(2, "4. Argmax from Score Differences")
    d.p("The argmax with the lowest-index tie rule depends only on the signs of three comparisons. With")
    d.equation("d_{0} = s_{0} − s_{2} ,          d_{1} = s_{1} − s_{2}")
    d.p("the comparisons become s_{0} ≥ s_{1} ⇔ d_{0} ≥ d_{1}, s_{0} ≥ s_{2} ⇔ d_{0} ≥ 0 and s_{1} ≥ s_{2} "
        "⇔ d_{1} ≥ 0. The class is 0 if d_{0} ≥ d_{1} and d_{0} ≥ 0, 1 if d_{1} ≥ 0, and 2 otherwise. Since "
        "d_{k} = (w_{k} − w_{2})·x + (b_{k} − b_{2}), the two differences are themselves linear scores with "
        "pre-computed difference coefficients: 8 products replace 12, and the decision needs two values "
        "instead of three.")
    d.h(2, "5. Hardware Concepts")
    d.p("**Pipelining, latency and initiation interval:** *Latency* is the number of clock cycles from the edge "
        "at which a sample is accepted to the cycle in which its result is valid. The *initiation interval* (II) "
        "is the minimum number of cycles between two accepted samples, so the throughput is f_{clk} / II. "
        "Registers between stages shorten the critical path and add latency; a valid bit that travels with the "
        "data marks which stage holds a real sample.")
    d.p("**Parallel and shared architectures:** A sum of products can be computed with one multiplier per "
        "product or with fewer multipliers reused over several clock cycles. Duplicating hardware gives speed; "
        "reusing it saves area at the cost of a larger initiation interval.")
    d.p("**Valid/ready handshake:** A sample is transferred on a clock edge at which `valid_in` and `ready_in` "
        "are both 1; while `ready_in` is 0 the sender holds the sample. A one-cycle `valid_out` pulse "
        "accompanies the result of the same sample.")
    d.p("**UART 8N1:** A byte is sent as a start bit (0), eight data bits with the least significant bit first "
        "and a stop bit (1). One bit lasts f_{clk} / baud clock cycles, about 434 cycles at 115,200 baud and "
        "50 MHz. The receiver detects the falling edge of the start bit, checks the line again in the middle of "
        "the start bit and samples every data bit in its middle.")
    d.p("**Asynchronous inputs:** Switches, keys and the UART line change without relation to the clock. A "
        "flip-flop that samples such a signal near a clock edge can become metastable, so every asynchronous "
        "input passes through two flip-flops before it is used. The reset is asserted asynchronously and "
        "released synchronously.")
    d.p("**Finite-state machines:** All state machines use a two-process style: the state register in a clocked "
        "`always` block with non-blocking assignments, and the next-state and output logic in a combinational "
        "`always @(*)` block with default values and a `default` branch; state names are `localparam` constants.")

    d.h(2, "6. Related Work")
    d.h(3, "Scientific papers")
    d.p("Table {T:papers} summarizes ten SVM hardware studies. For papers [12] and [13] only the abstracts "
        "were accessible, so their figures are quoted from the abstracts.")
    d.table([
        ["Ref.", "Paper", "Main features and strengths", "Reported results", "Gap for this project"],
        ["[4]", "FPGA-Accelerated ECG Analysis: Narrative Review of Signal Processing, ML/DL Models, and Design "
         "Optimizations", "Review of FPGA ECG pipelines including SVM and neural classifiers; relates "
         "preprocessing, arithmetic and hardware organization.", "A review: no single accuracy or accelerator "
         "result; tables summarize separate studies.", "Controlled evaluation of precision and multiplier sharing "
         "for a small three-class linear classifier."],
        ["[5]", "A Low-Resource Hardware Design for Bearing Fault Detection Using SVMs", "Compact feature "
         "extraction and one-vs-one SVM; quantization and normalization for bearing diagnostics.", "CWRU accuracy "
         "96.93 % (single-variate), 98.42 % (multi-variate); 409 LUTs, 299 FFs, 1 DSP, 2 BRAMs.",
         "Resource-accuracy trade-off for four-feature, three-class one-vs-rest inference."],
        ["[6]", "Embedded Hardware-Efficient FPGA Architecture for SVM Learning and Inference", "Parallel SMO with "
         "adaptive kernel datapath, error updates and clock gating for learning and inference.", "Maxima across "
         "benchmarks: 98 % accuracy; 2,427 training iterations/s; training power 47 mW; up to 51,640 "
         "iterations/J.", "Inference latency and resources of a linear datapath without on-chip training."],
        ["[7]", "HLS-based dataflow hardware architecture for SVM in FPGA", "Scalable dataflow with adjustable "
         "parallelism; fixed- and floating-point SVM on ZedBoard.", "MNIST, 784 features, 16,036 support vectors: "
         "98.56 % float vs 98.55 % fixed point; fixed-point latency 15.72 ms.", "Effect of word length and "
         "multiplier sharing on a small linear core on Cyclone IV."],
        ["[8]", "Real-Time Radar-Based Hand Motion Recognition on FPGA Using a Hybrid Deep Learning Model",
         "CNN feature extraction followed by a multiclass SVM; ZCU102 and KR260.", "Peak algorithm accuracy "
         "98.91 %; CNN+SVM 96.13 % (ZCU102) and 95.42 % (KR260), evaluated offline on board-extracted features.",
         "An RTL decision stage verified against integer reference scores."],
        ["[9]", "Enhancing crop yield classification with SVM implementation on PYNQ-Z2", "HLS SVM on PYNQ-Z2; "
         "compares memory organization and parallel execution.", "Parallel BRAM configuration: execution time "
         "-96.43 % vs software; on-chip power 1.657 W; 28.47 % slices.", "Controlled comparison of parallel and "
         "shared-multiplier Verilog cores under identical data, precision and clock."],
        ["[10]", "Low-Power FPGA Implementation of Twin SVM-Based Epileptic Seizure Detection", "Virtex-7 "
         "TSVM/SMO hardware; MATLAB EEG preprocessing and feature selection.", "CHB-MIT EEG; the abstract reports "
         "1.6-fold lower power than the cited SVM implementation.", "Resource and latency trade-offs of "
         "inference-only linear classification on a teaching FPGA."],
        ["[11]", "Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal Wearables",
         "Design-space exploration of over 1,200 bespoke classifiers (SVM, MLP, DT) with 4-10-bit quantization; "
         "fully parallel circuits with hard-wired coefficients.", "WESAD linear SVM: 85 % accuracy, 25 features, "
         "10-bit precision, 0.12 mW, 0.7 ms latency.", "Word length versus accuracy when the classifier is mapped "
         "to FPGA logic and embedded multipliers."],
        ["[12]", "A novel accelerated sparse SVM (AS-SVM) algorithm for binary classification of DNA sequences",
         "Exploits model sparsity to cut memory and arithmetic; FPGA accelerates inference; ZCU102.",
         "From the abstract: 132.33 MHz; 0.86 % LUT, 0 % BRAM, 3.3 % DSP; 0.678 W.", "Three-class, dense "
         "four-feature model; resources in absolute counts."],
        ["[13]", "FPGA-based ML adaptive accelerator: a partial reconfiguration approach", "SVM, KNN and DNN "
         "accelerators share reconfigurable area; a K-nearest-centroid selector picks the classifier per input.",
         "From the abstract: up to 45 % lower resource use than a static design; up to 8 % higher accuracy than "
         "software; four datasets.", "Resource sharing inside one fixed classifier at the multiplier level."],
    ], [0.45, 1.9, 2.0, 2.0, 1.75], caption="Recent SVM hardware studies and reported results", font_size=17,
        label="papers")
    d.p("The studies tailor arithmetic and feature processing to the trained model: [7] keeps the MNIST accuracy "
        "within 0.01 % when moving to fixed point, and [11] explores 4-10-bit coefficients. Their speed and power "
        "figures describe different units of work (training, whole pipelines, single inferences) on different "
        "devices and cannot be compared directly. This project therefore keeps one model from training to RTL and "
        "compares architectures and word lengths on one device, with identical coefficients, vectors, tool "
        "version and clock constraint, changing one factor at a time.")
    d.h(3, "Source-code repositories")
    d.table([
        ["Ref.", "Repository", "Main features and strengths", "Limitations and use in this project"],
        ["[14]", "Aakash5014 / svm-accelerator-on-fpga", "Iris, Python, Verilog, Q8.8 arithmetic and "
         "coefficient-file export: closest to the topic.", "Workflow reference only: one-vs-one SVC instead of "
         "one-vs-rest LinearSVC."],
        ["[15]", "GauravSingh789 / Cascaded-SVM-on-FPGA", "Verilog cascade SVM with separate ML, RTL, testbench "
         "and synthesis-report parts.", "Reference for project organization; a cascade digit classifier."],
        ["[16]", "Ad1thh / Pesticide Detection using SVM", "Verilog and MATLAB, three-stage pipeline, Q16.16 "
         "arithmetic for spectral data.", "Different data; useful for number representation and pipeline "
         "partitioning."],
        ["[17]", "floAfentaki / EDA-Driven-ML-Circuits-for-Flexible-Electronics", "Code of [11]: Verilog SVM, MLP "
         "and decision trees, quantization and pruning.", "Quantization method only; no testbench for the SVM "
         "designs."],
        ["[18]", "MohamedhaysamECE / SVM-Acceleration-on-ZCU102-FPGA", "ZCU102 SVM acceleration, "
         "hardware/software partitioning, execution-time analysis.", "Different board and flow; benchmarking "
         "reference only."],
        ["[19]", "aarav18 / svm-fpga-opt", "HLS, pipelining, parallelism and parameter exploration on ZedBoard.",
         "Different tool chain; not used as a reference design."],
        ["[20]", "custom-computing-ic / SVM", "Incremental/decremental SVM with configurable parallelism.",
         "Epsilon-SVR example on MaxJ/Maxeler; architectural reference only."],
        ["[21]", "cam-n / human-detection-hog-svm", "Verilog HOG features and a linear SVM using one "
         "floating-point multiplier and adder in sequence; Quartus and ModelSim flow.", "Example of a serial "
         "single-MAC SVM datapath; its system testbench is not self-checking."],
        ["[22]", "scikit-learn / scikit-learn", "LinearSVC (one-vs-rest), LinearDiscriminantAnalysis, "
         "StandardScaler, model selection and metrics.", "Used for training (version 1.9.1); floating point only."],
        ["[23]", "cjlin1 / libsvm", "C/C++ SVM library with several SVM types and kernels.", "Multiclass by "
         "one-against-one voting; algorithm comparison only."],
    ], [0.45, 2.1, 2.6, 2.6], caption="Source-code repositories", font_size=17)
    d.h(3, "FPGA platforms")
    d.table([
        ["No.", "Platform", "Project-relevant features", "Suitability"],
        ["1", "Digilent Basys 3", "Artix-7; USB-UART, switches, LEDs, seven-segment display.", "Convenient for RTL "
         "tests and label display; needs a protocol for four features."],
        ["2", "Digilent Arty A7-100T", "Artix-7 100T; Pmod connectors and expansion pins.", "Much of the device is "
         "unused; the demonstration needs a PC or extra peripherals."],
        ["3", "Digilent Nexys A7-100T", "Artix-7; USB-UART, switches, LEDs, seven-segment display.", "Convenient "
         "for display and debugging."],
        ["4", "Digilent Arty S7", "Spartan-7; USB-UART, Pmod and expansion pins.", "Suitable for a small design "
         "and PC link; no seven-segment display."],
        ["5", "Digilent Cmod A7-35T", "Compact Artix-7 module; USB-JTAG and USB-UART.", "Needs extra peripherals "
         "for a standalone demonstration."],
        ["6", "Digilent Zybo Z7", "Zynq-7000 (ARM + FPGA).", "Software-hardware partitioning possible, but the "
         "processor-logic interface adds integration effort."],
        ["7", "Digilent Cora Z7-07S", "XC7Z007S, one Cortex-A9; 14,400 LUTs, 66 DSP slices; USB-UART wired to the "
         "processor.", "No switches or seven-segment display; a logic-only UART cannot reach the USB-UART."],
        ["8", "Digilent Arty Z7-20", "XC7Z020, two Cortex-A9; 53,200 LUTs, 220 DSP slices; HDMI, Ethernet.",
         "ARM vs FPGA comparison possible, but needs AXI integration; no seven-segment display."],
        ["9", "PYNQ-Z2 (TUL)", "XC7Z020; Python/Jupyter overlays; HDMI, audio, Ethernet.", "Convenient Python "
         "control, but needs an OS image, overlay and block design."],
        ["10", "**Terasic DE2i-150 (selected)**", "Cyclone IV GX EP4CGX150DF31: 149,760 LEs, 6,480 Kbit memory, "
         "360 18x18 multipliers; on-board USB-Blaster; RS-232 port; 40-pin GPIO header; 18 switches, 4 debounced "
         "keys, 27 LEDs, 8 seven-segment digits; 50 MHz clock [1].", "Selected: a Verilog UART reaches the PC "
         "through the GPIO header, and the switches, keys, LEDs and digits support a standalone demonstration."],
    ], [0.35, 1.6, 3.4, 2.9], caption="Comparison of FPGA platforms", font_size=17)
    d.h(3, "Commercial inference products")
    d.p("No licensable SVM IP core with a public datasheet was found; the products in Table {T:commercial} target "
        "neural networks on other FPGA families, and the one commercial SVM block found is a Simulink block "
        "without HDL generation. Their value for this project lies in the engineering practice they document.")
    d.table([
        ["Ref.", "Product (vendor)", "Architecture and targets", "Vendor-stated figures", "Lesson for this project"],
        ["[24]", "DPUCZDX8G with Vitis AI (AMD)", "Micro-coded, deeply pipelined CNN processor; INT8 "
         "post-training quantization; Zynq UltraScale+.", "8 configurations, 512 to 4,096 peak operations per "
         "clock.", "State throughput as parallel MACs per cycle; re-check accuracy after quantization."],
        ["[25]", "VectorBlox SDK and CoreVectorBlox IP (Microchip)", "Software-configured overlay; INT8 TFLite "
         "models; bit-accurate simulator; PolarFire.", "MobileNet-v1: 11.814 ms, Top-1 70.1 % (TFLite) vs 70.1 % "
         "(hardware).", "Report software and bit-accurate hardware accuracy side by side."],
        ["[26]", "sensAI (Lattice)", "Low-power near-sensor AI stack with CNN accelerator IP.", "No power or "
         "accuracy figures on the product page; one demo at 40 FPS.", "Always state the measurement conditions."],
        ["[27]", "TinyML Platform (Efinix)", "RISC-V SoC with a configurable TinyML accelerator; Titanium "
         "FPGAs.", "Accelerator alone: 26,005 LUTs, 20,071 FFs, 87 M10K, 46 DSP (Ti60F225).", "Report resources "
         "per module; check outputs against a golden model."],
        ["[28]", "ClassificationSVM Predict block (MathWorks)", "Simulink block for one-class and binary SVM; "
         "C/C++ code generation and fixed-point conversion; no HDL generation listed.", "No performance figures; "
         "fixed-point defaults: floor rounding, no saturation.", "Choose and document rounding and overflow modes "
         "explicitly."],
    ], [0.45, 1.6, 2.1, 1.9, 2.0], caption="Commercial machine-learning inference products", font_size=17,
        label="commercial")

    # ============================================================ III. SPECIFICATIONS
    d.h(1, "III. SPECIFICATIONS")
    d.h(2, "1. Functional Requirements")
    d.figure(FIG / "fig_system_overview.png", "High-level system design", 6.2, label="overview")
    d.p("Figure {F:overview} summarizes the system. A PC program quantizes the four measurements of a flower, "
        "sends them to the FPGA in a request frame over a serial link, and receives the predicted class together "
        "with the number of clock cycles the core needed. Without a PC, the board classifies stored samples "
        "selected with the switches, and an on-chip self-test classifies the whole dataset and displays the "
        "number of correct answers. Table {T:fr} lists the functional requirements and how each is verified.")
    d.table([
        ["Requirement", "Target", "Verification", "Status"],
        ["Classify the 3 Iris species from 4 features with a linear classifier", "3 scores and 1 label per "
         "sample", "core test with scoreboard", "Met (simulation, board)"],
        ["Coefficients generated by script from the trained model", "12 weights and 3 biases per format",
         "coefficient ROM test", "Met"],
        ["Exact score s = Σ w·x + b: no truncation, no overflow", "0 error against the integer model",
         "multiplier and adder tests, worst case", "Met"],
        ["Label = largest score; ties go to the lowest class index", "all tie patterns", "argmax test", "Met"],
        ["valid/ready handshake; one-cycle valid_out with the label and the scores", "1-cycle valid_out pulse with class and 3 scores", "core and controller "
         "tests", "Met"],
        ["Parallel and shared cores with the same ports and the same results", "bit-identical", "core test, both "
         "architectures", "Met"],
        ["Word length set by one parameter", "Q4.4, Q4.8, Q4.12", "core test in 3 formats", "Met"],
        ["KEY[0] resets everything, also during an operation", "no stale result", "every testbench", "Met"],
        ["Standalone mode: SW[3:1] selects 1 of 8 stored samples, KEY[1] runs, display shows the class",
         "8 samples", "system test, board", "Met (simulation, board)"],
        ["PC mode over UART 8N1 with the request and answer frames of Table {T:frames}", "compatible with the PC "
         "program", "system test, co-simulation, board", "Met (simulation, board)"],
        ["Reject bad frames (checksum, missing bytes for 20 ms, noise)", "no answer; next frame correct",
         "frame parser and system tests, board", "Met (simulation, board)"],
        ["Measure the core latency on chip and send it to the PC", "3 / 6 cycles", "controller test, board",
         "Met (simulation, board)"],
        ["On-chip self-test over 150 or 30 samples; number correct and latency on the display", "P142 / P027; "
         "L-03 / L-06", "self-test and system tests, board", "Met (simulation, board)"],
        ["PC program: send samples, check answers against the integer model, report accuracy and round trip",
         "frames of Table {T:frames}", "co-simulation, board", "Met"],
    ], [3.4, 1.5, 1.9, 1.4], caption="Functional requirements", font_size=17, label="fr")
    d.h(2, "2. Non-Functional Requirements")
    d.p("**Performance:** The core must meet timing at 50 MHz on the EP4CGX150DF31C7 device; the parallel core "
        "must accept one sample per cycle with a latency of 3 cycles, and the shared core must use four "
        "multipliers with a latency of 6 cycles.")
    d.p("**Accuracy and determinism:** The fixed-point hardware must return exactly the label of a bit-exact "
        "integer model for every input, and the quantization must not change any label of the floating-point "
        "model on the 150 samples.")
    d.p("**Hardware constraints:** The implementation must be synthesizable Verilog-2001 with two-process state "
        "machines and no latches; asynchronous inputs pass through two-flip-flop synchronizers; pins are taken "
        "from the board manual. Table {T:nfr} gives the targets and the measured values.")
    d.table([
        ["Requirement", "Target", "Measured", "Status"],
        ["Bit-exact match with the integer model", "0 mismatch, 250 vectors x 3 formats x 2 cores",
         "0 mismatch (7 core configurations)", "Met"],
        ["Parallel core latency / initiation interval", "3 / 1 cycles", "3 / 1 (simulation); 3 on the board", "Met"],
        ["Shared core: 4 multipliers; latency / initiation interval", "6 / 3 cycles", "6 / 3 (simulation); 6 on the "
         "board; 8 9-bit multiplier elements", "Met"],
        ["Timing at 50 MHz on EP4CGX150DF31C7", "slack ≥ 0 at all corners", "setup %s ns / hold %s ns "
         "(parallel), %s / %s ns (shared)" % (q["iris_parallel"]["setup"], q["iris_parallel"]["hold"],
                                             q["iris_shared"]["setup"], q["iris_shared"]["hold"]), "Met"],
        ["Synthesizable Verilog-2001, two-process FSMs, no latches", "0 latches", "0 latch warnings in synthesis", "Met"],
        ["Every module has a self-checking testbench that detects injected bugs", "100 % detected",
         "%d of %d injected bugs detected" % (n_caught, n_mut), "Met"],
        ["Pins from the board manual; no unassigned pins; no critical warning", "all pins from manual; 0 critical warnings", "55 pins assigned; 0 critical "
         "warnings", "Met"],
        ["UART receiver tolerates a PC/board baud-rate mismatch", "±3 %", "receiver test over -3 % to +3 %", "Met"],
        ["Quantization keeps every floating-point label", "0 labels changed, 150 samples",
         "0 changed in Q4.4, Q4.8 and Q4.12", "Met"],
    ], [3.0, 1.9, 2.6, 0.7], caption="Non-functional requirements", font_size=17, label="nfr")
    d.h(2, "3. Interfaces")
    d.table([
        ["Port", "Dir.", "Width", "Meaning"],
        ["clk, rst_n", "in", "1", "50 MHz clock; asynchronous active-low reset (synchronized in the top level)"],
        ["valid_in / ready_in", "in / out", "1", "sample transfer when both are 1 on a clock edge"],
        ["x0..x3", "in", "DATA_W, signed", "features, Q4.(DATA_W−4)"],
        ["valid_out", "out", "1", "one-cycle pulse: result valid"],
        ["pred_class", "out", "2", "0, 1 or 2"],
        ["score0..score2", "out", "ACC_W = 2·DATA_W + 4, signed", "class scores (standard cores)"],
        ["d0, d1", "out", "17, signed", "score differences (optimized cores)"],
    ], [1.6, 0.8, 1.9, 4.2], caption="Core interface", label="coreif")
    d.table([
        ["Frame", "Bytes", "Content"],
        ["Request, standard", "10", "0xAA, four signed 16-bit Q4.12 features (big-endian), XOR of the 8 payload bytes"],
        ["Request, optimized", "6", "0xAA, four signed 8-bit Q4.4 features, XOR of the 4 payload bytes"],
        ["Answer, both designs", "4", "0x55, class, latency in clock cycles, class XOR latency"],
    ], [1.7, 0.7, 5.6], caption="Serial frames between the PC and the FPGA", label="frames")
    d.table([
        ["Control / display", "PC mode (SW4=0, SW0=0)", "Standalone (SW4=0, SW0=1)", "Self-test (SW4=1)"],
        ["KEY[0]", "reset", "reset", "reset"],
        ["KEY[1]", "ignored", "classify the stored sample SW[3:1]", "start a sweep (SW5=0: 150, SW5=1: 30 "
         "samples)"],
        ["HEX3..HEX0", "\" C-k\" (class k) after a result", "same", "\"Pnnn\": number of correct answers (E if "
         "any answer differs from the model); SW3=1: \"L-nn\": measured latency"],
        ["LEDG[2:0]", "class one-hot", "class one-hot", "pass, fail, running"],
        ["LEDG[7]", "bad checksum", "bad checksum", "bad checksum"],
        ["LEDR[7:0]", "finished inferences (mod 256)", "same", "samples evaluated"],
    ], [1.3, 2.2, 2.0, 2.5], caption="Board controls and displays", font_size=17, label="controls")

    # ============================================================ IV. SYSTEM DESIGN
    d.h(1, "IV. SYSTEM DESIGN")
    d.h(2, "1. Top-Level Design")
    d.figure(FIG / "fig_top_block.png", "Top-level design", 6.3, label="top")
    d.p("Figure {F:top} depicts the top level. Small modules, each with its own testbench, condition the inputs, "
        "deliver requests from three sources, run the core and present the result:")
    d.bullets([
        "**Input conditioning:** `reset_sync` (asynchronous assert, synchronous release), `sync_2ff` for the six "
        "switches, and `key_press`, which synchronizes KEY[1], filters it for 10 ms and emits one pulse per press.",
        "**Request sources:** `demo_rom` (8 held-out samples selected by SW[3:1]); `uart_rx` and the frame parser "
        "(header, payload, XOR check, 20 ms timeout); `bist_rom` and `bist_ctrl` for the self-test over the "
        "dataset.",
        "**Inference controller** (`infer_ctrl`): the only module that talks to the core. It keeps one pending "
        "flag per source (priority: self-test, UART, ROM), holds `valid_in` until `ready_in`, counts the cycles "
        "until `valid_out`, stores the class and the latency, and asks `resp_sender` to answer the PC.",
        "**Classifier core:** the parallel or the shared core, selected at compile time with a `generate` block; "
        "the optimized board design instantiates the difference-based core of Section VII.5.",
        "**Outputs:** `resp_sender` and `uart_tx` return the 4-byte answer; `bin2dec` and four `hex7seg` "
        "decoders drive the digits; the LEDs show the mode, the class and the status flags.",
    ])
    d.h(2, "2. Parallel Core")
    d.figure(FIG / "fig_parallel_core.png", "Parallel core", 6.2, label="par")
    d.p("The parallel core (Figure {F:par}) instantiates three `class_score` blocks, one per class, and an "
        "`argmax3`. Each `class_score` contains a constant coefficient ROM, four registered multipliers "
        "`mul_unit` and a registered two-level adder tree `adder_tree4` that adds the bias. Stage 1 registers "
        "the twelve products, stage 2 the three scores and stage 3 the label and the scores. A valid bit travels "
        "with the data, so the core accepts a sample every cycle (II = 1) and answers 3 cycles later "
        "(Figure {F:parwave}).")
    d.figure(FIG / "wave_parallel_pipeline.png", "Simulated waveform of the parallel core: back-to-back samples, "
             "latency 3 cycles", 6.2, label="parwave")
    d.h(2, "3. Shared Core")
    d.figure(FIG / "fig_shared_core.png", "Shared core: four multipliers reused for three classes", 6.2,
             label="shared")
    d.p("The shared core (Figure {F:shared}) stores the sample in `x0_r..x3_r` and lets a controller select the "
        "weights of class 0, 1 and 2 in three consecutive cycles. Each product set carries a tag (valid bit, "
        "class and the class bias), so the shared adder tree always adds the right bias. The scores of classes 0 "
        "and 1 wait in `s0_r` and `s1_r`; the score of class 2 goes straight to `argmax3`. Table {T:schedule} "
        "gives the schedule of one sample accepted in cycle 0.")
    d.table([
        ["Cycle", "0", "1", "2", "3", "4", "5", "6"],
        ["controller", "IDLE (accept)", "MUL0", "MUL1", "MUL2 (may accept next)", "", "", ""],
        ["multipliers -> products of", "", "class 0", "class 1", "class 2", "", "", ""],
        ["adder -> sum of", "", "", "class 0", "class 1", "class 2", "", ""],
        ["score registers / argmax", "", "", "", "s0_r", "s1_r", "argmax3 (s2 direct)", "valid_out"],
    ], [1.9, 1.0, 0.8, 0.8, 1.3, 0.8, 1.2, 0.8], caption="Schedule of the shared core (latency 6)", font_size=17,
        label="schedule")
    d.p("The controller is a 4-state FSM (Figure {F:fsms}a):")
    d.numbered([
        "**IDLE:** assert `ready_in`; on `valid_in`, load the sample into `x0_r..x3_r` and go to MUL0.",
        "**MUL0:** multiply the sample by the weights of class 0.",
        "**MUL1:** multiply by the weights of class 1.",
        "**MUL2:** multiply by the weights of class 2. With OVERLAP = 1 the controller also accepts a new sample "
        "here and returns to MUL0, so the multipliers work in every cycle and II = 3; otherwise it returns to "
        "IDLE and II = 4.",
    ])
    d.p("The class-0 score of the next sample reaches `s0_r` one cycle after `argmax3` has read the old value, so "
        "two samples never mix; the back-to-back test of 250 vectors confirms this (Figure {F:shwave}).")
    d.figure(FIG / "wave_shared_overlap.png", "Simulated waveform of the shared core with OVERLAP = 1: a new "
             "sample every 3 cycles", 6.2, label="shwave")
    d.h(2, "4. Serial Interface")
    d.p("**Receiver** (`uart_rx`): a 4-state FSM with a bit timer (Figure {F:fsms}d):")
    d.numbered([
        "**IDLE:** wait for a falling edge on the synchronized line.",
        "**START:** wait half a bit; if the line is high again the edge was a glitch and the FSM returns to "
        "IDLE, otherwise go to DATA.",
        "**DATA:** sample eight bits in their middle, least significant bit first.",
        "**STOP:** a high line completes the byte (`valid`); a low line raises the frame-error flag.",
    ])
    d.p("**Frame parser:** a 3-state FSM (WAIT_HDR, PAYLOAD, CHECK) waits for the header 0xAA, collects the "
        "payload while computing a running XOR, and outputs the features only when the checksum byte matches. "
        "If no byte arrives for 20 ms the partial frame is dropped.")
    d.p("**Response** (`resp_sender`, `uart_tx`): a 3-state FSM (IDLE, LOAD, WAIT) sends 0x55, the class, the "
        "latency and their XOR through an 8N1 transmitter built from a 10-bit shift register and a bit timer.")
    d.h(2, "5. Inference Controller and Self-Test")
    d.figure(FIG / "fig_fsms.png", "State machines: (a) shared-core controller, (b) inference controller, "
             "(c) self-test controller, (d) UART receiver", 6.2, label="fsms")
    d.p("**Inference controller** (`infer_ctrl`) is a 3-state FSM (Figure {F:fsms}b):")
    d.numbered([
        "**IDLE:** when a request is pending and the response sender is free, copy the sample of the source with "
        "the highest priority.",
        "**ISSUE:** assert `valid_in` and hold it until the core asserts `ready_in`.",
        "**WAIT:** count cycles until `valid_out`; store the class and the latency and, for a UART request, start "
        "the answer to the PC.",
    ])
    d.p("**Self-test controller** (`bist_ctrl`) is a 4-state FSM (Figure {F:fsms}c):")
    d.numbered([
        "**IDLE:** on KEY[1] in self-test mode, clear the counters and select the 150-sample or 30-sample sweep.",
        "**READ:** read the next sample, its true label and the expected label from the ROM.",
        "**SEND:** issue the sample to the inference controller.",
        "**WAIT:** when the result arrives, count a correct answer and flag any answer that differs from the "
        "expected label; continue with READ, or finish after the last sample.",
    ])
    d.p("The self-test ROM holds 150 words of 68 bits (four features, true label, expected label) and is placed "
        "in embedded M9K memory. The display converts the count to decimal by comparison (no divider) and "
        "drives the active-low segments in the bit order given by the board manual [1].")
    d.h(2, "6. Module Summary")
    d.table([
        ["Module", "Function", "Key ports and widths", "Latency"],
        ["mul_unit", "signed multiplier with output register and enable", "a, b: DATA_W; p: 2·DATA_W", "1"],
        ["adder_tree4", "sign-extends 4 products, 2-level tree, adds bias", "p0..p3: 2·DATA_W; bias, sum: ACC_W", "1"],
        ["argmax3", "registered argmax with '>=' (lowest index wins ties)", "s0..s2: ACC_W; pred_class: 2", "1"],
        ["coef_rom", "weights and bias of one class from a generated header", "cls: 2; w: DATA_W; bias: ACC_W", "0"],
        ["class_score", "coef_rom + 4 mul_unit + adder_tree4 for one class", "x0..x3 -> sum", "2"],
        ["controller", "FSM of the shared core; parameter OVERLAP", "ready, load_x, mul_en, cls", "-"],
        ["iris_svm_parallel", "3 x class_score + argmax3; valid pipeline", "core interface", "3 (II 1)"],
        ["iris_svm_shared", "controller + coef_rom + 4 mul_unit + adder_tree4 + argmax3", "core interface", "6 (II 3)"],
    ], [1.5, 3.5, 2.3, 0.9], caption="Core modules", font_size=17)
    d.table([
        ["Module", "Function"],
        ["sync_2ff, reset_sync", "two-flip-flop synchronizer; reset with asynchronous assert and synchronous release"],
        ["key_press", "synchronize KEY[1], 10 ms filter, one pulse per press"],
        ["uart_rx, uart_tx", "8N1 receiver (FSM and bit timer, glitch check, frame-error flag) and transmitter"],
        ["frame_parser", "request frame FSM with running XOR and 20 ms timeout"],
        ["resp_sender", "FSM that sends the 4-byte answer"],
        ["infer_ctrl", "request arbitration, handshake, latency counter, result registers"],
        ["demo_rom, bist_rom", "8 stored samples; 150 x 68-bit self-test ROM in M9K with a 30-entry test-subset map"],
        ["bist_ctrl", "self-test sweep, counts correct answers and mismatches, keeps the latency"],
        ["bin2dec, hex7seg", "decimal digits by comparison; active-low seven-segment decoder"],
    ], [1.9, 6.3], caption="System modules", font_size=17, label="sysmods")

    # ============================================================ V. EXPERIMENTAL SETUP
    d.h(1, "V. EXPERIMENTAL SETUP")
    d.h(2, "1. Dataset and Split")
    d.p("**Dataset:** We use the Iris dataset [2], [29]: 150 flowers, 50 per species, each described by four "
        "measurements in centimeters (Table {T:mlstats}). Setosa is separated from the other two species by the "
        "petal measurements alone, while versicolor and virginica overlap (Figure {F:mldata}).")
    st = ml["feature_stats"]
    rows = [["Feature", "Range (all)", "Setosa: mean ± std", "Versicolor: mean ± std", "Virginica: mean ± std"]]
    for f in st:
        rows.append([f["feature"].replace("_", " ") + " (cm)", "%.1f - %.1f" % (f["min"], f["max"])] +
                    ["%.3f ± %.3f" % (c["mean"], c["std"]) for c in f["cls"]])
    d.table(rows, [1.7, 1.2, 1.7, 1.8, 1.7], caption="Feature statistics of the Iris dataset", font_size=18,
            label="mlstats")
    d.figure(FIG / "fig_ml_dataset.png", "Iris dataset in the sepal and petal planes, with the train/test split",
             6.2, label="mldata")
    d.p("**Split:** The data are split once, stratified by class, with 20 %% held out and random seed 42: %d "
        "training samples (%s per class) and %d held-out samples (%s per class). The same split is used for "
        "training, test vectors, the 30-sample self-test and the board measurements."
        % (ml["n_train"], "/".join(map(str, ml["per_class_train"])), ml["n_test"],
           "/".join(map(str, ml["per_class_test"]))))
    d.h(2, "2. Model Training")
    tc = ml["train_config"]
    d.p("The features are standardized with the mean and standard deviation of the training samples only, and "
        "the standard one-vs-rest linear SVM is trained with the configuration of Table {T:mltrain}. The "
        "coefficients are reproducible: training again with this configuration yields all 45 quantized "
        "coefficients of the three formats unchanged.")
    d.table([
        ["Item", "Setting"],
        ["Library", "scikit-learn %s, LinearSVC (liblinear) [22]" % ml["versions"]["sklearn"]],
        ["Preprocessing", "StandardScaler fitted on the %d training samples" % ml["n_train"]],
        ["Multi-class scheme", "one-vs-rest: 3 binary classifiers, argmax of the 3 scores"],
        ["Loss / penalty", "%s / %s" % (tc["loss"].replace("_", " "), tc["penalty"].upper())],
        ["Regularization C", "%g" % tc["C"]],
        ["Solver settings", "dual = %s, max_iter = %d, random_state = %d (converged in %d iterations)"
         % (tc["dual"], tc["max_iter"], tc["random_state"], tc["n_iter"])],
    ], [2.2, 5.8], caption="Training configuration of the standard model", label="mltrain")
    rows = [["C", "5-fold CV accuracy (training set)", "Held-out set (30 samples)"]]
    for c in ml["cv"]:
        rows.append(["%g" % c["C"], "%.3f ± %.3f" % (c["cv_mean"], c["cv_std"]), "%d/30" % c["test_correct"]])
    d.table(rows, [1.2, 3.2, 2.4], caption="Effect of the regularization constant C", label="mlcv")
    cv1 = [c for c in ml["cv"] if c["C"] == 1.0][0]
    cvbest = max(ml["cv"], key=lambda c: c["cv_mean"])
    d.p("Table {T:mlcv} shows a 5-fold stratified cross-validation on the training set. With C = 1 the "
        "accuracy is %.3f ± %.3f; larger values reach %.3f ± %.3f, a difference smaller than one standard "
        "deviation. The standard model keeps C = 1, which also keeps the folded weights small (largest %.4f) and leaves "
        "headroom in the Q4.x formats." % (cv1["cv_mean"], cv1["cv_std"], cvbest["cv_mean"], cvbest["cv_std"],
                                          max(abs(v) for row in ml["coef_folded"]["W"] for v in row)))
    d.h(2, "3. Fixed-Point Conversion")
    d.p("Inputs and weights are rounded half up to the nearest step 2^{−n} and saturated; "
        "the bias is rounded with 2n fractional bits. Three formats are evaluated (Table {T:formats}); the "
        "largest feature (7.9 cm) and the largest folded weight are inside the range of all of them.")
    d.table([
        ["Quantity", "Q4.12 (board)", "Q4.8", "Q4.4"],
        ["Feature x, weight w", "signed 16 bit, 12 fractional", "12 bit, 8 fractional", "8 bit, 4 fractional"],
        ["Product x·w (exact)", "signed 32 bit, 24 fractional", "24 bit, 16 fractional", "16 bit, 8 fractional"],
        ["Bias, score (ACC_W = 2·DATA_W + 4)", "signed 36 bit, 24 fractional", "28 bit, 16 fractional",
         "20 bit, 8 fractional"],
        ["Rounding / saturation inside the FPGA", "none: every operation is exact", "none", "none"],
    ], [2.4, 2.3, 1.7, 1.7], caption="Number formats of the standard design", label="formats")
    rows = [["Model", "Input step", "Max weight error", "Max score error", "Held-out", "All", "Labels changed"]]
    fl = ml["float"]
    rows.append(["float64", "-", "-", "-", "%d/30" % fl["test_correct"], "%d/150" % fl["all_correct"], "-"])
    for f, nm in (("q4_4", "Q4.4 (8 bit)"), ("q4_8", "Q4.8 (12 bit)"), ("q4_12", "Q4.12 (16 bit)")):
        x = ml["formats"][f]
        rows.append([nm, "%g" % x["input_lsb"], "%.6f" % x["max_weight_err"], "%.5f" % x["max_score_err"],
                     "%d/30" % x["test_correct"], "%d/150" % x["all_correct"], str(x["changed_vs_float"])])
    d.table(rows, [1.5, 1.0, 1.3, 1.3, 0.8, 0.9, 1.1], caption="Standard model: floating point versus fixed "
            "point (150 samples)", font_size=18, label="mlquant")
    d.figure(FIG / "fig_ml_quant.png", "Decision margins of the floating-point model and largest score error of "
             "each format", 6.3, label="fmlquant")
    gap = ml["margin"]["decision_gap_min"]
    e12 = ml["formats"]["q4_12"]["max_score_err"]
    d.p("All three formats keep every label of the floating-point model (Table {T:mlquant}). The margin analysis "
        "of Figure {F:fmlquant} shows how safe this is: the smallest gap between the best and the second-best "
        "float score over the 150 samples is %.4f, and a label can only change if the quantization error moves "
        "two scores by more than half of that gap together. In Q4.12 the largest score error is %.5f, below "
        "%.4f, so no label can change. In Q4.8 and Q4.4 the largest errors (%.5f and %.5f) exceed the smallest "
        "gap; the labels are preserved on these samples but not guaranteed for other data. **Q4.12** is therefore "
        "chosen for the standard board design."
        % (gap, e12, gap / 2, ml["formats"]["q4_8"]["max_score_err"], ml["formats"]["q4_4"]["max_score_err"]))
    W, b = ml["coef_folded"]["W"], ml["coef_folded"]["b"]
    Wq, bq = ml["formats"]["q4_12"]["W"], ml["formats"]["q4_12"]["b"]
    rows = [["Class", "w0 (sepal L.)", "w1 (sepal W.)", "w2 (petal L.)", "w3 (petal W.)", "bias b"]]
    for k, nm in enumerate(["0 setosa", "1 versicolor", "2 virginica"]):
        rows.append([nm] + ["%+.4f\n(%d)" % (W[k][i], Wq[k][i]) for i in range(4)] + ["%+.4f\n(%d)" % (b[k], bq[k])])
    d.table(rows, [1.4, 1.3, 1.3, 1.3, 1.3, 1.6], caption="Standard folded coefficients: floating point and Q4.12 "
            "integer (weights x 2^{12}, bias x 2^{24})", font_size=18, label="mlcoef")
    d.h(2, "4. Coefficient Export and Test Vectors")
    d.p("A generator script reads the exported coefficients and writes the Verilog headers of every format, the "
        "contents of the standalone ROM (8 held-out samples) and of the self-test ROM (150 samples with their "
        "true and expected labels), and the vector files of the testbenches. For each standard format it writes "
        "250 vectors with the inputs and the expected three scores and label computed by an integer model of the "
        "datapath: the 150 Iris samples, 16 directed vectors (zeros, the largest positive and negative value on "
        "every feature, alternating extremes, ±1 LSB) and 84 random vectors over the full input range. Nothing "
        "is typed by hand, so a new model only requires running the generator again.")
    d.h(2, "5. PC Program")
    d.p("The PC program is a Python application with a graphical interface that runs on a standard Python "
        "installation. Its functions are:")
    d.bullets([
        "**Link:** a serial link to the board (8N1) or a virtual link that answers from the integer model for "
        "tests without hardware.",
        "**Data:** the 30 held-out samples, all 150 samples, a user CSV file, or a single sample typed in.",
        "**Protocol:** each sample is quantized (round half up, saturation), sent as a request frame (Table "
        "{T:frames}), and the 4-byte answer is checked for header and checksum.",
        "**Checking:** every class returned by the board is compared with the program's own integer model; the "
        "latency byte gives the measured core cycles.",
        "**Reporting:** accuracy, confusion matrix, per-class precision, recall and F1, round-trip statistics "
        "and a per-sample log.",
    ])
    d.p("A command-line variant uses the same functions for long measurement runs. Its helper functions were "
        "tested against the integer model: the quantization agrees on all 600 feature values, the predictor on "
        "20,150 inputs, and the frame decoder rejects every corrupted answer (wrong header, checksum, class or "
        "length).")
    d.h(2, "6. Implementation and Measurement Setup")
    d.table([
        ["Item", "Version / setting", "Use"],
        ["Quartus Prime Lite", "20.1.1 Build 720", "synthesis, fitting, timing analysis, power estimate"],
        ["Quartus Prime Programmer", "25.1std", "JTAG programming of the DE2i-150"],
        ["ModelSim Intel FPGA Starter Edition", "2020.1", "all simulations"],
        ["Python, scikit-learn, NumPy", "%s, %s, %s" % (ml["versions"]["python"], ml["versions"]["sklearn"],
                                                         ml["versions"]["numpy"]),
         "training, golden model, data generation, measurements"],
        ["Device", "EP4CGX150DF31C7", "Cyclone IV GX on the Terasic DE2i-150"],
        ["Timing constraint", "20 ns clock on CLOCK_50", "50 MHz; I/O paths declared false paths"],
        ["Serial link", "CP2102 USB-to-UART adapter, 3.3 V, GPIO header", "PC to FPGA"],
        ["Programming", "on-board USB-Blaster, JTAG", "volatile configuration"],
    ], [2.3, 2.6, 3.3], caption="Tools and setup", label="tools")
    d.p("Every board image is compiled with the same tool, device and constraint. All inputs (keys, switches, "
        "UART) enter through two-flip-flop synchronizers and all outputs are LEDs, digits or a serial line, so "
        "the paths from input pins and to output pins are declared false paths instead of being given "
        "input/output delays. Power figures are estimates of the Power Analyzer, not measurements.")
    d.p("**Board test sequence:** each board image is programmed over JTAG and driven by a script that compares "
        "every answer with the bit-exact integer model and records the class, the latency byte and the round-trip "
        "time. The sequence is:")
    d.numbered([
        "the 30 held-out samples;",
        "all 150 samples ten times, one request at a time;",
        "500 vectors outside the dataset: seven corner vectors (0, ±1, the largest and smallest values, "
        "alternating extremes) and 493 random vectors over the full signed input range;",
        "40 malformed inputs (20 frames with one checksum bit inverted, 10 partial frames followed by a 60 ms "
        "pause, 10 bursts of random bytes), each followed by a valid frame;",
        "the 150 frames written in one operation (burst);",
        "1,500 single requests for the round-trip time, and runs with 1 to 64 requests outstanding;",
        "300 bursts of 150 frames (45,000 frames) without pause.",
    ])
    d.p("A request passes only if the class equals the integer model and the latency byte equals the latency of "
        "the core.")

    # ============================================================ VI. VERIFICATION AND RESULTS
    d.h(1, "VI. VERIFICATION AND RESULTS")
    d.h(2, "1. System Verification")
    d.h(3, "Testbed architecture")
    d.figure(FIG / "fig_verification_flow.png", "Block diagram of the automated verification testbed", 6.0,
             label="flow")
    d.p("The verification environment uses a golden-model reference flow (Figure {F:flow}):")
    d.bullets([
        "**Python golden model:** an integer model of the datapath (score = Σ x·w + b, argmax with the lowest "
        "index on ties) that produces the expected scores and labels.",
        "**Input interface:** the data generator writes the stimuli, the coefficient headers and the ROM "
        "contents from the same source, so the RTL and the expected values cannot drift apart.",
        "**DUT (design under test):** each RTL module, each core and the complete board design.",
        "**Comparison engine:** a scoreboard in each testbench compares every output with the golden output and "
        "ends with a pass/fail verdict and the number of checks and errors.",
    ])
    d.h(3, "Verification methodology")
    d.numbered([
        "**Pre-processing:** the Python generator produces directed, corner-case and random stimuli and the "
        "expected outputs.",
        "**RTL simulation:** a regression script runs every testbench in ModelSim.",
        "**Post-processing and validation:** a test passes only if every output is identical to the golden model; "
        "a mutation check then confirms that the testbenches detect injected bugs.",
    ])
    d.h(2, "2. Module Verification")
    d.h(3, "Core verification")
    d.p("Each core testbench drives 250 vectors per format with back-to-back and randomly gapped handshakes and a "
        "reset in the middle of a stream. A scoreboard queue holds the expected scores and label of every "
        "accepted sample and compares them at each `valid_out`; the testbench also measures latency and II. "
        "Following the bit-true methodology, the error of each output is")
    d.equation("Error = Σ | Y_{HW} − Y_{Golden} |")
    d.p("summed over the three scores and the label. For an exact fixed-point datapath the error must be zero; "
        "any other value indicates a logic error or a mismatch in the quantization. All seven core "
        "configurations (two architectures in three formats, and the shared core without overlap) give zero "
        "error. Table {T:unit} lists every testbench of the standard design.")
    names = {
        "mul_unit_w16": "Multiplier, 16 bit (random and corner cases)",
        "mul_unit_w4_exhaustive": "Multiplier, 4 bit (exhaustive)",
        "adder_tree4": "Adder tree with bias (including worst case)",
        "argmax3": "Argmax and tie rule",
        "coef_rom_q4_4": "Coefficient ROM, Q4.4", "coef_rom_q4_8": "Coefficient ROM, Q4.8",
        "coef_rom_q4_12": "Coefficient ROM, Q4.12",
        "controller_overlap0": "Shared-core controller, OVERLAP = 0",
        "controller_overlap1": "Shared-core controller, OVERLAP = 1",
        "core_parallel_q4_4": "Parallel core, Q4.4", "core_parallel_q4_8": "Parallel core, Q4.8",
        "core_parallel_q4_12": "Parallel core, Q4.12",
        "core_shared_q4_4": "Shared core, Q4.4", "core_shared_q4_8": "Shared core, Q4.8",
        "core_shared_q4_12": "Shared core, Q4.12",
        "core_shared_overlap0_q4_12": "Shared core (OVERLAP = 0), Q4.12",
        "sync_2ff": "Two-flip-flop synchronizer", "reset_sync": "Reset synchronizer",
        "key_press": "Key press detector", "key_press_debounce": "Key press detector with filter",
        "uart_tx": "UART transmitter", "uart_rx": "UART receiver (±3 % baud, glitches, framing error, break)",
        "frame_parser": "Frame parser (checksum, timeout, byte order)", "resp_sender": "Response sender",
        "hex7seg": "Seven-segment decoder", "demo_rom": "Standalone sample ROM", "bist_rom": "Self-test ROM",
        "bist_ctrl": "Self-test controller", "bin2dec": "Binary-to-decimal converter (exhaustive)",
        "infer_ctrl": "Inference controller",
        "top_parallel": "Board design, parallel core", "top_shared": "Board design, shared core",
        "opt_core": "Difference-based core (optimized)", "opt_top": "Optimized board design",  # listed in VII.7
    }
    unit_rows = [["Testbench", "Checks", "Result", "Measured"]]
    std_rows = [r for r in rep_rows if not r["name"].startswith("opt_")]
    for r in std_rows:
        m = re.search(r"latency=(\d+) II=(\d+)", r["info"] or "")
        meas = "latency %s, II %s" % (m.group(1), m.group(2)) if m else "—"
        unit_rows.append([names[r["name"]], f"{r['checks']:,}", r["verdict"], meas])
    d.table(unit_rows, [3.6, 1.0, 0.8, 2.0], caption="Testbench results of the standard design (%d test "
            "configurations, %s checks)" % (len(std_rows), f"{sum(r['checks'] for r in std_rows):,}"),
            font_size=16, label="unit")
    d.h(3, "System verification")
    top_r = {r["name"]: r for r in rep_rows}
    d.p("The system testbench drives the board design only through its pins (keys, switches, UART, LEDs, digits), "
        "like a person and a PC, plus one probe that records the four features the core accepted. The UART runs "
        "at 3.125 Mbaud to keep the simulation short; the 115,200-baud path is covered by the UART unit tests.")
    d.table([
        ["Stimulus", "Checked"],
        ["reset", "dashes, counters 0, architecture LED"],
        ["standalone mode, all 8 stored samples", "class on the display and LEDs, counter, features accepted"],
        ["PC mode, 166 frames (150 Iris + 16 directed)", "every 4-byte answer, latency byte, display, features"],
        ["bad checksum; partial frame followed by the timeout", "no answer, error LED, next frame correct"],
        ["KEY[1] in PC mode; frame sent in standalone mode", "ignored; no late answer"],
        ["self-test over 150 and 30 samples, KEY[1] during a sweep", "P142 / P027, LEDR = 150 / 30, L-03 / L-06"],
        ["return to PC mode; reset during a self-test", "counter kept; everything cleared after reset"],
    ], [3.8, 4.4], caption="System test cases", font_size=18, label="systc")
    d.p("Both standard architectures pass all cases (%s checks each, 0 errors). Figure {F:topwave} shows one "
        "simulated PC-mode transaction." % f"{top_r['top_parallel']['checks']:,}")
    d.figure(FIG / "wave_top_pc_frame.png", "Simulated PC-mode transaction: request frame, core handshake and "
             "4-byte answer", 6.2, label="topwave")
    d.h(3, "Co-simulation with the PC program")
    d.p("A co-simulation imports the PC program unchanged, lets it encode the 150 Iris samples and four extra "
        "frames, plays the bytes into the board design through the UART pin and decodes the answers with the "
        "program's own decoder. For both standard cores: 154 frames, 0 answers rejected, 0 classes different from "
        "the program's integer model, latency byte 3 or 6, and an accuracy of 142/150 as the program would "
        "display it.")
    d.h(3, "Testbench quality: mutation check")
    d.p("A testbench that always passes proves nothing. A mutation script copies the design, changes exactly one "
        "line of RTL, runs the testbench that should notice it and expects a failure. Result: %d of %d injected "
        "bugs are detected (Table {T:mutants})." % (n_caught, n_mut))
    sel = [
        ("argmax_tie_rule", "tie between scores 0 and 1 goes to class 1", "argmax test"),
        ("adder_zero_extend", "sign extension replaced by zero extension", "adder tree test"),
        ("shared_bias_not_aligned", "bias of the shared core taken one cycle late", "shared core test"),
        ("shared_overlap_breaks_ii", "overlap disabled: II becomes 4", "shared core test"),
        ("rx_level_start", "UART start bit detected on a low level", "UART receiver test"),
        ("parser_byte_order", "features decoded little-endian", "frame parser test"),
        ("ctrl_send_too_early", "answer started in the capture cycle (previous class sent)", "system test"),
        ("hex_slide_bit_order", "digit pattern written in the opposite segment order", "seven-segment test"),
        ("bist_mismatch_never", "a wrong self-test answer never raises the mismatch flag", "self-test test"),
        ("top_demo_wrong_feature", "standalone mode feeds feature 1 instead of feature 0", "system test"),
    ]
    byname = {m["name"]: m for m in mut}
    mrows = [["Injected bug", "Detected by", "Result"]]
    for key, desc, test in sel:
        m = byname[key]
        res = re.search(r"(\d[\d,]*) checks, (\d+) errors", m["verdict"])
        mrows.append([desc, test, "%s: %s of %s checks fail" % ("detected" if m["status"] == "CAUGHT" else "missed",
                                                             res.group(2), res.group(1))])
    d.table(mrows, [4.0, 2.0, 2.2], caption="Selected injected bugs (%d in total, all detected)" % n_mut,
            font_size=16, label="mutants")
    d.p("The check also improved the testbenches. Feeding feature 1 instead of feature 0 in standalone mode "
        "still gave the right class for all 8 stored samples, so a test that checks only the class cannot see "
        "it; the system testbench therefore also checks the features the core accepts.")

    d.h(2, "3. FPGA Implementation Results")
    d.p("The two standard board designs were compiled for the EP4CGX150DF31C7 with Quartus Prime 20.1.1 under "
        "the constraint of Section V.6.")
    d.h(3, "Resource utilization")
    pw_s, pw_o = PW["iris_parallel"], PW[RB.OPT]
    d.table([
        ["Board design", "LE", "Registers", "9-bit mult.", "Memory bits", "Fmax (Slow 85C)", "Setup / hold slack (ns)",
         "Power est. (total / core dyn.)"],
        ["Standard, parallel", q["iris_parallel"]["le"], q["iris_parallel"]["regs"], q["iris_parallel"]["mult"],
         q["iris_parallel"]["mem"], q["iris_parallel"]["fmax"], "%s / %s" % (q["iris_parallel"]["setup"], q["iris_parallel"]["hold"]),
         "%s / %s" % (q["iris_parallel"]["power"], q["iris_parallel"]["dyn"])],
        ["Standard, shared", q["iris_shared"]["le"], q["iris_shared"]["regs"], q["iris_shared"]["mult"],
         q["iris_shared"]["mem"], q["iris_shared"]["fmax"], "%s / %s" % (q["iris_shared"]["setup"], q["iris_shared"]["hold"]),
         "%s / %s" % (q["iris_shared"]["power"], q["iris_shared"]["dyn"])],
    ], [1.6, 0.6, 0.8, 0.6, 0.8, 1.0, 1.1, 1.5], caption="Resource utilization and timing of the standard board "
       "designs (EP4CGX150DF31C7, 50 MHz)", font_size=16, label="res")
    d.p("Both designs compile with 0 critical warnings and meet the 50 MHz constraint at every timing corner "
        "(Table {T:res}). The device has 149,760 LEs, so even the parallel design uses about 1.5 % of the logic. "
        "Table {T:hier} breaks the designs down by block.")

    def grp(h, names_):
        tot = [0, 0, 0, 0]
        for c in h["__children__"]:
            if c["depth"] == 1 and c["name"] in names_:
                tot[0] += c["le"]; tot[1] += c["regs"]; tot[2] += c["mult"]; tot[3] += c["mem"]
        return tot
    groups = [("Classifier core", ["g_parallel.u_core", "g_shared.u_core"]), ("UART RX + frame parser", ["u_rx", "u_parser"]),
              ("UART TX + response sender", ["u_tx", "u_sender"]), ("Inference controller", ["u_ctrl"]),
              ("Self-test (controller, ROM, decimal conversion)", ["u_bist", "u_brom", "u_dec"]),
              ("Standalone ROM, key, synchronizers, reset", ["u_rom", "u_key1", "u_sw", "u_rst"]),
              ("Seven-segment decoders", ["u_hex0", "u_hex1", "u_hex2", "u_hex3"])]
    hrows = [["Block", "Parallel: LE / reg / mult / mem bits", "Shared: LE / reg / mult / mem bits"]]
    for lab, nm in groups:
        a, b_ = grp(hp, nm), grp(hs, nm)
        hrows.append([lab, " / ".join(f"{v:,}" for v in a), " / ".join(f"{v:,}" for v in b_)])
    hrows.append(["Top-level glue", "%d / — / — / —" % hp["__top__"]["own"], "%d / — / — / —" % hs["__top__"]["own"]])
    hrows.append(["**Total**", "%s / %s" % (f"{hp['__top__']['le']:,}", hp["__top__"]["regs"]),
                  "%s / %s" % (f"{hs['__top__']['le']:,}", hs["__top__"]["regs"])])
    d.table(hrows, [3.0, 2.6, 2.6], caption="Hierarchical resource utilization of the standard board designs",
            font_size=17, label="hier")
    core_p, core_s = child(hp, "g_parallel.u_core"), child(hs, "g_shared.u_core")
    d.p("The core is %s of %s LEs in the parallel design and %d of %s in the shared design. The parallel core uses "
        "no embedded multiplier: each of its twelve products has a constant weight, so synthesis builds it from "
        "shifts and additions in logic elements. The shared core multiplies by a weight that changes every cycle "
        "and therefore uses four 18x18 multipliers (8 9-bit elements). The self-test ROM occupies 2 M9K blocks."
        % (f"{core_p['le']:,}", f"{hp['__top__']['le']:,}", core_s["le"], f"{hs['__top__']['le']:,}"))
    d.h(3, "Timing")
    d.p("The worst setup path of the standard design lies inside the core, from the adder-tree output register to the "
        "label register of `argmax3` (36-bit comparisons), with a data delay of %s ns in the parallel design and "
        "%s ns in the shared one. Builds of the parallel design that differ only in the baud-rate parameter give "
        "Fmax between %.0f and %.0f MHz, so differences of a few MHz between builds come from placement, not from "
        "the design." % (cp_p["delay"], cp_s["delay"], min(fs), max(fs)))
    d.h(3, "Architecture and word length")
    d.figure(FIG / "fig_core_sweep.png", "Core-level comparison of architecture and word length", 6.3, label="sweep")
    d.table([
        ["Core", "Format", "LE", "Registers", "9-bit mult.", "Fmax (Slow 85C)", "Throughput at 50 MHz"],
        ["Parallel", "Q4.12", q["core_par_q4_12"]["le"], q["core_par_q4_12"]["regs"], q["core_par_q4_12"]["mult"],
         q["core_par_q4_12"]["fmax"], "50.0 M samples/s"],
        ["Shared, II 3", "Q4.12", q["core_sh_q4_12"]["le"], q["core_sh_q4_12"]["regs"], q["core_sh_q4_12"]["mult"],
         q["core_sh_q4_12"]["fmax"], "16.7 M samples/s"],
        ["Shared, II 4", "Q4.12", q["core_sh_ov0_q4_12"]["le"], q["core_sh_ov0_q4_12"]["regs"],
         q["core_sh_ov0_q4_12"]["mult"], q["core_sh_ov0_q4_12"]["fmax"], "12.5 M samples/s"],
        ["Parallel", "Q4.8 / Q4.4", "%s / %s" % (q["core_par_q4_8"]["le"], q["core_par_q4_4"]["le"]),
         "%s / %s" % (q["core_par_q4_8"]["regs"], q["core_par_q4_4"]["regs"]),
         "%s / %s" % (q["core_par_q4_8"]["mult"], q["core_par_q4_4"]["mult"]),
         "%s / %s" % (q["core_par_q4_8"]["fmax"], q["core_par_q4_4"]["fmax"]), "50.0 M samples/s"],
        ["Shared, II 3", "Q4.8 / Q4.4", "%s / %s" % (q["core_sh_q4_8"]["le"], q["core_sh_q4_4"]["le"]),
         "%s / %s" % (q["core_sh_q4_8"]["regs"], q["core_sh_q4_4"]["regs"]),
         "%s / %s" % (q["core_sh_q4_8"]["mult"], q["core_sh_q4_4"]["mult"]),
         "%s / %s" % (q["core_sh_q4_8"]["fmax"], q["core_sh_q4_4"]["fmax"]), "16.7 M samples/s"],
    ], [1.3, 1.1, 1.0, 1.0, 0.9, 1.6, 1.5], caption="Standard cores alone (virtual pins, same constraint)",
        font_size=17, label="cores")
    d.bullets([
        "At Q4.12 the shared core needs %s LEs against %s for the parallel core (%.1f times fewer) for one third "
        "of the throughput; overlapping samples (II 4 to 3) adds 33 %% throughput with the same logic."
        % (q["core_sh_q4_12"]["le"], q["core_par_q4_12"]["le"],
           RB.num(q["core_par_q4_12"]["le"]) / RB.num(q["core_sh_q4_12"]["le"])),
        "The comparison is \"twelve constant multipliers in logic, II 1\" against \"four embedded multipliers, II "
        "3\": the parallel core uses no embedded multiplier at any width.",
        "The logic of the parallel core grows roughly with the square of the word length (%s, %s, %s LEs for 8, "
        "12, 16 bits), as expected for multipliers built from logic." % (
            q["core_par_q4_4"]["le"], q["core_par_q4_8"]["le"], q["core_par_q4_12"]["le"]),
        "At Q4.4, Quartus maps only %s of the shared core's products to 9-bit multiplier elements and builds the "
        "remaining one in logic." % q["core_sh_q4_4"]["mult"],
        "These core-only builds include one register on every core input and output (177 register bits at "
        "Q4.12), so their totals are larger than the core rows of Table {T:hier} (%s LE / %d registers parallel, "
        "%s LE / %d registers shared)." % (f"{core_p['le']:,}", core_p["regs"], f"{core_s['le']:,}", core_s["regs"]),
    ])
    d.h(3, "Power consumption")
    d.p("The power analysis is derived from the fitted netlist without simulation activity (vectorless), so the "
        "figures are tool estimates with low confidence, not measurements.")
    d.bullets([
        "**Static and dynamic power:** the parallel design needs %.1f mW in total, of which %.1f mW is static "
        "device power and %.1f mW core dynamic power; the shared design needs %.1f mW and %.1f mW. Static power "
        "is about two thirds of the total and does not depend on the design."
        % (pw_s["vectorless"]["total"], pw_s["vectorless"]["core_static"], pw_s["vectorless"]["core_dyn"],
           PW["iris_shared"]["vectorless"]["total"], PW["iris_shared"]["vectorless"]["core_dyn"]),
        "**Activity dependence:** with an assumed toggle rate of 12.5 %% the core dynamic power rises to %.1f mW "
        "(parallel) and %.1f mW (shared); the estimate depends strongly on the assumed activity."
        % (pw_s["12.5%"]["core_dyn"], PW["iris_shared"]["12.5%"]["core_dyn"]),
    ])

    d.h(2, "4. On-Board Results")
    d.p("Both standard designs, at 115,200 baud, went through the test sequence of Section V.6.")
    d.h(3, "Classification")
    rows = [["Test", "Parallel core", "Shared core"]]
    KS = ("parallel", "shared")
    rows.append(["Held-out set (30 samples)"] + ["%d/30" % held[k] for k in KS])
    rows.append(["Full dataset, ten passes"] + [("%d/150 in every pass" % TL[k]["passes"][0])
                                                if len(TL[k]["passes"]) == 1 else "varies" for k in KS])
    rows.append(["Macro-averaged F1 (150 samples)"] + ["%.3f" % RB.macro_f1(first[k]["cm"]) for k in KS])
    rows.append(["Answers different from the integer model"] + ["%d of %s" % (TL[k]["bad"], f"{TL[k]['valid']:,}")
                                                               for k in KS])
    rows.append(["Wrong latency byte"] + ["%d" % TL[k]["lat_wrong"] for k in KS])
    d.table(rows, [3.4, 2.2, 2.2], caption="Classification measured on the board (standard design)", font_size=18,
            label="bacc")
    cm = first["parallel"]["cm"]
    d.p("Every answer of both cores equals the integer model, including the 500 corner and random vectors that "
        "exercise products far larger than the dataset produces (Table {T:bacc}). The errors are the samples "
        "that the floating-point model itself misclassifies: %d versicolor samples classified as virginica and %d "
        "virginica as versicolor; setosa is separated perfectly (Figure {F:confusion}). The 150 samples include "
        "the 120 training samples, so the full-dataset figure is not an independent test accuracy; the held-out "
        "figure is." % (cm[1][2], cm[2][1]))
    d.figure(FIG / "fig_board_confusion.png", "Confusion matrices returned by the standard cores for all 150 "
             "samples", 5.6, label="confusion")
    d.figure(FIG / "fig_petal_scatter.png", "Classes returned by the standard parallel core in the petal plane; "
             "circles mark the errors", 5.2)
    d.h(3, "Latency and round-trip time")
    d.p("The latency byte, counted by the FPGA between the acceptance of a sample and its valid result, was 3 in "
        "every answer of the parallel core and 6 in every answer of the shared core: 60 ns and "
        "120 ns at 50 MHz, the values of the design and of the simulation (Figure {F:blat}).")
    d.figure(RB.BF / "latency.png", "Core latency of the standard cores: design value, simulation and the latency "
             "byte of every recorded board answer", 6.3, label="blat")
    d.table([
        ["Round-trip time (ms), 1,500 single requests", "Parallel core", "Shared core"],
        ["Minimum / median / mean"] + ["%.3f / %.3f / %.3f" % (rtt[k]["min"], rtt[k]["p50"], rtt[k]["mean"]) for k in KS],
        ["95th / 99th percentile / maximum"] + ["%.3f / %.3f / %.3f" % (rtt[k]["p95"], rtt[k]["p99"], rtt[k]["max"]) for k in KS],
        ["Wire time of request + answer", "1.215", "1.215"],
        ["Core computation", "0.000060", "0.000120"],
    ], [3.4, 2.2, 2.2], caption="Latency budget measured on the board (standard design)", font_size=18, label="brtt")
    d.figure(FIG / "fig_board_rtt.png", "Distribution of the round-trip time of the standard cores", 6.0,
             label="brttd")
    d.p("The median round trip is about %.2f ms for both cores (Table {T:brtt}, Figure {F:brttd}): 1.215 ms is "
        "the transfer of 14 bytes (10-byte request, 4-byte answer, 10 bits each) at 115,200 baud and the rest is "
        "spent in the USB-to-UART adapter and the operating system; the core accounts for less than 0.01 %%."
        % ((rtt["parallel"]["p50"] + rtt["shared"]["p50"]) / 2))
    d.h(3, "Throughput")
    Wn = {k: R[k]["link"]["window"] for k in R}
    best = {k: max(Wn[k], key=lambda r: r["samples_per_s"])["samples_per_s"] for k in R}
    X = {k: R[k]["stress"] for k in R}
    d.table([
        ["Mode", "Parallel core", "Shared core"],
        ["One request at a time"] + ["%s /s" % f"{Wn[k][0]['samples_per_s']:,.0f}" for k in KS],
        ["Several requests outstanding (best)"] + ["%s /s" % f"{best[k]:,.0f}" for k in KS],
        ["300 bursts of 150 frames: frames / wrong / missing"] + ["%s / %d / %d" % (f"{X[k]['frames']:,}", X[k]["wrong"],
                                                                                    X[k]["missing"]) for k in KS],
        ["Sustained rate in the 300 bursts"] + ["%s /s" % f"{X[k]['samples_per_s']:,.0f}" for k in KS],
        ["Limit of the link (request frame)", "1,152 /s", "1,152 /s"],
        ["Limit of the core (50 MHz / II)", "50 M/s", "16.7 M/s"],
    ], [3.4, 2.2, 2.2], caption="Throughput measured on the board (standard design)", font_size=18, label="btp")
    d.figure(RB.BF / "throughput.png", "Standard cores: throughput versus requests outstanding, and the ceiling of "
             "each stage (logarithmic scale)", 6.3, label="btpf")
    d.p("With one request at a time the PC waits for each answer and the rate is the inverse of the round trip. "
        "With several requests outstanding both cores reach %.1f %% of the 1,152 samples/s that 10-byte requests "
        "allow at 115,200 baud (Table {T:btp}, Figure {F:btpf}): the link, not the core, sets the throughput, and "
        "the parallel and shared cores are indistinguishable at the system level."
        % (100 * best["parallel"] / 1152))
    d.h(3, "Robustness")
    names_e = {"bad checksum": "Frame with one checksum bit inverted",
               "partial frame + 60 ms pause": "Partial frame, then 60 ms pause",
               "noise bytes + 60 ms pause": "5 to 40 random bytes, then 60 ms pause"}
    rows = [["Disturbance", "Trials per core", "Answers given (expected 0)", "Next valid frame correct"]]
    for case, lab in names_e.items():
        e = {k: ER[k][case] for k in KS}
        rows.append([lab, str(e["parallel"]["trials"]), " / ".join(str(e[k]["answered"]) for k in KS),
                     " / ".join("%d/%d" % (e[k]["next_ok"], e[k]["trials"]) for k in KS)])
    d.table(rows, [3.0, 1.2, 1.8, 2.2], caption="Error handling on the board (parallel / shared core)",
            font_size=18, label="berr")
    d.p("No malformed input produced an answer and the next valid frame was always answered correctly (Table "
        "{T:berr}): the 20 ms timeout clears an incomplete frame, and random bytes, including accidental header "
        "bytes, do not leave the receiver in a wrong state. In the runs of 45,000 frames no answer was wrong or "
        "missing for either core, which bounds the frame error rate below 6.7·10^{−5} at 95 % confidence.")
    d.h(3, "Standalone and self-test modes")
    d.p("The modes without a PC were operated by hand. On the standard parallel design, the self-test over the "
        "150 samples displayed P142, the latency display showed L-03, and the standalone mode returned the "
        "expected class of the selected sample, in agreement with the system simulation.")

    # ============================================================ VII. DESIGN OPTIMIZATION
    d.h(1, "VII. DESIGN OPTIMIZATION")
    d.p("The standard design meets its specification. This chapter identifies what limits it, selects the changes "
        "that address those limits, describes the resulting optimized design and measures it on the same board "
        "with the same test sequence (Section V.6). Every change is evaluated against the standard parallel "
        "design, which has the same latency and initiation interval as the optimized parallel core. As for the "
        "standard design, a shared version of the core is also built and compared.")

    # ---------------------------------------------------------------- 1. bottleneck analysis
    d.h(2, "1. Bottleneck Analysis of the Standard Design")
    share = 100.0 * core_p["le"] / hp["__top__"]["le"]
    d.table([
        ["Aspect", "Measured on the standard design", "Limited by"],
        ["Accuracy", "%d/30 held-out, %d/150 in total; the board errors are exactly the errors of the "
         "floating-point model, and quantization changes no label; mean held-out accuracy over 200 random "
         "splits %.2f %% (Section VII.3)" % (held["parallel"], first["parallel"]["correct"],
                                            100 * T[BASE]["16"]["mean"]), "the training method"],
        ["Area", "core %s of %s LEs (%.0f %%) in the parallel design: twelve 16-bit constant products, three "
         "36-bit scores" % (f"{core_p['le']:,}", f"{hp['__top__']['le']:,}", share),
         "word length, number of products"],
        ["Timing", "critical path through the 36-bit comparisons of argmax3; Fmax %.0f-%.0f MHz"
         % (min(fs), max(fs)), "width of the comparison"],
        ["Throughput", "core 50 M samples/s; board at most %s samples/s, %.1f %% of the 1,152 samples/s that "
         "10-byte requests allow at 115,200 baud" % (f"{best['parallel']:,.0f}", 100 * best["parallel"] / 1152),
         "frame size and baud rate of the link"],
        ["Round trip", "median %.3f ms, of which 1.215 ms on the wire and 60 ns in the core"
         % rtt["parallel"]["p50"], "wire time, then the USB adapter"],
        ["Power (estimate)", "%.1f mW in total, of which %.1f mW static device power and %.1f mW core dynamic power"
         % (pw_s["vectorless"]["total"], pw_s["vectorless"]["core_static"], pw_s["vectorless"]["core_dyn"]),
         "static power of the device"],
    ], [1.4, 4.9, 1.9], caption="What limits the standard design", font_size=17, label="bneck")
    d.p("Two observations follow from Table {T:bneck}. First, the hardware reproduces the fixed-point model "
        "exactly and the fixed-point model reproduces the floating-point labels, so only a better model can give "
        "better answers; since any linear model has the form of Section II.1, it can reuse the same datapath. "
        "Second, the core is more than four orders of magnitude faster than the link, so the end-to-end rate can "
        "only be raised at the link. A smaller core does not change the system rate, but it lowers area and "
        "dynamic power and widens the timing margin. The optimization therefore pursues the following goals:")
    d.bullets([
        "**Accuracy:** a higher mean held-out accuracy with a linear model.",
        "**Exactness:** every answer identical to an integer model, as in the standard design.",
        "**Core timing:** latency 3 cycles and one sample per cycle, as in the standard parallel core.",
        "**Cost:** fewer logic elements and lower dynamic power than the standard parallel design.",
        "**System:** higher sustained throughput and a shorter round trip with the same board, controls, "
        "answer frame and type of USB-to-UART adapter.",
    ])

    # ---------------------------------------------------------------- 2. options
    d.h(2, "2. Optimization Options")
    d.p("Table {T:options} lists the options that were considered, the effect expected from each and the "
        "decision taken. The adopted options act at three levels: the model (accuracy), the arithmetic and "
        "architecture of the core (area, timing, power) and the link (throughput, round trip).")
    d.table([
        ["Option", "Expected effect", "Decision"],
        ["Another linear training method (other C, logistic regression, LDA)", "higher accuracy on the same "
         "datapath", "adopted: LDA with four features (Section VII.3)"],
        ["Word length 16 → 8 bits", "less logic and power; accuracy must be re-checked", "adopted (Section VII.4)"],
        ["Two score differences instead of three scores", "8 products instead of 12; narrower comparison",
         "adopted (Section VII.5)"],
        ["Request frame 10 → 6 bytes", "link limit × 1.67", "adopted (Section VII.6)"],
        ["Baud rate above 115,200", "link limit proportional to the baud rate", "adopted: 1.5 Mbaud (Section VII.6)"],
        ["Petal features only", "fewer products", "rejected: 8-bit LDA on two features is %.1f points less accurate "
         "than on four" % (100 * (T[LDA]["8"]["mean"] - T["LDA petal"]["8"]["mean"]))],
        ["Shared version of the optimized core", "fewer logic elements, lower core throughput",
         "built and compared (Sections VII.5 and VII.8); the parallel version is kept as the main design"],
        ["Extra pipeline stage before the decision", "higher Fmax, one more cycle of latency",
         "not needed: the difference form alone raises the core Fmax above 140 MHz for a 50 MHz clock"],
        ["Clock gating", "lower dynamic power", "rejected: core dynamic power is small next to the static power, "
         "and gated clocks add timing risk"],
        ["Hand-optimized constant multipliers (CSD/CSE)", "fewer adders", "future work: synthesis already builds "
         "every constant product from adders"],
        ["Several samples per frame; PCIe link", "higher system throughput", "future work: requires a new PC "
         "protocol or driver"],
    ], [2.7, 2.4, 3.1], caption="Optimization options considered", font_size=16, label="options")

    # ---------------------------------------------------------------- 3. model
    d.h(2, "3. Model Selection")
    d.p("With a single 120/30 split, one sample changes the held-out accuracy by 3.3 points, too coarse to "
        "compare models. Candidate models are therefore compared on 200 random stratified 120/30 splits, the "
        "same splits for every model (paired comparison). Every candidate is a linear classifier and runs on the "
        "same datapath. Each one is converted to fixed point exactly as the hardware computes it (inputs "
        "Q4.(W−4), weights scaled by a power of two to fill the word, biases on the product scale, Section "
        "VII.4) and scored on the 30 held-out samples of each split. Non-linear classifiers in floating point "
        "show what the four features allow.")
    order = [BASE, "OvR SVM 4f C=10", "OvR SVM petal C=10", "LDA petal", "LDA petal+sepal width",
             "softmax LogReg 4f C=100", LDA]
    label = {BASE: "One-vs-rest LinearSVC, C = 1 (standard)", "OvR SVM 4f C=10": "One-vs-rest LinearSVC, C = 10",
             "OvR SVM petal C=10": "One-vs-rest LinearSVC, petal features only",
             "LDA petal": "LDA, petal features only", "LDA petal+sepal width": "LDA, three features",
             "softmax LogReg 4f C=100": "Softmax logistic regression", LDA: "LDA, four features"}
    rows = [["Linear model", "16 bit", "8 bit", "8 bit vs standard (95 % CI)", "Better / worse splits"]]
    for n in order:
        t8 = T[n]["8"]
        rows.append([label[n], "%.2f %%" % (100 * T[n]["16"]["mean"]), "%.2f %%" % (100 * t8["mean"]),
                     "%+.1f (%+.1f to %+.1f)" % (100 * t8["diff"], 100 * t8["ci95"][0], 100 * t8["ci95"][1]),
                     "%d / %d" % (t8["better"], t8["worse"])])
    for n, lab in (("RBF SVM (C, gamma by inner 5-fold CV)", "Reference: RBF SVM (non-linear)"),
                   ("QDA", "Reference: QDA (non-linear)"), ("kNN (k=5)", "Reference: k-nearest neighbors, k = 5")):
        rows.append([lab, "%.2f %% (float)" % (100 * SEL["ceiling"][n]["mean"]), "—", "—", "—"])
    d.table(rows, [2.9, 1.0, 0.9, 1.9, 1.1], caption="Mean held-out accuracy over 200 random splits, computed as "
            "the hardware computes it", font_size=16, label="models")
    d.figure(FIG / "fig_model_accuracy.png", "Mean held-out accuracy of the linear models at the hardware word "
             "length", 6.3, label="fmodels")
    d.p("LDA with the four features is the most accurate model tried, including the non-linear references "
        "(Table {T:models}, Figure {F:fmodels}): %.2f %% at 16 bits and %.2f %% at 8 bits, against %.2f %% for "
        "the standard model. The improvement of %.1f points (95 %% confidence interval %.1f to %.1f) is "
        "consistent across splits: LDA is better in %d and worse in %d of the 200 splits. Raising C to 10, "
        "which the 5-fold cross-validation of Section V.2 could not distinguish from C = 1, recovers only part "
        "of the gap, and so does logistic regression."
        % (100 * T[LDA]["16"]["mean"], 100 * T[LDA]["8"]["mean"], 100 * T[BASE]["16"]["mean"],
           100 * T[LDA]["8"]["diff"], 100 * T[LDA]["8"]["ci95"][0], 100 * T[LDA]["8"]["ci95"][1],
           T[LDA]["8"]["better"], T[LDA]["8"]["worse"]))
    d.p("The difference comes from how the three scores are obtained. The one-vs-rest SVM trains three binary "
        "classifiers independently, each against a mixture of the other two classes, and the argmax then "
        "compares scores that were never trained against each other. LDA derives all three scores from one "
        "model of the data (Section II.1), so its scores are directly comparable. On these data the shared-"
        "covariance model is accurate enough that the non-linear references bring no further gain. Two samples "
        "(zero-based indices %d and %d) are misclassified by an RBF SVM, LDA and k-nearest neighbors alike in a "
        "leave-one-out test; they mark the limit of what the four features allow."
        % (SEL["loo_hard"][0], SEL["loo_hard"][1]))
    d.p("LDA is trained with scikit-learn LinearDiscriminantAnalysis [30] (singular value decomposition solver, "
        "class priors from the training set) directly on the measurements in centimeters, so its coefficients "
        "need no standardization folding. Because LDA was selected on the same 200 splits on which it is "
        "evaluated, its mean accuracy may be slightly optimistic; the margin over the standard model and the "
        "number of splits in which it wins are, however, large.")

    # ---------------------------------------------------------------- 4. 8-bit arithmetic
    d.h(2, "4. 8-Bit Fixed-Point Arithmetic")
    d.figure(RB.CF / "f02_accuracy_vs_wordlength.png", "Mean held-out accuracy versus word length", 5.6,
             label="fwl")
    d.p("**Word length:** Figure {F:fwl} shows the mean held-out accuracy of the models as a function of the "
        "word length. For LDA, 8 bits lose %.2f points against 16 bits, while below 8 bits the accuracy falls "
        "quickly (%.1f %% at 7 bits, %.1f %% at 6 bits). 8 bits is therefore the narrowest word that keeps "
        "almost all of the accuracy, and it is selected for the optimized design."
        % (100 * (T[LDA]["16"]["mean"] - T[LDA]["8"]["mean"]), 100 * T[LDA]["7"]["mean"],
           100 * T[LDA]["6"]["mean"]))
    wf = OQ["weight_frac"]
    wmax = max(abs(v) for r in LM["W"] for v in r)
    d.p("**Inputs:** the features are signed 8-bit Q4.4 values, rounded half up: the step is 0.0625 cm and the "
        "range ends at 7.9375 cm, just above the largest Iris measurement (7.9 cm). Larger inputs saturate.")
    d.p("**Weights and biases:** multiplying all three scores by the same positive constant does not change the "
        "argmax, so the weights need not keep a fixed number of fractional bits. They are scaled by 2^{F} with "
        "the largest F for which the largest weight still fits in 8 bits:")
    d.equation("F = max { f : max|w| · 2^{f} ≤ 127 }")
    d.p("The largest LDA weight is %.2f, so F = %d (%.1f ≤ 127, while 2^{%d} would give %.1f). The biases are "
        "rounded on the scale of the products, 2^{4+F} = 2^{%d}, and stored at full width, so the integer score "
        "is exactly 2^{%d} times the score of the quantized model and no rounding or saturation happens inside "
        "the datapath. Table {T:ldacoef} lists the coefficients."
        % (wmax, wf, wmax * 2 ** wf, wf + 1, wmax * 2 ** (wf + 1), 4 + wf, 4 + wf))
    rows = [["Coefficients", "x0 (sepal L.)", "x1 (sepal W.)", "x2 (petal L.)", "x3 (petal W.)", "bias"]]
    for k in range(3):
        rows.append(["class %d (%s)" % (k, CLS[k])] +
                    ["%+.3f\n(%d)" % (LM["W"][k][i], OQ["Wq"][k][i]) for i in range(4)] +
                    ["%+.3f\n(%d)" % (LM["b"][k], OQ["Bq"][k])])
    for k in range(2):
        rows.append(["d%d = s%d − s2" % (k, k)] + [str(v) for v in OQ["D"][k]] + [str(OQ["DB"][k])])
    d.table(rows, [1.8, 1.2, 1.2, 1.2, 1.2, 1.3], caption="Optimized model: LDA coefficients in floating point and "
            "as integers (weights x 2^{%d}, bias x 2^{%d}), and the difference coefficients used by the hardware"
            % (wf, 4 + wf), font_size=17, label="ldacoef")
    ps8 = SEL["project_split"][LDA]
    d.p("On the project split the 8-bit model classifies %d/30 held-out and %d/150 samples correctly, with the "
        "same %d errors as the floating-point LDA%s."
        % (ps8["8"]["test"], ps8["8"]["all"], 150 - ps8["8"]["all"],
           "" if ps8["8"]["wrong"] == ps8["None"]["wrong"] else " (different samples)"))

    # ---------------------------------------------------------------- 5. difference datapath
    d.h(2, "5. Difference-Based Datapath")
    d.p("Section II.4 shows that the class with the largest score, ties going to the lowest index, follows from "
        "the two differences d_{0} = s_{0} − s_{2} and d_{1} = s_{1} − s_{2}:")
    d.equation("ĉ = 0  if d_{0} ≥ d_{1} and d_{0} ≥ 0 ;   else ĉ = 1  if d_{1} ≥ 0 ;   else ĉ = 2")
    d.p("Both differences are linear scores with the difference coefficients D_{k} = W_{k} − W_{2} and "
        "DB_{k} = B_{k} − B_{2}, computed once from the integers of Table {T:ldacoef}, so they are exact. The "
        "core therefore evaluates 8 products instead of 12 and never forms the three scores.")
    d.figure(FIG / "fig_diff_core.png", "Difference-based core of the optimized design", 6.2, label="diff")
    worst = [128 * sum(abs(v) for v in OQ["D"][k]) + abs(OQ["DB"][k]) for k in (0, 1)]
    d.p("**Bit widths:** the largest difference weight is %d, so the difference weights need %d bits; a product "
        "of an 8-bit input and a 9-bit weight needs 17 bits. Over every possible 8-bit input, |x_{i}| ≤ 128, the "
        "largest difference is bounded by"
        % (max(abs(v) for r in OQ["D"] for v in r), OQ["diff_w"]))
    d.equation("|d_{k}| ≤ 128 · Σ_{i} |D_{k,i}| + |DB_{k}|")
    d.p("which gives %s for d_{0} and %s for d_{1}. Both fit in a signed %d-bit word, so the accumulator and "
        "the comparison are %d bits wide, against 36 bits in the standard core. The three-score form of the same "
        "model would need %d bits; the differences cost one bit more but remove a third of the products and one "
        "of the three comparisons."
        % (f"{worst[0]:,}", f"{worst[1]:,}", OQ["acc_w"], OQ["acc_w"], OQ["acc_w_3score"]))
    d.p("**Pipeline:** the core (Figure {F:diff}) keeps the timing of the standard parallel core. Stage 1 "
        "registers the eight products in two `diff_score` blocks, stage 2 registers the two sums with their "
        "biases, and stage 3 registers the class in `decide3`, which tests d_{0} ≥ d_{1} with one 17-bit "
        "comparator and d_{0} ≥ 0, d_{1} ≥ 0 with the sign bits. A valid bit travels with the data, `ready_in` "
        "is 1 whenever the core is out of reset, and the core accepts one sample per cycle with a latency of 3 "
        "cycles. The difference weights are constants, so synthesis builds each product from adders and no "
        "embedded multiplier is used.")
    d.p("**Interface:** the core keeps the valid/ready handshake and `pred_class`, but outputs d_{0} and d_{1} "
        "instead of three scores (Table {T:coreif}). The testbenches therefore compare the two differences and "
        "the class with the integer model.")
    d.p("**Equivalence:** before any RTL was written, the difference rule was compared with the three-score "
        "argmax in Python on %s input vectors: the 150 samples, all 625 combinations of five corner values "
        "(−128, −1, 0, 1, 127) and 200,000 random 8-bit vectors. The two rules agree on every vector, including "
        "the %d vectors with tied scores." % (f"{OQ['vectors_checked']:,}", OQ["ties"]))
    d.p("**Shared version:** `iris_svm_diff_shared` (Figure {F:diffsh}) computes the same two differences with four "
        "multipliers used twice. A 3-state FSM (IDLE, MUL0, MUL1) stores the sample, multiplies it by the weights "
        "of d_{0} in MUL0 and by those of d_{1} in MUL1; d_{0} waits one cycle in a register and d_{1} goes "
        "straight to `decide3`. A new sample can be accepted in MUL1, so the core has a latency of 5 cycles and "
        "an initiation interval of 2 (Table {T:dshsched}). Because its weights change from cycle to cycle, "
        "the products use embedded multipliers. A parameter of the board design selects the core.")
    d.figure(FIG / "fig_diff_shared_core.png", "Shared version of the optimized core: four multipliers reused for "
             "two differences", 6.2, label="diffsh")
    d.table([
        ["Cycle", "0", "1", "2", "3", "4", "5"],
        ["FSM", "IDLE (accept)", "MUL0", "MUL1 (may accept next)", "", "", ""],
        ["multipliers -> products of", "", "d0", "d1", "", "", ""],
        ["adder -> sum of", "", "", "d0", "d1", "", ""],
        ["d0 register / decide3", "", "", "", "d0_r", "decide3 (d1 direct)", "valid_out"],
    ], [1.9, 1.1, 0.8, 1.4, 0.8, 1.3, 0.9], caption="Schedule of the shared optimized core (latency 5)", font_size=16,
        label="dshsched")
    d.table([
        ["Module", "Function", "Key ports and widths", "Latency"],
        ["diff_score", "4 constant products with difference weights, adder tree with the difference bias",
         "x: 8; D: 9; d: 17", "2"],
        ["decide3", "class from d0 − d1 and the signs of d0, d1; registered", "d0, d1: 17; pred_class: 2", "1"],
        ["iris_svm_diff", "2 x diff_score + decide3; valid pipeline", "core interface", "3 (II 1)"],
        ["iris_svm_diff_shared", "FSM + 4 multipliers + 1 adder tree + decide3", "core interface", "5 (II 2)"],
        ["frame_parser8", "6-byte request frame, running XOR, 20 ms timeout", "four 8-bit features", "—"],
        ["de2i150_top_opt", "board top: the standard top with either optimized core, frame_parser8 and the ROM contents "
         "of the optimized model", "board pins", "—"],
    ], [1.6, 3.6, 2.0, 0.8], caption="Modules of the optimized design", font_size=17, label="optmods")
    d.p("All other modules of the board design (Table {T:sysmods}) are reused unchanged, so the controls, displays, "
        "self-test and answer frame are the same as in the standard design.")

    # ---------------------------------------------------------------- 6. link
    d.h(2, "6. Serial Link")
    d.p("With 8N1 framing each byte takes 10 bit times. The request and the answer travel in opposite directions "
        "at the same time, so the request alone limits the rate at which the PC can send samples:")
    d.equation("R_{max} = baud / (10 · N_{req})")
    d.p("where N_{req} is the number of bytes per request. The standard frame (N_{req} = 10) allows 1,152 "
        "samples/s at 115,200 baud. Two changes raise this limit:")
    d.bullets([
        "**Frame size:** with 8-bit features the request carries the header, four feature bytes and the XOR "
        "checksum: 6 bytes instead of 10, which raises the limit by 10/6 = 1.67 at any baud rate. The answer "
        "frame (Table {T:frames}) is unchanged.",
        "**Baud rate:** the limit grows in proportion to the baud rate. The highest usable rate depends on the "
        "USB-to-UART adapter, so it was determined by measurement.",
    ])
    d.p("To separate the two effects, the optimized design was built for baud rates from 115,200 to 3,000,000 and "
        "the standard parallel design was rebuilt with only its baud rate changed; every build went through the "
        "test sequence (Table {T:baud}).")
    sw = M["sweep"]
    border = [("std_par_b115200", "Standard", 115200), ("std_par_b921600", "Standard", 921600),
              ("std_par_b1000000", "Standard", 1000000), ("std_par_b2000000", "Standard", 2000000),
              ("std_par_b3000000", "Standard", 3000000), ("opt_b115200", "Optimized", 115200),
              ("opt_b230400", "Optimized", 230400), ("opt_b460800", "Optimized", 460800),
              ("opt_b921600", "Optimized", 921600), ("opt_b1000000", "Optimized", 1000000),
              ("opt_b1500000", "Optimized", 1500000), ("opt_b2000000", "Optimized", 2000000),
              ("opt_b3000000", "Optimized", 3000000)]
    rows = [["Design", "Baud", "Test sequence", "Burst of 150 frames", "Wire limit", "Median round trip"]]
    for k, dsg, bd in border:
        r = sw[k]["results"]
        if r is None:
            res = "no answer" if bd in (1000000, 2000000) else "port not opened by the driver"
            rows.append([dsg, f"{bd:,}", res, "—", "—", "—"])
            continue
        nb = 10 if dsg == "Standard" else 6
        rows.append([dsg, f"{bd:,}", "passed, 0 errors", "%s /s" % f"{r['T5']['samples_per_s']:,.0f}",
                     "%s /s" % f"{bd / 10 / nb:,.0f}", "%.3f ms" % sw[k]["link"]["rtt"]["p50"]])
    d.table(rows, [1.1, 1.0, 1.9, 1.4, 1.1, 1.3], caption="Baud-rate sweep measured on the board", font_size=16,
            label="baud")
    d.figure(FIG / "fig_baud_throughput.png", "Measured throughput versus baud rate", 5.8, label="fbaud")
    d.figure(FIG / "fig_baud_rtt.png", "Round trip of one request versus baud rate", 5.8, label="frtt")
    s921 = sw["opt_b921600"]["stress"]
    d.p("The measured rate follows the wire limit (Figure {F:fbaud}): at 115,200 baud the 6-byte frame alone "
        "raises the burst rate from %s to %s samples/s, and the baud rate does the rest. The adapter worked from "
        "115,200 to 921,600 baud and at 1.5 Mbaud; at 1 and 2 Mbaud the board did not answer, which indicates "
        "that the adapter does not generate those rates, and 3 Mbaud was refused when the port was opened. "
        "**1.5 Mbaud** is therefore selected; 921,600 baud, a standard rate, is the portable alternative and "
        "sustained %s samples/s over 45,000 frames without error. The median round trip falls from about 2 ms to "
        "1 ms as soon as the wire time is short and does not fall further (Figure {F:frtt}): 1 ms is the polling "
        "interval of the full-speed USB adapter, which now dominates the round trip."
        % (f"{sw['std_par_b115200']['results']['T5']['samples_per_s']:,.0f}",
           f"{sw['opt_b115200']['results']['T5']['samples_per_s']:,.0f}", f"{s921['samples_per_s']:,.0f}"))

    # ---------------------------------------------------------------- 7. verification
    d.h(2, "7. Verification of the Optimized Design")
    d.p("The optimized design is verified with the flow of Section VI.1. The integer three-score model of the "
        "8-bit LDA classifier is the golden model; the generator writes the difference coefficients, the ROM "
        "contents and the expected d_{0}, d_{1} and class of every test vector.")
    d.table([
        ["Testbench", "Stimulus", "Checks", "Result"],
        ["Difference-based core", "5,809 vectors: 150 samples, 625 corner vectors, 5,000 random vectors and every "
         "tie; back-to-back and gapped samples, reset in a stream, idle check; latency and II measured",
         f"{top_r['opt_core']['checks']:,}", "PASS: latency 3, II 1"],
        ["Optimized board design", "150 compact frames, bad checksum, cut frame, self-test over 150 and 30 "
         "samples with the latency display, all 8 standalone samples", f"{top_r['opt_top']['checks']:,}",
         "PASS: P147, P030, L-03"],
        ["Shared optimized core", "the same 5,809 vectors and cases", f"{top_r['opt_shared_core']['checks']:,}",
         "PASS: latency 5, II 2"],
        ["Optimized board design, shared core", "the same cases", f"{top_r['opt_shared_top']['checks']:,}",
         "PASS: P147, P030, L-05"],
        ["Board test sequence, parallel core", "requests of Section V.6 at 1.5 Mbaud: 2,220 valid frames, 40 malformed "
         "inputs, 20 bursts of 150 frames", f"{top_r['opt_sequence_parallel']['checks']:,}", "PASS"],
        ["Board test sequence, shared core", "the same requests", f"{top_r['opt_sequence_shared']['checks']:,}", "PASS"],
    ], [1.8, 4.2, 0.9, 1.4], caption="Testbenches of the optimized design", font_size=17, label="optunit")
    d.p("The last two testbenches repeat the board test sequence in simulation: the complete board design runs at "
        "its real clock, baud rate and timeout, and the testbench sends the same requests as the PC did, with the "
        "same random vectors and malformed inputs (the pause after an incomplete frame is shortened from 60 to 21 "
        "ms, above the 20 ms timeout). For the parallel core this simulation gives the same classes and latency "
        "bytes as the board. Both designs fill the link in a burst: %s samples/s on the serial wires, with no "
        "frame lost.%s" % (f"{RB.shared_sim()['shared']['rate']:,.0f}", "" if SO["board"] else
        " The two standard designs and the optimized parallel design were also measured on the board; the shared "
        "optimized design is evaluated with this simulation and with synthesis, so quantities that include the "
        "PC and the USB adapter are given for the three measured designs only."))
    d.p("All testbenches pass with 0 errors (Table {T:optunit}). Together with the %d testbenches of the "
        "standard design, the project counts %d test configurations and %s checks. The mutation check of Section "
        "VI.2 was run on the modules of the standard design; the new modules `diff_score`, `decide3`, "
        "`iris_svm_diff_shared` and `frame_parser8` were not mutated." % (len(std_rows), len(rep_rows), f"{total_checks:,}"))

    # ---------------------------------------------------------------- 8. results
    d.h(2, "8. Results")
    d.h(3, "Effect of each change on the core")
    steps = [("att_c0_std16", "Standard parallel core: one-vs-rest, 16 bit, 3 scores"), ("att_c1_std8", "+ 8-bit word length"),
             ("att_c2_lda8", "+ LDA coefficients"), ("att_c3_opt8", "+ score differences (optimized parallel core)"), ("att_c4_opt8_shared", "Shared version of the optimized core")]
    rows = [["Core (registered inputs and outputs)", "LE", "Registers", "9-bit mult.", "Fmax (MHz)", "Dynamic power (mW)"]]
    for k, lab in steps:
        rows.append([lab, QO[k]["le"], QO[k]["regs"], QO[k]["mult"], "%.1f" % RB.num(QO[k]["fmax"]), "%.2f" % RB.num(QO[k]["dyn"])])
    d.table(rows, [3.3, 0.8, 0.9, 0.9, 1.0, 1.3], caption="Effect of each change on the core alone (one change per row)",
            font_size=17, label="attr")
    d.figure(RB.CF / "f03_core_attribution.png", "Core alone: effect of each change", 6.5, label="fattr")
    c0, c1, c2, c3, c4 = (RB.num(QO[k]["le"]) for k, _ in steps)
    d.p("To attribute the gain, the core alone was compiled with one change added per build (Table "
        "{T:attr}, Figure {F:fattr}):")
    d.bullets([
        "**8-bit word length:** %.0f %% fewer LEs. Each constant product is built from adders whose number and "
        "width grow with the word length, so halving the word removes most of the logic." % -pct(c1, c0),
        "**LDA coefficients:** %+.0f %% LEs. The LDA weights fill the 8-bit range and have more non-zero bits "
        "than the 8-bit SVM weights, so their constant products need more adders. This is the hardware cost of "
        "the accuracy gain." % pct(c2, c1),
        "**Score differences:** %.0f %% fewer LEs and Fmax from %.0f to %.0f MHz: 8 products instead of 12, two "
        "adder trees instead of three, and one %d-bit comparison instead of three, which shortens the critical "
        "path." % (-pct(c3, c2), RB.num(QO["att_c2_lda8"]["fmax"]), RB.num(QO["att_c3_opt8"]["fmax"]), OQ["acc_w"]),
    ])
    d.p("In total the optimized parallel core needs %.0f %% fewer LEs and %.0f %% less dynamic power than the "
        "standard core, and none of these four builds uses an embedded multiplier. The shared version needs a "
        "further %.0f %% fewer LEs, but uses %s 9-bit multipliers and accepts a sample only every second cycle."
        % (-pct(c3, c0), -pct(RB.num(QO["att_c3_opt8"]["dyn"]), RB.num(QO["att_c0_std16"]["dyn"])), -pct(c4, c3),
           QO["att_c4_opt8_shared"]["mult"]))
    d.h(3, "Board design")
    d.table([
        ["Board design", "LE", "Registers", "9-bit mult.", "Memory bits", "Fmax (Slow 85C)", "Setup / hold slack (ns)",
         "Power est. (total / core dyn.)"],
        ["Standard, parallel", q["iris_parallel"]["le"], q["iris_parallel"]["regs"], q["iris_parallel"]["mult"],
         q["iris_parallel"]["mem"], q["iris_parallel"]["fmax"], "%s / %s" % (q["iris_parallel"]["setup"], q["iris_parallel"]["hold"]),
         "%s / %s" % (q["iris_parallel"]["power"], q["iris_parallel"]["dyn"])],
        ["Standard, shared", q["iris_shared"]["le"], q["iris_shared"]["regs"], q["iris_shared"]["mult"],
         q["iris_shared"]["mem"], q["iris_shared"]["fmax"], "%s / %s" % (q["iris_shared"]["setup"], q["iris_shared"]["hold"]),
         "%s / %s" % (q["iris_shared"]["power"], q["iris_shared"]["dyn"])],
        ["Optimized, parallel", fin["le"], fin["regs"], fin["mult"], fin["mem"], fin["fmax"],
         "%s / %s" % (fin["setup"], fin["hold"]), "%s / %s" % (fin["power"], fin["dyn"])],
        ["Optimized, shared", fsh["le"], fsh["regs"], fsh["mult"], fsh["mem"], fsh["fmax"],
         "%s / %s" % (fsh["setup"], fsh["hold"]), "%s / %s" % (fsh["power"], fsh["dyn"])],
    ], [1.6, 0.6, 0.8, 0.6, 0.8, 1.0, 1.1, 1.5], caption="Resource utilization and timing of the standard and "
       "optimized board designs (EP4CGX150DF31C7, 50 MHz)", font_size=16, label="optres")
    d.figure(RB.CF / "f04_board_image_resources.png", "Resources and Fmax of the four board designs", 6.5,
             label="fres")
    d.p("The optimized parallel design uses %.0f %% fewer LEs and %.0f %% fewer registers than the standard "
        "parallel design (Table {T:optres}, Figure {F:fres}); the core accounts for most of the saving, while the "
        "UART, controllers and displays are unchanged. Builds that differ only in the baud rate give Fmax between "
        "%.0f and %.0f MHz, against %.0f to %.0f MHz for the standard parallel design."
        % (-pct(le_opt, le_std), -pct(RB.num(fin["regs"]), RB.num(q["iris_parallel"]["regs"])),
           min(fo), max(fo), min(fs), max(fs)))
    sl, sm = seeds("board", "shared", "le"), seeds("board", "parallel", "le")
    sd, pd_ = seeds("board", "shared", "dyn"), seeds("board", "parallel", "dyn")
    sf, pf = seeds("board", "shared", "fmax"), seeds("board", "parallel", "fmax")
    d.p("To separate the difference between the two optimized cores from placement noise, both board designs were "
        "compiled with three placement seeds. The shared design needs %.0f LEs on average against %.0f (%.0f %%) "
        "and 4 embedded multipliers against none. Fmax (%.0f-%.0f against %.0f-%.0f MHz) and the estimated dynamic "
        "power (%.1f-%.1f against %.1f-%.1f mW) overlap, so the two designs do not differ measurably in these "
        "respects."
        % (sl[1], sm[1], pct(sl[1], sm[1]), sf[0], sf[2], pf[0], pf[2], sd[0], sd[2], pd_[0], pd_[2]))
    d.figure(RB.CF / "f07_power_estimate.png", "Dynamic power of the FPGA logic of the board designs versus the "
             "toggle-rate assumption (tool estimate)", 5.8, label="fpow")
    e_s = pw_s["vectorless"]["total"] / x_par * 1000
    e_o = pw_o["vectorless"]["total"] / x_opt * 1000
    d.p("Figure {F:fpow} shows what the Power Analyzer calls core dynamic power: the dynamic power of all FPGA logic "
        "of the board design, including the UART, self-test and display, not only the classifier. From the standard "
        "parallel to the optimized parallel design it falls from %.1f to %.1f mW (vectorless), and both optimized "
        "designs stay below both standard designs at every assumed toggle rate. The total falls only from %.1f to "
        "%.1f mW, because the static power of the device does not change. Divided by the sustained throughput "
        "measured on the board, the total power gives an energy of %.0f µJ per classification for the standard "
        "design and %.1f µJ for the optimized one; most of this reduction comes from the higher throughput."
        % (pw_s["vectorless"]["core_dyn"], pw_o["vectorless"]["core_dyn"], pw_s["vectorless"]["total"],
           pw_o["vectorless"]["total"], e_s, e_o))
    d.h(3, "Classification")
    cmo = first["optimized"]["cm"]
    KO = ("parallel", "optimized")
    if SO["board"]:
        rs = SO["run"]["results"]
        tls = RB.tally(rs)
        ps = rs["T2"]["passes"]
        sh_acc = ["%d/30" % rs["T1"]["correct"],
                  "%d/150 in every pass" % tls["passes"][0] if len(tls["passes"]) == 1 else "varies",
                  "%.3f" % RB.macro_f1(ps[0]["cm"]), "%d of %s" % (tls["bad"], f"{tls['valid']:,}"),
                  "%d" % tls["lat_wrong"]]
        sh_held, sh_all = rs["T1"]["correct"], ps[0]["correct"]
    else:
        z = SO["shared"]                        # the testbench passed: every class and latency byte was right
        assert z["all10"] == 10 * OQ["correct_all"] and z["test"] == OQ["correct_test"]
        sh_acc = ["%d/30" % z["test"], "%d/150 in every pass" % (z["all10"] // 10), "%.3f" % RB.macro_f1(cmo),
                  "0 of %s" % f"{z['valid']:,}", "0"]
        sh_held, sh_all = z["test"], z["all10"] // 10
    rows = [["Test", "Standard, parallel", "Optimized, parallel", KSH]]
    rows.append(["Held-out set (30 samples)"] + ["%d/30" % held[k] for k in KO])
    rows.append(["Full dataset, ten passes"] + [("%d/150 in every pass" % TL[k]["passes"][0])
                                                if len(TL[k]["passes"]) == 1 else "varies" for k in KO])
    rows.append(["Macro-averaged F1 (150 samples)"] + ["%.3f" % RB.macro_f1(first[k]["cm"]) for k in KO])
    rows.append(["Answers different from the integer model"] + ["%d of %s" % (TL[k]["bad"], f"{TL[k]['valid']:,}")
                                                               for k in KO])
    rows.append(["Wrong latency byte"] + ["%d" % TL[k]["lat_wrong"] for k in KO])
    rows = [rows[0]] + [r + [v] for r, v in zip(rows[1:], sh_acc)]
    d.table(rows, [2.6, 1.8, 1.8, 1.9], caption="Classification of the optimized designs", font_size=17, label="optacc")
    d.p("The optimized parallel design answered all %s requests of the test sequence exactly as its integer model (Table "
        "{T:optacc}). It classifies all 30 held-out samples correctly and leaves 3 errors over the 150 samples: "
        "%d versicolor samples classified as virginica and %d virginica sample as versicolor, against 5 and 3 for "
        "the standard design. As for the standard design, the board errors are exactly the errors of the model. The "
        "shared version evaluates the same integer model and gave the same answers to the same requests."
        % (f"{TL['optimized']['valid']:,}", cmo[1][2], cmo[2][1]))
    d.h(3, "Latency, round trip and throughput")
    if SO["board"]:
        rl, rs_ = SO["run"]["link"], SO["run"]["stress"]
        sh_link = ["5 cycles = 100 ns", "0.067 ms (10 bytes)",
                   "%.3f / %.3f / %.3f" % (rl["rtt"]["min"], rl["rtt"]["p50"], rl["rtt"]["p99"]),
                   "%s /s" % f"{rl['window'][0]['samples_per_s']:,.0f}",
                   "%s /s" % f"{max(w['samples_per_s'] for w in rl['window']):,.0f}",
                   "%s /s" % f"{rs_['samples_per_s']:,.0f}",
                   "%s / %d / %d" % (f"{rs_['frames']:,}", rs_["wrong"], rs_["missing"]), "25,000 /s"]
    else:
        sh_link = ["5 cycles = 100 ns", "0.067 ms (10 bytes)", "—", "—", "—",
                   "—", "—", "25,000 /s"]
    rows = [
        ["Core latency (latency byte of every answer)", "3 cycles = 60 ns", "3 cycles = 60 ns"],
        ["Wire time of request + answer", "1.215 ms (14 bytes)", "0.067 ms (10 bytes)"],
        ["Round trip at the PC: minimum / median / 99th percentile (ms)"] + ["%.3f / %.3f / %.3f" % (rtt[k]["min"], rtt[k]["p50"],
                                                                                         rtt[k]["p99"]) for k in KO],
        ["Throughput, one request at a time"] + ["%s /s" % f"{Wn[k][0]['samples_per_s']:,.0f}" for k in KO],
        ["Throughput, several requests outstanding (best)"] + ["%s /s" % f"{best[k]:,.0f}" for k in KO],
        ["Sustained throughput, 300 bursts of 150 frames"] + ["%s /s" % f"{X[k]['samples_per_s']:,.0f}" for k in KO],
        ["Frames / wrong / missing in the 300 bursts"] + ["%s / %d / %d" % (f"{X[k]['frames']:,}", X[k]["wrong"],
                                                                           X[k]["missing"]) for k in KO],
        ["Wire limit of the request frame", "1,152 /s", "25,000 /s"],
    ]
    rows = [r + [v] for r, v in zip(rows, sh_link)]
    d.table([["Quantity", "Standard, parallel (115,200 baud)", "Optimized, parallel (1.5 Mbaud)",
              KSH + " (1.5 Mbaud)"]] + rows, [2.7, 1.8, 1.8, 1.8],
            caption="Latency, round trip and throughput", font_size=16, label="optlink")
    d.p("The latency of the parallel core is unchanged at 3 cycles (Table {T:optlink}). The median round trip halves to %.2f ms, "
        "now set by the USB polling interval rather than by the wire. The sustained throughput rises from %s to "
        "%s samples/s, %.1f times the standard design and %.0f %% of the wire limit at 1.5 Mbaud, with no wrong "
        "or missing answer in 45,000 frames."
        % (rtt["optimized"]["p50"], f"{x_par:,.0f}", f"{x_opt:,.0f}", x_opt / x_par, 100 * x_opt / 25000))
    d.p("The shared core takes 2 cycles (40 ns) longer per sample. This is negligible next to a round trip of about "
        "1 ms, and its 25 million samples/s remain far above the wire limit, so the link sets the system rate for "
        "both cores. The two standard cores show the same behavior: their round trips (%.3f and %.3f ms) and "
        "sustained rates (%s and %s samples/s) are practically equal although their latencies differ."
        % (rtt["parallel"]["p50"], rtt["shared"]["p50"], f"{X['parallel']['samples_per_s']:,.0f}",
           f"{X['shared']['samples_per_s']:,.0f}"))
    d.h(3, "Robustness and modes without a PC")
    eo = ER["optimized"]
    d.p("The optimized parallel design gave no answer to any of the %d malformed inputs of the test sequence and answered "
        "the following valid frame correctly every time, like the standard design (Table {T:berr}). Operated by "
        "hand, its self-test displayed P147 over the 150 samples and P030 over the 30 held-out samples, the "
        "latency display showed L-03, and the standalone mode returned the expected classes."
        % sum(eo[c]["trials"] for c in eo))

    # ---------------------------------------------------------------- 9. comparison
    d.h(2, "9. Comparison and Trade-offs")
    crows = [
        ["Metric", "Standard (parallel)", "Optimized (parallel)", "Change"],
        ["Mean held-out accuracy, 200 splits", "%.2f %%" % (100 * T[BASE]["16"]["mean"]),
         "%.2f %%" % (100 * T[LDA]["8"]["mean"]), "%+.1f points" % (100 * T[LDA]["8"]["diff"])],
        ["Held-out / full dataset", "%d/30, %d/150" % (held["parallel"], first["parallel"]["correct"]),
         "%d/30, %d/150" % (held["optimized"], first["optimized"]["correct"]), "+%d / +%d samples"
         % (held["optimized"] - held["parallel"], first["optimized"]["correct"] - first["parallel"]["correct"])],
        ["Macro-F1, 150 samples", "%.3f" % RB.macro_f1(first["parallel"]["cm"]),
         "%.3f" % RB.macro_f1(first["optimized"]["cm"]),
         "%+.3f" % (RB.macro_f1(first["optimized"]["cm"]) - RB.macro_f1(first["parallel"]["cm"]))],
        ["Answers equal to the integer model", "100 %", "100 %", "="],
        ["Logic elements / registers", "%s / %s" % (q["iris_parallel"]["le"], q["iris_parallel"]["regs"]),
         "%s / %s" % (fin["le"], fin["regs"]), "%.0f %% / %.0f %%" % (pct(le_opt, le_std),
                                                                    pct(RB.num(fin["regs"]), RB.num(q["iris_parallel"]["regs"])))],
        ["Memory bits", q["iris_parallel"]["mem"], fin["mem"],
         "%.0f %%" % pct(RB.num(fin["mem"]), RB.num(q["iris_parallel"]["mem"]))],
        ["Fmax over repeated builds (Slow 85C)", "%.0f-%.0f MHz" % (min(fs), max(fs)),
         "%.0f-%.0f MHz" % (min(fo), max(fo)), "about +60 %"],
        ["Dynamic power of the FPGA logic (estimate)", "%.1f mW" % pw_s["vectorless"]["core_dyn"],
         "%.1f mW" % pw_o["vectorless"]["core_dyn"],
         "%.0f %%" % pct(pw_o["vectorless"]["core_dyn"], pw_s["vectorless"]["core_dyn"])],
        ["Core latency", "3 cycles = 60 ns", "3 cycles = 60 ns", "="],
        ["Round trip: median / 99th percentile", "%.2f / %.2f ms" % (rtt["parallel"]["p50"], rtt["parallel"]["p99"]),
         "%.2f / %.2f ms" % (rtt["optimized"]["p50"], rtt["optimized"]["p99"]),
         "%.0f %%" % pct(rtt["optimized"]["p50"], rtt["parallel"]["p50"])],
        ["Sustained throughput, 45,000 frames", "%s /s" % f"{x_par:,.0f}", "%s /s" % f"{x_opt:,.0f}",
         "×%.1f" % (x_opt / x_par)],
        ["Energy per classification (estimate)", "%.0f µJ" % e_s, "%.1f µJ" % e_o, "÷%.0f" % (e_s / e_o)],
    ]
    sh_rtt = "%.2f / %.2f ms" % (rl["rtt"]["p50"], rl["rtt"]["p99"]) if SO["board"] else "—"
    sh_x = "%s /s" % f"{rs_['samples_per_s']:,.0f}" if SO["board"] else "—"
    sh_e = "%.1f µJ" % (PW[RB.SHARED_OPT]["vectorless"]["total"] / rs_["samples_per_s"] * 1000) if SO["board"] else "—"
    sh_col = ["Optimized (shared)",
              "%.2f %%" % (100 * T[LDA]["8"]["mean"]), "%d/30, %d/150" % (sh_held, sh_all), sh_acc[2], "100 %",
              "%s / %s" % (fsh["le"], fsh["regs"]), fsh["mem"], "%.0f-%.0f MHz" % (sf[0], sf[2]),
              "%.1f mW" % PW[RB.SHARED_OPT]["vectorless"]["core_dyn"], "5 cycles = 100 ns", sh_rtt, sh_x, sh_e]
    assert len(sh_col) == len(crows)
    crows = [r[:4] + [c] for r, c in zip(crows, sh_col)]
    crows.insert(6, ["9-bit multipliers", q["iris_parallel"]["mult"], fin["mult"], "=", fsh["mult"]])
    crows.insert(11, ["Core throughput at 50 MHz", "50 M/s", "50 M/s", "=", "25 M/s"])
    d.table(crows, [2.2, 1.45, 1.55, 1.2, 1.6], caption="Standard and optimized designs", font_size=16, label="cmp")
    d.p("The optimized parallel design meets every goal of Section VII.1 (Table {T:cmp}). Each level contributes one "
        "kind of gain: the model gives the accuracy, the 8-bit difference datapath gives the area, Fmax and "
        "dynamic-power reductions, and the frame and baud rate give the throughput and round-trip gains. The "
        "changes have costs:")
    d.bullets([
        "**8 bits instead of 16:** about 0.5 point of mean held-out accuracy for LDA; inputs saturate above "
        "7.94 cm, so measurements outside the Iris range cannot be represented.",
        "**Score differences:** the core outputs two differences and the class instead of three scores, so the "
        "individual class scores are no longer observable.",
        "**LDA coefficients:** %+.0f %% core logic compared with 8-bit SVM coefficients." % pct(c2, c1),
        "**6-byte frame at 1.5 Mbaud:** a new PC protocol and an adapter that supports 1.5 Mbaud; 921,600 baud "
        "is the portable alternative at %s samples/s." % f"{s921['samples_per_s']:,.0f}",
    ])
    d.p("**Parallel or shared:** the same model runs on both optimized cores, so the accuracy is identical. The shared "
        "core saves %.0f LEs (%.1f %% of the device) and costs 4 embedded multipliers, half of the core throughput and "
        "40 ns of latency, without a measurable gain in power. On this device logic is not scarce, so the parallel "
        "core, which also keeps the core timing required in Section VII.1, remains the main design. The shared core "
        "is the better choice on a small device that is short of logic elements but has free multipliers; the "
        "serial link hides the difference in speed."
        % (sm[1] - sl[1], 100 * (sm[1] - sl[1]) / 149760))
    d.figure(RB.CF / "f08_throughput_hierarchy.png", "Throughput at each level of the system (logarithmic scale)",
             6.3, label="fhier")
    d.p("Figure {F:fhier} places the result in the whole system. The parallel core accepts one sample per cycle, 50 "
        "million samples/s. The on-chip request path, which waits for each result before taking the next "
        "request, needs 1,189 cycles for the 150 samples of the self-test in simulation (7.93 cycles per sample, "
        "6.3 million samples/s; 9.93 cycles and 5.0 million samples/s with the shared core). The 1.5 Mbaud link allows 25,000 samples/s and the board sustains %s. Table "
        "{T:limits} summarizes how much further each quantity can be improved in this setup." % f"{x_opt:,.0f}")
    d.table([
        ["Quantity", "Current limit", "Further improvement"],
        ["Accuracy", "LDA reaches %.1f %% at 16 bits, above every non-linear reference; two samples are not "
         "separable with these features" % (100 * T[LDA]["16"]["mean"]), "only with more features or data"],
        ["Word length", "8 bits is the knee: 7 bits cost %.1f points, 6 bits %.1f points"
         % (100 * (T[LDA]["8"]["mean"] - T[LDA]["7"]["mean"]), 100 * (T[LDA]["8"]["mean"] - T[LDA]["6"]["mean"])),
         "none worth the accuracy loss"],
        ["Area", "%s LEs, %.1f %% of the device; mostly UART, controllers and displays"
         % (fin["le"], 100 * le_opt / 149760), "the shared core (%s LEs) on a smaller device" % fsh["le"]],
        ["Fmax and core latency", "%.0f-%.0f MHz against a 50 MHz clock; 60 ns latency" % (min(fo), max(fo)),
         "not needed: the round trip is about 16,000 times longer than the core latency"],
        ["Round trip", "about 1 ms, the polling interval of a full-speed USB device",
         "a high-speed USB bridge or the on-board PCIe link"],
        ["Throughput", "%s samples/s against a wire limit of 25,000" % f"{x_opt:,.0f}",
         "several samples per frame, a faster adapter, or PCIe; then the request path must issue one sample per "
         "cycle"],
        ["Power", "static power is %.0f %% of the total" % (100 * pw_o["vectorless"]["core_static"] /
                                                           pw_o["vectorless"]["total"]),
         "measurement on the board instead of estimates"],
    ], [1.6, 3.6, 3.0], caption="Remaining limits of the optimized design", font_size=16, label="limits")

    # ============================================================ CONCLUSION
    d.h(1, "CONCLUSION")
    d.p("This work presented a linear classifier for the Iris dataset in Verilog RTL on a Terasic DE2i-150 "
        "board. The trained model is folded into fixed-point coefficients that the hardware evaluates exactly; "
        "coefficients, ROM contents and test vectors are generated by script, and a PC program drives the board "
        "and checks every answer. The standard one-vs-rest SVM was implemented as a parallel core (latency 3, one "
        "sample per cycle) and a shared core with four multipliers (latency 6, one sample every 3 cycles). Every "
        "module was verified with a self-checking testbench against a bit-exact golden model, and all %d "
        "injected bugs were detected. On the board, both standard cores answered all %s requests of the test "
        "sequence exactly as the model, classified %d/30 held-out and %d/150 samples correctly and processed "
        "45,000 frames without error."
        % (n_mut, f"{TL['parallel']['valid']:,}", held["parallel"], first["parallel"]["correct"]))
    d.p("The analysis of the standard design showed that the training method, not the hardware, limited the "
        "accuracy, and that the serial link, not the core, limited the speed. An optimized design with LDA coefficients, an 8-bit "
        "datapath that computes two score differences, a 6-byte frame and a 1.5 Mbaud link raises the mean "
        "held-out accuracy from %.1f %% to %.1f %% (%d/30 and %d/150 on the board), uses %.0f %% fewer logic "
        "elements, raises Fmax by about 60 %%, halves the round trip to %.2f ms and sustains %s samples/s, %.1f "
        "times the standard design, with no error in 45,000 frames. The remaining limits are the four features (two "
        "samples are not separated by any tested model), the 1 ms polling interval of the USB adapter, and power "
        "figures that are tool estimates rather than measurements."
        % (100 * T[BASE]["16"]["mean"], 100 * T[LDA]["8"]["mean"], held["optimized"], first["optimized"]["correct"],
           -pct(le_opt, le_std), rtt["optimized"]["p50"], f"{x_opt:,.0f}", x_opt / x_par))
    d.p("A shared version of the optimized core with four multipliers gives the same answers with %.0f %% fewer logic "
        "elements in the board design, at half the core throughput." % -pct(RB.num(fsh["le"]), le_opt))
    d.p("Future work will focus on the link and the system around the core: packing several samples into one "
        "frame, a faster USB-to-UART adapter, or the PCIe connection between the FPGA and the processor of the "
        "DE2i-150, at which point the on-chip request path should issue one sample per cycle. Power should be "
        "measured on the board rather than estimated, and the mutation check should be extended to the modules "
        "of the optimized design. On the core side, the constant multipliers generated by synthesis could be "
        "replaced with hand-optimized canonical signed digit (CSD) / common subexpression elimination (CSE) "
        "shift-and-add networks, each change evaluated with before/after measurements.")

    # ============================================================ REFERENCES
    d.h(1, "REFERENCES")
    refs = [
        "Terasic, *DE2i-150 FPGA System User Manual*, 21 April 2016.",
        "R. A. Fisher, \"Iris,\" UCI Machine Learning Repository, 1936.",
        "scikit-learn developers, \"sklearn.svm.LinearSVC,\" scikit-learn 1.9.1 documentation, "
        "https://scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVC.html.",
        "L.-I. Mihăilă, C.-G. Barbura, P. Faragó, S. Hintea, B. S. Kirei, and A. Fazakas, \"FPGA-Accelerated ECG "
        "Analysis: Narrative Review of Signal Processing, ML/DL Models, and Design Optimizations,\" *Electronics*, "
        "vol. 15, no. 2, art. 301, 2026.",
        "J. Timmer, A. Elahi, P. Lehninger, and A. Jantsch, \"A Low-Resource Hardware Design for Bearing Fault "
        "Detection Using Support Vector Machines,\" *IEEE Access*, vol. 14, pp. 31316–31326, 2026.",
        "B. B. Shabarinath and M. Pullakandam, \"Embedded Hardware-Efficient FPGA Architecture for SVM Learning and "
        "Inference,\" *IEEE Access*, vol. 13, pp. 68930–68947, 2025.",
        "M. A. Mansoori and M. R. Casu, \"HLS-based dataflow hardware architecture for Support Vector Machine in "
        "FPGA,\" in *Proc. IEEE Int. Symp. Circuits and Systems (ISCAS)*, 2022, pp. 41–45.",
        "T. S. Ahmed, A. F. Mahmoud, M. Elbahnasawy, P. F. Driessen, and A. Youssef, \"Real-Time Radar-Based Hand "
        "Motion Recognition on FPGA Using a Hybrid Deep Learning Model,\" *Sensors*, vol. 26, no. 1, art. 172, 2026.",
        "S. Pavani and P. A. S. Beulet, \"Enhancing crop yield classification with SVM implementation on PYNQ Z2 for "
        "improved execution speed and efficient resource utilization,\" *Scientific Reports*, vol. 16, art. 19889, "
        "2026.",
        "R. U. Khan, A. Chenchaiah, S. R. Ahamed, and M. K. Bhuyan, \"Low-Power FPGA Implementation of Twin Support "
        "Vector Machine-Based Epileptic Seizure Detection Algorithm,\" *IEEE Trans. Very Large Scale Integr. (VLSI) "
        "Syst.*, vol. 34, no. 9, pp. 3001–3014, 2026.",
        "F. Afentaki et al., \"Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal "
        "Wearables,\" in *Proc. IEEE/ACM Int. Symp. Low Power Electronics and Design (ISLPED)*, 2025, "
        "arXiv:2508.19661.",
        "P. Mukherji, S. Rajput, and V. Mudaliar, \"A novel accelerated sparse Support Vector Machine (AS-SVM) "
        "algorithm for binary classification of DNA sequences,\" *Franklin Open*, vol. 13, art. 100427, 2025.",
        "A. El Bouazzaoui, A. Hadjoudja, O. Mouhib, and N. Cherkaoui, \"FPGA-based ML adaptive accelerator: A "
        "partial reconfiguration approach for optimized ML accelerator utilization,\" *Array*, vol. 21, art. "
        "100337, 2024.",
        "Aakash5014, \"svm-accelerator-on-fpga,\" GitHub repository, https://github.com/Aakash5014/svm-accelerator-on-fpga.",
        "GauravSingh789, \"Cascaded-SVM-on-FPGA,\" GitHub repository, https://github.com/GauravSingh789/Cascaded-SVM-on-FPGA.",
        "Ad1thh, \"FPGA-Based Pesticide Detection in Soil Using SVM Classification,\" GitHub repository, "
        "https://github.com/Ad1thh/FPGA-Based-Pesticide-Detection-in-Soil-Using-SVM-Classification-and-Mid-Infrared-Spectroscopy.",
        "floAfentaki, \"EDA-Driven-ML-Circuits-for-Flexible-Electronics,\" GitHub repository, "
        "https://github.com/floAfentaki/EDA-Driven-ML-Circuits-for-Flexible-Electronics.",
        "MohamedhaysamECE, \"SVM-Acceleration-on-ZCU102-FPGA,\" GitHub repository, "
        "https://github.com/MohamedhaysamECE/SVM-Acceleration-on-ZCU102-FPGA.",
        "aarav18, \"svm-fpga-opt,\" GitHub repository, https://github.com/aarav18/svm-fpga-opt.",
        "custom-computing-ic, \"SVM,\" GitHub repository, https://github.com/custom-computing-ic/SVM.",
        "cam-n, \"human-detection-hog-svm,\" GitHub repository, https://github.com/cam-n/human-detection-hog-svm; "
        "V.-C. Nguyen, H.-T.-D. Le, and H.-T. Huynh, arXiv:2205.02689.",
        "scikit-learn, \"scikit-learn\" (version 1.9.1), GitHub repository, https://github.com/scikit-learn/scikit-learn.",
        "C.-C. Chang and C.-J. Lin, \"LIBSVM\" (version 3.37), GitHub repository, https://github.com/cjlin1/libsvm.",
        "AMD, *DPUCZDX8G for Zynq UltraScale+ MPSoCs Product Guide*, PG338 v4.1, 2023.",
        "Microchip, \"VectorBlox Accelerator SDK 3.2,\" https://github.com/Microchip-Vectorblox/VectorBlox-SDK.",
        "Lattice Semiconductor, \"sensAI Solution Stack,\" product web page, "
        "https://www.latticesemi.com/solutions/emergingapplications/sensai.",
        "Efinix, \"TinyML Platform,\" https://github.com/Efinix-Inc/tinyml.",
        "MathWorks, \"ClassificationSVM Predict Block Documentation,\" "
        "https://www.mathworks.com/help/stats/classificationsvmpredict.html.",
        "R. A. Fisher, \"The use of multiple measurements in taxonomic problems,\" *Annals of Eugenics*, vol. 7, "
        "no. 2, pp. 179–188, 1936.",
        "scikit-learn developers, \"sklearn.discriminant_analysis.LinearDiscriminantAnalysis,\" scikit-learn 1.9.1 "
        "documentation.",
    ]
    for i, r in enumerate(refs, 1):
        d.raw('<w:p><w:pPr><w:pStyle w:val="RefItem"/></w:pPr>%s%s</w:p>' % (run("[%d]\t" % i), inline(r)))

    # final section properties: arabic page numbers from 1
    final = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter1"/><w:pgSz w:w="11906" w:h="16838"/>'
             '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" '
             'w:gutter="0"/><w:pgNumType w:fmt="decimal" w:start="1"/><w:cols w:space="720"/></w:sectPr>')
    d.save(cover_xml(), OUT, final, pages=pages)
    return d


SOFFICE = Path("C:/Program Files/LibreOffice/program/soffice.exe")


def compute_pages(d):
    """Lay the document out with LibreOffice and read back on which page every heading and caption lands.
    Page labels are the numbers printed in the footer (roman in the front matter, arabic in the body)."""
    import subprocess
    import tempfile
    import pymupdf
    tmp = Path(tempfile.mkdtemp(prefix="report_layout_"))
    src = tmp / "layout.docx"
    src.write_bytes(OUT.read_bytes())
    subprocess.run([str(SOFFICE), "--headless", "--convert-to", "pdf", "--outdir", str(tmp), str(src)],
                   capture_output=True, timeout=600)
    pdf = pymupdf.open(str(tmp / "layout.pdf"))
    labels, lines = [], []
    for page in pdf:
        h = page.rect.height
        foot = [b[4].strip() for b in page.get_text("blocks") if b[1] > h * 0.9 and b[4].strip()]
        labels.append(foot[-1] if foot else "")
        lines.append([l.strip() for l in page.get_text().splitlines()])
    # the body starts on the first page numbered in arabic; the contents and the lists come before it
    body = next(i for i, lab in enumerate(labels) if lab.isdigit())

    def find(pred, cursor):
        for i in range(cursor, len(lines)):
            if any(pred(l) for l in lines[i]):
                return i
        raise ValueError("not found in the layout")

    out = {"toc": [], "fig": [], "tab": []}
    cur = body
    for _, text in d.toc_entries:
        if text == "ABSTRACT":                      # front matter, before the contents
            out["toc"].append(labels[find(lambda l: l == "ABSTRACT", 0)])
            continue
        cur = find(lambda l, t=text: l == t, cur)
        out["toc"].append(labels[cur])
    tasks_page = find(lambda l: l.startswith("Table 1. "), 0)   # the task table is in the front matter
    for key, entries, word in (("fig", d.fig_entries, "Figure"), ("tab", d.tab_entries, "Table")):
        cur = body
        for n in range(1, len(entries) + 1):
            if key == "tab" and n == 1:
                out[key].append(labels[tasks_page])
                continue
            cur = find(lambda l, p="%s %d. " % (word, n): l.startswith(p), cur)
            out[key].append(labels[cur])
    out["n_pages"] = len(lines)
    return out


def write_gaps():
    text = """# Báo cáo: những thiếu sót còn lại

Báo cáo `report/project_report/iris_svm_fpga_report.docx` được viết lại ngày 2026-12-21. Trình tự phần theo bản mẫu
`reference/report/Full/Report_Final.tex` (TASK ASSIGNMENT, PREFACE, ABSTRACT, CONTENTS, I-VI, CONCLUSION, REFERENCES),
thêm chương VII. DESIGN OPTIMIZATION: phân tích điểm nghẽn của bản chuẩn, các phương án đã cân nhắc, mô hình, số học
8 bit, datapath dạng hiệu, đường truyền, kiểm chứng, kết quả, so sánh và giới hạn còn lại. Chương IV-VI chỉ còn bản chuẩn. Số liệu board là lần đo ngày 19/12/2026 (bản chuẩn và bản tối ưu). Báo cáo không nhắc lần đo cũ, không
nhắc việc chỉnh board trước khi đo, không dùng nhãn nội bộ, không trỏ tới file hay thành phần chỉ có ở máy local.

## 1. Những gì đã bỏ khỏi báo cáo (cố ý)
1. So sánh với gói code tham khảo ("initial version"): bảng so sánh tài nguyên, mô phỏng lockstep, lịch sử phiên bản.
   Lý do: gói đó không công khai. Kết quả lockstep vẫn ở `results/verification/results.txt`.
2. Mạch chẩn đoán board (board_io_test, gpio_scan, pin_finder), kiểm tra dây, GND, echo, việc tìm chân SW3.
3. Hai ảnh build dùng cổng DB9 (không đo trên board).
4. Checksum file nạp, JTAG ID; ghi chú về cách đọc cổng COM ảnh hưởng RTT.
5. Lỗi cố ý của các testbench không báo cáo (lockstep, io_test): bảng mutation còn 43/43.
6. Phụ lục hướng dẫn đặt switch, nối dây (Appendix A cũ).

## 2. Điểm cần nhóm xác nhận
1. PREFACE dùng nguyên văn FOREWORD nhóm đã viết trong bản online (5 đoạn, có cảm ơn SigM Lab cho mượn board).
   Các chỉnh sửa khác của bản online cũng đã đưa vào: tên khoa, tài liệu tham khảo đầy đủ, chính tả Mỹ,
   ô trống trong bảng, ghi chú core-only, CSD/CSE trong hướng phát triển. Phần chỉ liên quan đến bản cũ
   (lockstep, bitstream 25.1std ban đầu, so sánh initial/final, Appendix A) không đưa vào.
2. Bảng Task assignment chia theo phân công ban đầu (Vũ: mô hình, PC; Phong: RTL; Khang: kiểm thử, board).
   Tuần 8 (tối ưu) chia theo cùng nguyên tắc. Nhóm kiểm tra lại có đúng với thực tế không.
3. Bản tối ưu đổi mô hình (LDA) và khung UART: báo cáo trình bày như một thiết kế đã đánh giá, không nói nhóm đã
   chọn nó làm bản chính.
4. Cấu hình huấn luyện (bảng Training configuration) tìm lại bằng cách huấn luyện lại, tái tạo đúng 45/45 hệ số;
   Vũ nên xác nhận.

## 3. Số liệu và cách diễn giải
1. 142/150 và 147/150 gồm cả mẫu huấn luyện; số độc lập là tập held-out và trung bình 200 lần chia.
2. Công suất là ước lượng vectorless của Power Analyzer, không phải đo.
3. Q4.4/Q4.8 giữ đủ nhãn trên 150 mẫu nhưng không có bảo đảm; chỉ Q4.12 có bảo đảm.
4. Trung bình 200 lần chia có thiên lệch nhẹ do chọn mô hình trên cùng các lần chia.
5. 7,93 chu kỳ/mẫu của đường yêu cầu on-chip là kết quả mô phỏng (tb_bist_cycles), không đo trên board.
6. Chế độ độc lập và self-test của ảnh shared không được thao tác tay trên board (chỉ parallel và optimized).
9. Bản optimized shared (iris_svm_diff_shared) CHƯA ĐO TRÊN BOARD (CHỜ BOARD). Số liệu của nó là mô phỏng toàn thiết kế
   board (tb_opt_sequence, đúng chuỗi yêu cầu, 1,5 Mbaud) và Quartus; báo cáo nêu cách đánh giá từng bản một lần ở VII.7,
   các ô phụ thuộc PC/USB để "—".
   Khi có board, từ thư mục gốc:
     sh board/board_run_opt.sh opt_shared_b1500000 opt opt_shared 1500000
     python board/board_stress.py --port COM8 --proto opt --baud 1500000 --lat 5 --bursts 300 --out board_test/optimized/measurements/opt_shared_b1500000/stress.json
     python analysis/opt_compare.py ; python report/project_report/build_report.py
   Có đủ results/link/stress.json thì các bảng tự chuyển sang số đo thật và câu ở VII.7 tự bỏ.
7. Mutation check chỉ chạy trên module của bản chuẩn; diff_score, decide3, frame_parser8, iris_svm_diff_shared chưa được mutation
   (báo cáo ghi rõ ở VII.7 và đưa vào hướng phát triển).
8. Giải thích vì sao LDA hơn OvR SVM (VII.3) là lập luận định tính, không có thí nghiệm riêng chứng minh.

## 4. Khảo sát
1. Bảng bài báo và repo lấy từ báo cáo nhóm; tài liệu tham khảo [1]-[28] theo bản online nhóm đã sửa.

## 5. Hình thức
1. Mục lục, danh mục hình và bảng có số trang theo bản dàn trang LibreOffice. Nếu Word dàn trang khác, chuột phải
   vào mục lục, chọn Update Field, rồi Update page numbers only (làm tương tự cho hai danh mục).
"""
    (ROOT / "report" / "project_report" / "known_gaps.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    if "--out" in sys.argv:                     # e.g. when the report is open in Word
        OUT = Path(sys.argv[sys.argv.index("--out") + 1])
    doc = build()
    pages = compute_pages(doc)
    for _ in range(3):
        doc = build(pages)
        again = compute_pages(doc)
        if again == pages:
            break
        pages = again
    write_gaps()
    print("wrote", OUT, "pages:", pages["n_pages"], "figures:", doc.n_fig, "tables:", doc.n_tab,
          "highlighted placeholders:", len(doc.todo))
