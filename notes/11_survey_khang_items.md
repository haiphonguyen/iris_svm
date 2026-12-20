# 11. Khảo sát các mục trước đây giao cho Khang: bài báo 8-10, repo 8-10, nền tảng 7-10, sản phẩm thương mại

Ngày kiểm tra nguồn: 2026-12-15. Người thực hiện: Claude Code, hỗ trợ Phong. Phong cần đọc lại và tự trình bày được trước khi đưa vào báo cáo.

## 0. Phạm vi, phương pháp, quy ước

**Phạm vi.** Các dòng của báo cáo `docs/project_report.pdf`:
- Bảng 2.1 (tr. 5-6), bài báo 8, 9, 10.
- Bảng 2.2 (tr. 8), repo 8, 9, 10.
- Bảng 2.3 (tr. 9), nền tảng 7, 8, 9, 10, cùng đoạn "Selected platform" ngay dưới bảng.
- Mục mới: sản phẩm thương mại (IP core, bộ tăng tốc suy luận), vì báo cáo hiện mới khảo sát board.

**Phương pháp.**
- Bài báo: đọc trang nhà xuất bản, arXiv, Crossref, OpenAlex, Semantic Scholar. Bài 8 đọc được toàn văn (arXiv PDF). Bài 9 và 10 là bài open access của Elsevier, nhưng trang ScienceDirect trả HTTP 403 với công cụ tự động, nên **chỉ đối chiếu được phần tóm tắt** (lấy qua OpenAlex).
- Repo: **không tải lại, không build**. Chỉ đọc bằng chứng có sẵn `reference/week2/WEEK2_EVIDENCE.md` (mục repo-08, repo-09, repo-10, sanity-iris-ovr, mục 5, mục 6) và đọc file trong `reference/week2/repos/08-*`, `09-*`, `10-*`.
- Nền tảng: DE2i-150 lấy từ manual Terasic trong máy (`docs/de2i_150_manual.pdf`, bản ngày 21/4/2016, số trang in trùng số trang PDF). Tài nguyên chip lấy từ handbook Altera Cyclone IV và data sheet DS190 của Xilinx Zynq-7000. Trang reference của Digilent trả 403, nên dùng bản in của chính trang đó do bên thứ ba lưu (ghi rõ ở từng chỗ).
- Sản phẩm thương mại: chỉ giữ những gì đọc được từ trang hoặc repo GitHub chính thức của hãng.

**Quy ước nhãn trong file này.**
- **[TG]**: số liệu do tác giả hoặc hãng công bố. Nhóm chưa tự đo.
- **[W2]**: nhóm đã chạy thật trong đợt kiểm tra tuần 2, có log trong `reference/week2/logs/` (theo `WEEK2_EVIDENCE.md`).
- **[ĐỌC]**: nhóm tự đọc code hoặc tài liệu gốc để rút ra, không chạy.
- **chưa xác minh**: không mở được nguồn gốc. Có ghi lý do.
- Số liệu phần cứng của dự án mình (LE, bộ nhân, Fmax, công suất ước lượng) đã đo bằng Quartus và nằm ở `06_results.md`; file này không lặp lại. Kết quả trên board vẫn là **CHỜ BOARD**.

---

## 1. Bài báo (Bảng 2.1, mục 8-10)

### 1.1 Bài 8: Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal Wearables

F. Afentaki, S. S. R. Nakkilla, K. Balaskas, P. C. Lozano Duarte, S. Jiang, G. Zervakis, F. Firouzi, K. Chakrabarty, M. B. Tahoori. Được nhận đăng tại ISLPED 2025. arXiv:2508.19661v1 (27/8/2025): https://arxiv.org/abs/2508.19661. **Đã đọc toàn văn PDF (7 trang).**

**Kiến trúc phần cứng [ĐỌC]**
- Không phải FPGA. Đây là mạch số **bespoke** cho điện tử dẻo: transistor màng mỏng IGZO, công nghệ FlexIC, thư viện cell tự xây trên PDK PragmatIC FlexIC "Helvellyn 2.1.0", chạy ở 1 V (tr. 2 và tr. 4).
- Bộ phân loại là mạch **song song hoàn toàn, hệ số nối cứng** (hằng số). SVM tuyến tính được tính như tổng có trọng số, mỗi lớp một tổng riêng (tr. 2).
- Verilog sinh tự động từ template Python sang Verilog. Tổng hợp bằng Synopsys Design Compiler S-2021.06, mô phỏng bằng VCS T-2022.06, phân tích bằng PrimeTime T-2022.03 (tr. 4).
- Thiết kế ở tần số 2 kHz (tr. 5). Bài viết là "clock period of 2kHz".
- Không gian khám phá: 3 thuật toán (SVM, MLP, DT) × 3 cách chọn đặc trưng (DISR, Fisher, JMI) × độ chính xác hệ số 4/6/8/10 bit × mức pruning cho MLP. Tổng cộng hơn 1200 bộ phân loại (tóm tắt và tr. 3, tr. 5). SVM chỉ dùng kernel tuyến tính để tránh chi phí phần cứng (tr. 3).
- Mã nguồn: https://github.com/floAfentaki/EDA-Driven-ML-Circuits-for-Flexible-Electronics (chú thích 1, tr. 1). Đây chính là repo 4 trong Bảng 2.2.

**Số liệu (có nguồn)**: Bảng II, tr. 6, cột WESAD SVM [TG]

| Chỉ số | Giá trị | Ghi chú |
|---|---|---|
| Chọn đặc trưng | DISR | |
| Số đặc trưng | 25 | |
| Độ chính xác hệ số (Precision) | 10 bit | |
| Accuracy | 85 % | |
| F1 | 85 % | |
| Diện tích | 0,021 cm² | công nghệ dẻo, không so được với FPGA |
| Công suất | 0,12 mW | |
| Latency | 0,7 ms | ở 2 kHz |
| Năng lượng | 0,08 µJ | mỗi lần suy luận |

- Cùng bảng, WESAD: MLP1 và DT đều đạt 94 %. AffectiveROAD SVM đạt 65 %. Vậy câu "94 % là của MLP/DT, không phải SVM" trong báo cáo là đúng.
- Kết quả tốt nhất về phần cứng là DT: khoảng 9 µW, 0,2 mm² (tr. 2, mục đóng góp 3, và tr. 6).
- Kết luận định tính (tr. 5): giảm độ chính xác làm SVM và DT tụt accuracy nhiều hơn MLP, "of 2% on average".
- Lỗi nhỏ trong chính bài, chỉ ghi nhận: tr. 6 viết "Both DTs and SVMs consume less than 0.1 mW" cho AffectiveROAD, trong khi Bảng II ghi SVM AffectiveROAD 0,19 mW.

**Ưu điểm**
- Khám phá hệ thống cả thuật toán lẫn độ rộng bit, có đường Pareto accuracy-công suất.
- Mạch hệ số hằng số nên rất nhỏ.
- Có công bố mã nguồn.

**Nhược điểm**
- Công nghệ dẻo, tần số kHz. Diện tích và công suất không chuyển sang Cyclone IV được.
- Repo đi kèm không có testbench hay vector cho phần SVM. Week2 ghi repo-04 là PARTIAL vì "SVM design folders ship no testbench or vectors" [W2].
- Không có so sánh "dùng chung bộ nhân" vì mọi thiết kế đều song song hoàn toàn.

**Bài học / cải tiến cho nhóm**
1. **Quét độ rộng bit có hệ thống.** Làm như bài: chạy 8/12/16 bit (có thể thêm 6 và 10), mỗi mức ghi accuracy trên 30 mẫu test và 150 mẫu, cùng số LE, số 9-bit multiplier element, Fmax. Bài cho thấy SVM nhạy với giảm bit hơn MLP, nên phải đo lại với hệ số của Vũ, không suy từ hệ số tham khảo.
2. **Hệ số hằng số.** Bài nối cứng hệ số nên công cụ tổng hợp rút gọn được phép nhân. Trên Quartus cũng vậy: phép nhân với hằng số có thể bị chuyển thành logic. Phải đọc Fitter report để biết thật sự dùng bao nhiêu bộ nhân (đúng quy tắc trong CLAUDE.md).
3. **Thước đo chung.** Bài báo cáo cả latency lẫn năng lượng mỗi lần suy luận. Nhóm nên báo latency (chu kỳ), II, Fmax và công suất ước lượng của Quartus Power Analyzer (ghi rõ là ước lượng).

### 1.2 Bài 9: A novel accelerated sparse Support Vector Machine (AS-SVM) algorithm for binary classification of DNA sequences

P. Mukherji, S. Rajput, V. Mudaliar. *Franklin Open*, tập 13, bài 100427, 12/2025. DOI: https://doi.org/10.1016/j.fraope.2025.100427. Open access CC BY 4.0 (theo Crossref và Semantic Scholar). **Chỉ đọc được tóm tắt**: ScienceDirect trả HTTP 403 cho cả trang bài và PDF. Tóm tắt lấy từ OpenAlex: https://api.openalex.org/works/https://doi.org/10.1016/j.fraope.2025.100427

**Kiến trúc phần cứng (theo tóm tắt) [TG]**
- SVM thưa (sparse): tận dụng độ thưa của mô hình để giảm bộ nhớ và phép tính.
- Chỉ tăng tốc pha suy luận trên FPGA, dùng xử lý song song.
- Đích: Xilinx UltraScale+ ZCU102. Phân loại nhị phân chuỗi DNA.
- Chi tiết datapath, kiểu số, cách lập lịch: **chưa xác minh** (không đọc được toàn văn).

