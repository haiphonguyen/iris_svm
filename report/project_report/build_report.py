"""Build the project report: report/project_report/iris_svm_fpga_report.docx

Frame: reference/report/Template.docx (cover page, styles, page size are kept).
Structure follows the sample report in reference/report/Full (Report_Final.tex):
front matter, introduction, background, specification, design, verification, results,
conclusion, references. Numbers come from report_data.py (files written by real runs).
Known gaps of the report are listed in report/project_report/known_gaps.md (written by this script).
Page numbers of the TOC and of the lists of figures/tables come from a LibreOffice layout pass.

Usage:  python report/project_report/make_report_figures.py   (once, or after new results)
        python report/project_report/build_report.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_data as D
from docx_writer import Doc, run, escape

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in report/project_report/)
TEMPLATE = ROOT / "reference" / "report" / "Template.docx"
FIG = ROOT / "report" / "project_report" / "figures"
NFIG = ROOT / "notes" / "figures"
OUT = ROOT / "report" / "project_report" / "iris_svm_fpga_report.docx"

TITLE = "IRIS FLOWER CLASSIFIER USING A LINEAR SUPPORT VECTOR MACHINE (SVM) ON FPGA"
MEMBERS = [("Phan Trường Khang", "20233912"), ("Đào Nguyên Minh Vũ", "20233948"), ("Nguyễn Hải Phong", "20233928")]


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
            # keep the paragraph layout, replace the two placeholders
            q = p.replace("[Full Name]", name, 1).replace("[Student ID]", sid, 1)
            out.append(q)
            if not members:
                out.append(retext(p, "Class ID: 175826"))
        elif "[MM/YYYY]" in text:
            out.append(p.replace("[MM/YYYY]", "12/2026"))
        else:
            out.append(p)
    return "".join(out)


def build(pages=None):
    d = Doc(TEMPLATE)
    q = D.quartus_rows()
    sim_rows, sim_summary = D.sim_results()
    mut_rows, mut_summary = D.mutation_results()
    runs = D.board_runs()
    par, sh = runs["parallel"], runs["shared4"]
    raw_p, raw_s = D.raw_uart("parallel"), D.raw_uart("shared4")
    rob_p, rob_s = D.robustness("parallel"), D.robustness("shared4")
    prog_p, prog_s = D.programmer_log("parallel"), D.programmer_log("shared4")
    pkg = D.board_package_metrics()
    pkg_p = pkg["board_de2i_150_gpio_uart_parallel_q4_12"]
    pkg_s = pkg["board_de2i_150_gpio_uart_shared4_q4_12"]
    hp, hs = D.hierarchy("iris_parallel"), D.hierarchy("iris_shared")
    hrp, hrs = D.hierarchy("ref_parallel"), D.hierarchy("ref_shared4")
    cp_p, cp_s = D.critical_path("iris_parallel"), D.critical_path("iris_shared")
    total_checks = sum(r["checks"] for r in sim_rows)
    lock = D.lockstep_info()

    def child(h, name):
        for c in h["__children__"]:
            if c["name"] == name:
                return c
        raise KeyError(name)

    # ============================================================ front matter
    d.section_break(fmt=None, footer=False)            # ends the cover section
    d.front_heading("TABLE OF CONTENTS")
    d.toc_placeholder("TOC")
    d.front_heading("LIST OF TABLES")
    d.toc_placeholder("LOT")
    d.front_heading("LIST OF FIGURES")
    d.toc_placeholder("LOF")

    d.front_heading("FOREWORD")
    d.p("This report is submitted as the project of the course *Digital System Design with Verilog HDL* at the "
        "School of Electronic and Electrical Engineering, Hanoi University of Science and Technology. It describes "
        "a linear Support Vector Machine (SVM) classifier for the Iris data set, implemented in Verilog-2001 on a "
        "Terasic DE2i-150 FPGA board, from the trained model to the measured results on the board.")
    d.p("We would like to thank Dr. Võ Lê Cường for his guidance and his comments throughout the project.")

    d.front_heading("ABSTRACT")
    d.p("We implement a three-class linear SVM (one-vs-rest, four features) for the Iris flower data set on the "
        "Cyclone IV GX FPGA of a Terasic DE2i-150 board. The model is trained with scikit-learn on a stratified "
        "split of 120 training and 30 test samples and classifies 27 of the 30 held-out samples correctly; the "
        "8-, 12- and 16-bit fixed-point versions keep every floating-point label. Feature standardization is folded into the weights, so the "
        "hardware computes three dot products with bias and an argmax in exact signed Q4.12 fixed-point arithmetic "
        "with no rounding inside the datapath. Two cores share one valid/ready interface: a parallel core with "
        "latency 3 cycles and one sample per cycle, and a shared core that reuses four multipliers over the three "
        "classes with latency 6 cycles and an initiation interval of 3 cycles. The board design adds a UART link "
        "to a PC program, a stand-alone ROM demonstration and an on-chip self-test over all 150 samples.")
    d.p("Every module has a self-checking testbench (%s, %s checks), 46 of 46 deliberately injected one-line RTL "
        "bugs are detected, and both cores match an integer reference model bit for bit on 250 vectors in three word "
        "lengths. On the board, both cores classified the 150 Iris samples with 142 correct answers (94.67 %%) and "
        "no answer different from the fixed-point model, over %d UART transactions per core. The core computes a "
        "result in 60 ns (parallel) or 120 ns (shared) at 50 MHz, while the measured PC round trip has a median of "
        "%.2f ms, dominated by the 115200-baud link. Quartus reports %s logic elements for the parallel board "
        "image and %s logic elements with 8 embedded 9-bit multipliers for the shared one, both meeting 50 MHz."
        % (sim_summary.replace(" tests, ", " test configurations, ").split(",")[0], f"{total_checks:,}",
           raw_p["n"], raw_p["rtt_med"], q["iris_parallel"]["le"], q["iris_shared"]["le"]))

    d.front_heading("PROJECT SCHEDULE")
    d.p("Table {T:resp} lists the responsibilities agreed at the start of the project, and Table {T:plan} the eight-week plan "
        "with the status at the time of writing.")
    d.table([
        ["Member", "Main responsibilities", "Deliverables and collaboration"],
        ["Đào Nguyên Minh Vũ", "Review Papers 1-4, Repositories 1-3 and Platforms 1-3; coordinate objectives and "
         "progress. Lead data preparation, OvR training, quantization, standardization folding, coefficient export "
         "and the PC program.", "Python model, fixed-point reference, coefficients, test vectors and ML results. "
         "Agree on arithmetic with the RTL side; compare labels and prepare the report."],
        ["Nguyễn Hải Phong", "Review Papers 5-7, Repositories 4-7 and Platforms 4-6. Lead MACs, accumulators, "
         "decision logic, the controller, both Verilog architectures and datapath optimization.",
         "RTL, numerical/interface specifications and architecture descriptions. Align coefficients with the "
         "model side; resolve simulation, timing and board-integration issues."],
        ["Phan Trường Khang", "Review Papers 8-10, Repositories 8-10 and Platforms 7-10. Lead the testbench, "
         "scoreboard, regression, constraints, implementation, board deployment and performance measurements.",
         "Verification logs, waveforms, resource/timing reports, latency, initiation interval, throughput and the "
         "demonstration; reproducibility and instructions."],
    ], [1.3, 3.2, 3.2], caption="Responsibilities across the project", label="resp")
    d.table([
        ["Week", "Work packages", "Deliverables and status"],
        ["1-2", "Survey papers, repositories and FPGA platforms; define the three-class Iris scope; select references, "
         "Python dependencies and the board.", "Completed: survey; platform decision (later changed from DE2-115 "
         "to DE2i-150)."],
        ["3", "Reproducible Iris split; LinearSVC (OvR) training; fixed-point reference; coefficients and vectors; "
         "Quartus project for the device.", "Completed: split, coefficients and vectors for Q4.4, Q4.8, Q4.12."],
        ["4", "MAC, score accumulation, label decision; parallel core with handshake.", "Completed: parallel core "
         "verified against the integer model."],
        ["5", "Four-multiplier shared core; regression of both cores; 8/12/16-bit comparison; first synthesis.",
         "Completed: both cores verified in three word lengths; Q4.12 selected for the board."],
        ["6", "PC communication path; fit, timing and programming of the board.", "Completed: board images meet "
         "timing at 50 MHz; both architectures run on the board."],
        ["7", "Measure latency, II, throughput and communication overhead on both cores.", "Completed on the board "
         "(Chapter 7): 150-sample runs and robustness runs for both cores."],
        ["8", "Freeze code and coefficients, repeat the workflow, final report, slides, rehearsal.",
         "Completed: final design revision, regression and this report."],
    ], [0.6, 3.6, 3.3], caption="Eight-week work plan and status", label="plan")
    d.section_break(fmt="lowerRoman", start=1)         # ends the front-matter section

    # ============================================================ chapter 1
    d.h(1, "Chapter 1: Introduction")
    d.h(2, "1.1. Recognition in embedded systems")
    d.p("An industrial monitor can use vibration measurements to flag a bearing fault, and a radar interface can "
        "recognize a hand gesture from reflected signals. Both must turn sensor readings into a decision within a "
        "limited time and with limited hardware. When such a system makes a mistake, the cause may lie in the "
        "sensor, the extracted features or the classifier. We start with a smaller task that lets us examine the "
        "classifier in isolation.")
    d.p("The Iris data set gives four measurements in centimetres for each flower: the length and width of its "
        "sepals and petals [2]. From these values the FPGA must identify the flower as *setosa*, *versicolor* or "
        "*virginica*. The 150 labelled samples fit in a single simulation run, so an incorrect decision can be "
        "traced from the output label back to the three class scores and the individual products. This makes Iris "
        "a practical test case for studying how number formats and hardware architecture affect a classifier.")
    d.h(2, "1.2. Why a linear SVM")
    d.p("A linear SVM learns a separating hyperplane that balances a wide margin against training errors. We train "
        "one classifier per species against the other two (one-vs-rest, OvR) [3]. Each classifier multiplies four "
        "measurements by four weights and adds a bias; the largest of the three scores gives the species. A "
        "k-nearest-neighbour classifier would have to store training samples and search them at run time, and a "
        "kernel SVM would need kernel evaluations against support vectors. The linear model stores only 12 weights "
        "and 3 biases, and its cost per prediction is fixed: 12 multiplications, 12 additions and two comparisons. "
        "Its limitation is a linear boundary, which shows up in the results: all errors are between versicolor and "
        "virginica, whose measurements overlap.")
    d.p("The fixed computation also allows a clean hardware comparison: twelve multipliers can evaluate all three "
        "classes at once, or four multipliers can process one class per clock cycle. Both designs are compared "
        "with the same inputs, coefficients, device, tool and clock constraint.")
    d.h(2, "1.3. Objectives and scope")
    d.bullets([
        "Train a one-vs-rest linear SVM on a reproducible split of the Iris data set, fold the standardization into "
        "the coefficients, choose a fixed-point format that keeps every floating-point label, and export "
        "coefficients and test vectors for the hardware automatically.",
        "Provide a PC program that sends samples to the board, checks every answer against a bit-exact model and "
        "reports accuracy, latency and round-trip time.",
        "Implement the OvR linear SVM inference in synthesizable Verilog-2001, split into small modules that each "
        "have their own self-checking testbench.",
        "Build two architectures with one interface: a parallel core (one sample per cycle) and a resource-shared "
        "core (four multipliers), and compare latency, initiation interval, logic, multipliers and Fmax.",
        "Reproduce every score and label of an integer reference model exactly, in three word lengths "
        "(Q4.4, Q4.8, Q4.12), and keep the floating-point accuracy of 142/150.",
        "Run the classifier on the Terasic DE2i-150 board at 50 MHz: from a PC over a UART link, stand-alone from "
        "switches and keys, and as an on-chip self-test.",
        "Report latency, throughput, resources, timing and estimated power with the tool, device and conditions "
        "under which they were obtained.",
    ])
    d.p("Training and coefficient export are done on the PC. The FPGA performs inference only. Communication time "
        "and core computation time are reported separately.")
    d.h(2, "1.4. Organization of the report")
    d.p("Chapter 2 surveys related papers, code repositories, FPGA platforms and commercial inference products. "
        "Chapter 3 gives the background: the classifier, fixed-point arithmetic and the hardware concepts used. "
        "Chapter 4 lists the numbered requirements. Chapter 5 covers the model and the PC software: data, training, "
        "quantization, coefficient export, test vectors and the PC program. Chapter 6 describes the hardware "
        "architecture and the RTL modules. Chapter 7 presents the verification, and Chapter 8 the implementation "
        "and on-board results. The conclusion summarizes the work.")

    # ============================================================ chapter 2
    d.h(1, "Chapter 2: Survey of Related Work and Platforms")
    d.h(2, "2.1. Scientific papers")
    d.p("Table {T:papers} summarizes ten SVM hardware studies. For papers 9 and 10 only the abstracts were "
        "accessible, so their figures are quoted from the abstracts.")
    d.table([
        ["No.", "Paper", "Main features and strengths", "Reported results", "Gap for this project"],
        ["1", "FPGA-Accelerated ECG Analysis: Narrative Review of Signal Processing, ML/DL Models, and Design "
         "Optimizations [4]", "Review of FPGA ECG pipelines including SVM and neural classifiers; relates "
         "preprocessing, arithmetic and hardware organization.", "A review: no single accuracy or accelerator "
         "result; tables summarize separate studies.", "Controlled evaluation of precision and multiplier sharing "
         "for a small three-class linear SVM."],
        ["2", "A Low-Resource Hardware Design for Bearing Fault Detection Using SVMs [5]", "Compact feature "
         "extraction and OvO SVM; quantization and normalization for bearing diagnostics.", "CWRU accuracy 96.93 % "
         "(single-variate), 98.42 % (multi-variate); FPGA design 409 LUTs, 299 FFs, 1 DSP, 2 BRAMs.",
         "Resource-accuracy trade-off when the design is adapted to four-feature, three-class OvR inference."],
        ["3", "Embedded Hardware-Efficient FPGA Architecture for SVM Learning and Inference [6]", "Parallel SMO with "
         "adaptive kernel datapath, error updates and clock gating for learning and inference.", "Maxima across "
         "benchmarks: 98 % accuracy; 2,427 training iterations/s; training power 47 mW; up to 51,640 "
         "iterations/J.", "Inference latency and resources of a linear OvR datapath without on-chip training."],
        ["4", "HLS-based dataflow hardware architecture for SVM in FPGA [7]", "Scalable dataflow with adjustable "
         "parallelism; fixed- and floating-point SVM on ZedBoard.", "MNIST, 784 features, 16,036 support vectors: "
         "98.56 % float vs 98.55 % fixed point; fixed-point latency 15.72 ms.", "Effect of word length and "
         "multiplier sharing on a small linear OvR core on Cyclone IV."],
        ["5", "Real-Time Radar-Based Hand Motion Recognition on FPGA Using a Hybrid Deep Learning Model [8]",
         "CNN feature extraction followed by a multiclass SVM; ZCU102 and KR260.", "Peak algorithm accuracy "
         "98.91 %; CNN+SVM 96.13 % (ZCU102) and 95.42 % (KR260), evaluated offline on board-extracted features.",
         "An RTL SVM decision stage verified against integer reference scores."],
        ["6", "Enhancing crop yield classification with SVM implementation on PYNQ-Z2 [9]", "HLS SVM on PYNQ-Z2; "
         "compares memory organization and parallel execution.", "Parallel BRAM configuration: execution time "
         "-96.43 % vs software; on-chip power 1.657 W; 28.47 % slices.", "Controlled comparison of parallel and "
         "shared-multiplier Verilog cores under identical data, precision and clock."],
        ["7", "Low-Power FPGA Implementation of Twin SVM-Based Epileptic Seizure Detection [10]", "Virtex-7 "
         "TSVM/SMO hardware; MATLAB EEG preprocessing and feature selection.", "CHB-MIT EEG; the abstract reports "
         "1.6-fold lower power than the cited SVM implementation.", "Resource and latency trade-offs of "
         "inference-only linear SVM on a teaching FPGA."],
        ["8", "Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal Wearables [11]",
         "Design-space exploration of over 1,200 bespoke classifiers (SVM, MLP, DT) with 4-10-bit quantization; "
         "fully parallel circuits with hard-wired coefficients, Verilog generated for a flexible IGZO cell library "
         "at 2 kHz.", "WESAD linear SVM: 85 % accuracy, 25 features, 10-bit precision, 0.12 mW, 0.021 cm², 0.7 ms "
         "latency (Table II). The 94 % results belong to MLP/DT.", "Word-length vs accuracy when the classifier "
         "is mapped to FPGA logic and embedded multipliers instead of flexible standard cells."],
        ["9", "A novel accelerated sparse SVM (AS-SVM) algorithm for binary classification of DNA sequences [12]",
         "Exploits model sparsity to cut memory and arithmetic; FPGA accelerates inference; ZCU102.",
         "From the abstract: 132.33 MHz; 0.86 % LUT, 0 % BRAM, 3.3 % DSP; 0.678 W.", "Three-class, dense "
         "four-feature model; resources in absolute counts rather than percentages of a large device."],
        ["10", "FPGA-based ML adaptive accelerator: a partial reconfiguration approach [13]", "SVM, KNN and DNN "
         "accelerators share reconfigurable area; a K-nearest-centroid selector picks the classifier per input.",
         "From the abstract: up to 45 % lower resource use than a static design; up to 8 % higher accuracy than "
         "software; four data sets.", "Resource sharing inside one fixed SVM at the multiplier level, without "
         "reconfiguration overhead."],
    ], [0.35, 1.9, 2.0, 2.0, 1.75], caption="Recent SVM hardware studies and reported results", font_size=17, label="papers")
    d.h(3, "Trends and the gap addressed")
    d.p("The studies tailor arithmetic and feature processing to the trained model: paper 4 keeps the MNIST "
        "accuracy within 0.01 % when moving to fixed point, and paper 8 explores 4-10-bit coefficients. Their speed "
        "and power figures describe different units of work (training, whole pipelines, single inferences) on "
        "different devices, so they cannot be compared directly with each other or with this project. We therefore "
        "keep one model from training to RTL and compare the two architectures and three word lengths on one "
        "device, with identical coefficients, vectors, tool version and clock constraint, changing one factor at a "
        "time. Inference latency, initiation interval and PC round-trip time are reported separately.")

    d.h(2, "2.2. Source-code repositories")
    d.table([
        ["No.", "Repository", "Main features and strengths", "Limitations and use in this project"],
        ["1", "Aakash5014 / svm-accelerator-on-fpga [14]", "Iris, Python, Verilog, Q8.8 arithmetic and "
         "coefficient-file export: closest to the topic.", "Workflow reference only: replace the SVC/OvO path with "
         "LinearSVC/OvR and regenerate coefficients and tests."],
        ["2", "GauravSingh789 / Cascaded-SVM-on-FPGA [15]", "Verilog cascade SVM with separate ML, RTL, testbench "
         "and synthesis-report parts.", "RTL/testbench organization reference; the cascade digit classifier is not "
         "the Iris core."],
        ["3", "Ad1thh / Pesticide Detection using SVM [16]", "Verilog and MATLAB, three-stage pipeline, Q16.16 "
         "arithmetic for spectral data.", "Different data; README claims need reproduction. Useful for number "
         "representation and pipeline partitioning."],
        ["4", "floAfentaki / EDA-Driven-ML-Circuits-for-Flexible-Electronics [17]", "Code of paper 8: Verilog SVM, "
         "MLP and decision trees, quantization and pruning.", "Quantization method only; no testbench or vectors "
         "for the SVM designs."],
        ["5", "MohamedhaysamECE / SVM-Acceleration-on-ZCU102-FPGA [18]", "ZCU102 SVM acceleration, "
         "hardware/software partitioning, execution-time analysis.", "Different board and flow; benchmarking "
         "reference only."],
        ["6", "aarav18 / svm-fpga-opt [19]", "HLS, pipelining, parallelism and parameter exploration on ZedBoard.",
         "Different tool chain; claims not verified; not used as a baseline."],
        ["7", "custom-computing-ic / SVM [20]", "Incremental/decremental SVM with configurable parallelism.",
         "Epsilon-SVR example on MaxJ/Maxeler; architectural reference only."],
        ["8", "cam-n / human-detection-hog-svm [21] (substitute; the originally listed repository returns HTTP 404)",
         "Verilog HOG features and a linear SVM using one floating-point multiplier and adder in sequence; DE2-115 "
         "flow with Quartus and ModelSim.", "Compiles in ModelSim with 0 errors; its system testbench is not "
         "self-checking. Used only as an example of a serial single-MAC SVM datapath."],
        ["9", "scikit-learn / scikit-learn [22]", "Selected dependency: LinearSVC (one-vs-rest by default), "
         "StandardScaler, model selection and metrics.", "Pinned to 1.9.1. Floating point only; quantization is "
         "done by the project scripts."],
        ["10", "cjlin1 / libsvm [23]", "C/C++ SVM library with several SVM types and kernels.", "Multiclass is "
         "one-against-one voting, unlike the project's OvR argmax; algorithm comparison only."],
    ], [0.35, 2.1, 2.6, 2.6], caption="Survey of source-code repositories", font_size=17)

    d.h(2, "2.3. FPGA platforms")
    d.table([
        ["No.", "Platform", "Project-relevant features", "Suitability"],
        ["1", "Digilent Basys 3", "Artix-7; USB-UART, switches, LEDs, seven-segment display.", "Convenient for RTL "
         "tests and label display; needs a protocol for four features."],
        ["2", "Digilent Arty A7-100T", "Artix-7 100T; Pmod connectors and expansion pins.", "Much of the device is "
         "unused for Iris; the demonstration needs a PC or extra peripherals."],
        ["3", "Digilent Nexys A7-100T", "Artix-7; USB-UART, switches, LEDs, seven-segment display.", "Convenient "
         "for display and debugging; a practical alternative if available."],
        ["4", "Digilent Arty S7", "Spartan-7; USB-UART, Pmod and expansion pins.", "Suitable for a small design "
         "and PC link; no seven-segment display."],
        ["5", "Digilent Cmod A7-35T", "Compact Artix-7 module; USB-JTAG and USB-UART.", "Needs extra peripherals "
         "for a stand-alone demonstration."],
        ["6", "Digilent Zybo Z7", "Zynq-7000 (ARM + FPGA).", "Software-hardware partitioning possible, but the PS-PL "
         "interface adds integration effort."],
        ["7", "Digilent Cora Z7-07S", "XC7Z007S, one Cortex-A9; 14,400 LUTs, 66 DSP slices, 1.8 Mb BRAM; USB-UART "
         "wired to the processor; 2 buttons, 2 RGB LEDs.", "No switches or seven-segment display; a PL-only Verilog "
         "UART cannot use the USB-UART without the processor."],
        ["8", "Digilent Arty Z7-20", "XC7Z020, two Cortex-A9; 53,200 LUTs, 220 DSP slices, 4.9 Mb BRAM; USB-UART "
         "wired to the processor; HDMI, Ethernet.", "ARM vs FPGA comparison possible, but needs PS-PL (AXI) "
         "integration; no seven-segment display."],
        ["9", "PYNQ-Z2 (TUL)", "XC7Z020; Python/Jupyter overlays; HDMI, audio, Ethernet; Arduino, Raspberry Pi and "
         "Pmod headers.", "Convenient Python control, but needs an OS image, overlay and block design."],
        ["10", "**Terasic DE2i-150 (selected)**", "Cyclone IV GX EP4CGX150DF31: 149,760 LEs, 6,480 Kbit memory "
         "(720 M9K), 360 18x18 multipliers; on-board USB-Blaster; RS-232 (ZT3232, DB9); 40-pin GPIO header; 18 "
         "switches, 4 debounced keys, 27 LEDs, 8 seven-segment digits; 50 MHz clock.", "Selected: a pure-Verilog "
         "UART reaches the PC through the GPIO header or the RS-232 port, and the switches, keys, LEDs and digits "
         "support a stand-alone demonstration."],
    ], [0.35, 1.6, 3.4, 2.9], caption="Comparison of FPGA platforms", font_size=17)
    d.p("The earlier version of this survey selected the Terasic DE2-115 (Cyclone IV E EP4CE115). The board "
        "available to the team is the DE2i-150, so the project targets the Cyclone IV GX EP4CGX150DF31C7 [1]; "
        "Table {T:board} gives the figures used in this report.")
    d.table([
        ["Item", "Terasic DE2i-150 (used)", "Source"],
        ["FPGA", "Cyclone IV GX EP4CGX150DF31C7", "Quartus device; programmer log: JTAG ID %s" % prog_p["jtag"]],
        ["Logic elements / memory / multipliers", "149,760 LEs / 6,635,520 bits (720 M9K) / 720 9-bit elements "
         "(360 18x18)", "Quartus Fitter device summary"],
        ["Clock", "50 MHz oscillator, PIN_AJ16", "Manual p.36"],
        ["UART link", "GPIO[0] PIN_G16 (RX), GPIO[1] PIN_F17 (TX) on header JP3, USB-to-UART "
         "TTL 3.3 V adapter", "Manual p.41 Fig. 3-15, p.42 Table 3-11"],
        ["Alternative UART", "RS-232 UART_RXD PIN_B27, UART_TXD PIN_H24 (ZT3232, DB9)", "Manual p.46"],
        ["User I/O used", "KEY[1:0], SW[5:0], LEDG[7:0], LEDR[7:0], HEX3..HEX0", "Manual pp.32-35"],
        ["Programming", "On-board USB-Blaster, JTAG (volatile configuration; flash not written)", "Manual p.28"],
    ], [2.0, 3.6, 2.4], caption="Board used in this project", label="board")

    d.h(2, "2.4. Commercial inference products")
    d.p("Besides boards, we looked for commercial IP cores and inference accelerators. No licensable SVM IP core "
        "with a public datasheet was found; the products in Table {T:commercial} target neural networks on other FPGA families, "
        "and the one commercial SVM block found is a Simulink block without HDL generation. Their value for this "
        "project lies in the engineering practice they document.")
    d.table([
        ["No.", "Product (vendor)", "Architecture and targets", "Vendor-stated figures", "Fit and lesson"],
        ["1", "DPUCZDX8G with Vitis AI (AMD) [24]", "Micro-coded, deeply pipelined CNN processor; INT8 "
         "post-training quantization; Zynq UltraScale+.", "8 configurations, 512 to 4,096 peak operations per "
         "clock (PG338).", "Oversized and not for Cyclone IV. Lesson: state throughput as parallel MACs per "
         "cycle, re-check accuracy after quantization."],
        ["2", "VectorBlox SDK and CoreVectorBlox IP (Microchip) [25]", "Software-configured overlay; INT8 TFLite "
         "models; bit-accurate simulator; PolarFire.", "MobileNet-v1: 11.814 ms, Top-1 70.1 % (TFLite) vs 70.1 % "
         "(hardware).", "Oversized. Lesson: report software and bit-accurate hardware accuracy side by side."],
        ["3", "sensAI (Lattice) [26]", "Low-power near-sensor AI stack with CNN accelerator IP.", "No power or "
         "accuracy figures on the product page; one demo at 40 FPS.", "Oversized. Lesson: always state the "
         "measurement conditions."],
        ["4", "TinyML Platform (Efinix) [27]", "RISC-V SoC with a configurable TinyML accelerator; Titanium "
         "FPGAs.", "Accelerator alone: 26,005 LUTs, 20,071 FFs, 87 M10K, 46 DSP (Ti60F225).", "Oversized. Lesson: "
         "report resources per module; check outputs against a golden model."],
        ["5", "ClassificationSVM Predict block (MathWorks) [28]", "Simulink block for one-class and binary SVM; "
         "C/C++ code generation and fixed-point conversion; no HDL generation listed.", "No performance figures; "
         "fixed-point defaults: floor rounding, no saturation.", "Not an HDL core. Lesson: choose and document "
         "rounding and overflow modes explicitly."],
    ], [0.35, 1.6, 2.1, 1.9, 2.1], caption="Commercial machine-learning inference products", font_size=17, label="commercial")

    # ============================================================ chapter 3
    d.h(1, "Chapter 3: Theoretical Background")
    d.h(2, "3.1. Linear SVM with one-vs-rest decision")
    d.p("For a feature vector **x** = (x0, x1, x2, x3), the OvR linear SVM computes one score per class k:")
    d.equation("s_{k} = w_{k,0}·x_{0} + w_{k,1}·x_{1} + w_{k,2}·x_{2} + w_{k,3}·x_{3} + b_{k} ,     k = 0, 1, 2")
    d.p("and predicts the class with the largest score. When two scores are equal the hardware returns the lowest "
        "class index, a rule fixed in the specification and tested explicitly. Class indices are 0 = setosa, "
        "1 = versicolor, 2 = virginica. Each binary classifier k is trained to separate class k from the other two "
        "by minimizing a regularized hinge-type loss; the training itself is described in Chapter 5.")
    d.h(2, "3.2. Folding the standardization into the coefficients")
    d.p("The model is trained on standardized features z = (x − μ)/σ, computed per feature, where μ and σ are the mean and "
        "standard deviation over the training set. Substituting z into the score gives an equivalent model on the "
        "raw measurements:")
    d.equation("w'_{k,i} = w_{k,i} / σ_{i} ,          b'_{k} = b_{k} − Σ_{i} w_{k,i}·μ_{i} / σ_{i}")
    d.p("The FPGA therefore receives the measurements in centimetres and needs no subtraction or division. In the "
        "earlier project report this removed one pipeline stage (latency 5 to 3 cycles in the parallel core).")
    d.h(2, "3.3. Fixed-point arithmetic")
    d.p("A signed Qm.n number has m integer bits (including the sign) and n fractional bits, so a stored integer q "
        "represents q·2^{−n}. The board uses Q4.12 (16 bits, range −8 to +7.99976, step 2^{−12}). The largest feature "
        "is 7.9 cm and the largest folded weight 2.0954, both inside the range. Q4.8 (12 bits) and Q4.4 (8 bits) "
        "are evaluated at core level.")
    d.table([
        ["Quantity", "Q4.12 (board)", "Q4.8", "Q4.4"],
        ["Feature x, weight w", "signed 16 bit, 12 fractional", "12 bit, 8 fractional", "8 bit, 4 fractional"],
        ["Product x·w (exact)", "signed 32 bit, 24 fractional", "24 bit, 16 fractional", "16 bit, 8 fractional"],
        ["Bias, score (ACC_W = 2·DATA_W + 4)", "signed 36 bit, 24 fractional", "28 bit, 16 fractional",
         "20 bit, 8 fractional"],
        ["Rounding / saturation inside the FPGA", "none: every operation is exact", "none", "none"],
        ["Quantization of the features", "on the PC: round half up, then saturate", "same", "same"],
    ], [2.4, 2.3, 1.7, 1.7], caption="Number formats")
    d.p("The product of two N-bit numbers needs 2N bits. The sum of four products needs two more bits, and adding "
        "the bias one more, so 2N + 3 bits suffice; the design uses 2N + 4 (36 bits for Q4.12), one spare bit, and "
        "the adder testbench checks the worst case. The bias is stored with 2n fractional bits, the scale of the "
        "products, so the datapath never shifts or rounds. The only quantization is that of the inputs, which is "
        "why the fixed-point model can be reproduced bit for bit.")
    d.h(2, "3.4. Pipelining, latency and initiation interval")
    d.p("*Latency* is the number of clock cycles from the edge at which a sample is accepted to the cycle in which "
        "its result is valid. The *initiation interval* (II) is the minimum number of cycles between two accepted "
        "samples. Throughput equals f_{clk} / II. Registers between stages shorten the critical path and add latency; "
        "a valid bit that moves with the data marks which stage holds a real sample.")
    d.h(2, "3.5. Parallel and shared architectures")
    d.p("A sum of products can be computed with one multiplier per product or with fewer multipliers reused over "
        "several clock cycles: duplicating hardware gives speed, reusing it saves area. The parallel core instantiates the twelve "
        "multiplications of the three classes. The shared core reuses four multipliers and one adder tree for "
        "class 0, 1 and 2 in three consecutive cycles, so it needs fewer resources and accepts a new sample only "
        "every three cycles.")
    d.h(2, "3.6. Valid/ready handshake")
    d.p("Both cores use the same interface. A sample is transferred on a clock edge at which `valid_in` and "
        "`ready_in` are both 1; while `ready_in` is 0 the sender holds the sample. `valid_out` is a one-cycle pulse "
        "that accompanies the predicted class and the three scores of the same sample. The parallel core is always "
        "ready (except in reset); the shared core is ready only in the states that can load a new sample.")
    d.h(2, "3.7. UART 8N1 and the frame format")
    d.p("A UART byte is a start bit (0), eight data bits LSB first and a stop bit (1). At 115200 baud and 50 MHz "
        "one bit lasts 50,000,000 / 115,200 ≈ 434 clock cycles. "
        "The receiver detects the falling edge of the start bit, checks the line again in the middle of the start "
        "bit, then samples each bit in its middle, which tolerates a few percent of baud-rate error. The PC sends "
        "a 10-byte frame `AA x0 x1 x2 x3 XOR` (four signed 16-bit Q4.12 values, big-endian, XOR of the 8 payload "
        "bytes) and the FPGA answers with 4 bytes `55 class latency class^latency`, where latency is the number of "
        "core clock cycles measured on chip. One request and its answer occupy 14 bytes, that is 140 bit times or "
        "1.215 ms on the wire.")
    d.h(2, "3.8. Asynchronous inputs and reset")
    d.p("Switches, keys and the UART line change without any relation to the 50 MHz clock. A flip-flop that "
        "samples such a signal near a clock edge can become metastable, so each of them passes through two "
        "flip-flops before any logic uses it. The reset from KEY[0] "
        "is asserted asynchronously and released synchronously, two clock edges later, so that all flip-flops "
        "leave reset on the same edge.")
    d.h(2, "3.9. Finite-state machine coding style")
    d.p("All state machines use the same two-process style: the state register in its own clocked `always` block with "
        "non-blocking assignments; next-state and output logic in one combinational `always @(*)` block with "
        "default values first and a `default` branch that returns to the reset state; state names as `localparam`.")

    # ============================================================ chapter 4
    d.h(1, "Chapter 4: Specifications")
    d.p("The requirements below define what the system must do and how each item is verified. The status column "
        "refers to the evidence in Chapters 7 and 8.")
    d.h(2, "4.1. Functional requirements")
    d.table([
        ["Requirement", "Target", "Verification", "Status"],
        ["Classify the 3 Iris species from 4 features with a one-vs-rest linear SVM", "3 scores and 1 label per "
         "sample", "core test with scoreboard", "Met (simulation, board)"],
        ["Coefficients generated by script from the trained model, never typed", "12 weights and 3 biases per "
         "format", "coefficient ROM test", "Met"],
        ["Exact score s = Σ w·x + b: no truncation, no overflow", "0 error against the integer model",
         "multiplier and adder tests, worst case", "Met"],
        ["Label = largest score; ties go to the lowest class index", "all tie patterns", "argmax test", "Met"],
        ["valid/ready handshake; valid_out lasts one cycle and carries the label and the scores", "",
         "core, controller and inference-controller tests", "Met"],
        ["Parallel and shared cores with the same ports and the same results", "bit-identical", "core test, both "
         "architectures", "Met"],
        ["Word length set by one parameter", "Q4.4, Q4.8, Q4.12", "core test in 3 formats", "Met"],
        ["KEY[0] resets everything, also during an operation", "no stale result", "every testbench", "Met"],
        ["Stand-alone mode: SW[3:1] selects 1 of 8 stored samples, KEY[1] runs, HEX/LED show the class",
         "8 samples", "system test", "Met (simulation)"],
        ["PC mode over UART 115200 8N1 with the frame of Section 3.7", "compatible with the PC program",
         "system test, co-simulation", "Met (simulation, board)"],
        ["Reject bad frames (checksum, missing bytes for 20 ms, noise); LEDG[7] lit on a bad checksum",
         "no answer; next frame correct", "frame parser and system tests", "Met (simulation, board)"],
        ["Measure the core latency on chip and send it to the PC", "3 / 6 cycles", "inference-controller test, "
         "board runs", "Met (simulation, board)"],
        ["On-chip self-test over 150 or 30 samples; score and mismatch flag on the digits",
         "P142 / P027; L-03 / L-06", "self-test controller and system tests", "Met (simulation)"],
        ["Training on a reproducible split; coefficients and test vectors exported by script for 3 formats",
         "45 coefficients, 250 vectors per format", "re-training reproduces every coefficient", "Met"],
        ["PC program: send samples, check answers against a Q4.12 model, report accuracy and round-trip time",
         "frame of Section 3.7", "co-simulation, board runs", "Met"],
    ], [3.4, 1.5, 1.9, 1.4], caption="Functional requirements", font_size=17)
    d.h(2, "4.2. Non-functional requirements")
    d.table([
        ["Requirement", "Target", "Measured", "Status"],
        ["Bit-exact match with the integer model", "0 mismatch, 250 vectors x 3 formats x 2 cores",
         "0 mismatch (7 core configurations)", "Met"],
        ["Parallel core latency / initiation interval", "3 / 1 cycles", "3 / 1 (simulation); 3 on the board", "Met"],
        ["Shared core: 4 multipliers; latency / initiation interval", "6 / 3 (OVERLAP = 1), 6 / 4 (OVERLAP = 0)",
         "6 / 3 and 6 / 4 (simulation); 8 9-bit multiplier elements", "Met"],
        ["Timing at 50 MHz on EP4CGX150DF31C7", "slack >= 0 at all corners", "setup %s ns / hold %s ns "
         "(parallel), %s / %s ns (shared)" % (q["iris_parallel"]["setup"], q["iris_parallel"]["hold"],
                                             q["iris_shared"]["setup"], q["iris_shared"]["hold"]), "Met"],
        ["Resources, Fmax and estimated power per architecture and word length", "reported", "Chapter 8", "Done"],
        ["Asynchronous inputs through 2 flip-flops; reset released synchronously", "", "synchronizer tests, "
         "code review", "Met"],
        ["Synthesizable Verilog-2001, two-process FSMs, no latches", "0 lint warnings, 0 latches",
         "lint: 0 errors, 0 warnings", "Met"],
        ["Every module has a self-checking testbench that detects injected bugs", "100 % detected",
         "46 of 46 injected bugs detected", "Met"],
        ["Pins from the board manual; no unassigned pins; no critical warning", "", "55 pins assigned; 0 critical "
         "warnings", "Met"],
        ["Data, simulation and builds reproducible from scripts", "", "clean rebuild: identical files, test "
         "results and Quartus numbers", "Met"],
        ["UART receiver tolerates a PC/board baud-rate mismatch", "±3 %", "receiver test over -3 % to +3 %", "Met"],
        ["Quantization keeps every floating-point label", "0 labels changed, 150 samples",
         "0 changed in Q4.4, Q4.8 and Q4.12", "Met"],
    ], [3.0, 1.9, 2.6, 0.7], caption="Non-functional requirements", font_size=17)
    d.h(2, "4.3. Core interface")
    d.table([
        ["Port", "Dir.", "Width", "Meaning"],
        ["clk, rst_n", "in", "1", "50 MHz clock; asynchronous active-low reset (synchronized in the top)"],
        ["valid_in / ready_in", "in / out", "1", "sample transfer when both are 1 on a clock edge"],
        ["x0..x3", "in", "DATA_W, signed", "features, Q4.(DATA_W-4)"],
        ["valid_out", "out", "1", "one-cycle pulse: result valid"],
        ["pred_class", "out", "2", "0, 1 or 2"],
        ["score0..score2", "out", "ACC_W = 2·DATA_W + 4, signed", "class scores, 2·(DATA_W-4) fractional bits"],
    ], [1.6, 0.8, 1.9, 4.2], caption="Interface shared by both cores")
    d.h(2, "4.4. Board interface")
    d.p("Table {T:controls} lists the controls and displays of the board design.")
    d.table([
        ["Control / display", "PC mode (SW4=0, SW0=0)", "Stand-alone (SW4=0, SW0=1)", "Self-test (SW4=1)"],
        ["KEY[0]", "reset", "reset", "reset"],
        ["KEY[1]", "ignored", "classify ROM sample SW[3:1]", "start a sweep (SW5=0: 150, SW5=1: 30 samples)"],
        ["HEX3..HEX0", "\" C-k\" (class k) after a result, \" ---\" before", "same", "\"P142\" / \"P027\" (or E if "
         "any answer differs from the integer model); SW3=1: \"L-03\" / \"L-06\"; \"----\" before"],
        ["LEDG[2:0]", "class one-hot", "class one-hot", "pass, fail, running"],
        ["LEDG[3] / [4] / [5]", "result shown / shared core / 0", "result shown / shared core / 1",
         "sweep finished / shared core / 1"],
        ["LEDG[6] / [7]", "toggles per UART byte / bad checksum", "same", "30-sample subset / bad checksum"],
        ["LEDR[7:0]", "finished inferences (mod 256)", "same", "samples evaluated"],
    ], [1.3, 2.2, 2.0, 2.5], caption="Board controls and displays", font_size=17, label="controls")

    # ============================================================ chapter 5 (model and software)
    ml = D.ml_data()
    d.h(1, "Chapter 5: Model Development and PC Software")
    d.p("This chapter covers the software side of the project: the data set and its split, the training of the "
        "classifier, the folding of the standardization, the choice of the fixed-point format, the export of "
        "coefficients and test vectors for the hardware, and the PC program used to drive the board. Training "
        "uses Python %s with scikit-learn %s and NumPy %s." % (ml["versions"]["python"], ml["versions"]["sklearn"],
                                                              ml["versions"]["numpy"]))
    d.h(2, "5.1. Data set")
    d.p("The UCI Iris data set [2] contains 150 flowers, 50 per species, each described by four measurements in "
        "centimetres. The file used by the project is identical, row by row, to the copy distributed with "
        "scikit-learn, and its SHA-256 hash is stored with the split so that any change is detected. Table "
        "{T:mlstats} summarizes the features per class. Setosa is separated from the other two species by the petal "
        "measurements alone; versicolor and virginica overlap (Figure {F:mldata}), which is where every error of "
        "the model occurs.")
    st = ml["feature_stats"]
    rows = [["Feature", "Range (all)", "Setosa: mean ± std", "Versicolor: mean ± std", "Virginica: mean ± std"]]
    for f in st:
        rows.append([f["feature"].replace("_", " ") + " (cm)", "%.1f - %.1f" % (f["min"], f["max"])] +
                    ["%.3f ± %.3f" % (c["mean"], c["std"]) for c in f["cls"]])
    d.table(rows, [1.7, 1.2, 1.7, 1.8, 1.7], caption="Feature statistics of the Iris data set", font_size=18,
            label="mlstats")
    d.figure(FIG / "fig_ml_dataset.png", "Iris data set in the sepal and petal planes, with the train/test split",
             6.2, label="mldata")
    d.h(2, "5.2. Train/test split")
    d.p("The data are split once, stratified by class, with 20 %% held out and random seed 42: %d training samples "
        "(%s per class) and %d test samples (%s per class). The indices of both sets are stored and reused by every "
        "later step (training, test vectors, the 30-sample self-test and the PC program), so all results refer to "
        "the same split." % (ml["n_train"], "/".join(map(str, ml["per_class_train"])), ml["n_test"],
                             "/".join(map(str, ml["per_class_test"]))))
    d.h(2, "5.3. Training")
    tc = ml["train_config"]
    d.p("The features are standardized with the mean and standard deviation of the training samples only, so "
        "that no information from the test set leaks into the model. A linear SVM with one-vs-rest decision is "
        "then trained (Table {T:mltrain}).")
    d.table([
        ["Item", "Setting"],
        ["Library", "scikit-learn %s, LinearSVC (liblinear)" % ml["versions"]["sklearn"]],
        ["Preprocessing", "StandardScaler fitted on the %d training samples" % ml["n_train"]],
        ["Multi-class scheme", "one-vs-rest: 3 binary classifiers, argmax of the 3 scores"],
        ["Loss / penalty", "%s / %s" % (tc["loss"].replace("_", " "), tc["penalty"].upper())],
        ["Regularization C", "%g" % tc["C"]],
        ["Solver settings", "dual = %s, max_iter = %d, random_state = %d (converged in %d iterations)"
         % (tc["dual"], tc["max_iter"], tc["random_state"], tc["n_iter"])],
    ], [2.2, 5.8], caption="Training configuration", label="mltrain")
    d.p("The coefficients used by the hardware were re-derived from scratch with this configuration: all 45 "
        "quantized coefficients of the three formats (12 weights and 3 biases each) are identical, so the model is "
        "reproducible from the data, the split and Table {T:mltrain}.")
    d.h(3, "Sensitivity to the regularization constant")
    d.p("Table {T:mlcv} shows a 5-fold stratified cross-validation on the training set for five values of C, "
        "together with the accuracy on the held-out test set of a model trained on all training samples. The test "
        "column is given for information only; it was not used to choose C.")
    rows = [["C", "5-fold CV accuracy (training set)", "Test set (30 samples)"]]
    for c in ml["cv"]:
        rows.append(["%g" % c["C"], "%.3f ± %.3f" % (c["cv_mean"], c["cv_std"]), "%d/30" % c["test_correct"]])
    d.table(rows, [1.2, 3.2, 2.4], caption="Effect of the regularization constant C", label="mlcv")
    cv1 = [c for c in ml["cv"] if c["C"] == 1.0][0]
    cvbest = max(ml["cv"], key=lambda c: c["cv_mean"])
    d.p("With C = 1 the cross-validation accuracy is %.3f ± %.3f; larger values reach %.3f ± %.3f, a difference "
        "smaller than one standard deviation over five folds of 24 samples. The model keeps the default C = 1. A "
        "larger C also produces larger weights, which reduces the headroom of the Q4.x formats (largest folded "
        "weight %.4f with C = 1, against a format limit of 7.99)." % (
            cv1["cv_mean"], cv1["cv_std"], cvbest["cv_mean"], cvbest["cv_std"],
            max(abs(v) for row in ml["coef_folded"]["W"] for v in row)))
    d.h(2, "5.4. Folding and coefficient export")
    d.p("The scaler is folded into the weights and biases with the formulas of Section 3.2, so the hardware takes "
        "the raw measurements. Table {T:mlscaler} gives the training statistics used for the folding and Table "
        "{T:mlcoef} the resulting coefficients, in floating point and as the Q4.12 integers stored in the RTL.")
    fn = ["sepal length", "sepal width", "petal length", "petal width"]
    d.table([["Feature", "Mean μ (cm)", "Std σ (cm)"]] +
            [[fn[i], "%.4f" % ml["scaler"]["mean"][i], "%.4f" % ml["scaler"]["std"][i]] for i in range(4)],
            [2.4, 2.0, 2.0], caption="Standardization statistics of the training set", label="mlscaler")
    W, b = ml["coef_folded"]["W"], ml["coef_folded"]["b"]
    Wq, bq = ml["formats"]["q4_12"]["W"], ml["formats"]["q4_12"]["b"]
    rows = [["Class", "w0 (sepal L.)", "w1 (sepal W.)", "w2 (petal L.)", "w3 (petal W.)", "bias b"]]
    for k, nm in enumerate(["0 setosa", "1 versicolor", "2 virginica"]):
        rows.append([nm] + ["%+.4f\n(%d)" % (W[k][i], Wq[k][i]) for i in range(4)] +
                    ["%+.4f\n(%d)" % (b[k], bq[k])])
    d.table(rows, [1.4, 1.3, 1.3, 1.3, 1.3, 1.6], caption="Folded coefficients: floating point and Q4.12 integer "
            "(weights x 2^{12}, bias x 2^{24})", font_size=18, label="mlcoef")
    d.p("A generator script reads the exported coefficients and writes the Verilog headers for the three formats, "
        "the contents of the stand-alone ROM (8 held-out samples) and of the self-test ROM (150 samples with their "
        "true and expected labels), and the vector files of the testbenches. Nothing is typed by hand, so a new "
        "model only requires running the generator again.")
    d.h(2, "5.5. Fixed-point format and quantization")
    d.p("Inputs and weights are rounded half up to the nearest step 2^{−n} and saturated to the format range; the "
        "bias is rounded with 2n fractional bits, the scale of the products. Table {T:mlquant} compares the three "
        "formats with the floating-point model on all 150 samples.")
    rows = [["Model", "Input step", "Max weight error", "Max score error", "Test", "All", "Labels changed"]]
    fl = ml["float"]
    rows.append(["float64", "-", "-", "-", "%d/30" % fl["test_correct"], "%d/150" % fl["all_correct"], "-"])
    for f, nm in (("q4_4", "Q4.4 (8 bit)"), ("q4_8", "Q4.8 (12 bit)"), ("q4_12", "Q4.12 (16 bit)")):
        x = ml["formats"][f]
        rows.append([nm, "%g" % x["input_lsb"], "%.6f" % x["max_weight_err"], "%.5f" % x["max_score_err"],
                     "%d/30" % x["test_correct"], "%d/150" % x["all_correct"], str(x["changed_vs_float"])])
    d.table(rows, [1.5, 1.0, 1.3, 1.3, 0.8, 0.9, 1.1], caption="Floating point versus fixed point (150 samples)",
            font_size=18, label="mlquant")
    d.figure(FIG / "fig_ml_quant.png", "Decision margins of the floating-point model and largest score error of "
             "each format", 6.3, label="mlquant")
    gap = ml["margin"]["decision_gap_min"]
    e12 = ml["formats"]["q4_12"]["max_score_err"]
    d.p("All three formats keep every label of the floating-point model. The margin analysis of Figure "
        "{F:mlquant} explains how safe this is. The smallest gap between the best and the second-best float score "
        "over the 150 samples is %.4f (sample %d). A label can only change if the quantization error moves two scores "
        "by more than half of that gap together. In Q4.12 the largest score error is %.5f, below %.4f, so no "
        "label can change on these samples. In Q4.8 and Q4.4 the largest errors (%.5f and %.5f) exceed the "
        "smallest gap; the labels happen to be preserved because the large errors do not occur on the "
        "close samples, but this is not guaranteed for other data or coefficients. Q4.12 is therefore used on the "
        "board, while Q4.8 and Q4.4 are evaluated as cheaper alternatives in Section 8.4." % (
            gap, ml["margin"]["decision_gap_argmin"], e12, gap / 2,
            ml["formats"]["q4_8"]["max_score_err"], ml["formats"]["q4_4"]["max_score_err"]))
    d.h(2, "5.6. Accuracy of the model")
    pt = fl["prf_test"]
    d.table([["Class", "Precision", "Recall", "F1", "Test samples"]] +
            [[c["cls"], "%.3f" % c["precision"], "%.3f" % c["recall"], "%.3f" % c["f1"], str(c["support"])] for c in pt],
            [1.8, 1.4, 1.4, 1.4, 1.4], caption="Test-set metrics (float and all fixed-point formats identical)",
            label="mltest")
    cmt = fl["cm_test"]
    d.p("On the 30 held-out samples the model is correct for 27 (90.0 %%); the test confusion matrix, rows = true "
        "class, is [%s]. Over all 150 samples it is correct for 142 (94.67 %%). Table {T:mlerr} lists the eight "
        "misclassified samples: all are versicolor/virginica confusions, three in the test set and five in the "
        "training set, which shows the limit of a linear boundary rather than over-fitting." %
        "; ".join(" ".join(str(v) for v in row) for row in cmt))
    rows = [["Sample", "Set", "Features (cm)", "True", "Predicted", "Scores s0 / s1 / s2"]]
    for e in ml["errors"]:
        rows.append(["#%d" % e["idx"], e["split"], ", ".join("%.1f" % v for v in e["x"]),
                     ["setosa", "versicolor", "virginica"][e["true"]], ["setosa", "versicolor", "virginica"][e["pred"]],
                     " / ".join("%.3f" % v for v in e["scores"])])
    d.table(rows, [0.8, 0.7, 2.0, 1.1, 1.1, 2.4], caption="The eight samples misclassified by the model",
            font_size=17, label="mlerr")
    d.h(2, "5.7. Test vectors")
    d.p("For each format the generator writes 250 vectors with the inputs and the expected three scores and label "
        "computed by an integer model of the datapath: the 150 Iris samples, 16 directed vectors (all zeros, the "
        "largest positive and negative value on every feature, alternating extremes, one feature at a time at its "
        "limit, ±1 LSB and a few intermediate values) and 84 random vectors over the full input range. The integer model was also checked against the 166 reference vectors "
        "delivered with the coefficients: 0 differences in all three formats.")
    d.h(2, "5.8. PC program")
    d.p("The PC program is a Python application with a Tkinter interface and an embedded copy of pyserial, so it "
        "runs on a standard Python installation without extra packages. Its functions are:")
    d.bullets([
        "**Link:** a real serial link to the board at 115200 8N1 with a list of available COM ports, or a virtual "
        "link that answers from the Q4.12 model for tests without hardware.",
        "**Data:** the 30 held-out samples, all 150 samples, a user CSV file, or a single sample typed in.",
        "**Protocol:** each sample is quantized to Q4.12 (round half up, saturation), sent as the 10-byte request "
        "frame of Section 3.7, and the 4-byte answer is checked for header and checksum.",
        "**Checking:** every class returned by the board is compared with the program's own Q4.12 integer model; "
        "the latency byte gives the measured core cycles.",
        "**Reporting:** accuracy, confusion matrix, per-class precision, recall and F1, round-trip statistics "
        "(minimum, median, 95th and 99th percentile, maximum), a per-sample log, a JSON result file and a set of "
        "figures.",
    ])
    d.p("A command-line variant uses the same functions for long measurement runs: it repeats the data set, sends "
        "random fixed-point vectors, injects corrupted frames and reconnects the port, and records every request "
        "and answer.")
    d.h(2, "5.9. Verification of the software")
    d.p("The helper functions of the PC program were tested against the project's own integer model: the "
        "quantization agrees on all 600 feature values of the data set, the Q4.12 predictor agrees on 20,150 "
        "inputs (the 150 samples and 20,000 random vectors), the frame encoder produces no malformed frame on "
        "those inputs, and the decoder accepts every valid answer and rejects the four kinds of corrupted answer "
        "(wrong header, wrong checksum, wrong class, wrong length). Section 7.4 connects the unchanged program to "
        "the RTL in simulation, and Section 8.5 to the board. One behaviour is worth knowing: an input above "
        "7.9998 cm is saturated without warning; no Iris sample comes close (largest 7.9 cm).")

    # ============================================================ chapter 5
    d.h(1, "Chapter 6: Hardware Architecture and RTL Design")
    d.h(2, "6.1. System overview")
    d.figure(FIG / "fig_system_overview.png", "System overview: PC, UART adapter, programming cable and the "
             "DE2i-150 board", 6.2, label="overview")
    d.p("Figure {F:overview} shows the complete system. The PC runs the team's PC program (or the command-line script "
        "a command-line measurement script), which quantizes the four measurements to Q4.12, sends request frames and "
        "checks every answer against its own fixed-point model. The frames travel through a USB-to-UART TTL 3.3 V "
        "adapter wired to the GPIO header JP3. The bitstream is loaded through the on-board USB-Blaster (JTAG); the "
        "configuration flash is never written. A second pair of bitstreams uses the RS-232 DB9 port instead of the "
        "GPIO header.")
    d.h(2, "6.2. Top-level design")
    d.figure(FIG / "fig_top_block.png", "Block diagram of de2i150_top", 6.3, label="top")
    d.p("The top level `de2i150_top` (Figure {F:top}) connects small modules, each with its own testbench:")
    d.bullets([
        "**Input conditioning:** `reset_sync` (asynchronous assert, synchronous release), `sync_2ff` for the six "
        "switches, and `key_press`, which synchronizes KEY[1], filters it for 10 ms and emits one pulse per press.",
        "**Request sources:** `demo_rom` (8 held-out samples selected by SW[3:1]); `uart_rx` and `frame_parser` "
        "(header, 8 payload bytes, XOR check, 20 ms timeout); `bist_rom` and `bist_ctrl` for the self-test.",
        "**infer_ctrl:** the only module that talks to the core. It keeps one pending flag per source (priority "
        "self-test, then UART, then ROM), copies the chosen sample, holds `valid_in` until `ready_in`, counts the "
        "cycles until `valid_out`, stores the class and latency, and asks `resp_sender` to answer the PC.",
        "**SVM core:** selected at compile time by the parameter ARCH with a `generate` block, so the two "
        "architectures are two bitstreams built from the same source.",
        "**Outputs:** `resp_sender` and `uart_tx` return the 4-byte answer; `bin2dec` and four `hex7seg` "
        "decoders drive the digits; the LEDs show the mode, the class and the status flags.",
    ])
    d.h(2, "6.3. Parallel core")
    d.figure(FIG / "fig_parallel_core.png", "Parallel core iris_svm_parallel: three class_score blocks and argmax3", 6.2, label="par")
    d.p("The parallel core (Figure {F:par}) instantiates three `class_score` blocks, one per class, and an `argmax3`. "
        "Each `class_score` contains a constant coefficient ROM, four registered multipliers `mul_unit` and a "
        "registered two-level adder tree `adder_tree4` that adds the bias. Stage 1 registers the twelve products, "
        "stage 2 the three scores and stage 3 the label and scores. A valid bit travels with the data through "
        "`v1` and `v2`, so the core accepts a sample every cycle (II = 1) and answers 3 cycles later. `ready_in` is "
        "1 whenever the core is out of reset.")
    d.figure(FIG / "wave_parallel_pipeline.png", "Simulated waveform of the parallel core: back-to-back samples, "
             "latency 3 cycles (ModelSim)", 6.2)
    d.h(2, "6.4. Shared core")
    d.figure(FIG / "fig_shared_core.png", "Shared core iris_svm_shared: four multipliers reused for three classes", 6.2, label="shared")
    d.p("The shared core (Figure {F:shared}) stores the sample in `x0_r..x3_r` and lets a four-state controller (IDLE, MUL0, "
        "MUL1, MUL2) select the weights of class 0, 1 and 2 in three consecutive cycles. Each product set carries a "
        "tag (valid bit, class and that class's bias), so the shared adder tree always adds the right bias. The "
        "scores of classes 0 and 1 wait in `s0_r` and `s1_r`; the score of class 2 goes straight from the adder "
        "to `argmax3`. Table {T:schedule} gives the schedule of one sample accepted in cycle 0.")
    d.table([
        ["Cycle", "0", "1", "2", "3", "4", "5", "6"],
        ["controller", "IDLE (accept)", "MUL0", "MUL1", "MUL2 (may accept next)", "", "", ""],
        ["multipliers -> products of", "", "class 0", "class 1", "class 2", "", "", ""],
        ["adder -> sum of", "", "", "class 0", "class 1", "class 2", "", ""],
        ["score registers / argmax", "", "", "", "s0_r", "s1_r", "argmax3 (s2 direct)", "valid_out"],
    ], [1.9, 1.0, 0.8, 0.8, 1.3, 0.8, 1.2, 0.8], caption="Schedule of the shared core (latency 6)", font_size=17, label="schedule")
    d.p("With OVERLAP = 1 the controller also accepts a new sample in MUL2, while class 2 of the current sample is "
        "being multiplied, so the multipliers work every cycle and II = 3; with OVERLAP = 0 it returns to IDLE "
        "first and II = 4. The next sample's class-0 score reaches `s0_r` one cycle after `argmax3` has read the "
        "old value, so two samples never mix; the 250-vector back-to-back test confirms this (Figure {F:shwave}). The "
        "initial version of the design used II = 6 for the same four multipliers (Section 6.7).")
    d.figure(FIG / "wave_shared_overlap.png", "Simulated waveform of the shared core with OVERLAP = 1: a new "
             "sample every 3 cycles (ModelSim)", 6.2, label="shwave")
    d.h(2, "6.5. Core modules")
    d.table([
        ["Module", "Function", "Key ports and widths", "Latency"],
        ["mul_unit", "signed multiplier with output register and enable", "a, b: DATA_W; p: 2·DATA_W", "1"],
        ["adder_tree4", "sign-extends 4 products, 2-level tree, adds bias", "p0..p3: 2·DATA_W; bias, sum: ACC_W",
         "1"],
        ["argmax3", "registered argmax with '>=' (lowest index wins ties); latches scores", "s0..s2: ACC_W; "
         "pred_class: 2", "1"],
        ["coef_rom", "weights and bias of class 'cls' from the generated header; width check at elaboration",
         "cls: 2; w: DATA_W; bias: ACC_W", "0"],
        ["class_score", "coef_rom + 4 mul_unit + adder_tree4 for one class (parameter CLASS)", "x0..x3 -> sum",
         "2"],
        ["controller", "FSM IDLE/MUL0/MUL1/MUL2 of the shared core; parameter OVERLAP", "ready, load_x, mul_en, "
         "cls", "-"],
        ["iris_svm_parallel", "3 x class_score + argmax3; valid pipeline", "core interface", "3 (II 1)"],
        ["iris_svm_shared", "controller + coef_rom + 4 mul_unit + adder_tree4 + argmax3", "core interface",
         "6 (II 3/4)"],
    ], [1.5, 3.5, 2.3, 0.9], caption="Core modules", font_size=17)
    d.h(2, "6.6. System modules and state machines")
    d.table([
        ["Module", "Function"],
        ["sync_2ff, reset_sync", "two-flip-flop synchronizer; reset with asynchronous assert and synchronous release"],
        ["key_press", "synchronize KEY[1], 10 ms filter (parameter DEBOUNCE), one pulse per press"],
        ["uart_rx", "8N1 receiver: FSM IDLE/START/DATA/STOP + bit timer; start on a falling edge, glitch check at "
         "half bit, frame-error flag"],
        ["uart_tx", "8N1 transmitter: 10-bit shift register and bit timer, 'done' pulse"],
        ["frame_parser", "FSM WAIT_HDR/PAYLOAD/CHECK; running XOR; 20 ms inter-byte timeout"],
        ["resp_sender", "FSM IDLE/LOAD/WAIT: sends 55, class, latency, XOR through uart_tx"],
        ["infer_ctrl", "FSM IDLE/ISSUE/WAIT: request arbitration, handshake, latency counter, result registers"],
        ["demo_rom", "8 held-out samples (combinational case on a generated table)"],
        ["bist_rom", "150 x 68-bit synchronous ROM (features, true label, expected label) placed in M9K; 30-entry "
         "test-subset map"],
        ["bist_ctrl", "FSM IDLE/READ/SEND/WAIT: runs the sweep, counts correct answers and mismatches, keeps the "
         "latency"],
        ["bin2dec, hex7seg", "decimal digits by comparison (no divider); active-low segment decoder {g..a} per the "
         "board manual"],
    ], [1.8, 6.4], caption="System modules", font_size=17)
    d.figure(FIG / "fig_fsms.png", "State machines: (a) shared-core controller, (b) infer_ctrl, (c) bist_ctrl, "
             "(d) uart_rx", 6.2)
    d.p("The board manual wires segment a of each digit to bit 0 (Figure 3-11 of [1]); `hex7seg` follows this "
        "order, and its testbench builds the expected patterns from segment letters, so a table written in the "
        "opposite bit order fails.")
    d.h(2, "6.7. Design versions")
    d.p("The design went through two versions. The initial version was the integrated design used to bring up "
        "the board: one module per core and the whole board logic (UART framing, ROM demonstration, self-test, "
        "display) in a single 565-line module. The final version, described in this chapter, keeps the board "
        "interface and the observable behaviour of the initial version and restructures the RTL into small modules "
        "with a uniform coding style. Table {T:diff} lists the differences; Section 7.5 shows by simulation that "
        "both versions produce identical outputs at every board pin, and Section 8.3 compares their "
        "implementation results.")
    d.table([
        ["Aspect", "Initial version", "Final version"],
        ["Structure", "one module per core; the whole board logic in one 565-line module",
         "8 core modules + 13 system modules + top, each with its own testbench"],
        ["FSM style", "state, datapath and outputs in one clocked always block", "two-process style in every FSM"],
        ["Shared core", "latency 6, II 6", "latency 6, II 3 (OVERLAP = 1), same 8 multiplier elements"],
        ["UART start bit", "start on a low level", "start on a falling edge (a low line after a frame error is not "
         "a new byte)"],
        ["Frame received outside PC mode", "kept and answered after the switch returns to PC mode", "dropped (no "
         "late answer)"],
        ["Board pins, frames, displays, ROM contents", "-", "identical (ROMs generated by script, bit-identical)"],
        ["Verification", "core and top-level testbench", "unit, core and system testbenches, mutation check, "
         "lockstep comparison with the initial version"],
    ], [1.9, 3.0, 3.3], caption="Differences between the two design versions", font_size=17, label="diff")

    # ============================================================ chapter 7 (verification)
    d.h(1, "Chapter 7: Verification")
    d.h(2, "7.1. Methodology")
    d.figure(FIG / "fig_verification_flow.png", "Verification flow: one golden model, self-checking testbenches "
             "and mutation check", 6.0, label="flow")
    d.p("All expected values come from sources independent of the RTL (Figure {F:flow}). A Python data generator reads "
        "the data set, the split and the folded coefficients, runs an integer model of the datapath "
        "(score = Σ x·w + b, argmax with lowest index on ties) and writes both the coefficient headers used by the "
        "RTL and the vector files read by the testbenches. It also re-checks all 166 reference vectors of each "
        "format (0 mismatches). Every testbench is self-checking and ends with a pass/fail verdict and the number "
        "of checks and errors; a regression script runs all of them in ModelSim Intel FPGA Starter Edition 2020.1.")
    d.h(2, "7.2. Unit and core testbenches")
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
        "core_shared_q4_4": "Shared core (OVERLAP = 1), Q4.4", "core_shared_q4_8": "Shared core (OVERLAP = 1), Q4.8",
        "core_shared_q4_12": "Shared core (OVERLAP = 1), Q4.12",
        "core_shared_overlap0_q4_12": "Shared core (OVERLAP = 0), Q4.12",
        "sync_2ff": "Two-flip-flop synchronizer", "reset_sync": "Reset synchronizer",
        "key_press": "Key press detector", "key_press_debounce": "Key press detector with 20-cycle filter",
        "uart_tx": "UART transmitter", "uart_rx": "UART receiver (±3 % baud, glitches, framing error, break)",
        "frame_parser": "Frame parser (checksum, timeout, byte order)", "resp_sender": "Response sender",
        "hex7seg": "7-segment decoder", "demo_rom": "Stand-alone sample ROM", "bist_rom": "Self-test ROM",
        "bist_ctrl": "Self-test controller", "bin2dec": "Binary-to-decimal converter (exhaustive)",
        "infer_ctrl": "Inference controller",
    }
    unit_rows = [["Testbench", "Checks", "Result", "Measured"]]
    for r in sim_rows:
        if r["name"] not in names:
            continue
        m = re.search(r"latency=(\d+) II=(\d+)", r["info"] or "")
        meas = "latency %s, II %s" % (m.group(1), m.group(2)) if m else ""
        unit_rows.append([names[r["name"]], f"{r['checks']:,}", r["verdict"], meas])
    d.table(unit_rows, [3.6, 1.0, 0.8, 2.0], caption="Unit and core test results", font_size=16)
    d.p("The core testbench drives 250 vectors per format (150 Iris samples, 16 directed edge vectors and 84 "
        "random vectors) with back-to-back and randomly gapped handshakes and a reset in the middle of a stream. A "
        "scoreboard queue holds the expected three scores and label of every accepted sample and compares them at "
        "each `valid_out`; the testbench also measures latency and II. All seven core configurations pass with "
        "zero mismatches. Other tests include an exhaustive 4-bit multiplier, the worst case of the adder tree, "
        "every tie pattern of the argmax, a UART receiver run at ±3 % baud error with glitches, a framing error and "
        "a 30-bit break, and an exhaustive check of the binary-to-decimal converter.")
    d.h(2, "7.3. System testbench")
    d.p("The system testbench drives the top level only through the board pins (KEY, SW, UART, LEDs, digits), "
        "like a person and a PC, plus one internal probe that records the four features the core accepted. UART "
        "runs at 3.125 Mbaud to keep the run short; the 115200-baud path is covered by the UART unit tests.")
    top_r = {r["name"]: r for r in sim_rows}
    d.table([
        ["Stimulus", "Checked"],
        ["reset", "dashes, counters 0, architecture LED"],
        ["stand-alone mode, all 8 stored samples", "class on HEX0 and LEDs, counter, features accepted by the core"],
        ["PC mode, 166 frames (150 Iris + 16 directed)", "every 4-byte answer, latency byte, display, features"],
        ["bad checksum; partial frame followed by the timeout", "no answer, LEDG[7], next frame correct"],
        ["KEY[1] in PC mode; frame sent in stand-alone mode", "ignored; no late answer"],
        ["self-test over 150 and 30 samples, KEY[1] pressed during a sweep", "P142 / P027, LEDR = 150 / 30, "
         "L-03 / L-06"],
        ["return to PC mode; reset during a self-test", "counter kept; everything cleared after reset"],
    ], [3.8, 4.4], caption="System test cases", font_size=18)
    d.p("Both architectures pass all cases: %s checks each, 0 errors." % f"{top_r['top_parallel']['checks']:,}")
    d.figure(FIG / "wave_top_pc_frame.png", "Simulated PC-mode transaction in de2i150_top: request frame, core "
             "handshake and 4-byte answer (ModelSim)", 6.2)
    d.h(2, "7.4. Co-simulation with the PC program")
    d.p("A co-simulation imports the team's PC program unchanged, lets it encode the 150 Iris samples and four "
        "extra frames, plays the bytes into the top level through the UART pin and decodes the answers with the "
        "program's own decoder. For both cores: 154 frames, 0 answers rejected, 0 classes different from the "
        "program's Q4.12 model, latency byte 3 or 6, and the accuracy the program would show is 142/150.")
    d.h(2, "7.5. Equivalence with the initial version")
    d.figure(FIG / "fig_lockstep.png", "Lockstep testbench: final version next to the initial version", 6.0,
             label="lockstep")
    lp, ls = lock["lockstep_ref_parallel"], lock["lockstep_ref_shared"]
    d.p("Restructuring a design that already works on the board must not change what the board does. The lockstep "
        "testbench (Figure {F:lockstep}) simulates the initial and the final version side by side. Both receive "
        "the same KEY, SW and UART input: reset, the 8 stored samples, 166 data-set frames, a bad checksum, noise "
        "bytes, a partial frame with the 20 ms timeout, both self-tests with the latency display, mode changes, a "
        "reset during a self-test and 200 random frames. At every checkpoint all LEDs, all four digits and every "
        "byte sent back on UART_TXD must be identical. Result: %s checks with 0 differences for each "
        "architecture, and %s identical UART bytes per architecture (370 answers of 4 bytes). A deliberately "
        "changed LED or latency byte in the final version makes this test fail." % (
            f"{lp['checks']:,}", lp["info"].split()[0]))
    d.p("The only behaviour excluded from the comparison is the deliberate difference of Table {T:diff}: a frame "
        "sent while the board is not in PC mode, which the final version drops; the system test checks this case.")
    d.h(2, "7.6. Testbench quality: mutation check")
    d.p("A testbench that always passes proves nothing. A mutation script copies the design to a temporary folder, "
        "changes exactly one line of RTL, runs the testbench that should notice it and expects a failure. Result: "
        "46 of 46 injected bugs are detected. Table {T:mutants} shows a selection.")
    sel = [
        ("argmax_tie_rule", "tie between scores 0 and 1 goes to class 1", "argmax test"),
        ("adder_zero_extend", "sign extension replaced by zero extension", "adder tree test"),
        ("shared_bias_not_aligned", "bias of the shared core taken one cycle late", "shared core test"),
        ("shared_overlap_breaks_ii", "overlap disabled: II becomes 4", "shared core test"),
        ("rx_level_start", "UART start bit detected on a low level", "UART receiver test"),
        ("parser_byte_order", "features decoded little-endian", "frame parser test"),
        ("ctrl_send_too_early", "answer started in the capture cycle (previous class sent)", "system test"),
        ("hex_slide_bit_order", "digit pattern written in the opposite segment order", "7-segment test"),
        ("bist_mismatch_never", "a wrong self-test answer never raises the mismatch flag", "self-test controller test"),
        ("top_demo_wrong_feature", "stand-alone mode feeds feature 1 instead of feature 0", "system test"),
        ("lockstep_led6", "LEDG[6] differs from the initial version in self-test mode", "lockstep test"),
        ("lockstep_latency_byte", "latency byte one cycle short", "lockstep test"),
    ]
    byname = {m["name"]: m for m in mut_rows}
    mrows = [["Injected bug", "Detected by", "Result"]]
    for key, desc, test in sel:
        m = byname[key]
        res = re.search(r"(\d[\d,]*) checks, (\d+) errors", m["verdict"])
        mrows.append([desc, test, "%s: %s of %s checks fail" % ("detected" if m["status"] == "CAUGHT" else "missed",
                                                             res.group(2), res.group(1))])
    d.table(mrows, [4.0, 2.0, 2.2], caption="Selected injected bugs (46 in total, all detected)", font_size=16,
            label="mutants")
    d.p("One injected bug was missed at first: feeding feature 1 instead of feature 0 in stand-alone mode still "
        "gave the right class for all 8 stored samples, so a test that checks only the class cannot see it (the "
        "testbench of the initial version has the same blind spot). The system testbench now also checks the "
        "four features the core accepts, and the bug is detected. The same method exposed a real bug during "
        "development: when the answer to the PC was started in the same cycle as the result was stored, the "
        "response carried the previous class; the request is now registered one cycle later, and an injected bug "
        "that undoes this fix is detected by the system test.")

    # ============================================================ chapter 7
    d.h(1, "Chapter 8: FPGA Implementation and Results")
    d.h(2, "8.1. Implementation flow and constraints")
    d.p("A build script creates and compiles every project with Quartus Prime 20.1.1 Lite for "
        "EP4CGX150DF31C7. Pin assignments are generated from a pin table in which each pin carries the "
        "page of the DE2i-150 manual it was taken from; only the ports of the top level are assigned. The timing "
        "constraint is a 20 ns clock on CLOCK_50 with `derive_clock_uncertainty`. All inputs (keys, "
        "switches, UART) enter through two-flip-flop synchronizers and all outputs are LEDs, digits or a 115200-baud "
        "line, so the paths from input pins and to output pins are declared false paths instead of being given "
        "invented input/output delays. Power figures are vectorless estimates of the Power Analyzer with default "
        "toggle rates, not measurements.")
    d.h(2, "8.2. Resource utilization and timing")
    qr = lambda k: q[k]
    d.table([
        ["Build", "LE", "Registers", "9-bit mult.", "Memory bits", "Fmax (Slow 85C)", "Setup / hold slack (ns)",
         "Power est. (total / core dyn.)"],
        ["Parallel, UART on GPIO", q["iris_parallel"]["le"], q["iris_parallel"]["regs"], q["iris_parallel"]["mult"],
         q["iris_parallel"]["mem"], q["iris_parallel"]["fmax"], "%s / %s" % (q["iris_parallel"]["setup"], q["iris_parallel"]["hold"]),
         "%s / %s" % (q["iris_parallel"]["power"], q["iris_parallel"]["dyn"])],
        ["Shared, UART on GPIO", q["iris_shared"]["le"], q["iris_shared"]["regs"], q["iris_shared"]["mult"],
         q["iris_shared"]["mem"], q["iris_shared"]["fmax"], "%s / %s" % (q["iris_shared"]["setup"], q["iris_shared"]["hold"]),
         "%s / %s" % (q["iris_shared"]["power"], q["iris_shared"]["dyn"])],
        ["Parallel, UART on DB9", q["iris_parallel_db9"]["le"], q["iris_parallel_db9"]["regs"], q["iris_parallel_db9"]["mult"],
         q["iris_parallel_db9"]["mem"], q["iris_parallel_db9"]["fmax"], "%s / %s" % (q["iris_parallel_db9"]["setup"], q["iris_parallel_db9"]["hold"]),
         "%s / %s" % (q["iris_parallel_db9"]["power"], q["iris_parallel_db9"]["dyn"])],
        ["Shared, UART on DB9", q["iris_shared_db9"]["le"], q["iris_shared_db9"]["regs"], q["iris_shared_db9"]["mult"],
         q["iris_shared_db9"]["mem"], q["iris_shared_db9"]["fmax"], "%s / %s" % (q["iris_shared_db9"]["setup"], q["iris_shared_db9"]["hold"]),
         "%s / %s" % (q["iris_shared_db9"]["power"], q["iris_shared_db9"]["dyn"])],
        ["Board I/O test image", q["board_io_test"]["le"], q["board_io_test"]["regs"], q["board_io_test"]["mult"],
         q["board_io_test"]["mem"], q["board_io_test"]["fmax"], "%s / %s" % (q["board_io_test"]["setup"], q["board_io_test"]["hold"]),
         "%s / %s" % (q["board_io_test"]["power"], q["board_io_test"]["dyn"])],
    ], [1.8, 0.6, 0.8, 0.6, 0.8, 1.0, 1.1, 1.5], caption="Board images of the final design (Quartus Prime 20.1.1, "
       "EP4CGX150DF31C7, 50 MHz)", font_size=16)
    d.p("All builds compile with 0 critical warnings and meet the 50 MHz constraint at every timing corner. The "
        "device has 149,760 LEs and 720 9-bit multiplier elements, so even the parallel image uses about 1.5 %% of "
        "the logic. The worst setup path lies inside the core: from the adder-tree output register to the "
        "`argmax3` label register (36-bit comparisons), with a data delay of %s ns in the parallel image and %s ns "
        "in the shared one. The GPIO and DB9 images differ only in the location of two UART pins, yet their Fmax "
        "differs by several MHz (%s vs %s for the parallel core); this spread comes from placement and should not "
        "be read as an architectural difference." % (cp_p["delay"], cp_s["delay"], q["iris_parallel"]["fmax"],
                                                    q["iris_parallel_db9"]["fmax"]))
    # hierarchy table
    def grp(h, names):
        tot = [0, 0, 0, 0]
        for c in h["__children__"]:
            if c["depth"] == 1 and c["name"] in names:
                tot[0] += c["le"]; tot[1] += c["regs"]; tot[2] += c["mult"]; tot[3] += c["mem"]
        return tot
    groups = [("SVM core", ["g_parallel.u_core", "g_shared.u_core"]), ("UART RX + frame parser", ["u_rx", "u_parser"]),
              ("UART TX + response sender", ["u_tx", "u_sender"]), ("infer_ctrl", ["u_ctrl"]),
              ("self-test (bist_ctrl, bist_rom, bin2dec)", ["u_bist", "u_brom", "u_dec"]),
              ("ROM demo, keys, sync, reset", ["u_rom", "u_key1", "u_sw", "u_rst"]),
              ("7-segment decoders", ["u_hex0", "u_hex1", "u_hex2", "u_hex3"])]
    hrows = [["Block", "Parallel: LE / reg / mult / mem bits", "Shared: LE / reg / mult / mem bits"]]
    for label, names in groups:
        a, b = grp(hp, names), grp(hs, names)
        hrows.append([label, "%d / %d / %d / %d" % tuple(a), "%d / %d / %d / %d" % tuple(b)])
    hrows.append(["top-level glue", "%d / - / - / -" % hp["__top__"]["own"], "%d / - / - / -" % hs["__top__"]["own"]])
    hrows.append(["**Total**", "%d / %d" % (hp["__top__"]["le"], hp["__top__"]["regs"]),
                  "%d / %d" % (hs["__top__"]["le"], hs["__top__"]["regs"])])
    d.table(hrows, [2.8, 2.7, 2.7], caption="Resources per block (Fitter, Resource Utilization by Entity)",
            font_size=17)
    core_p, core_s = child(hp, "g_parallel.u_core"), child(hs, "g_shared.u_core")
    d.p("The core is %d of %d LEs in the parallel image and %d of %d in the shared image. The parallel core uses "
        "no embedded multiplier: every one of its twelve products has a constant weight, so synthesis builds it "
        "from shifts and additions in logic elements. The shared core multiplies by a weight that changes every "
        "cycle and therefore uses four 18x18 multipliers (8 9-bit elements). The self-test ROM is placed in "
        "2 M9K blocks (11,008 bits)." % (core_p["le"], hp["__top__"]["le"], core_s["le"], hs["__top__"]["le"]))
    d.figure(FIG / "fig_board_resources.png", "Board images of the two design revisions, compiled with the same "
             "tool and constraints", 6.3)
    d.h(2, "8.3. Comparison of the two revisions")
    rp_core = child(hrp, "gen_parallel.u_core")
    rs_core = child(hrs, "gen_shared4.u_core")
    d.table([
        ["Build", "Tool and constraints", "LE", "Registers", "9-bit mult.", "Core LE (reg)", "Fmax (Slow 85C)"],
        ["Initial, parallel", "Quartus 25.1std, its own constraints (2 ns I/O delays)",
         f"{pkg_p['fit']['total_les']:,}", str(pkg_p["fit"]["total_registers"]), str(pkg_p["fit"]["embedded_mult_9bit"]),
         "%d (%d)" % (pkg_p["hierarchy"]["svm_core"]["les"], pkg_p["hierarchy"]["svm_core"]["regs"]),
         "%.2f MHz" % pkg_p["timing"]["slow_85c_fmax_mhz"]],
        ["Initial, shared (II 6)", "same", f"{pkg_s['fit']['total_les']:,}", str(pkg_s["fit"]["total_registers"]),
         str(pkg_s["fit"]["embedded_mult_9bit"]),
         "%d (%d)" % (pkg_s["hierarchy"]["svm_core"]["les"], pkg_s["hierarchy"]["svm_core"]["regs"]),
         "%.2f MHz" % pkg_s["timing"]["slow_85c_fmax_mhz"]],
        ["Initial, parallel", "Quartus 20.1.1, constraints of Section 8.1", q["ref_parallel"]["le"],
         q["ref_parallel"]["regs"], q["ref_parallel"]["mult"], "%d (%d)" % (rp_core["le"], rp_core["regs"]),
         q["ref_parallel"]["fmax"]],
        ["Initial, shared (II 6)", "same", q["ref_shared4"]["le"], q["ref_shared4"]["regs"],
         q["ref_shared4"]["mult"], "%d (%d)" % (rs_core["le"], rs_core["regs"]), q["ref_shared4"]["fmax"]],
        ["Final, parallel", "Quartus 20.1.1, constraints of Section 8.1", q["iris_parallel"]["le"],
         q["iris_parallel"]["regs"], q["iris_parallel"]["mult"], "%d (%d)" % (core_p["le"], core_p["regs"]),
         q["iris_parallel"]["fmax"]],
        ["Final, shared (II 3)", "same", q["iris_shared"]["le"], q["iris_shared"]["regs"],
         q["iris_shared"]["mult"], "%d (%d)" % (core_s["le"], core_s["regs"]), q["iris_shared"]["fmax"]],
    ], [1.6, 2.4, 0.7, 0.8, 0.7, 1.0, 1.0], caption="Initial and final version", font_size=16)
    d.p("Under the same tool and constraints the two revisions are close in size: the parallel cores differ by "
        "%d LEs, and the shared cores use the same %d LEs and 8 multiplier elements although the final version accepts a sample "
        "every 3 cycles instead of 6 (%d instead of %d registers), which doubles the throughput of the shared core "
        "at no cost in logic. The whole images are %s and %s LEs for the final version against %s and %s for the initial one, so the modular "
        "structure did not cost area." % (
            abs(rp_core["le"] - core_p["le"]), core_s["le"], core_s["regs"], rs_core["regs"],
            q["iris_parallel"]["le"], q["iris_shared"]["le"], q["ref_parallel"]["le"], q["ref_shared4"]["le"]))
    cp_pkg = D.critical_path("ref_parallel_pkgsdc")
    d.p("The Fmax of about 54 MHz of the initial build flow is set by its constraints, not by its core. Compiling "
        "the initial parallel RTL with its own constraints in Quartus 20.1.1 gives %s, and the worst path then "
        "runs from the self-test score register `%s` through the decimal conversion and the 7-segment decoder to "
        "the output pin `%s` (slack %s ns, data delay %s ns): the 2 ns output delay is applied to a display that a "
        "person reads. With the false-path constraints of Section 8.1, the same RTL reaches %s and its worst path "
        "is inside the core." % (q["ref_parallel_pkgsdc"]["fmax"], cp_pkg["frm"].split("|")[-1], cp_pkg["to"],
                                 cp_pkg["slack"], cp_pkg["delay"], q["ref_parallel"]["fmax"]))
    d.h(2, "8.4. Architecture and word-length comparison")
    d.figure(FIG / "fig_core_sweep.png", "Core-level comparison of architecture and word length", 6.3)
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
    ], [1.3, 1.1, 1.0, 1.0, 0.9, 1.6, 1.5], caption="Core-only results (virtual pins, same constraint)",
       font_size=17)
    d.p("Observations, with every other factor unchanged:")
    d.bullets([
        "At Q4.12 the shared core needs %s LEs against %s for the parallel core (%.1fx fewer) at one third of the "
        "throughput." % (q["core_sh_q4_12"]["le"], q["core_par_q4_12"]["le"],
                        int(q["core_par_q4_12"]["le"].replace(",", "")) / int(q["core_sh_q4_12"]["le"].replace(",", ""))),
        "Overlapping samples in the shared core (II 4 to 3) raises throughput by 33 % with the same LEs and registers.",
        "The comparison is \"twelve constant multipliers in logic, II 1\" against \"four embedded multipliers, II 3\", "
        "not \"twelve against four multipliers\": the parallel core uses no embedded multiplier at any width.",
        "The logic of the parallel core grows roughly with the square of the word length (%s, %s, %s LEs for 8, 12, "
        "16 bits), as expected for multipliers built from logic." % (q["core_par_q4_4"]["le"], q["core_par_q4_8"]["le"],
                                                                    q["core_par_q4_12"]["le"]),
        "All three formats give the same 142/150 labels as the floating-point model (0 labels changed); the "
        "smallest gap between the best and second-best float score is 0.0235, while one score LSB is 0.0039 in "
        "Q4.4. Q4.12 is used on the board for its margin; with other coefficients the narrower formats must be "
        "re-checked.",
    ])
    d.h(2, "8.5. On-board results")
    d.p("Both architectures were programmed into the DE2i-150 over JTAG; the programmer reports device %s with "
        "JTAG ID %s and a successful configuration. The PC communicates with the board through a CP210x "
        "USB-to-UART adapter on header JP3 at 115200 8N1 and uses the team's PC program for the classification "
        "runs and a script for the robustness runs. The board images were those of the initial version; since the "
        "final version produces identical outputs at every board pin (Section 7.5), the results apply to both."
        % (prog_p["device"].split("@")[0], prog_p["jtag"]))
    d.h(3, "8.5.1. Classification over the full data set")
    cmet = par["classification_metrics"]["per_class"]
    d.figure(FIG / "fig_board_confusion.png", "Confusion matrices returned by the board for all 150 samples", 5.6, label="confusion")
    d.table([
        ["Class", "Precision", "Recall", "F1", "Samples"],
        *[[c["class_name"].lower(), "%.4f" % c["precision"], "%.4f" % c["recall"], "%.4f" % c["f1"], str(c["support"])]
          for c in cmet],
        ["Macro average", "", "", "%.4f" % par["classification_metrics"]["macro_f1"], "150"],
    ], [1.8, 1.4, 1.4, 1.4, 1.2], caption="Per-class metrics measured on the board (identical for both cores)")
    d.p("Both cores returned %d correct answers out of 150 (%.2f %%) and %d answers that differ from the Q4.12 "
        "integer model of the PC program, with a measured core latency of %d and %d cycles (%d and %d ns at 50 MHz). "
        "The eight errors are the same for both cores and match the floating-point model: five versicolor samples "
        "classified as virginica and three virginica as versicolor (Figure {F:confusion}). Setosa is separated perfectly. "
        "The 150 samples include the 120 training samples, so 94.67 %% is not an independent test accuracy; on "
        "the 30 held-out samples the model gives 27/30." % (
            par["labeled_correct"], par["accuracy_pct"], par["rtl_mismatches"] + sh["rtl_mismatches"],
            int(par["mean_core_latency_cycles"]), int(sh["mean_core_latency_cycles"]),
            int(par["mean_core_latency_ns"]), int(sh["mean_core_latency_ns"])))
    d.figure(FIG / "fig_petal_scatter.png", "Classes returned by the board in the petal plane; circles mark the "
             "eight errors", 5.2)
    d.h(3, "8.5.2. Robustness of the link")
    d.p("A scripted run sent, for each core, the data set three times, 1,005 fixed-point vectors (5 directed "
        "extremes such as -32768 and 32767 in all features, and 1,000 random vectors from a fixed seed), three "
        "corrupted-frame cases and three port reconnections. Every answer was compared with the PC program's "
        "Q4.12 model and every latency byte with the expected value.")
    d.table([
        ["Item", "Parallel", "Shared"],
        ["Valid transactions", str(raw_p["n"]), str(raw_s["n"])],
        ["Answers different from the Q4.12 model", str(raw_p["mismatch"]), str(raw_s["mismatch"])],
        ["Latency byte (cycles)", ", ".join(map(str, raw_p["lat"])), ", ".join(map(str, raw_s["lat"]))],
        ["Data set repeated 3 times", "142/150 each time", "142/150 each time"],
        ["Bad checksum / partial frame / noise bytes", "no answer; next frame correct", "no answer; next frame correct"],
        ["Verdict", rob_p["verdict"], rob_s["verdict"]],
    ], [3.2, 2.4, 2.4], caption="Board robustness run")
    d.h(3, "8.5.3. Latency and round-trip time")
    d.figure(FIG / "fig_board_rtt.png", "Distribution of the PC round-trip time measured on the board", 6.0)
    d.table([
        ["Quantity", "Parallel", "Shared"],
        ["Core latency (on chip, measured)", "3 cycles = 60 ns", "6 cycles = 120 ns"],
        ["UART wire time, 14 bytes at 115200", "1.215 ms", "1.215 ms"],
        ["PC round trip, 150-sample run: min / median / p95 / max",
         "%.3f / %.3f / %.3f / %.3f ms" % (par["rtt_stats"]["min_ms"], par["rtt_stats"]["p50_ms"], par["rtt_stats"]["p95_ms"], par["rtt_stats"]["max_ms"]),
         "%.3f / %.3f / %.3f / %.3f ms" % (sh["rtt_stats"]["min_ms"], sh["rtt_stats"]["p50_ms"], sh["rtt_stats"]["p95_ms"], sh["rtt_stats"]["max_ms"])],
        ["PC round trip, robustness run: median / mean / max",
         "%.3f / %.3f / %.1f ms" % (raw_p["rtt_med"], raw_p["rtt_mean"], raw_p["rtt_max"]),
         "%.3f / %.3f / %.1f ms" % (raw_s["rtt_med"], raw_s["rtt_mean"], raw_s["rtt_max"])],
        ["Requests slower than 5 ms (robustness run)", "%d of %d" % (raw_p["over5"], raw_p["n"]),
         "%d of %d" % (raw_s["over5"], raw_s["n"])],
    ], [3.4, 2.3, 2.6], caption="Latency budget measured on the board", font_size=18)
    d.p("The round trip is never shorter than about 1.5 ms, while the core needs 60 or 120 ns: more than 99.99 % of the time "
        "per request is spent in the serial link, the USB adapter and the operating system. The few requests above "
        "5 ms come from the PC side (scheduling, USB polling); the distribution of the fast requests is the same "
        "for both cores. The architecture therefore does not change the end-to-end rate of this demonstration; "
        "it matters when samples arrive faster than one per cycle, for example from an on-chip sensor interface.")
    d.h(3, "8.5.4. Stand-alone and self-test modes")
    d.p("The stand-alone ROM mode and the on-chip self-test are verified in simulation: the system testbench "
        "checks all 8 ROM samples and both sweeps (P142 with LEDR = 150, P027 with LEDR = 30, L-03 / L-06), and the "
        "lockstep test shows the same displays as the initial version at every checkpoint. The self-test feeds the same 150 samples "
        "through the same core as the PC runs above, so its expected score of 142 agrees with the board "
        "measurements of Section 8.5.1.")
    d.h(2, "8.6. Discussion")
    d.bullets([
        "**Accuracy** is limited by the linear model, not by the hardware: float, Q4.4, Q4.8 and Q4.12 give the same "
        "labels, and the board returned exactly the fixed-point labels.",
        "**Architecture:** the shared core saves about 60 % of the core logic at Q4.12 for one third of the "
        "throughput; either core is far faster than the 115200-baud link.",
        "**Verification:** the integer model, the scoreboard, the mutation check and the lockstep comparison together "
        "make every claim of equality testable; the initially missed injected bug of Section 7.6 shows why checking only the output "
        "class is not enough.",
        "**Limitations:** the 94.67 % accuracy includes the training samples (27/30 on the held-out set); the "
        "stand-alone and self-test modes are verified in simulation; power figures are tool estimates, not "
        "measurements.",
    ])

    # ============================================================ conclusion
    d.h(1, "Conclusion")
    d.p("We trained, quantized and implemented a three-class linear SVM classifier for the Iris data set on a "
        "Terasic DE2i-150 board. On the software side, a reproducible split, a documented training configuration "
        "and a margin analysis show that the 16-bit fixed-point model cannot change any floating-point label; "
        "coefficients, ROM contents and test vectors are generated by script, and a PC program drives the board "
        "and checks every answer against a bit-exact model. The RTL is split into small Verilog-2001 modules with two-process state machines, "
        "exact signed fixed-point arithmetic and two interchangeable cores: a parallel core (latency 3, one sample "
        "per cycle) and a shared core that reuses four multipliers (latency 6, one sample every 3 cycles). Every "
        "module has a self-checking testbench; the cores match an integer model bit for bit in three word lengths, "
        "all 46 injected bugs are detected, and a lockstep simulation shows that the board-level behaviour is "
        "identical to that of the build run on the board.")
    d.p("On the board, both cores classified all 150 samples with 142 correct answers and no difference from the "
        "fixed-point model over %d transactions per core. The core needs 60 or 120 ns per sample, while the PC round "
        "trip is about 2 ms, dominated by the serial link." % raw_p["n"])
    d.p("Future work: reduce the twelve multiplications to eight by computing score differences, replace the "
        "constant multipliers by shift-and-add networks, and add a pipeline stage before the argmax (the current "
        "critical path), each evaluated with before/after measurements; and extend the board interface to stream "
        "samples faster than the serial link allows.")

    # ============================================================ references
    d.h(1, "References")
    refs = [
        "Terasic, *DE2i-150 FPGA System User Manual*, 21 April 2016.",
        "R. A. Fisher, \"Iris,\" UCI Machine Learning Repository, 1936. doi:10.24432/C56C76.",
        "scikit-learn developers, \"sklearn.svm.LinearSVC,\" scikit-learn 1.9.1 documentation.",
        "\"FPGA-Accelerated ECG Analysis: Narrative Review of Signal Processing, ML/DL Models, and Design "
        "Optimizations,\" *Electronics*, doi:10.3390/electronics15020301.",
        "\"A Low-Resource Hardware Design for Bearing Fault Detection Using Support Vector Machines,\" *IEEE Access*, "
        "doi:10.1109/ACCESS.2026.3666778.",
        "\"Embedded Hardware-Efficient FPGA Architecture for SVM Learning and Inference,\" *IEEE Access*, "
        "doi:10.1109/ACCESS.2025.3562453.",
        "M. A. Mansoori and M. R. Casu, \"HLS-based dataflow hardware architecture for Support Vector Machine in "
        "FPGA,\" in *Proc. IEEE Int. Symp. Circuits and Systems (ISCAS)*, 2022, pp. 41-45.",
        "\"Real-Time Radar-Based Hand Motion Recognition on FPGA Using a Hybrid Deep Learning Model,\" *Sensors*, "
        "doi:10.3390/s26010172.",
        "\"Enhancing crop yield classification with SVM implementation on PYNQ Z2 for improved execution speed and "
        "efficient resource utilization,\" *Scientific Reports*, doi:10.1038/s41598-026-47986-6.",
        "\"Low-Power FPGA Implementation of Twin Support Vector Machine-Based Epileptic Seizure Detection "
        "Algorithm,\" *IEEE Trans. VLSI Systems*, doi:10.1109/TVLSI.2026.3713542.",
        "F. Afentaki et al., \"Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal "
        "Wearables,\" ISLPED 2025, arXiv:2508.19661.",
        "P. Mukherji, S. Rajput, V. Mudaliar, \"A novel accelerated sparse Support Vector Machine (AS-SVM) algorithm "
        "for binary classification of DNA sequences,\" *Franklin Open*, vol. 13, 100427, 2025.",
        "A. El Bouazzaoui, A. Hadjoudja, O. Mouhib, N. Cherkaoui, \"FPGA-based ML adaptive accelerator: A partial "
        "reconfiguration approach for optimized ML accelerator utilization,\" *Array*, vol. 21, 100337, 2024.",
        "Aakash5014, svm-accelerator-on-fpga, GitHub repository.",
        "GauravSingh789, Cascaded-SVM-on-FPGA, GitHub repository.",
        "Ad1thh, Pesticide Detection using SVM, GitHub repository.",
        "floAfentaki, EDA-Driven-ML-Circuits-for-Flexible-Electronics, GitHub repository.",
        "MohamedhaysamECE, SVM-Acceleration-on-ZCU102-FPGA, GitHub repository.",
        "aarav18, svm-fpga-opt, GitHub repository.",
        "custom-computing-ic, SVM, GitHub repository.",
        "cam-n, human-detection-hog-svm, GitHub repository; V.-C. Nguyen, H.-T.-D. Le, H.-T. Huynh, arXiv:2205.02689.",
        "scikit-learn, scikit-learn, GitHub repository (version 1.9.1).",
        "C.-C. Chang, C.-J. Lin, LIBSVM (cjlin1/libsvm), version 3.37.",
        "AMD, *DPUCZDX8G for Zynq UltraScale+ MPSoCs Product Guide*, PG338 v4.1, 2023.",
        "Microchip, VectorBlox Accelerator SDK 3.2, github.com/Microchip-Vectorblox/VectorBlox-SDK.",
        "Lattice Semiconductor, sensAI solution stack, product web page.",
        "Efinix, TinyML Platform, github.com/Efinix-Inc/tinyml.",
        "MathWorks, ClassificationSVM Predict block documentation.",
    ]
    for i, r in enumerate(refs, 1):
        for m in re.findall(r"\[\[(.+?)\]\]", r):
            d.note_todo("reference [%d]: %s" % (i, m))
        from docx_writer import inline
        d.raw('<w:p><w:pPr><w:pStyle w:val="RefItem"/></w:pPr>%s%s</w:p>' % (run("[%d]\t" % i), inline(r)))

    # ============================================================ appendix
    d.h(1, "Appendix A: Tools and Board Set-up")
    d.table([
        ["Tool", "Version", "Use"],
        ["Quartus Prime Lite", "20.1.1 Build 720", "synthesis, fitting, timing analysis, power estimate, programming"],
        ["ModelSim Intel FPGA Starter Edition", "2020.1", "all simulations"],
        ["Python", "3.13", "data generator, integer reference model, regression, mutation and figures"],
        ["scikit-learn / NumPy", "1.9.1 / 2.5.5", "training and audit of the model"],
        ["Device", "EP4CGX150DF31C7", "Cyclone IV GX on the Terasic DE2i-150"],
    ], [2.4, 1.6, 4.2], caption="Tools and versions")
    d.p("Board set-up for the PC mode:")
    d.numbered([
        "Set SW19 to RUN and program the image of the chosen architecture through the on-board USB-Blaster "
        "(JTAG mode).",
        "Wire a USB-to-UART TTL 3.3 V adapter to header JP3: pin 1 (GPIO[0]) to the adapter TXD, pin 2 (GPIO[1]) "
        "to the adapter RXD, pin 12 to GND. Do not connect the adapter supply and do not use pin 11 (5 V).",
        "Set SW4 = 0 and SW0 = 0 (PC mode) and press KEY0 once.",
        "Start the PC program, select the adapter's COM port at 115200 8N1 and send the data set.",
    ])
    d.p("Stand-alone mode: SW4 = 0, SW0 = 1, choose a sample with SW[3:1] and press KEY1. Self-test: SW4 = 1, "
        "SW5 = 0 (150 samples) or 1 (30 samples), press KEY1; SW3 = 1 shows the measured core latency.")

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
    start = next(i for i, ls in enumerate(lines) if "FOREWORD" in ls)

    def find(pred, cursor):
        for i in range(cursor, len(lines)):
            if any(pred(l) for l in lines[i]):
                return i
        raise ValueError("not found in the layout")

    out = {"toc": [], "fig": [], "tab": []}
    cur = start
    for _, text in d.toc_entries:
        cur = find(lambda l, t=text: l == t, cur)
        out["toc"].append(labels[cur])
    for key, entries, word in (("fig", d.fig_entries, "Figure"), ("tab", d.tab_entries, "Table")):
        cur = start
        for n in range(1, len(entries) + 1):
            cur = find(lambda l, p="%s %d. " % (word, n): l.startswith(p), cur)
            out[key].append(labels[cur])
    out["n_pages"] = len(lines)
    return out


def write_gaps():
    text = """# Báo cáo: những thiếu sót còn lại