**Số liệu (có nguồn)**: tất cả trong tóm tắt [TG]
- 132.33 MHz.
- LUT 0.86 %, BRAM 0 %, DSP 3.3 % trên ZCU102.
- Công suất 0.678 W.
- Tăng tốc "up to five orders of magnitude" so với CPU.
- Accuracy: tóm tắt chỉ viết "high accuracy", không có số. Một kết quả tìm kiếm thứ cấp có nhắc 82.59 %, nhưng **chưa xác minh**, không dùng.

**Ưu điểm**
- Tận dụng cấu trúc mô hình (thưa) để giảm phần cứng.
- Dùng rất ít tài nguyên. 0 % BRAM nghĩa là tham số không nằm trong block RAM.

**Nhược điểm**
- Chỉ nhị phân.
- Số liệu ở dạng phần trăm của một chip rất lớn, khó so với chip khác.
- Không rõ 0.678 W là công suất toàn chip hay chỉ phần lõi (chưa đọc được toàn văn).
- So sánh với CPU dễ phóng đại vì phụ thuộc phần mềm đối chứng.

**Bài học / cải tiến cho nhóm**
1. **Khai thác cấu trúc mô hình.** Ý tưởng "bỏ phép tính không cần" của AS-SVM tương ứng với hướng cải tiến giảm 12 phép nhân xuống 8 trong CLAUDE.md (dùng hiệu điểm số). Cũng có thể bỏ phép nhân khi hệ số lượng tử hóa bằng 0, nếu hệ số của Vũ có giá trị 0.
2. **Báo số tuyệt đối, không chỉ %.** Ghi "x / 149,760 LE", "y / 720 9-bit multiplier elements", kèm tên file báo cáo Quartus. Phần trăm trên chip lớn làm thiết kế trông nhỏ.
3. **Công suất phải ghi rõ phạm vi** (toàn chip, core dynamic, I/O) và ghi là ước lượng của công cụ.

### 1.3 Bài 10: FPGA-based ML adaptive accelerator: A partial reconfiguration approach for optimized ML accelerator utilization

A. El Bouazzaoui, A. Hadjoudja, O. Mouhib, N. Cherkaoui. *Array*, tập 21, bài 100337, 3/2024. DOI: https://doi.org/10.1016/j.array.2024.100337. Open access CC BY-NC-ND 4.0. **Chỉ đọc được tóm tắt** (ScienceDirect 403). Tóm tắt lấy qua OpenAlex: https://api.openalex.org/works/https://doi.org/10.1016/j.array.2024.100337

**Kiến trúc phần cứng (theo tóm tắt) [TG]**
- Kết hợp bộ tăng tốc phần cứng của 3 bộ phân loại: SVM, KNN, DNN. Không cần tổng diện tích của cả ba.
- Có một "Accelerator Selector" bằng phần cứng, dựa trên K-Nearest Centroid, chọn bộ phân loại phù hợp cho từng dữ liệu vào.
- Tên bài nói rõ dùng partial reconfiguration (PR).
- Board, device, công cụ, thời gian nạp lại cấu hình: **chưa xác minh**.
- Bài arXiv:2311.09516 của cùng nhóm tác giả là một nghiên cứu **khác** (chỉ gồm các biến thể mạng nơ-ron). Không dùng số của bài đó cho bài 10.

**Số liệu (có nguồn)** [TG, tóm tắt]
- Giảm tài nguyên "up to 45%" so với bản static.
- Accuracy tăng "up to 8%" so với bản phần mềm.
- Thử trên 4 bộ dữ liệu.
- Tài nguyên nào giảm 45 % (LUT, FF hay DSP) và trên dataset nào: **chưa xác minh**.

**Ưu điểm**
- Dùng chung vùng logic giữa các bộ phân loại khác nhau.
- Có bộ chọn tự động.
- Có số so sánh với bản static.

**Nhược điểm**
- PR có chi phí: thời gian nạp lại và độ phức tạp của luồng thiết kế.
- Tóm tắt không cho latency khi phải đổi bộ phân loại.
- Con số "up to" là giá trị tốt nhất, không phải trung bình.

**Bài học / cải tiến cho nhóm**
1. **Hai mức chia sẻ tài nguyên.** Bài 10 chia sẻ ở mức bộ phân loại (theo thời gian, nhờ PR). Kiến trúc shared-MAC của nhóm chia sẻ ở mức bộ nhân, trong cùng một mô hình, không phải nạp lại cấu hình. Đây là câu trả lời tốt khi thầy hỏi "sao không dùng PR?". Nhóm không dùng PR, và chưa kiểm tra Cyclone IV GX có hỗ trợ PR hay không.
2. **So sánh có đối chứng.** Bài so với "static implementation" trên cùng nền. Nhóm làm tương tự: parallel và shared cùng device, hệ số, vector, ràng buộc clock, mỗi lần đổi một yếu tố.
3. **Ghi đúng kiểu số "up to".** Khi báo cáo cải tiến của mình, ghi cả giá trị thấp nhất và cao nhất, không chỉ giá trị tốt nhất.

---

## 2. Repository (Bảng 2.2, mục 8-10)

### 2.1 Repo 8 (THAY THẾ): cam-n / human-detection-hog-svm

**Đây là repo thay thế, không phải repo báo cáo ghi.**
- Repo gốc `https://github.com/LolwahThamer/FBGA-Based_Support_Vector_Machine_Classifier` không còn tồn tại. Đo lại ngày 2026-11-19: `git ls-remote` thoát mã 128 "Repository not found", trang web HTTP 404 [W2, `logs/repo-08-original-link.log`].
- Người dùng cho phép thay ngày 2026-11-19.
- Repo thay thế: https://github.com/cam-n/human-detection-hog-svm, commit `a24c59ff908f60a302580f0a76aff627e1785722`, 102 file [W2, `logs/repo-08-clone.log`].
- Bài báo đi kèm: V.-C. Nguyen, H.-T.-D. Le, H.-T. Huynh, "Hardware System Implementation for Human Detection using HOG and SVM Algorithm", arXiv:2205.02689 (5/2022): https://arxiv.org/abs/2205.02689

**Kiến trúc / vai trò [ĐỌC]**
- Ảnh 130×66 → HOG (ô 8×8, khối 2×2, 9 bin, chuẩn hóa L2) → vector 3780 đặc trưng → SVM tuyến tính nhị phân. Tham số HOG lấy theo README.
- Verilog 31 file, 37 module. Có FPU số thực 32 bit (`FPU.v`, `fpu_norm.v`). Huấn luyện bằng MATLAB (`fitcsvm`).
- `SVMCLASSIFY.v` dùng **một bộ nhân và một bộ cộng số thực, chạy tuần tự**.
  - Trọng số đọc từ `TrainedDataMEM.txt` (3780 dòng hex IEEE-754) bằng `$readmemh` trong testbench.
  - Nhãn là bit dấu của tổng: `oHUMAN = ~sum[31]`.
- Phong cách RTL **không nên học theo**:
  - Bộ đếm chạy ở cả hai cạnh clock (`always @(posedge iClk or negedge iClk)`).
  - Tự tạo clock con (`clk`, `clk1`, `clk_sum`) để kích FPU. Đây là kiểu derived/gated clock, đúng rủi ro mà L8.25-26 cảnh báo.
  - Có `always @(iClk)` không đầy đủ.
  - Dùng gán `=` trong `always @(posedge iDone)`.

**Đã xác minh ở week2** (trạng thái tổng: **PARTIAL**)
- Biên dịch: **PASS** [W2]. `vlog` 31 file trong ModelSim Intel Starter 2020.1, 0 lỗi, 0 cảnh báo (`logs/repo-08-compile.log`).
- Mô phỏng `SYSTEM_tb` với ảnh dương và ảnh âm: **TIMEOUT** [W2].
  - Dừng ở giới hạn 600 s, mới mô phỏng được 5,4 µs và 5,6 µs. `isHUMAN` và `oFINISH` vẫn là `x`.
  - Week2 ước tính cần khoảng 23 giờ để chạy đến `oFINISH` (`logs/repo-08-system-tb-positive.log`, `-negative.log`).
- Luồng MATLAB: **NOT_RUN** vì máy không có MATLAB [W2].
- Kiểm tra giao diện board: **không có** `.qsf/.qpf/.sdc`, **không có** tên tín hiệu board (CLOCK_50, LEDR, LEDG, HEX0-7, KEY, SW, UART). Module duy nhất nối cả hệ thống là testbench [W2, `logs/repo-08-board-interface.log`].
- Số trong README (84.35 %, 0.757 ms ở 50 MHz, nhanh hơn MATLAB khoảng 54 lần, DE2-115) là [TG], week2 chưa tái tạo.
  - Tóm tắt arXiv nói thiết kế "was simulated in the ModelSim tool".
  - README lại nói đã chạy trên DE2-115.
  - Chưa có bằng chứng chạy trên board.
- Suy luận [ĐỌC], chưa mô phỏng xác nhận: bộ đếm trong `SVMCLASSIFY` lặp 20 bước, đếm ở cả hai cạnh clock, tức khoảng 10 chu kỳ cho mỗi phép MAC. 3780 × 10 = 37,800 chu kỳ ≈ 0,756 ms ở 50 MHz, khớp với 0.757 ms trong README. Nếu đúng, thời gian SVM tỉ lệ thuận với số đặc trưng vì chỉ có 1 bộ MAC.

**Còn đóng vai trò báo cáo giao cho repo 8 không?** **Không.**
- Báo cáo ghi repo 8 "Useful for demonstration interfaces only" (LED, LED 7 đoạn, DE2-115).
- Repo thay thế không có mã giao diện board nào. Vai trò "tham khảo giao diện demo" phải bỏ, hoặc chuyển sang tài liệu chính thức của Terasic: manual DE2i-150 chương 3 và DE2i-150 System Builder (manual tr. 58).
- Repo thay thế có ích ở vai trò khác: ví dụ SVM tuyến tính **nối tiếp một MAC** với số thực, để đối chiếu với kiến trúc song song và shared-MAC số cố định của nhóm.