Báo cáo `report/project_report/iris_svm_fpga_report.docx` đã hoàn chỉnh: không còn chỗ trống hay phần tô vàng, không trỏ tới
file nào trong dự án, mở bằng Word không bị hỏi cập nhật trường. Dưới đây là những điểm báo cáo **không** có hoặc
chỉ có một phần, để Phong biết trước khi nộp và khi bị hỏi.

## 1. Kết quả trên board
1. Số đo trên board (mục 8.5) lấy từ file nạp của **phiên bản đầu (initial version)**, tức gói `reference/iris_svm_de2i_150_last_run`.
   File nạp của bản cuối (final version, `build/quartus/sof/iris_*.sof`) chưa từng chạy trên board. Báo cáo ghi một câu ở 8.5:
   "board images were those of the initial version; ... the results apply to both", dựa trên mô phỏng lockstep
   (mục 7.5: mọi LED, HEX và byte UART giống hệt). Nếu thầy hỏi, đây là câu trả lời; muốn bỏ câu đó thì sửa
   `report/project_report/build_report.py`, nhưng khi đó báo cáo sẽ ngầm nói bản cuối đã chạy trên board, điều này không đúng.
2. Chế độ ROM độc lập và tự kiểm tra (BIST, "P142") chưa thao tác trên board, chỉ kiểm chứng bằng mô phỏng.
   Báo cáo ghi "verified in simulation".