**Ưu điểm**
- Pipeline hoàn chỉnh từ ảnh đến nhãn, chia module rõ (gradient, histogram, chuẩn hóa, SVM).
- Có bài báo đi kèm.
- Có testbench đọc file bằng `$readmemh` (L6.18-19).

**Nhược điểm**
- Testbench không tự kiểm tra.
- Mô phỏng quá chậm để chạy hết.
- Không có project Quartus.
- Clock tự tạo.
- Số thực 32 bit tốn tài nguyên.
- Không có giao diện board.

**Bài học / cải tiến cho nhóm**
1. **Minh họa latency của kiến trúc nối tiếp.** Repo này dùng 1 MAC nên latency ≈ N × (chu kỳ mỗi MAC). Đây là ví dụ thật cho L8.27-32 (nhân nối tiếp, dạng cây, dùng chung). Với Iris chỉ có 12 phép nhân, nhóm chọn song song (II = 1) hoặc 4 bộ nhân dùng chung.
2. **Số cố định thay số thực.** FPU 32 bit chiếm nhiều logic và làm mô phỏng rất chậm. Nhóm dùng Q-format với độ rộng tích và tổng ghi rõ.
3. **Không tự tạo clock.** Mọi thanh ghi của nhóm chạy cùng CLOCK_50, dùng tín hiệu enable (L4.12-16) thay clock con.
4. **Testbench phải tự kiểm tra và chạy nhanh**: so với mô hình số nguyên, in PASS/FAIL, số ca, số lỗi.

### 2.2 Repo 9: scikit-learn / scikit-learn

https://github.com/scikit-learn/scikit-learn, tag 1.9.1, commit `866c0f51e7560ef0303cbcc5f159df5382ea9e3f` [W2].

**Kiến trúc / vai trò [ĐỌC]**
- Thư viện học máy Python, không phải phần cứng. Dự án dùng để huấn luyện (phần của Vũ).
- `LinearSVC` cài trên liblinear. Đa lớp mặc định là **one-vs-rest**: `multi_class : {'ovr', 'crammer_singer'}, default='ovr'` (`sklearn/svm/_classes.py`, dòng 97-101 của bản clone).
- `SVC` cài trên libsvm, đa lớp là **one-vs-one** (cùng file, dòng 634).
- Như vậy `LinearSVC` cho đúng dạng mô hình mà RTL cần: 3 vector trọng số, 3 bias, argmax.

**Đã xác minh ở week2** (trạng thái tổng: **PASS**)
- Bộ test con `sklearn.svm`, `preprocessing`, `model_selection`, `metrics`: 5806 passed, 3840 skipped, 4 xfailed [W2, `logs/repo-09-subset.log`].
- Toàn bộ test: 34326 passed, 12776 skipped, 226 xfailed, 118 xpassed [W2, `logs/repo-09-full.log`]. Test lấy từ wheel 1.9.1, không phải từ bản clone.
- Các thư viện phụ thuộc NumPy 2.5.5, SciPy 1.18.1, joblib 1.6.0, narwhals 2.29.0, threadpoolctl 3.8.0: đều PASS [W2].
- Kiểm tra Iris OvR (`sanity-iris-ovr`, PASS) [W2, `logs/sanity-iris-ovr.log`]:
  - Chia 120/30, phân tầng.
  - `coef_` có shape (3, 4).
  - Argmax tự tính khớp `predict` trên 150 mẫu.
  - Accuracy test 27/30.
  - Gộp scaler vào trọng số: sai số tối đa 1.332e-15.
  - Huấn luyện lại cho hệ số y hệt.

**Ưu điểm**
- Chuẩn de facto, có tài liệu, có bộ test rất lớn.
- OvR mặc định khớp với kiến trúc RTL.
- Kết quả tái tạo được (week2 fit lại ra hệ số giống hệt).

**Nhược điểm**
- Chỉ tính số thực. Lượng tử hóa sang Q-format phải tự viết.
- Kết quả có thể đổi theo phiên bản, nên phải ghim phiên bản (`requirements.txt` của week2).
- Không có gì về phần cứng.

**Bài học / cải tiến cho nhóm**
1. **Thống nhất với Vũ**: dùng `LinearSVC` (OvR), ghi phiên bản 1.9.1 cùng `random_state`. Gộp `StandardScaler` vào trọng số trước khi lượng tử hóa (week2 đã chứng minh phép gộp đúng đến 1e-15).
2. **Lấy argmax tự tính làm mô hình tham chiếu.** Đây là cầu nối giữa Python và RTL: mô hình số nguyên phải khớp 100 % điểm số và nhãn với core.

### 2.3 Repo 10: cjlin1 / libsvm

https://github.com/cjlin1/libsvm, commit `6b907139084abf2da4d6d3cb10dc3b7eaffa2fbb`, `LIBSVM_VERSION 337` (`svm.h`) [W2, ĐỌC].

**Kiến trúc / vai trò [ĐỌC]**
- Thư viện C/C++ có giao diện Python, Java, MATLAB.
- Hỗ trợ C-SVC, nu-SVC, one-class SVM, epsilon-SVR, nu-SVR (README) và nhiều kernel.
- Đa lớp theo **one-against-one** (FAQ.html, dòng 1090 và 1574 của bản clone).
- Trong báo cáo, repo này chỉ dùng để so sánh thuật toán.

**Đã xác minh ở week2** (trạng thái tổng: **PASS**)
- Build từ mã nguồn bằng MSVC 19.29 (`nmake -f Makefile.win`) ra `svm-train`, `svm-predict`, `svm-scale`, `libsvm.dll` [W2, `logs/repo-10-build.log`]. Không chạy file .exe có sẵn trong repo.
- `svm-scale heart_scale`: 270 dòng, giá trị nằm trong [-1, 1] [W2].
- Kiểm định chéo 5-fold: 80.7407 % (chạy xong, không có giá trị chuẩn để so) [W2].
- Train rồi predict trên chính tập train: 86.6667 % (234/270), đúng giá trị mong đợi của phiên bản này [W2].
- Giao diện Python dùng đúng DLL vừa build, cho 86.6667 % [W2].

**Ưu điểm**
- Gọn, ổn định, có công cụ chọn tham số và scale dữ liệu.
- Nhiều kernel.
- Build được trên Windows.

**Nhược điểm**
- Đa lớp OvO, khác OvR của dự án. Với 3 lớp, OvO cũng có 3 bộ phân loại nhị phân nhưng chọn lớp bằng bỏ phiếu, không phải argmax điểm số.
- Không có xuất hệ số dạng fixed-point.
- Duy trì luồng phần mềm thứ hai tốn công.

**Bài học / cải tiến cho nhóm**
1. **Câu hỏi vấn đáp.** "Vì sao OvR mà không OvO?" Với 3 lớp, cả hai cần 3 bộ phân loại. OvR dùng argmax trên 3 điểm số nên RTL chỉ cần cây so sánh. OvO cần bỏ phiếu và xử lý hòa phiếu. Đồng thời scikit-learn `LinearSVC` cho OvR trực tiếp.
2. **Làm mốc đối chứng thuật toán**, nếu nhóm muốn: chạy libsvm kernel tuyến tính trên cùng tập Iris để thấy accuracy tương đương. Không đưa vào luồng chính.

---

## 3. Nền tảng FPGA (Bảng 2.3, mục 7-10)

### 3.0 Lưu ý đơn vị khi so sánh Xilinx và Intel/Altera

| Đại lượng | Xilinx 7-series / Zynq-7000 | Intel/Altera Cyclone IV |
|---|---|---|
| Logic | "True 6-input LUTs" (DS190 tr. 14). LUT và FF đếm riêng (DS190 tr. 3) | LE "made of 4-input look up tables" (Cyclone IV Handbook ch. 1, tr. 1-8). Mỗi LE có kèm thanh ghi. Chi tiết ở chương "Logic Elements and Logic Array Blocks", chưa trích trang |
| Bộ nhân | DSP slice "18x25 MACCs" (DS190 tr. 3) | Embedded multiplier 18×18, mỗi khối tách được thành 2 bộ 9×9 (Cyclone IV Handbook, ch. 1, tr. 1-8). Quartus đếm theo "9-bit elements", nên 360 bộ 18×18 = 720 element |
| RAM khối | Block RAM 36 Kb | M9K (9 Kbit) |

- Không quy đổi 1:1 giữa LUT và LE, giữa DSP và 18×18. Báo cáo của nhóm chỉ dùng đơn vị Intel, đúng như báo cáo đã viết ở tr. 9.
- Ví dụ thật từ week2: Quartus báo EP4CE115 có "Embedded Multiplier 9-bit elements : 0 / 532" [W2, `logs/quartus-compile.log`]. 532 = 2 × 266 bộ 18×18 (Handbook Bảng 1-1).

### 3.1 Nền tảng 7: Digilent Cora Z7-07S

Trang chính thức: https://digilent.com/reference/programmable-logic/cora-z7/reference-manual. Trang này trả 403 với công cụ tự động. Đã đọc bản in của chính trang đó (ngày 30/7/2019) do Temple University lưu: https://sites.temple.edu/silage/files/2022/04/cora_z7_rm.pdf. Tài nguyên chip đối chiếu với Xilinx DS190 v1.11.1, tr. 3.

**Kiến trúc phần cứng**
- SoC Zynq-7000 **XC7Z007S-1CLG400C**: 1 lõi ARM Cortex-A9 667 MHz cùng phần logic tương đương Artix-7 (Cora RM tr. 3 và 5).
- Tài nguyên (bảng biến thể, Cora RM tr. 5; trùng DS190 tr. 3):
  - 14,400 LUT.
  - 28,800 FF.
  - 66 DSP slice.
  - 225 KB block RAM. DS190 ghi 1.8 Mb (50 khối 36 Kb).
  - Mâu thuẫn trong chính Cora RM: danh sách tính năng (tr. 3) ghi "(*60)" DSP, còn bảng biến thể và DS190 ghi **66**. Dùng 66.
- Bộ nhớ 512 MB DDR3 (tr. 4).
- **UART**: cầu USB-UART FTDI FT2232HQ dùng chung cổng micro-USB với JTAG (J12). Cổng này **nối vào chân PS (MIO)**, dùng với bộ điều khiển UART 0 của PS (tr. 12).
- Giao diện người dùng: **2 nút bấm, 2 LED RGB**, không có công tắc gạt, không có LED 7 đoạn (tr. 4).
- Mở rộng: 2 Pmod, header Arduino/chipKIT (tr. 4).
- Công cụ: Vivado, hỗ trợ bản WebPACK miễn phí (tr. 5-6).

**Ưu điểm**
- Nhỏ, rẻ, có ARM để chạy phần mềm đối chiếu.
- Có Ethernet.
- Còn sản xuất (Digilent thông báo bản -10 đã ngừng, bản -07S thì không). Thông tin này lấy từ kết quả tìm kiếm, **chưa xác minh trực tiếp**.

**Nhược điểm cho dự án này**
- Không có công tắc gạt và LED 7 đoạn, nên không làm được chế độ demo độc lập (chọn mẫu bằng SW, hiện nhãn trên HEX) nếu không gắn thêm Pmod.
- UART của USB nối vào PS. Thiết kế thuần Verilog trong PL muốn dùng phải cấu hình PS hoặc định tuyến qua EMIO (cần Vivado block design), hoặc gắn module USB-UART qua Pmod.
- Đơn vị Xilinx, khác toolchain Quartus của nhóm.

**Bài học / cải tiến**
- Đây là lý do cụ thể để chọn board có UART nối thẳng vào FPGA: DE2i-150 nối RS-232 vào chân FPGA (mục 3.4).
- Nếu sau này muốn so sánh phần mềm ARM với phần cứng, đây là nền rẻ nhất trong nhóm Zynq.

### 3.2 Nền tảng 8: Digilent Arty Z7-20

Trang chính thức: https://digilent.com/reference/programmable-logic/arty-z7/reference-manual (403 với công cụ tự động). Đã đọc bản in trang này (ngày 31/7/2019) do TestEquity lưu: https://assets.testequity.com/te1/Documents/pdf/digilent/Digilent_Arty_Z7_Reference_Manual.pdf. Tài nguyên chip đối chiếu DS190 tr. 3.

**Kiến trúc phần cứng**
- **XC7Z020-1CLG400C**: 2 lõi Cortex-A9 650 MHz (Arty RM tr. 1, 3, 4).
- Tài nguyên:
  - 53,200 LUT, 106,400 FF, 630 KB BRAM (Arty RM tr. 4).
  - DS190: 85K logic cell, 4.9 Mb BRAM (140 khối 36 Kb), **220 DSP slice**. Arty RM không ghi số DSP.
- 512 MB DDR3, 16 MB Quad-SPI flash (tr. 3).
- **UART**: FT2232HQ USB-UART trên J14, **nối vào chân PS (MIO)**, dùng với UART 0, mặc định 115200 8N1 (tr. 12).
- Có HDMI vào và ra, Gigabit Ethernet.
- Giao diện người dùng: **4 nút bấm, 2 công tắc gạt, 4 LED, 2 LED RGB**. Danh sách tính năng không có LED 7 đoạn (tr. 3).
- Mở rộng: 2 Pmod, shield Arduino/chipKIT (tr. 4).
- Dùng chung SoC với PYNQ-Z1 (tr. 4).
- Công cụ: Vivado WebPACK, Petalinux, SDSoC (tr. 1, 5).

**Ưu điểm**
- Chip lớn, có HDMI, chạy được phần mềm ARM để so sánh với phần cứng trên cùng board.

**Nhược điểm cho dự án này**
- Chỉ 2 công tắc gạt, không có LED 7 đoạn, nên demo độc lập hạn chế.
- UART qua PS, giống Cora.
- Phải dùng Vivado, khác Quartus.

**Bài học / cải tiến**
- Nếu muốn mở rộng sang hướng "PC/ARM gửi mẫu, FPGA phân loại", đây là ví dụ SoC. Đổi lại phải học giao tiếp AXI giữa PS và PL. Đó là công sức tích hợp mà báo cáo đã nêu.

### 3.3 Nền tảng 9: PYNQ-Z2 (TUL)

**Nguồn nhà sản xuất chưa xác minh được**:
- Trang TUL `tulembedded.com/FPGA/ProductsPYNQ-Z2.html` trả về trang rỗng.
- Trang `tul.com.tw` trả 404.
- Trang AMD University Program https://www.amd.com/en/corporate/university-program/aup-boards/pynq-z2.html không phản hồi trong 30 s.
- Thông số board dưới đây lấy từ **nguồn thứ cấp** CNX Software (25/3/2019): https://www.cnx-software.com/2019/03/25/pynq-z2-python-fpga-board-raspberry-pi-header-audio-codec/. Tài nguyên chip lấy từ DS190.

**Kiến trúc phần cứng**
- XC7Z020-1CLG400C, 2 lõi Cortex-A9 650 MHz, 512 MB DDR3 (CNX).
- Tài nguyên chip giống Arty Z7-20: 53,200 LUT, 106,400 FF, 4.9 Mb BRAM, 220 DSP (DS190 tr. 3).
- Có HDMI vào và ra, codec âm thanh ADAU1761, Gigabit Ethernet.
- Giao diện người dùng: 4 nút bấm, 2 công tắc, "6x user LEDs".
- Mở rộng: header Arduino, 2 Pmod, header 40 chân kiểu Raspberry Pi (CNX).
- Đường UART (USB-UART nối vào PS hay PL): **chưa xác minh** từ tài liệu TUL.
- Phần mềm PYNQ: trang https://www.pynq.io/ mô tả PYNQ là dự án mã nguồn mở của AMD, dùng Python, Jupyter và "overlays".
  - Ngày 2026-12-15, trang này xếp PYNQ-Z2 vào mục **"Previous board images"**, ảnh mới nhất cho Z2 là v3.1.1.
  - Bản PYNQ mới nhất v4.0.0 không có ảnh cho PYNQ-Z2.

**Ưu điểm**
- Điều khiển IP bằng Python/Jupyter, thuận tiện cho demo trên PC nhúng.
- Cộng đồng lớn.

**Nhược điểm cho dự án này**
- Cần ảnh hệ điều hành, overlay, block design Vivado.
- PYNQ-Z2 không còn được ra ảnh ở bản PYNQ mới nhất.
- Không có LED 7 đoạn (theo danh sách của CNX).
- Khác toolchain.

**Bài học / cải tiến**
- Ý tưởng "overlay + Python" giống chương trình PC của Vũ gửi mẫu qua UART. Nhóm làm phần tương tự bằng UART và script Python, rẻ hơn về tích hợp.

### 3.4 Nền tảng 10 (ĐÃ CHỌN, CẬP NHẬT): Terasic DE2i-150, thay cho DE2-115

**Báo cáo đang ghi Terasic DE2-115. Nhóm hiện dùng DE2i-150.** Mọi số dưới đây lấy từ `docs/de2i_150_manual.pdf` (bản 21/4/2016) nếu không ghi khác.

**Kiến trúc phần cứng**

| Thành phần | Thông số | Nguồn |
|---|---|---|
| FPGA | Cyclone IV GX **EP4CGX150DF31** | manual tr. 8 |
| Logic | **149,760 LE** | manual tr. 8; Cyclone IV Handbook ch. 1, Bảng 1-2 (tr. 1-4) |
| Bộ nhớ nhúng | 720 khối M9K, **6,480 Kbit** | manual tr. 8; Handbook Bảng 1-2 |
| Bộ nhân | **360 bộ 18×18** = 720 "9-bit elements" trong Quartus | Handbook Bảng 1-2 và tr. 1-8 (manual board không ghi số bộ nhân) |
| PLL | 8 PLL | manual tr. 8 |
| Transceiver | 8 transceiver 3.125 Gbps, 1 khối PCIe hard IP | Handbook Bảng 1-2 |
| Nạp cấu hình | USB-Blaster trên board, chế độ JTAG và AS. JTAG cần công tắc RUN/PROG (SW19) ở RUN | manual tr. 6, 8, 28 |
| Clock | 50 MHz | manual tr. 6, 8 |
| Nút bấm | **4 KEY**, chống dội bằng Schmitt trigger. Mức cao khi thả, mức thấp khi nhấn | manual tr. 30-31 |
| Công tắc gạt | **18 SW**, không chống dội. Gạt lên = mức cao | manual tr. 31 |
| LED | **18 LED đỏ + 9 LED xanh**. Mức cao là sáng | manual tr. 6, 31 |
| LED 7 đoạn | **8 số**, anode chung. Mức thấp là đoạn sáng | manual tr. 9, 33 |
| UART | **RS-232: chip ZT3232 + cổng DB9**. UART_RXD = PIN_B27, UART_TXD = PIN_H24 (3.3V), thêm CTS = PIN_D26, RTS = PIN_A29. Nối thẳng vào chân FPGA | manual tr. 45-46, Bảng 3-15 |
| Máy chủ nhúng | Intel Atom **N2600**, nối với FPGA bằng "two high-speed PCIe lanes" | trang sản phẩm Terasic: https://www.terasic.com.tw/cgi-bin/page/archive.pl?Language=English&CategoryNo=167&No=529 |
| Phần mềm trên Atom | Linux Yocto, có SDK PCIe (`terasic_pcie_qsys.so`) | manual chương 6, tr. 85-89 |
| Công cụ | Quartus II, manual yêu cầu bản 12.1 trở lên | manual tr. 10 |