3. Không có ảnh chụp board, ảnh HEX hay ảnh màn hình chương trình PC. Hai video có trong `result/Video demo/`
   nhưng máy không có ffmpeg nên chưa cắt được khung hình.
4. Thông lượng của core shared (II 3) chỉ đo trong mô phỏng. Trên board không đo được II vì UART là nút cổ chai,
   và board chạy bản đầu (II 6).

## 2. Khảo sát (chương 2)
5. Dòng 1-7 của bảng bài báo và bảng repo lấy nguyên từ báo cáo nhóm cũ, chưa đối chiếu lại nguồn. Với từng mục,
   yêu cầu của thầy gồm 5 ý (kiến trúc phần cứng, số liệu có nguồn, ưu điểm, nhược điểm, bài học); các bảng hiện
   chỉ có đặc điểm, số liệu và khoảng trống nghiên cứu. Bài 9 và 10 chỉ đọc được tóm tắt (đã ghi trong báo cáo).
6. Tài liệu tham khảo [4]-[10] chỉ có tên bài và DOI, chưa có tên tác giả; [26] (Lattice) chỉ là trang web.
6b. Báo cáo công khai nên đã bỏ: bảng gắn cú pháp với slide bài giảng (mục 6.8 cũ), mọi số slide, tài liệu
   tham khảo slide bài giảng, mã yêu cầu FR/NFR, tên testbench, nhãn ca kiểm thử T1-T11, tên lỗi cố ý, ký hiệu R1/R2.
   Bảng gắn cú pháp với slide vẫn ở `notes/05_slide_mapping.md` để dùng khi vấn đáp.