So với DE2-115 (EP4CE115: 114,480 LE, 3,888 Kbit, 266 bộ 18×18; Handbook Bảng 1-1, tr. 1-3), chip của DE2i-150 lớn hơn ở cả ba loại tài nguyên.

**Ưu điểm**
- UART nối thẳng vào chân FPGA, nên viết `uart_rx`/`uart_tx` bằng Verilog thuần và dùng ngay. Không cần CPU hay block design.
- Đủ SW, KEY, LED, HEX cho chế độ demo độc lập.
- USB-Blaster có sẵn trên board.
- Cùng hệ Intel/Quartus mà nhóm đã cài.
- Tài nguyên dư rất nhiều so với một core 12 phép nhân.

**Nhược điểm**
- Cổng là RS-232 (mức điện áp RS-232, cổng DB9). PC cần **bộ chuyển USB sang RS-232** (không phải USB-TTL).
- Board cũ (manual 2016). Quartus Prime 20.1.1 Lite trên máy **có** hỗ trợ EP4CGX150DF31C7: đã biên dịch đầy đủ và đạt timing 50 MHz (`06_results.md`, mục MÔI TRƯỜNG MÁY trong CLAUDE.md). Hậu tố C7 vẫn cần đọc trên chip thật.
- Phần Atom và PCIe phức tạp, nằm ngoài phạm vi.
- KEY và SW dùng chuẩn I/O 2.5V (manual tr. 32, Bảng 3-2 và 3-3). Phải gán đúng I/O standard trong `.qsf`.

**Bài học / cải tiến**
- Dùng chế độ demo độc lập (SW chọn mẫu, KEY chạy, HEX/LED hiện kết quả) làm phương án chính. UART với PC là phần thứ hai.
- KEY đã chống dội bằng Schmitt trigger nhưng vẫn là tín hiệu bất đồng bộ, nên vẫn qua 2 tầng FF. SW không chống dội, cũng qua 2 tầng FF.
- Đường PCIe tới Atom là hướng mở rộng có thật ("PC trên cùng board"), nhưng không làm trong đồ án này.

---

## 4. Sản phẩm thương mại (mục mới)

Tiêu chí: sản phẩm đang được hãng cung cấp, có trang hoặc repo chính thức đọc được. Kết quả tìm kiếm **không thấy IP core SVM thương mại nào có datasheet đọc được**. Mọi kết quả về "SVM IP core" đều là bài báo học thuật. Vì vậy mục 4.5 khảo sát công cụ thương mại có khối SVM, không phải IP core.

### 4.1 AMD DPUCZDX8G (Deep Learning Processor Unit) + Vitis AI

Nguồn: PG338 "DPUCZDX8G for Zynq UltraScale+ MPSoCs Product Guide", v4.1, 23/1/2023. Hai trang đã đọc:
- https://docs.amd.com/r/en-US/pg338-dpu/Hardware-Architecture
- https://docs.amd.com/r/en-US/pg338-dpu/Architecture-of-the-DPUCZDX8G

Tài liệu Vitis AI 3.5 đã đọc:
- https://xilinx.github.io/Vitis-AI/3.5/html/docs/workflow-system-integration
- https://xilinx.github.io/Vitis-AI/3.5/html/docs/workflow-model-development.html

**Kiến trúc**
- Bộ xử lý vi lệnh: "DPU is a micro-coded processor with its Instruction Set Architecture". DPU nạp lệnh do Vitis AI compiler sinh ra (file `.xmodel`) từ bộ nhớ ngoài.
- Engine tính toán là "deep pipelined", có mảng processing element (PE) và bộ đệm on-chip cho activation và feature map.
- Thiết bị đích: Zynq UltraScale+ MPSoC và Kria K26 (bảng DPU IP trong Vitis AI 3.5). Không thấy Zynq-7000 trong danh sách.

**Số liệu hãng công bố [TG]**: 8 cấu hình, PG338 "Architecture of the DPUCZDX8G". Peak ops/chu kỳ = PP × ICP × OCP × 2.

| Cấu hình | B512 | B800 | B1024 | B1152 | B1600 | B2304 | B3136 | B4096 |
|---|---|---|---|---|---|---|---|---|
| Peak ops/chu kỳ | 512 | 800 | 1024 | 1152 | 1600 | 2304 | 3136 | 4096 |

- Lượng tử hóa: DPU dùng **INT8**. Quy trình mặc định là post-training quantization với tập hiệu chuẩn "typically 100-1000 samples, no labels required". Nếu mất accuracy nhiều thì dùng quantization-aware training (Vitis AI 3.5, model development).
- Số tối đa 4 lõi DPU trên một SoC: lấy từ kết quả tìm kiếm trích PG338, **chưa xác minh trực tiếp**.

**Mức phù hợp với SVM tuyến tính 4 đặc trưng**
- Quá lớn. DPU dành cho CNN, cần SoC UltraScale+, bộ nhớ DDR ngoài và runtime Linux.
- Một mẫu Iris chỉ cần 12 phép nhân, dưới mức một chu kỳ của B512.
- Không chạy trên Cyclone IV.

**Bài học cho nhóm**
1. Cách định nghĩa thông lượng "ops/chu kỳ = song song × 2". Nhóm áp dụng được: core parallel làm 12 MAC/chu kỳ (II = 1), core shared làm 4 MAC/chu kỳ. Ghi rõ đơn vị khi so sánh.
2. Quy trình lượng tử hóa: hiệu chuẩn trên dữ liệu, kiểm tra lại accuracy sau lượng tử hóa, rồi mới sinh phần cứng. Tương ứng với luồng Python của Vũ (Q-format, đo accuracy số cố định trên 150 mẫu).

### 4.2 Microchip VectorBlox Accelerator SDK + CoreVectorBlox IP

Nguồn: repo chính thức https://github.com/Microchip-Vectorblox/VectorBlox-SDK. Bản release-v3.2 phát hành 18/11/2026. Đã đọc README, `docs/VectorBloxPG.md`, `tutorials/README.md`. Trang microchip.com trả 403.

**Kiến trúc**
- IP **CoreVectorBlox** chạy trên PolarFire và PolarFire SoC.
- SDK biên dịch mô hình **TFLite đã lượng tử hóa INT8** thành file nhị phân (`.vnnx`).
- Có "bit-accurate simulator" (bằng C và Python) để chạy mô hình mà không cần board.
- Mô tả repo: "allows software-based implementation of AI deployment without reprogramming the FPGA". Đổi mô hình không cần tổng hợp lại.
- Ba cỡ phần cứng: V250, V500, V1000 (tham số `-s` của `vnnx_compile`).

**Số liệu hãng công bố [TG]**: đo trên PolarFire SoC Video Kit, accuracy trên 1000 mẫu (`tutorials/README.md`)

| Mô hình | Runtime | Top-1 TFLite | Top-1 VNNX |
|---|---|---|---|
| mobilenet-v1-1.0-224 | 11.814 ms | 70.1 | 70.1 |
| onnx_resnet18-v1 | 25.982 ms | 69.1 | 68.9 |

Bảng tutorial không ghi số LUT, DSP hay công suất của từng cỡ V250/V500/V1000: **chưa xác minh**.

**Mức phù hợp**
- Quá lớn: dành cho CNN ảnh, cần PolarFire.
- Không hỗ trợ Cyclone IV.

**Bài học cho nhóm**
1. **Mô phỏng bit-accurate.** VectorBlox so accuracy của mô hình TFLite với mô hình chạy trên simulator khớp từng bit (cột TFLITE và VNNX). Đây đúng là việc nhóm làm: mô hình số nguyên Python phải khớp 100 % điểm số và nhãn với RTL.
2. Báo cáo accuracy trước và sau khi chuyển sang phần cứng **trong cùng một bảng**, như cột TFLITE và VNNX.

### 4.3 Lattice sensAI

Nguồn: https://www.latticesemi.com/solutions/solutions/solutionsdetails02/sensai (đọc ngày 2026-12-15).

**Kiến trúc**
- Bộ giải pháp AI/ML công suất thấp cho thiết bị "far-edge, near-sensor".
- Các thành phần:
  - IP tăng tốc CNN: "Advanced CNN Accelerator IP", "CNN Plus Accelerator IP Core".
  - Công cụ sensAI Studio (huấn luyện, tối ưu, biên dịch, triển khai).
  - Edge Vision Engine SDK, model zoo.
  - Thiết kế tham chiếu trên CertusPro-NX.
- Thiết bị: CrossLink-NX, Certus-NX, CertusPro-NX, Avant-E/X (theo trang). Brochure I0265 bản 8.0 ngày 4/4/2025.

**Số liệu hãng công bố [TG]**
- Trang không ghi số công suất, tần số hay accuracy.
- Con số duy nhất là demo giám sát tài xế trên Avant "maintains a 40 FPS rate".
- Độ chính xác số học (INT8 hay nhị phân): **chưa xác minh** từ trang này.

**Mức phù hợp**
- Quá lớn về phạm vi (CNN, thị giác).
- Khác hãng FPGA.

**Bài học cho nhóm**
- Thị trường gọi đây là bài toán "near-sensor, low power". Iris là bài toán nhỏ cùng loại (ít đặc trưng, nhãn ra ngay). Phần giới thiệu có thể dùng cách đặt vấn đề này.
- Trang không cho số đo. Đây là ví dụ cho thấy vì sao báo cáo của nhóm phải ghi số đo kèm điều kiện đo.

### 4.4 Efinix TinyML Platform

Nguồn: repo chính thức https://github.com/Efinix-Inc/tinyml (push gần nhất 3/12/2026, release `efinity-v2026.1.132` ngày 28/8/2026). Đã đọc `README.md`, `tinyml_hello_world/README.md`, `docs/faq.md`. Trang efinixinc.com/solutions/tinyml.html trả 404.

**Kiến trúc**
- SoC RISC-V Sapphire cùng "Efinix TinyML Accelerator" gắn vào, có DMA.
- Phần mềm dùng TensorFlow Lite (interpreter `tflite::GetModel`, FAQ).
- "Efinix TinyML Generator" tùy biến accelerator theo chế độ và mức song song.
- Có socket cho accelerator do người dùng tự viết.
- Thiết bị: Titanium Ti60F225, Ti180J484 (đơn lõi), Ti375C529 (đa lõi).

**Số liệu hãng công bố [TG]**: `docs/faq.md`, Ti60F225, Efinity v2025.2, thiết kế TinyML Hello World

| Khối | LUT | FF | M10K | DSP |
|---|---|---|---|---|
| Toàn thiết kế | 38,254 | 31,621 | 177 | 52 |
| Riêng Efinix TinyML Accelerator | 26,005 | 20,071 | 87 | 46 |

**Mức phù hợp**
- Quá lớn: riêng accelerator đã dùng 46 DSP và khoảng 26 nghìn LUT. Core Iris chỉ cần tối đa 12 phép nhân.
- Không hỗ trợ Intel.

**Bài học cho nhóm**
1. **Báo tài nguyên theo từng khối.** Efinix tách tài nguyên của SoC, DMA và accelerator. Nhóm làm tương tự bằng báo cáo theo hierarchy của Quartus Fitter: `mac_unit`, `adder_tree`, `argmax3`, `uart_rx`… Như vậy biết core chiếm bao nhiêu so với UART và hiển thị.
2. **Đối chiếu với mô hình vàng.** README Hello World nói đầu ra suy luận "can be used to cross-check against the golden reference model in equivalent Python or PC-based C++ implementations". Đúng là cách nhóm kiểm chứng core.

### 4.5 MathWorks ClassificationSVM Predict (công cụ thương mại có khối SVM, không phải IP core)

Nguồn: https://www.mathworks.com/help/stats/classificationsvmpredict.html

**Kiến trúc**
- Khối Simulink thuộc Statistics and Machine Learning Toolbox, có từ R2020b.
- Phân loại một lớp hoặc nhị phân (không trực tiếp đa lớp).
- Phần "Extended Capabilities" ghi hỗ trợ sinh mã C/C++ (Simulink Coder) và chuyển sang số cố định (Fixed-Point Designer). **Không ghi hỗ trợ HDL Code Generation.**

**Số liệu [TG]**: không có số hiệu năng. Tham số số cố định mặc định:
- Integer rounding mode = `Floor`.
- "Saturate on integer overflow" = `off` (tràn thì quấn vòng).

**Mức phù hợp**
- Không sinh Verilog, nên không thay được RTL của nhóm.
- Muốn dùng cho 3 lớp OvR phải ghép 3 khối nhị phân.

**Bài học cho nhóm**
- Ngay cả công cụ thương mại cũng để mặc định **làm tròn Floor và không bão hòa**. Nhóm phải tự chọn và ghi rõ chế độ làm tròn và chế độ tràn trong đặc tả số học, thống nhất với Vũ. Câu này dùng tốt khi thầy hỏi "làm tròn kiểu gì, tràn thì sao".

### 4.6 Ứng viên chưa xác minh đủ: Altera FPGA AI Suite

- Đây là sản phẩm cùng hệ Intel/Altera với board của nhóm, nên đáng nhắc.
- Trang sản phẩm trên intel.com chuyển hướng sang trang 404, trang altera.com trả 403. Chỉ có kết quả tìm kiếm trích tài liệu "FPGA AI Suite: Getting Started Guide" và "FPGA AI Suite Handbook":
  - Hỗ trợ Agilex 5, Agilex 7, Arria 10 (danh sách thay đổi theo phiên bản; bản cũ có Cyclone 10 GX và Stratix 10).
  - Tích hợp OpenVINO.
  - Có các kiểu số block floating point (FP12, FP16).
- **Tất cả chưa xác minh trực tiếp.** Không đưa vào bảng tiếng Anh. Nếu Phong muốn dùng, cần mở tài liệu trên docs.altera.com bằng trình duyệt và ghi lại số trang.
- Dù vậy, các họ được liệt kê đều không có Cyclone IV.

---

## 5. Đối chiếu số liệu trong báo cáo

| Bảng | Mục | Báo cáo ghi | Kết quả kiểm tra | Đề xuất sửa |
|---|---|---|---|---|
| 2.1 | 8 | WESAD SVM 85 % accuracy | **Đúng**: Bảng II, tr. 6 (arXiv:2508.19661v1) | Giữ. Thêm "F1 85 %, latency 0.7 ms at 2 kHz" nếu cần |
| 2.1 | 8 | 25 features | **Đúng**: Bảng II | Giữ |
| 2.1 | 8 | 10-bit precision | **Đúng**: Bảng II | Giữ |
| 2.1 | 8 | 0.12 mW | **Đúng**: Bảng II | Giữ. Nói rõ là công nghệ IGZO dẻo |
| 2.1 | 8 | 0.021 cm² | **Đúng**: Bảng II | Giữ |
| 2.1 | 8 | "94 % WESAD belong to MLP/DT, not SVM" | **Đúng**: Bảng II, MLP1 94 %, DT 94 % | Giữ |
| 2.1 | 8 | "accompanying Verilog circuits" | **Đúng**: chú thích 1, tr. 1, trỏ tới repo 4 | Ghi chú thêm rằng repo này không có testbench SVM (week2 repo-04 PARTIAL) |
| 2.1 | 9 | 132.33 MHz | **Đúng**, chỉ theo tóm tắt | Thêm DOI 10.1016/j.fraope.2025.100427 và ghi "(abstract)" |
| 2.1 | 9 | LUT 0.86 %, BRAM 0 %, DSP 3.3 % | **Đúng**, chỉ theo tóm tắt | Như trên. Bảng tài nguyên trong toàn văn: chưa xác minh |
| 2.1 | 9 | 0.678 W | **Đúng**, chỉ theo tóm tắt | Như trên. Chưa rõ là công suất toàn chip hay chỉ lõi |
| 2.1 | 9 | ZCU102 | **Đúng**: tóm tắt ghi "Xilinx Ultrascale+ ZCU102 FPGA" | Giữ |
| 2.1 | 10 | Up to 45 % resource reduction vs static | **Đúng**, chỉ theo tóm tắt | Thêm DOI 10.1016/j.array.2024.100337. Có thể thêm "accuracy up to +8 % vs software, four datasets" (cũng từ tóm tắt) |
| 2.1 | 10 | "Time-multiplexes SVM, KNN and DNN accelerators using partial reconfiguration" | Ba bộ phân loại và PR **đúng** (tóm tắt và tên bài). Chữ "time-multiplexes" không có trong tóm tắt, nhưng hợp với PR | Giữ, hoặc viết "shares reconfigurable area among SVM, KNN and DNN accelerators" |
| 2.1 | chung | "Nine selected papers were published in 2024–2026" | Bài 8: 2025. Bài 9: 12/2025. Bài 10: 3/2024. **Khớp** với ba bài này | Giữ |
| 2.2 | 8 | LolwahThamer / FBGA-Based SVM Classifier: "Modular Verilog, ModelSim, DE2-115, LEDs and seven-segment display" | **Sai, không còn dùng được**: repo trả HTTP 404, `git ls-remote` báo "Repository not found" [W2] | Thay bằng cam-n/human-detection-hog-svm (bảng tiếng Anh mục 6.2). Bỏ vai trò "demonstration interfaces". Ghi "substitute, original link 404" |
| 2.2 | 9 | scikit-learn và các thư viện phụ thuộc NumPy, SciPy, joblib, narwhals, threadpoolctl | **Đúng**. Week2 PASS cả 5 thư viện và scikit-learn 1.9.1 | Thêm "pinned: scikit-learn 1.9.1" và "LinearSVC is one-vs-rest by default" |
| 2.2 | 10 | libsvm "supporting multiclass classification, regression and kernels" | **Đúng**: README liệt kê C-SVC, nu-SVC, one-class, epsilon-SVR, nu-SVR. Week2 build và chạy PASS | Thêm "multiclass is one-against-one (FAQ), unlike the project's OvR" |
| 2.3 | 7 | Cora Z7-07S: "Zynq-7000; Ethernet and expansion pins" | **Đúng** nhưng thiếu | Thêm XC7Z007S, 1 lõi A9, 14,400 LUT, 66 DSP, 1.8 Mb BRAM, USB-UART nối vào PS, chỉ có 2 nút và 2 LED RGB |
| 2.3 | 8 | Arty Z7-20: "ARM combined with FPGA; USB-UART and Ethernet" | **Đúng** | Thêm XC7Z020, 53,200 LUT, 220 DSP, 4.9 Mb BRAM, USB-UART nối vào PS, 4 nút, 2 SW, 4 LED + 2 RGB, không có 7 đoạn |
| 2.3 | 9 | PYNQ-Z2: "Zynq XC7Z020; Python/PYNQ, USB-UART and Ethernet" | XC7Z020 và Ethernet **đúng** (nguồn thứ cấp). USB-UART: **chưa xác minh** từ TUL | Thêm "listed under previous board images at pynq.io (latest image v3.1.1; PYNQ v4.0.0 has none)" |
| 2.3 | 10 | Terasic DE2-115, Cyclone IV E EP4CE115, 114,480 LE | Số **đúng cho DE2-115** (Handbook Bảng 1-1), nhưng **board đã đổi** | Thay toàn bộ dòng 10 và đoạn "Selected platform" bằng DE2i-150 (mục 6.3) |
| 2.3 | 10 | "Use RS-232 through a suitable PC adapter" | Với DE2i-150 **vẫn đúng**: RS-232 qua ZT3232 và DB9 (manual tr. 45-46) | Giữ ý, đổi tên board, ghi "USB-to-RS-232 adapter (RS-232 levels, not TTL)" |
| 2.1.2 (tr. 4) | đoạn văn | "compared on the same DE2-115" | Board đã đổi | Thay bằng "on the same DE2i-150 (Cyclone IV GX EP4CGX150DF31)" |