## 3. Số liệu và cách diễn giải
7. Độ chính xác 94,67 % (142/150) gồm cả 120 mẫu huấn luyện; trên tập test 30 mẫu là 27/30. Báo cáo đã ghi rõ.
8. Công suất là ước lượng của Power Analyzer (không có dữ liệu chuyển mạch), không phải đo.
9. Phần mô hình (chương 5): script huấn luyện gốc (`ml/train_and_export.py`) không có trong gói của nhóm. Cấu hình
   huấn luyện trong báo cáo (bảng "Training configuration") là cấu hình mình tìm lại được bằng cách huấn luyện lại
   (`model/standard/ml_report_data.py`): tái tạo đúng 45/45 hệ số, nên mô tả là đúng, nhưng Vũ nên xác nhận đây đúng là
   cấu hình đã dùng. Kiểm định chéo C (bảng "Effect of the regularization constant") do mình chạy để phân tích độ
   nhạy, không phải cách nhóm đã chọn C; báo cáo ghi rõ C = 1 là mặc định.
9b. Q4.4 và Q4.8 giữ đủ nhãn trên 150 mẫu nhưng không có bảo đảm (sai số điểm lớn hơn khoảng cách nhỏ nhất);
   chỉ Q4.12 có bảo đảm. Báo cáo đã ghi rõ.
10. Fmax của top giảm từ 107 MHz (top cũ, trước khi đổi giao diện) xuống 73 MHz; đường tới hạn là phép so sánh
    36 bit trong `argmax3`. Báo cáo chỉ nêu số cuối và đường tới hạn.

## 4. Hình thức
11. Mục lục, danh mục bảng và hình có số trang tính theo bản dàn trang của LibreOffice. Nếu Word dàn trang khác
    một chút, chuột phải vào mục lục, chọn Update Field, rồi Update page numbers only (làm tương tự cho hai danh mục).
12. Phân công (bảng 1) giữ nguyên như ban đầu. Bảng kế hoạch tuần ghi trạng thái "Completed"; slide và buổi tập
    thuyết trình không được nhắc.
13. FOREWORD dùng tên học phần theo Template ("Digital System Design with Verilog HDL"), không ghi mã học phần.
    Số nhóm (Group 47, theo tên file PDF cũ) không ghi ở trang bìa vì Template không có ô này.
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