---

## 6. Bảng tóm tắt (tiếng Anh, dán được vào báo cáo)

Các bảng giữ cột của Bảng 2.1, 2.2, 2.3. Câu nào chưa xác minh đã được ghi rõ ngay trong ô.

### 6.1 Papers (replaces rows 8-10 of Table 2.1)

| No. | Paper | Main features and strengths | Reported numerical results | Research gap |
|---|---|---|---|---|
| 8 | Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal Wearables (Afentaki et al., ISLPED 2025; arXiv:2508.19661) | Design-space exploration of over 1,200 bespoke classifiers (SVM, MLP, DT) with feature selection, pruning and 4-10-bit quantization. Fully parallel circuits with hard-wired coefficients, generated as Verilog and synthesized for a flexible IGZO standard-cell library at 2 kHz. Code is public. | WESAD linear SVM: 85% accuracy, 85% F1, 25 features, 10-bit precision, 0.12 mW, 0.021 cm², 0.7 ms latency, 0.08 µJ per inference (Table II). The 94% WESAD results belong to MLP/DT. | Word-length versus accuracy trade-off when a linear classifier is mapped to FPGA logic elements and embedded multipliers instead of flexible standard cells. |
| 9 | A novel accelerated sparse Support Vector Machine (AS-SVM) algorithm for binary classification of DNA sequences (Mukherji et al., Franklin Open 13, 2025; doi:10.1016/j.fraope.2025.100427) | Exploits model sparsity to cut memory and arithmetic; FPGA accelerates inference only; binary DNA classification on ZCU102. | From the abstract: 132.33 MHz; 0.86% LUT, 0% BRAM, 3.3% DSP; 0.678 W; up to five orders of magnitude faster than CPU. Full-text tables were not accessible. | Three-class inference and quantization behavior for a dense four-feature model, reported in absolute resource counts rather than percentages of a large device. |
| 10 | FPGA-based ML adaptive accelerator: A partial reconfiguration approach for optimized ML accelerator utilization (El Bouazzaoui et al., Array 21, 2024; doi:10.1016/j.array.2024.100337) | SVM, KNN and DNN accelerators share reconfigurable area through partial reconfiguration; a hardware K-Nearest-Centroid selector picks the classifier per input. | From the abstract: up to 45% lower resource use than a static implementation; up to 8% higher accuracy than software; four datasets. Device and reconfiguration time were not verified. | Resource sharing inside one fixed linear SVM at the multiplier level, without reconfiguration overhead. |

### 6.2 Repositories (replaces rows 8-10 of Table 2.2)

| No. | Repository and link | Main features and strengths | Limitations and intended use |
|---|---|---|---|
| 8 | cam-n / human-detection-hog-svm (substitute; the original entry, LolwahThamer / FBGA-Based_Support_Vector_Machine_Classifier, returns HTTP 404) | Verilog HOG feature extraction (3,780 features) and a linear SVM using one 32-bit floating-point multiplier and adder in sequence; MATLAB training; companion paper arXiv:2205.02689. Authors report 84.35% accuracy and 0.757 ms per detection at 50 MHz. | Verified by the team: compiles in ModelSim with 0 errors and 0 warnings; the system testbench is not self-checking and did not finish within 600 s. No Quartus project and no board I/O (LEDs, seven-segment), so it does not serve as a demonstration-interface reference. Used only as an example of a serial single-MAC SVM datapath. |
| 9 | scikit-learn / scikit-learn | Selected software dependency. LinearSVC (liblinear) is one-vs-rest by default, matching the RTL's three scores and argmax; StandardScaler, model selection and metrics. | Pinned to 1.9.1 with NumPy, SciPy, joblib, narwhals and threadpoolctl. Verified by the team: 34,326 upstream tests passed; the Iris OvR check gives 27/30 test accuracy, and a manual argmax matches predict on all 150 samples. Floating point only; quantization is done by the project scripts. |
| 10 | cjlin1 / libsvm | C/C++ SVM library (C-SVC, nu-SVC, one-class, epsilon-SVR, nu-SVR) with several kernels and Python bindings; version 3.37. | Multiclass uses one-against-one voting, unlike the project's OvR argmax. Verified by the team: built from source with MSVC; 234/270 (86.67%) on heart_scale as expected. Used only for algorithm comparison. |

### 6.3 Platforms (replaces rows 7-10 of Table 2.3)

| No. | Platform and manufacturer source | Project-relevant features | Suitability assessment |
|---|---|---|---|
| 7 | Digilent Cora Z7-07S | Zynq-7000 XC7Z007S, single Cortex-A9; 14,400 LUTs, 66 DSP slices, 1.8 Mb block RAM; USB-UART (FT2232HQ) wired to the processor's MIO pins; Ethernet; 2 buttons and 2 RGB LEDs; Pmod and Arduino headers; Vivado. | Small and low-cost; no slide switches or seven-segment display for a standalone demonstration, and a PL-only Verilog UART cannot use the USB-UART without processor configuration or an extra Pmod. |
| 8 | Digilent Arty Z7-20 | Zynq-7000 XC7Z020, dual Cortex-A9; 53,200 LUTs, 220 DSP slices, 4.9 Mb block RAM; USB-UART wired to MIO; HDMI in/out, Ethernet; 4 buttons, 2 switches, 4 LEDs, 2 RGB LEDs; Vivado. | Can compare ARM software and FPGA hardware on one board, but requires PS-PL (AXI) integration; no seven-segment display. |
| 9 | PYNQ-Z2 (TUL) | Zynq-7000 XC7Z020 (same resources as row 8); Python/Jupyter overlays (PYNQ); HDMI in/out, audio codec, Ethernet; 4 buttons, 2 switches, user LEDs; Arduino, Raspberry Pi and Pmod headers. | Convenient Python control of IP, but needs an OS image, overlay and block design. pynq.io lists the board under previous images (latest v3.1.1). Board details are from secondary sources; the manufacturer page could not be retrieved. |
| 10 | Terasic DE2i-150 (selected) | Cyclone IV GX EP4CGX150DF31: 149,760 LEs, 6,480 Kbit embedded memory (720 M9K), 360 18×18 multipliers (720 9-bit elements in Quartus), 8 PLLs; on-board USB-Blaster (JTAG/AS); RS-232 via ZT3232 and DB9 wired directly to FPGA pins; 18 switches, 4 Schmitt-trigger debounced keys, 18 red and 9 green LEDs, 8 seven-segment displays; 50 MHz clock; Intel Atom N2600 host linked to the FPGA by two PCIe lanes. | Selected platform. Quartus compilation and pin/clock constraints target this device. A pure-Verilog UART connects directly to the RS-232 transceiver (USB-to-RS-232 adapter on the PC side). Switches, keys, LEDs and seven-segment displays support a standalone demonstration. The Atom/PCIe path is out of scope. |

Replacement for the "Selected platform" paragraph:

> Selected platform: Terasic DE2i-150. The project uses the Cyclone IV GX EP4CGX150DF31 on the DE2i-150 with Quartus and an HDL simulator. Switches select a stored sample, a key starts classification, and LEDs and seven-segment displays show the label without a PC. The PC link uses the board's RS-232 port (ZT3232 transceiver, DB9 connector) through a USB-to-RS-232 adapter. The on-board USB-Blaster is used for JTAG programming. Resource reports use logic elements, registers, 9-bit embedded multiplier elements and M9K blocks, rather than treating Xilinx LUT/DSP/BRAM counts as equivalent units.

Bản tiếng Việt cho Phong: Board được chọn là Terasic DE2i-150 với chip Cyclone IV GX EP4CGX150DF31, dùng Quartus và trình mô phỏng HDL. Công tắc chọn mẫu lưu sẵn, nút bấm bắt đầu phân loại, LED và LED 7 đoạn hiện nhãn mà không cần PC. Kết nối với PC qua cổng RS-232 của board (chip ZT3232, cổng DB9) bằng bộ chuyển USB sang RS-232. Nạp qua JTAG bằng USB-Blaster trên board. Báo cáo tài nguyên dùng LE, thanh ghi, phần tử nhân 9 bit và khối M9K, không coi LUT/DSP/BRAM của Xilinx là cùng đơn vị.

### 6.4 Commercial ML inference products (new table)

| No. | Product (vendor) | Architecture and targets | Vendor-stated figures | Fit for a 4-feature linear SVM; lesson for the project |
|---|---|---|---|---|
| 1 | DPUCZDX8G with Vitis AI (AMD) | Micro-coded, deeply pipelined CNN processor executing compiler-generated instructions (.xmodel); INT8 post-training quantization with 100-1,000 calibration samples; Zynq UltraScale+ MPSoC and Kria K26. | Eight configurations, B512 to B4096 = 512 to 4,096 peak operations per clock (PG338 v4.1). | Far oversized (one Iris sample needs 12 multiplications) and not available for Cyclone IV. Lesson: define throughput as parallel MACs × 2 per cycle, and re-check accuracy after quantization. |
| 2 | VectorBlox Accelerator SDK 3.2 and CoreVectorBlox IP (Microchip) | Overlay accelerator configured by software; compiles INT8 TFLite models to .vnnx without re-synthesis; bit-accurate simulator; sizes V250, V500, V1000; PolarFire and PolarFire SoC. | MobileNet-v1 224: 11.814 ms, Top-1 70.1% (TFLite) vs 70.1% (hardware); ResNet-18: 25.982 ms, 69.1% vs 68.9% (SoC Video Kit). | Oversized and a different vendor. Lesson: report software and bit-accurate hardware accuracy side by side, as the project does with its integer reference model. |
| 3 | sensAI 8.0 (Lattice) | Low-power AI stack for near-sensor devices: CNN accelerator IP cores, sensAI Studio, Edge Vision Engine SDK and model zoo; CrossLink-NX, Certus-NX, CertusPro-NX, Avant. | Webpage gives no power, frequency or accuracy figures; one demo on Avant "maintains a 40 FPS rate". | Oversized (vision CNNs). Lesson: vendor pages often omit measurement conditions, so the project reports every figure with its tool, device and clock. |
| 4 | TinyML Platform (Efinix) | Sapphire RISC-V SoC with a configurable TinyML accelerator running TensorFlow Lite models; user accelerator socket; Titanium Ti60, Ti180, Ti375. | Ti60F225, Efinity 2025.2: accelerator alone uses 26,005 LUTs, 20,071 FFs, 87 M10K and 46 DSP blocks; whole Hello World design uses 38,254 LUTs and 52 DSP blocks. | Oversized. Lesson: report resources per module from the Quartus hierarchy, and cross-check outputs against a golden Python reference. |
| 5 | ClassificationSVM Predict block (MathWorks) | Simulink block for one-class and binary SVM (R2020b and later); C/C++ code generation and fixed-point conversion; HDL generation is not listed. | No performance figures; fixed-point defaults are Floor rounding and no saturation on overflow. | Not an HDL IP core; no licensable SVM IP core with a public datasheet was found. Lesson: rounding and overflow modes must be chosen and documented explicitly. |

---

## 7. Nguồn không truy cập được hoặc chưa xác minh

| Nguồn | Lý do | Ảnh hưởng |
|---|---|---|
| Toàn văn bài 9 (ScienceDirect S2773186325002154) | HTTP 403 cho trang bài và PDF. Đã thử tải PDF bằng cách giả user-agent trình duyệt nhưng bị hệ thống chặn, nên không thử tiếp | Chỉ xác minh theo tóm tắt. Không có bảng tài nguyên chi tiết hay accuracy |
| Toàn văn bài 10 (ScienceDirect S2590005624000031) | HTTP 403 | Không rõ device, tài nguyên nào giảm 45 %, thời gian nạp lại cấu hình |
| Trang reference Digilent (Cora Z7, Arty Z7) | HTTP 403 | Dùng bản in trang của chính Digilent (2019) do bên thứ ba lưu, và DS190 |
| Trang PYNQ-Z2 của TUL và AMD | Trang rỗng, 404, hoặc quá thời gian | Thông số board lấy từ CNX Software (thứ cấp). Đường UART chưa xác minh |
| Altera FPGA AI Suite (intel.com, altera.com) | Chuyển hướng 404, hoặc 403 | Chỉ nêu ở mục 4.6, không đưa vào bảng |
| Trang microchip.com VectorBlox, efinixinc.com TinyML | 403, 404 | Đã thay bằng repo GitHub chính thức của hãng |
| Số lõi DPU tối đa (4) | Chỉ thấy trong kết quả tìm kiếm | Không đưa vào bảng |

---

## 8. Tài liệu tham khảo

Bài báo
1. F. Afentaki et al., "Exploration of Low-Power Flexible Stress Monitoring Classifiers for Conformal Wearables," ISLPED 2025. arXiv:2508.19661v1. https://arxiv.org/abs/2508.19661 ; PDF: https://arxiv.org/pdf/2508.19661v1
2. P. Mukherji, S. Rajput, V. Mudaliar, "A novel accelerated sparse Support Vector Machine (AS-SVM) algorithm for binary classification of DNA sequences," *Franklin Open*, vol. 13, 100427, 2025. https://doi.org/10.1016/j.fraope.2025.100427 ; tóm tắt: https://api.openalex.org/works/https://doi.org/10.1016/j.fraope.2025.100427
3. A. El Bouazzaoui, A. Hadjoudja, O. Mouhib, N. Cherkaoui, "FPGA-based ML adaptive accelerator: A partial reconfiguration approach for optimized ML accelerator utilization," *Array*, vol. 21, 100337, 2024. https://doi.org/10.1016/j.array.2024.100337 ; tóm tắt: https://api.openalex.org/works/https://doi.org/10.1016/j.array.2024.100337
4. V.-C. Nguyen, H.-T.-D. Le, H.-T. Huynh, "Hardware System Implementation for Human Detection using HOG and SVM Algorithm," arXiv:2205.02689, 2022. https://arxiv.org/abs/2205.02689

Repository
5. cam-n/human-detection-hog-svm, commit a24c59ff90. https://github.com/cam-n/human-detection-hog-svm
6. Repo gốc mục 8 (404): https://github.com/LolwahThamer/FBGA-Based_Support_Vector_Machine_Classifier
7. scikit-learn 1.9.1, commit 866c0f51e7. https://github.com/scikit-learn/scikit-learn ; LinearSVC: https://scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVC.html
8. LIBSVM 3.37, commit 6b90713908. https://github.com/cjlin1/libsvm
9. floAfentaki/EDA-Driven-ML-Circuits-for-Flexible-Electronics (repo 4, đi kèm bài 8). https://github.com/floAfentaki/EDA-Driven-ML-Circuits-for-Flexible-Electronics
10. Bằng chứng tuần 2 của nhóm: `reference/week2/WEEK2_EVIDENCE.md` và `reference/week2/logs/`

Nền tảng
11. Terasic, *DE2i-150 User Manual*, 21/4/2016. Bản trong máy: `docs/de2i_150_manual.pdf` (tr. 6-9, 10, 28, 30-33, 45-46, 85-89)
12. Terasic, trang sản phẩm DE2i-150. https://www.terasic.com.tw/cgi-bin/page/archive.pl?Language=English&CategoryNo=167&No=529
13. Altera, *Cyclone IV Device Handbook*, Vol. 1, Ch. 1 "Cyclone IV FPGA Device Family Overview," CYIV-51001-2.0, 3/2016 (Bảng 1-1, 1-2, tr. 1-8). Bản đọc: https://www.ecb.torontomu.ca/~courses/coe718/Data-Sheets/sopc/cyiv-51001.pdf ; trang Intel: https://www.intel.com/content/www/us/en/content-details/654630/cyclone-iv-device-handbook-volume-1-chapter-1-fpga-device-family-overview.html
14. Xilinx, *Zynq-7000 SoC Data Sheet: Overview*, DS190 v1.11.1, 2/7/2018, tr. 3. https://docs.amd.com/v/u/en-US/ds190-Zynq-7000-Overview ; bản đọc: https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf
15. Digilent, *Cora Z7 Reference Manual*. https://digilent.com/reference/programmable-logic/cora-z7/reference-manual ; bản in 30/7/2019: https://sites.temple.edu/silage/files/2022/04/cora_z7_rm.pdf
16. Digilent, *Arty Z7 Reference Manual*. https://digilent.com/reference/programmable-logic/arty-z7/reference-manual ; bản in 31/7/2019: https://assets.testequity.com/te1/Documents/pdf/digilent/Digilent_Arty_Z7_Reference_Manual.pdf
17. CNX Software, "PYNQ-Z2 Python FPGA Board Adds Raspberry Pi Header, 24-Bit Audio Codec," 25/3/2019 (nguồn thứ cấp). https://www.cnx-software.com/2019/03/25/pynq-z2-python-fpga-board-raspberry-pi-header-audio-codec/
18. PYNQ project. https://www.pynq.io/ ; AMD AUP PYNQ-Z2 (không truy cập được): https://www.amd.com/en/corporate/university-program/aup-boards/pynq-z2.html

Sản phẩm thương mại
19. AMD, *DPUCZDX8G for Zynq UltraScale+ MPSoCs Product Guide*, PG338 v4.1, 23/1/2023. https://docs.amd.com/r/en-US/pg338-dpu/Architecture-of-the-DPUCZDX8G ; https://docs.amd.com/r/en-US/pg338-dpu/Hardware-Architecture
20. AMD, Vitis AI 3.5 documentation. https://xilinx.github.io/Vitis-AI/3.5/html/docs/workflow-system-integration ; https://xilinx.github.io/Vitis-AI/3.5/html/docs/workflow-model-development.html
21. Microchip, VectorBlox SDK 3.2. https://github.com/Microchip-Vectorblox/VectorBlox-SDK (README, docs/VectorBloxPG.md, tutorials/README.md)
22. Lattice Semiconductor, sensAI. https://www.latticesemi.com/solutions/solutions/solutionsdetails02/sensai
23. Efinix, TinyML Platform. https://github.com/Efinix-Inc/tinyml (README.md, tinyml_hello_world/README.md, docs/faq.md)
24. MathWorks, ClassificationSVM Predict. https://www.mathworks.com/help/stats/classificationsvmpredict.html
25. Altera, FPGA AI Suite (chưa xác minh): https://www.intel.com/content/www/us/en/docs/programmable/768970/2025-1/getting-started-guide-document-revision.html
