# Hướng dẫn test bộ phân loại Iris SVM trên board DE2i-150

Hướng dẫn này dành cho người **chưa từng dùng FPGA**: làm lần lượt từng bước, so kết quả thấy được với kết quả mong đợi, và quay/chụp lại để làm minh chứng.

Hướng dẫn dùng **bản code mới** của dự án (RTL trong `rtl/`, tách module và viết theo quy ước của môn học). File nạp là các file trong `build/quartus/sof/`. **Không dùng** các file `.sof` trong `reference/iris_svm_de2i_150_last_run/quartus/output_files/`: đó là bản cũ đã chạy board ngày 15/12/2026.

Tổng thời gian: khoảng 1,5–2 giờ, gồm 20 phút chuẩn bị ở nhà và khoảng 1 giờ bên board.

---

## Mục lục

1. [Bạn sẽ làm gì](#1-bạn-sẽ-làm-gì)
2. [Cần chuẩn bị gì](#2-cần-chuẩn-bị-gì)
3. [Làm quen với board](#3-làm-quen-với-board)
4. [Chuẩn bị ghi minh chứng](#4-chuẩn-bị-ghi-minh-chứng)
5. [Bước A – Ở nhà: mô phỏng và chạy thử không cần board](#5-bước-a--ở-nhà-mô-phỏng-và-chạy-thử-không-cần-board)
6. [Bước B – Nối dây](#6-bước-b--nối-dây)
7. [Bước C – Nạp file và kiểm tra đúng bản code mới](#7-bước-c--nạp-file-và-kiểm-tra-đúng-bản-code-mới)
8. [Bước D – (Tùy chọn) Thử I/O của board](#8-bước-d--tùy-chọn-thử-io-của-board)
9. [Bước E – Chế độ độc lập: 8 mẫu có sẵn trên chip](#9-bước-e--chế-độ-độc-lập-8-mẫu-có-sẵn-trên-chip)
10. [Bước F – Tự kiểm tra trên chip (BIST)](#10-bước-f--tự-kiểm-tra-trên-chip-bist)
11. [Bước G – Chế độ PC: gửi 30 và 150 mẫu qua UART](#11-bước-g--chế-độ-pc-gửi-30-và-150-mẫu-qua-uart)
12. [Bước H – Lặp lại với kiến trúc shared](#12-bước-h--lặp-lại-với-kiến-trúc-shared)
13. [Bước I – Thu dọn và sắp xếp dữ liệu](#13-bước-i--thu-dọn-và-sắp-xếp-dữ-liệu)
14. [Phiếu ghi kết quả](#14-phiếu-ghi-kết-quả)
15. [Xử lý sự cố](#15-xử-lý-sự-cố)
16. [Phụ lục: phiên bản công cụ và mức độ tương thích](#16-phụ-lục-phiên-bản-công-cụ-và-mức-độ-tương-thích)

---

## 1. Bạn sẽ làm gì

Mạch trên FPGA nhận 4 số đo của một bông hoa Iris (chiều dài và chiều rộng đài hoa, cánh hoa), rồi cho biết hoa thuộc loài nào: **lớp 0** = setosa, **lớp 1** = versicolor, **lớp 2** = virginica. Có hai phiên bản mạch, mỗi bản là một file nạp riêng:

| File nạp | Kiến trúc | Số chu kỳ clock để ra kết quả (latency) |
|---|---|---|
| `build/quartus/sof/iris_parallel.sof` | **parallel**: 12 phép nhân chạy song song | 3 chu kỳ = 60 ns |
| `build/quartus/sof/iris_shared.sof` | **shared**: 4 bộ nhân dùng chung | 6 chu kỳ = 120 ns |

Với mỗi file, bạn sẽ thử 3 chế độ:

1. **Chế độ độc lập:** chọn 1 trong 8 mẫu có sẵn trên chip bằng công tắc, bấm nút, đọc kết quả trên LED 7 đoạn. Không cần máy tính.
2. **Chế độ tự kiểm tra (BIST):** chip tự chạy 150 (hoặc 30) mẫu và hiện số câu đúng.
3. **Chế độ PC:** máy tính gửi mẫu qua cáp USB-UART, chip trả lời, phần mềm trên máy tính tính độ chính xác và thời gian.

Ngoài ra bạn quay lại một đoạn **mô phỏng** (waveform) để chứng minh mạch xử lý một mẫu đúng 3 hoặc 6 chu kỳ.

**Kết quả mong đợi** được lấy từ mô phỏng của bản code mới (35/35 testbench PASS) và trùng với lần chạy board ngày 15/12/2026:

| | Parallel | Shared |
|---|---|---|
| 30 mẫu test | 27/30 (90,00 %) | 27/30 (90,00 %) |
| Toàn bộ 150 mẫu | 142/150 (94,67 %) | 142/150 (94,67 %) |
| Số câu trả lời khác mô hình số nguyên Q4.12 | 0 | 0 |
| Latency đo trên chip | 3 chu kỳ | 6 chu kỳ |
| BIST 150 / 30 mẫu | `P142` / `P027` | `P142` / `P027` |
| Hiển thị latency | `L-03` | `L-06` |

---

## 2. Cần chuẩn bị gì

### 2.1. Phần cứng

| Thứ cần có | Ghi chú |
|---|---|
| Board Terasic **DE2i-150** + adapter nguồn 12 V đi kèm | Chip FPGA trên board: Cyclone IV GX `EP4CGX150DF31C7` |
| Cáp USB (đầu vuông) để nạp mạch | Cắm vào cổng **USB Blaster** của board |
| Module **USB-to-UART TTL 3,3 V** (loại CP2102/CP210x; lần trước dùng CP210x) | Phải chọn mức **3,3 V**. Không dùng module chỉ có 5 V |
| 3 sợi dây cắm (jumper) cái–cái | Nối module UART vào hàng chân GPIO `JP3` |
| Điện thoại có camera | Quay board (LED, công tắc) |

### 2.2. Phần mềm trên máy tính dùng để test (Windows)

| Phần mềm | Dùng để | Bản đã kiểm tra với code mới |
|---|---|---|
| **Quartus Prime Programmer** | Nạp file `.sof` vào FPGA | Máy nhóm dùng ngày 15/12 có **Quartus Prime 25.1std**. Máy của Phong có **Quartus Prime 20.1.1**. Bản nào cũng được (xem mục 16) |
| **Questa Altera Starter FPGA Edition 2025.2** hoặc **ModelSim Intel FPGA Starter 2020.1** | Mô phỏng và quay waveform | Đã chạy cả hai: kết quả giống hệt nhau |
| **Python 3** (khuyên dùng 3.10 trở lên; nên có `matplotlib` để xuất hình PNG) | Chạy phần mềm PC | Không cần cài `pyserial`: đã có sẵn trong gói |
| **OBS Studio** (miễn phí) hoặc **Snipping Tool** của Windows 11 | Quay màn hình | Xem mục 4 |
| Driver **USB-Blaster** và driver **CP210x** | Để Windows nhận cáp | Xem mục 15 nếu Windows không nhận |

### 2.3. Thư mục dự án

1. Chép toàn bộ thư mục dự án `iris_svm` vào một đường dẫn **không có dấu tiếng Việt và không có khoảng trắng**, ví dụ `C:\iris_svm`. Lần trước Questa đã báo lỗi vì đường dẫn có dấu (`D:\ET5080E VHDL\BÁO CÁO PROJECT\...`).
2. Chép riêng thư mục `reference\iris_svm_de2i_150_last_run` ra `C:\iris_pc_demo`. Đây là phần mềm PC có giao diện, dùng ở bước G. Chép ra ngoài để các file kết quả nó xuất ra không ghi vào thư mục `reference` của dự án.

Trong tài liệu này, **"thư mục dự án"** là `C:\iris_svm`. Mọi lệnh đều gõ trong **PowerShell** sau khi chuyển vào thư mục đó:

```powershell
cd C:\iris_svm
```

### 2.4. Kiểm tra nhanh file nạp là bản mới

Chạy lệnh:

```powershell
certutil -hashfile quartus\sof\iris_parallel.sof SHA256
certutil -hashfile quartus\sof\iris_shared.sof SHA256
```

Kết quả phải trùng với bảng dưới. Bảng này được lấy từ bản build ngày 16/12/2026, 21:34 bằng Quartus 20.1.1, và bản build đó mới hơn mọi file RTL hiện có.

| File | SHA-256 | Checksum Quartus in ra khi nạp |
|---|---|---|
| `iris_parallel.sof` | `e06ecde743e8dfccde49e500db045687b916dce39d58cf93c6a3e465a575aab3` | `0x00870019` |
| `iris_shared.sof` | `50e302a0bec96bf5846cda05b4272e1f322b3e97b5b5ae52c53b8d24eb4a2108` | `0x007D554B` |
| `board_io_test.sof` | `7c0d5e1f36f5585482a07a8ffa02a9fe3b45018a23fa2bdb5e4af4de64665905` | `0x0074DDE8` |
| `iris_parallel_db9.sof` | `81056db186825afa2a7c9c002c8f7d21882ec1aa1f8c1b87dcdfbbc6903a8ded` | `0x00873F1F` |
| `iris_shared_db9.sof` | `3ad9cd7ba09a58e49e672ddae9ed3ea6596809549c09a00f22b36dd4fa284aef` | `0x007D5595` |

> Lần chạy ngày 15/12 dùng file của gói cũ, checksum `0x00886495`. Nếu thấy số này khi nạp tức là đang nạp **nhầm bản cũ**.

Các file `_db9` dùng khi nối UART qua cổng DB9 (RS-232) của board thay cho hàng chân `JP3`. Hướng dẫn này dùng `JP3` như lần trước.

---

## 3. Làm quen với board

Board nằm ngang, các công tắc gạt ở mép dưới. Mỗi công tắc, nút và LED đều có **nhãn in trên board** (SW0, KEY0, LEDG0, HEX0…). Luôn đọc nhãn, đừng đếm vị trí.

| Bộ phận | Nhãn trên board | Cách dùng trong bài |
|---|---|---|
| Công tắc gạt | `SW0` … `SW17` | Chỉ dùng `SW0`–`SW5`. **Gạt lên = 1, gạt xuống (sát mép board) = 0** |
| Nút bấm | `KEY0` … `KEY3` | `KEY0` = reset (xóa hết); `KEY1` = chạy. Chỉ dùng 2 nút này |
| LED xanh lá | `LEDG0` … `LEDG8` | `LEDG0`–`LEDG7` báo trạng thái (bảng dưới) |
| LED đỏ | `LEDR0` … `LEDR17` | `LEDR0`–`LEDR7` là bộ đếm nhị phân 8 bit (`LEDR7` là bit cao nhất) |
| LED 7 đoạn | `HEX0` … `HEX7` | Chỉ dùng 4 chữ số `HEX3 HEX2 HEX1 HEX0` (đọc từ trái sang phải). Các chữ số còn lại có thể tắt |
| Công tắc nạp | `SW19` (RUN/PROG) | **Luôn để ở RUN.** Công tắc này **không** nằm trong hàng `SW0–SW17`. Nó nằm ở **góc trên bên phải** board, ngay dưới cổng USB Blaster, cạnh mép phải; manual ghi là "Programming Mode Switch" (tr. 5 Hình 1-1, tr. 29 Hình 3-5). Gạt về phía có chữ RUN in trên board |
| Cổng USB Blaster | `USB Blaster` | Cáp nạp mạch |
| Hàng chân GPIO | `JP3` (40 chân) | Nối module USB-UART |

**Ý nghĩa của LED xanh lá:**

| LED | Chế độ PC / độc lập | Chế độ tự kiểm tra (BIST) |
|---|---|---|
| `LEDG0` | sáng khi kết quả là lớp 0 | sáng: mọi câu trả lời khớp mô hình |
| `LEDG1` | sáng khi kết quả là lớp 1 | sáng: có câu trả lời **khác** mô hình (lỗi) |
| `LEDG2` | sáng khi kết quả là lớp 2 | đang chạy (rất nhanh, gần như không thấy) |
| `LEDG3` | đã có kết quả | đã chạy xong |
| `LEDG4` | **tắt = parallel, sáng = shared** | như bên trái |
| `LEDG5` | tắt = chế độ PC, sáng = chế độ độc lập | sáng |
| `LEDG6` | nhấp nháy mỗi khi nhận một byte từ PC | sáng = đang chọn bộ 30 mẫu |
| `LEDG7` | sáng = khung vừa nhận bị sai checksum | như bên trái |

**Cách chọn chế độ bằng công tắc:**

| Chế độ | `SW4` | `SW0` | Khác |
|---|---|---|---|
| PC | 0 | 0 | |
| Độc lập | 0 | 1 | `SW3 SW2 SW1` chọn mẫu 0…7 |
| Tự kiểm tra (BIST) | 1 | bất kỳ | `SW5` = 0: 150 mẫu, = 1: 30 mẫu; `SW3` = 1: xem latency |

> **Lưu ý:** với bản code mới, nếu PC gửi dữ liệu khi board **không** ở chế độ PC thì dữ liệu bị bỏ qua và PC không nhận được trả lời. Bản cũ thì giữ lại và trả lời muộn. Vì vậy phải gạt công tắc về chế độ PC **trước** khi chạy phần mềm PC.

**Những việc không được làm** (board đi mượn):

- Không gạt `SW19` sang PROG, không nạp file `.pof`. Chỉ nạp `.sof`: file này chỉ ghi vào bộ nhớ tạm của FPGA, tắt nguồn là board trở về như cũ.
- Không nối chân 5 V hay VCC của module UART vào board. Không cắm gì vào chân 11 của `JP3` (chân 5 V).

---

## 4. Chuẩn bị ghi minh chứng

### 4.1. Tạo thư mục lưu dữ liệu

Trong thư mục dự án, tạo một thư mục theo ngày test (thay `YYYYMMDD` bằng ngày, ví dụ `20261222`):

```powershell
$D = "measurements\board_YYYYMMDD"
New-Item -ItemType Directory -Force "$D\program", "$D\photos", "$D\pc_gui", "$D\sim", "$D\videos" | Out-Null
```

| Thư mục | Chứa gì |
|---|---|
| `program\` | Log nạp mạch, ảnh cửa sổ Programmer |
| `photos\` | Ảnh chụp board ở từng bước |
| `pc_gui\` | Các thư mục kết quả do phần mềm PC xuất ra |
| `sim\` | Ảnh waveform, file transcript mô phỏng |
| `videos\` | Video quay màn hình và video quay board |

Kết quả của script đo dòng lệnh (`board/board_pc_run.py`) tự lưu vào `measurements\<thời gian>_<kiến trúc>_<bộ mẫu>\`. Cuối buổi mới chuyển vào thư mục trên.

### 4.2. Công cụ quay màn hình

- **OBS Studio** (khuyên dùng, quay được cả màn hình): cài từ obsproject.com → ô **Sources** bấm `+` → **Display Capture** → OK. Vào **Settings → Output**, đặt *Recording Format* = `mp4` và *Recording Path* = thư mục `videos\` ở trên. Bấm **Start Recording** / **Stop Recording**.
- **Snipping Tool** (có sẵn trên Windows 11): mở Snipping Tool → chọn biểu tượng máy quay (**Record**) → **New** → kéo chọn vùng màn hình → **Start**. Khi xong, bấm Stop rồi lưu file vào `videos\`.

### 4.3. Cách quay cho dễ dùng làm minh chứng

- Để **đồng hồ Windows** (góc phải thanh taskbar) hiện trong khung hình màn hình. Như vậy có thể ghép video màn hình với video quay board theo giờ.
- Quay board bằng điện thoại: đặt máy cố định, quay thẳng từ trên xuống, thấy được cả `HEX3–HEX0`, hàng LED xanh lá và các công tắc `SW0–SW5`. Tránh chói đèn trên LED 7 đoạn.
- Mỗi lần đổi bước, **nói to** (hoặc giơ tờ giấy ghi) tên bước, ví dụ "Bước E, parallel, mẫu số 3".
- Đặt tên file chữ thường, nối bằng gạch dưới, theo thứ tự quay:

| File | Nội dung |
|---|---|
| `v01_sim_waveform_parallel.mp4` | Bước A: mô phỏng, waveform 3 chu kỳ |
| `v02_program_parallel.mp4` | Bước C: nạp `iris_parallel.sof`, thấy checksum `0x00870019` |
| `v03_board_parallel_standalone_bist.mp4` | Bước E và F với parallel (quay board) |
| `v04_pc_parallel.mp4` | Bước G với parallel (quay màn hình) |
| `v05_board_parallel_pc.mp4` | Bước G với parallel (quay board trong lúc PC gửi dữ liệu) |
| `v06_program_shared.mp4` … `v09_board_shared_pc.mp4` | Như trên với shared |

---

## 5. Bước A – Ở nhà: mô phỏng và chạy thử không cần board

Mục đích: chắc chắn bản code mới chạy đúng trên máy bạn trước khi đi mượn board, và có sẵn video waveform.

### A1. Chạy toàn bộ testbench (khoảng 5 phút)

ModelSim 2020.1 (nếu lệnh `vsim` đã có trong PATH):

```powershell
python sim\run_all.py
```

Questa 2025.2 (chỉnh đường dẫn cho đúng chỗ cài trên máy):

```powershell
$env:SIM_BIN = "C:\altera_lite\25.1std\questa_fse\win64"
python sim\run_all.py
```

**Mong đợi:** dòng cuối là `35 tests, 35 passed, 0 failed`. Kết quả nằm trong `sim\results.txt`.

> Lệnh này ghi đè `sim\results.txt` và `sim\logs\`. Trên máy của Phong, hai file này là số liệu ModelSim đang dùng cho báo cáo. Nếu chạy trên máy đó bằng Questa, hãy chạy trong một bản sao của thư mục dự án. (Hai trình mô phỏng cho cùng kết quả, đã đối chiếu từng dòng.)

### A2. Quay waveform một mẫu đi qua mạch

Mở ModelSim hoặc Questa → **File → Change Directory…** → chọn thư mục dự án. Trong ô **Transcript** ở dưới cùng, gõ:

```tcl
do sim/do/gui/show_pc_frame.do
```

Macro này làm các việc sau:

1. Biên dịch toàn bộ RTL và testbench của board.
2. Mô phỏng: 8 mẫu ROM, 166 khung UART, các khung lỗi, BIST…
3. Chỉ hiện 16 tín hiệu chính.
4. Tự phóng to vào khung UART đầu tiên và đặt hai con trỏ vàng ở `valid_in` và `valid_out`.

Khi chạy xong (khoảng 10–30 giây), Transcript in ra:

```
# PASS: tb_de2i150_top 2156 checks, 0 errors
# PC frame accepted at 40690 ns; valid_in at 40730 ns; valid_out at 40790 ns
# Core latency = 60 ns = 3 clock cycles (expected 3)
```

Phóng to cửa sổ **Wave** ra toàn màn hình (nút phóng to ở góc phải, hoặc **Window → Undock** rồi phóng to). Bắt đầu quay (`v01_...`), rồi chỉ chuột theo thứ tự từ trên xuống:

| Tín hiệu | Thấy gì |
|---|---|
| `rx_valid`, `rx_byte` | Byte cuối của khung đến: `rx_byte` đổi từ `33` sang `b3` (byte kiểm tra XOR) |
| `frame_valid` | Xung 1 chu kỳ: khung 10 byte hợp lệ |
| `valid_in` (con trỏ 1) | Mạch SVM nhận mẫu |
| `lat_cnt` | Đếm 0 → 1 → 2 → 3 |
| `valid_out` (con trỏ 2) | Mạch SVM ra kết quả, cách con trỏ 1 đúng **60 ns = 3 chu kỳ**. Khoảng cách in ở thanh dưới cùng của Wave |
| `pred_class`, `res_lat` | Lớp dự đoán, latency 3 được giữ lại để gửi về PC |
| `send_resp`, `tx_start`, `tx_data` | Bắt đầu trả lời: byte đầu `55` |
| `UART_TXD` | Đường truyền về PC bắt đầu đi xuống (bit start) |
| `infer_cnt` | Số lần suy luận tăng 8 → 9 |

Làm lại với core shared (khoảng cách hai con trỏ phải là **120 ns = 6 chu kỳ**), quay thành `v01_sim_waveform_shared.mp4`:

```tcl
do sim/do/gui/show_pc_frame.do 1
```

Chụp ảnh màn hình Wave của cả hai lần, lưu vào `sim\`. Lưu luôn Transcript: **File → Save Transcript As…** → lưu thành `sim\transcript_parallel.txt`.

> Testbench chạy UART ở 3,125 Mbaud (16 chu kỳ/bit) để mô phỏng nhanh; board thật chạy 115200 baud. Phần còn lại của mạch giống hệt mạch nạp lên board.

### A3. Chạy thử phần mềm PC khi chưa có board

```powershell
python board\board_pc_run.py --mock --arch parallel --scope all
```

**Mong đợi:** `accuracy (first pass): 142/150`, `class differs from the Q4.12 reference: 0`. Dòng đầu ghi `MOCK`: đây chỉ là câu trả lời giả lập để kiểm tra script, **không** phải kết quả board. Có thể xóa thư mục `measurements\..._mock` vừa tạo.

Mở thử giao diện: nháy đúp `C:\iris_pc_demo\OPEN_PC_DEMO_UART.bat`. Chọn **Offline Simulation**, bấm **Run Held-Out Test Set (30 Samples)** để làm quen. Kết quả ở chế độ này là giả lập, không dùng làm minh chứng.

---

## 6. Bước B – Nối dây

**Tắt nguồn board trước khi nối dây.**

1. Đặt board trên mặt bàn khô, không có vật kim loại bên dưới.
2. Gạt `SW19` (RUN/PROG) về **RUN**. Công tắc nằm ở góc trên bên phải board, ngay dưới cổng USB Blaster (manual tr. 28–29, Hình 3-5).
3. Nối module USB-UART (đã chọn 3,3 V) vào `JP3` bằng 3 dây (manual tr. 41 Hình 3-15, tr. 42 Bảng 3-11):

```
        JP3 (nhìn từ trên xuống, chân 1 có ký hiệu tam giác hoặc ô vuông)
   chân 1  GPIO[0]  ●  ●  GPIO[1]  chân 2
   chân 3           ●  ●           chân 4
   chân 5           ●  ●           chân 6
   chân 7           ●  ●           chân 8
   chân 9           ●  ●           chân 10
   chân 11   5 V    ●  ●   GND     chân 12
```

| Chân `JP3` | Tín hiệu FPGA | Nối vào chân của module USB-UART |
|---|---|---|
| **1** (`GPIO[0]`, chân FPGA `G16`) | FPGA **nhận** | **TXD** của module |
| **2** (`GPIO[1]`, chân FPGA `F17`) | FPGA **gửi** | **RXD** của module |
| **12** | GND | **GND** của module |
| 11 | 5 V | **KHÔNG cắm** |

Nhớ quy tắc: **TX của bên này nối RX của bên kia**. Không nối chân VCC/3V3/5V của module.

4. Cắm module USB-UART vào máy tính. Mở **Device Manager → Ports (COM & LPT)**: phải thấy `Silicon Labs CP210x USB to UART Bridge (COMx)`. Ghi lại số `COMx`; lần trước là `COM3`.
5. Cắm cáp USB vuông từ máy tính vào cổng **USB Blaster** của board.
6. Cắm adapter 12 V và bật công tắc nguồn của board.

📷 Chụp ảnh phần dây nối, thấy rõ chân 1, 2, 12, lưu thành `photos\01_wiring.jpg`.

---

## 7. Bước C – Nạp file và kiểm tra đúng bản code mới

Bắt đầu quay màn hình (`v02_program_parallel.mp4`).

### Cách 1: dùng giao diện

1. Mở **Quartus Prime Programmer**: trong Quartus chọn **Tools → Programmer**, hoặc mở trực tiếp "Quartus Prime Programmer" từ menu Start.
2. Bấm **Hardware Setup…**, chọn `USB-Blaster [USB-0]` → **Close**.
3. Ô **Mode**: chọn `JTAG`.
4. Bấm **Add File…** và chọn `C:\iris_svm\quartus\sof\iris_parallel.sof`.
5. Đánh dấu ô **Program/Configure** ở dòng `EP4CGX150DF31`.
6. Bấm **Start**. Thanh **Progress** lên `100% (Successful)`.
7. Trong ô thông báo bên dưới, tìm dòng `Using programming file ...iris_parallel.sof with checksum 0x00870019`. Đây là bằng chứng đã nạp đúng bản code mới. Chụp màn hình lưu vào `program\program_parallel.png`.

### Cách 2: dùng dòng lệnh (có log để lưu)

Thay `<QUARTUS>` bằng thư mục cài Quartus:
- máy cài Quartus 25.1std đầy đủ: `C:\altera_lite\25.1std\quartus`;
- máy chỉ cài gói Programmer 25.1std, như máy Phong từ 19/12/2026: `C:\altera_lite\25.1std\qprogrammer`.

```powershell
& "<QUARTUS>\bin64\quartus_pgm.exe" -l
& "<QUARTUS>\bin64\quartus_pgm.exe" -c "USB-Blaster [USB-0]" -m JTAG -o "p;quartus\sof\iris_parallel.sof@1" *> "$D\program\program_parallel.log"
Get-Content "$D\program\program_parallel.log"
```

**Mong đợi trong log:**

- `Using programming file quartus\sof\iris_parallel.sof with checksum 0x00870019`
- `Device 1 contains JTAG ID code 0x028040DD` (đúng chip EP4CGX150DF31; lần trước cũng là số này)
- `Configuration succeeded -- 1 device(s) configured`

### Ngay sau khi nạp

Bấm `KEY0` một lần. Bắt đầu quay board bằng điện thoại (`v03_...`). Kiểm tra:

- `HEX3–HEX0` hiện ` ---` (một ô trống và ba dấu gạch).
- `LEDG4` **tắt** (parallel), `LEDR0–7` tắt.

📷 `photos\02_after_program_parallel.jpg`

---

## 8. Bước D – (Tùy chọn) Thử I/O của board

Chỉ làm bước này khi muốn kiểm tra dây và nút trước, hoặc khi các bước sau cho kết quả lạ. Nạp `quartus\sof\board_io_test.sof` (checksum `0x0074DDE8`) giống bước C.

| Thao tác | Mong đợi |
|---|---|
| Vừa nạp xong | `LEDG8` (ở giữa các chữ số 7 đoạn) nhấp nháy 1 lần/giây; `HEX7–HEX5` đếm |
| Gạt lần lượt `SW0` … `SW17` | LED đỏ ngay trên công tắc đó sáng; `HEX4–HEX0` hiện giá trị các công tắc |
| Giữ `KEY0` … `KEY3` | `LEDG0` … `LEDG3` sáng khi giữ |
| Thử UART (lệnh dưới, đổi `COM3` thành cổng của bạn) | In ra `b'IRIS'`; `LEDG7` đổi trạng thái theo mỗi byte |

```powershell
python -c "import sys; sys.path.insert(0, r'C:\iris_pc_demo\pc_demo\vendor'); import serial; s = serial.Serial('COM3', 115200, timeout=1); s.write(b'IRIS'); print(s.read(4))"
```

**Kiểm tra dây GND.** Lệnh thử UART ở trên không kiểm tra được dây GND, vì board và module còn nối đất chung qua cổng USB của máy tính. Chạy thêm lệnh sau (đổi `COM3` cho đúng):

```powershell
python board\diagnostics\gpio_scan_check.py --port COM3
```

Script nạp mạch thử `quartus\sof\gpio_scan.sof`. Mạch này bật điện trở kéo lên trên cả 36 chân dữ liệu của `JP3` và báo về máy những chân đang bị kéo xuống 0 V.

| Script in ra | Ý nghĩa |
|---|---|
| `no JP3 data pin is held low` | Dây GND không nằm ở chân dữ liệu nào. Nếu dây đã cắm vào header thì nó đang ở chân 12 hoặc 30 (GND): **đúng**. Riêng trường hợp dây không cắm vào đâu thì script không phát hiện được |
| `GPIO[k] = JP3 pin n is held low` | Dây GND đang cắm nhầm vào chân `n`: chuyển sang chân 12 |
| `only 0 report(s) received` | Hai dây TX/RX (chân 1, 2) chưa đúng: kiểm tra lại trước |

Xong bước này thì nạp lại `iris_parallel.sof` (bước C).

---

## 9. Bước E – Chế độ độc lập: 8 mẫu có sẵn trên chip

Đặt `SW4 = 0`, `SW0 = 1`; lúc này `LEDG5` sáng. Với mỗi dòng trong bảng: gạt `SW3 SW2 SW1` cho đúng, **bấm `KEY1` một lần**, rồi đọc `HEX3–HEX0`. Giữ điện thoại quay liên tục.

| Mẫu | `SW3` | `SW2` | `SW1` | Hoa số (trong bộ 150) | Loài thật | HEX phải hiện | LED xanh sáng |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 38 | 0 | ` C-0` | `LEDG0`, `LEDG3`, `LEDG5` |
| 1 | 0 | 0 | 1 | 42 | 0 | ` C-0` | `LEDG0`, `LEDG3`, `LEDG5` |
| 2 | 0 | 1 | 0 | 22 | 0 | ` C-0` | `LEDG0`, `LEDG3`, `LEDG5` |
| 3 | 0 | 1 | 1 | 57 | 1 | ` C-1` | `LEDG1`, `LEDG3`, `LEDG5` |
| 4 | 1 | 0 | 0 | 93 | 1 | ` C-1` | `LEDG1`, `LEDG3`, `LEDG5` |
| 5 | 1 | 0 | 1 | 56 | 1 | ` C-2` ⚠ | `LEDG2`, `LEDG3`, `LEDG5` |
| 6 | 1 | 1 | 0 | 127 | 2 | ` C-2` | `LEDG2`, `LEDG3`, `LEDG5` |
| 7 | 1 | 1 | 1 | 147 | 2 | ` C-2` | `LEDG2`, `LEDG3`, `LEDG5` |

⚠ Mẫu 5 là mẫu **mô hình đoán sai** (loài thật là 1, mô hình ra 2). Thấy ` C-2` tức là **mạch đúng**: phần cứng phải cho kết quả giống hệt mô hình, kể cả chỗ mô hình sai.

Mỗi lần bấm `KEY1`, bộ đếm `LEDR7…LEDR0` tăng 1 (đếm nhị phân).

📷 Chụp ít nhất mẫu 0, 3, 5 và 7: `photos\03_standalone_parallel_s0.jpg`, …

---

## 10. Bước F – Tự kiểm tra trên chip (BIST)

| # | Thao tác | HEX phải hiện | LED |
|---|---|---|---|
| F1 | Gạt `SW4 = 1`, `SW5 = 0`, `SW3 = 0` | `----` | `LEDG5` sáng |
| F2 | Bấm `KEY1` | `P142` (chạy xong gần như tức thì) | `LEDG0`, `LEDG3` sáng; `LEDG1` **tắt**; `LEDR7…0` = `10010110` (= 150) |
| F3 | Gạt `SW3 = 1` | `L-03` | |
| F4 | Gạt `SW3 = 0`, `SW5 = 1`, bấm `KEY1` | `P027` | `LEDG6` sáng; `LEDR7…0` = `00011110` (= 30) |
| F5 | Gạt `SW3 = 1` | `L-03` | |

Ý nghĩa:

- `P142`: chip tự đưa 150 mẫu qua mạch SVM, đúng 142 mẫu, và **mọi** câu trả lời khớp mô hình số nguyên.
- `L-03`: chip đo được latency 3 chu kỳ.

Nếu thấy chữ `E` thay cho `P`, hoặc `LEDG1` sáng, nghĩa là có câu trả lời khác mô hình. Ghi lại, chụp ảnh, xem mục 15.

📷 `photos\04_bist150_parallel.jpg` (P142), `05_latency_parallel.jpg` (L-03), `06_bist30_parallel.jpg` (P027). Dừng video `v03`.

---

## 11. Bước G – Chế độ PC: gửi 30 và 150 mẫu qua UART

### G1. Chuẩn bị

1. Gạt `SW4 = 0`, `SW0 = 0`, `SW3 = 0`, `SW5 = 0`; `LEDG5` phải **tắt**.
2. Bấm `KEY0` một lần (reset). HEX hiện ` ---`.
3. Bắt đầu quay màn hình (`v04_pc_parallel.mp4`) và quay board bằng điện thoại (`v05_...`). Trong lúc PC gửi dữ liệu, `LEDG6` sẽ nhấp nháy và `LEDR` đếm lên.

### G2. Chạy bằng giao diện (để quay video trình diễn)

1. Nháy đúp `C:\iris_pc_demo\OPEN_PC_DEMO_UART.bat`. Cửa sổ "Terasic DE2i-150 Iris SVM — PC <-> FPGA UART Demo & Telemetry (115200 8N1)" mở ra.
2. Mục **1**: chọn **Real DE2i-150 Board (COM Port)** và chọn cổng `COMx … CP210x`. Nếu không thấy cổng, bấm **Refresh COM Ports**.
3. Mục **2**: bấm **Run Held-Out Test Set (30 Samples)**. Thanh tiến độ chạy đến `Done (30/30)`. Kiểm tra khung kết quả:

   | Dòng | Phải thấy |
   |---|---|
   | `Detected FPGA Core` | `PARALLEL (3.0 cycles = 60.0 ns @ 50 MHz)` |
   | `Classification Accuracy` | `90.00% (27/30)` |
   | `Confusion Matrix (3x3)` | `[[10, 0, 0], [0, 8, 2], [0, 1, 9]]` |
   | `Mismatches vs Q4.12 RTL` | `0 (expected = 0)` |
   | `Measured PC RTT (ms)` | Ghi lại nguyên dòng. Lần trước trung vị khoảng 1,8 ms. Đây là thời gian khứ hồi qua USB và Windows, nên có dao động |

4. Bấm `KEY0` trên board, rồi bấm **Run Full Iris Dataset (150 Samples)**:

   | Dòng | Phải thấy |
   |---|---|
   | `Classification Accuracy` | `94.67% (142/150)` |
   | `Confusion Matrix (3x3)` | `[[50, 0, 0], [0, 45, 5], [0, 3, 47]]` |
   | `Mismatches vs Q4.12 RTL` | `0 (expected = 0)` |

5. Board lúc này hiện ` C-k`, với `k` là lớp của mẫu cuối cùng.
6. Bấm **Open Exported Figures Folder**. Mỗi lần chạy, giao diện tạo một thư mục `C:\iris_pc_demo\pc_demo_outputs\<ngày>_<giờ>_test30` (hoặc `_all150`), gồm `summary_report.txt`, `results.json` và các hình `fig1`–`fig6`. Chép các thư mục này vào `pc_gui\parallel\`.

> ⚠ **Không dùng phần "VERIFIED EP4CGX150DF31C7 QUARTUS 25.1std RESOURCE, TIMING & POWER" trong khung kết quả, cũng như hình `fig5_resource_utilization` và `fig6_power_and_efficiency`.** Giao diện này lấy các số đó từ một file có sẵn của **bản build cũ** (2305 LE, Fmax 54,25 MHz…), không đo từ file `.sof` đang chạy. Số tài nguyên và timing của bản code mới nằm trong `quartus\results_summary.md` (Quartus 20.1.1: parallel 2196 LE, Fmax 73,02 MHz; shared 1073 LE, Fmax 76,42 MHz).

### G3. Chạy bằng dòng lệnh (dữ liệu đo chính thức)

Đóng giao diện trước (mỗi lúc chỉ một chương trình được mở cổng COM). Bấm `KEY0`, rồi chạy (đổi `COM3` cho đúng):

```powershell
python board\board_pc_run.py --port COM3 --arch parallel --scope test
python board\board_pc_run.py --port COM3 --arch parallel --scope all --repeat 10
```

Lệnh thứ hai gửi 150 mẫu × 10 lần = 1500 khung để thử độ bền. **Mong đợi** trong phần tóm tắt in ra:

- `timeouts: 0   bad frames: 0`
- `class differs from the Q4.12 reference: 0 (expected 0)`
- `latency byte different from 3 cycles: 0`
- `accuracy (first pass): 142/150   confusion matrix: [[50, 0, 0], [0, 45, 5], [0, 3, 47]]`
- Dòng `PC round trip (measured): mean …, median …, p95 …, max …`: ghi lại nguyên dòng

Kết quả tự lưu vào `measurements\<thời gian>_parallel_test\` và `..._parallel_all\` (`summary.txt`, `samples.csv`). Dừng quay video.

📷 Chụp board sau khi chạy xong (` C-k`, `LEDR` đã đếm): `photos\07_pc_parallel.jpg`

---

## 12. Bước H – Lặp lại với kiến trúc shared

1. Nạp `quartus\sof\iris_shared.sof` theo bước C (video `v06_program_shared.mp4`). Checksum phải là **`0x007D554B`**, log lưu thành `program\program_shared.log`.
2. Bấm `KEY0`. Lần này `LEDG4` **sáng** (shared).
3. Làm lại bước E, F, G, đặt tên file `..._shared...`. Những điểm khác parallel:

| | Parallel | Shared |
|---|---|---|
| `LEDG4` | tắt | **sáng** |
| HEX khi gạt `SW3 = 1` ở BIST | `L-03` | **`L-06`** |
| `Detected FPGA Core` trong giao diện | `PARALLEL (3.0 cycles = 60.0 ns ...)` | **`SHARED4 (6.0 cycles = 120.0 ns ...)`** |
| Lệnh dòng lệnh | `--arch parallel` | **`--arch shared`**; phải thấy `latency byte different from 6 cycles: 0` |
| Kết quả phân loại | 27/30, 142/150 | **giống hệt parallel** |

> Giao diện gọi kiến trúc shared là `SHARED4` (tên của bản cũ). Ở bản code mới, mạch shared nhận mẫu mới sau mỗi 3 chu kỳ thay vì 6, nhưng latency của một mẫu vẫn là 6 chu kỳ. Vì vậy giao diện vẫn nhận ra đúng kiến trúc.

---

## 13. Bước I – Thu dọn và sắp xếp dữ liệu

1. Tắt nguồn board, rút cáp USB, rút 3 dây khỏi `JP3`. Gạt `SW19` vẫn ở RUN và trả các công tắc `SW0–SW5` về 0.
2. Chuyển các thư mục `measurements\<thời gian>_parallel_*` và `..._shared_*` vào `measurements\board_YYYYMMDD\pc_script\`.
3. Chép ảnh và video từ điện thoại vào `photos\` và `videos\`, đổi tên theo mục 4.3.
4. Điền **phiếu ghi kết quả** (mục 14) và lưu thành `measurements\board_YYYYMMDD\ket_qua.md`.
5. Kiểm tra lại đủ minh chứng:

| Minh chứng | Có chưa |
|---|---|
| Log hoặc ảnh nạp có checksum `0x00870019` và `0x007D554B` | ☐ |
| Ảnh `P142`, `P027`, `L-03`, `L-06` | ☐ |
| Ảnh hoặc video 8 mẫu độc lập (ít nhất mẫu 5 = ` C-2`) | ☐ |
| Thư mục kết quả của giao diện: 30 và 150 mẫu × 2 kiến trúc | ☐ |
| `summary.txt` của script: test, all ×10 × 2 kiến trúc | ☐ |
| Video waveform 60 ns và 120 ns | ☐ |
| Video màn hình và video board của chế độ PC | ☐ |

---

## 14. Phiếu ghi kết quả

Chép bảng này vào `ket_qua.md` và điền. Chỉ ghi **"Đạt"** khi **chính mắt** thấy đúng như mong đợi. Nếu khác, ghi đúng cái thấy được.

```markdown
# Kết quả test board DE2i-150 – ngày ......  người test: ......
Máy tính: ......   Quartus Programmer bản: ......   Cổng COM: ......

| Bước | Kiến trúc | Mong đợi | Thấy được | Đạt? | Minh chứng (file) |
|---|---|---|---|---|---|
| C  | parallel | checksum 0x00870019, JTAG ID 0x028040DD, Configuration succeeded | | | |
| E  | parallel | 8 mẫu: C-0 C-0 C-0 C-1 C-1 C-2 C-2 C-2 | | | |
| F2 | parallel | P142, LEDR=10010110 | | | |
| F3 | parallel | L-03 | | | |
| F4 | parallel | P027, LEDR=00011110 | | | |
| G2 | parallel | GUI 27/30; 142/150; Mismatches 0; 3.0 cycles | | | |
| G3 | parallel | script: 0 timeout, 0 khác mô hình, 142/150, ×10 lần | | | |
| G  | parallel | RTT (mean / median / p95 / max) | | – | |
| C  | shared | checksum 0x007D554B, Configuration succeeded | | | |
| E  | shared | giống parallel | | | |
| F2–F4 | shared | P142, L-06, P027 | | | |
| G2 | shared | GUI 27/30; 142/150; Mismatches 0; 6.0 cycles | | | |
| G3 | shared | script: 0 timeout, 0 khác mô hình, 142/150, ×10 lần | | | |
| G  | shared | RTT (mean / median / p95 / max) | | – | |
| A2 | (mô phỏng) | 60 ns / 120 ns giữa valid_in và valid_out | | | |
```

---

## 15. Xử lý sự cố

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Programmer không thấy `USB-Blaster` (Hardware Setup trống) | Chưa có driver, cáp lỏng, board chưa bật | Bật board, cắm lại cáp. Mở Device Manager: nếu thấy "USB-Blaster" có dấu chấm than, chọn **Update driver → Browse my computer**, trỏ tới `<QUARTUS>\drivers\usb-blaster` |
| Cài driver USB-Blaster báo *"A required certificate is not within its validity period"* | Driver đi kèm **Quartus 20.1** được ký bằng chứng chỉ Intel đã hết hạn ngày 25/01/2021, và chữ ký không có dấu thời gian, nên Windows 11 chặn (đã gặp trên máy Phong ngày 19/12/2026) | Dùng driver của Quartus bản mới hơn (máy có Quartus 25.1std đã nạp được ngày 15/12), hoặc nạp mạch bằng máy đó. Không tắt kiểm tra chữ ký driver của Windows |
| Module UART hiện "CP2102 USB to UART Bridge Controller" có dấu chấm than | Chưa có driver CP210x | Windows Update có driver chính thức của Silicon Labs: Device Manager → chuột phải → **Update driver → Search automatically**, hoặc cài "CP210x VCP Driver" từ trang Silicon Labs. Sau khi cài, thiết bị hiện là `Silicon Labs CP210x USB to UART Bridge (COMx)` |
| Nạp báo lỗi hoặc không đến 100 % | `SW19` đang ở PROG, chọn nhầm chế độ | `SW19` = RUN; Mode = `JTAG`; thử lại. **Không** chuyển sang chế độ AS và không nạp `.pof` |
| Checksum khi nạp không phải `0x00870019` / `0x007D554B` | Chọn nhầm file (ví dụ file của gói cũ, checksum `0x00886495`) | Add File lại từ `quartus\sof\` của thư mục dự án |
| Không thấy cổng COM của module UART | Thiếu driver CP210x | Cài "CP210x USB to UART Bridge VCP Driver" của Silicon Labs, rút ra cắm lại |
| Giao diện hoặc script báo timeout, không có trả lời | Board không ở chế độ PC; dây TX/RX đảo; thiếu dây GND; chọn sai COM; nạp nhầm file `_db9` | Kiểm tra `SW4 = 0`, `SW0 = 0` (`LEDG5` tắt); đổi chỗ hai dây chân 1 và 2; kiểm tra chân 12 = GND; chạy bước D để thử UART |
| `LEDG6` không nhấp nháy khi PC gửi | Dữ liệu không tới FPGA | Như dòng trên: kiểm tra dây TXD của module → chân 1 `JP3` |
| `LEDG7` sáng | Có khung bị sai checksum (nhiễu, đứt dây, sai baud) | Bấm `KEY0`, chạy lại. Nếu vẫn sáng: kiểm tra dây và module đang ở 3,3 V, 115200 |
| Cổng COM "đang bận" (Access denied) | Giao diện và script cùng mở cổng | Đóng giao diện trước khi chạy script, và ngược lại |
| HEX hiện `E…` ở BIST, hoặc `Mismatches` khác 0 | Kết quả phần cứng khác mô hình | Chụp ảnh, lưu log. Chạy lại `python sim\run_all.py top` ở nhà. Kiểm tra checksum file đã nạp. Báo lại cho Phong kèm minh chứng |
| HEX hiện ký tự lạ hoặc thiếu nét | Một số đoạn LED hỏng, hoặc nạp nhầm file | Chạy bước D (`board_io_test`) để kiểm tra các đoạn |
| Questa báo lỗi đường dẫn khi mô phỏng | Đường dẫn có dấu tiếng Việt hoặc khoảng trắng | Chép dự án ra `C:\iris_svm` (mục 2.3) |
| Giao diện không mở | Thiếu Python, hoặc Python không có Tkinter | Cài Python 3 từ python.org (đánh dấu "tcl/tk"), rồi chạy `python C:\iris_pc_demo\pc_demo\iris_fpga_gui.py` để xem thông báo lỗi |

---

## 16. Phụ lục: phiên bản công cụ và mức độ tương thích

### Lần chạy board ngày 15/12/2026 (bản code cũ, theo log trong `board_test/archive/20261215_reference_package/`)

| Việc | Công cụ |
|---|---|
| Nạp mạch | **Quartus Prime Programmer 25.1std.0 Build 1129 Lite** (`program_*.log`) |
| Biên dịch file nạp của gói cũ | Quartus 25.1std (giao diện PC in "QUARTUS 25.1std") |
| Mô phỏng | **Questa Altera Starter FPGA Edition-64 2025.2** (đi kèm Quartus 25.1std, ở `C:\altera_lite\25.1std\questa_fse`), chạy testbench **của gói cũ** |
| Phần mềm PC | `pc_demo/iris_fpga_gui.py` của gói cũ (đã sửa lỗi cỡ chữ 9.5 thành 10) |

### Cấu hình kiểm chứng của bản code mới

| Việc | Công cụ | Kết quả |
|---|---|---|
| Mô phỏng (cấu hình chính của dự án) | ModelSim Intel FPGA Starter 2020.1 | 35/35 PASS (`results/verification/results.txt`) |
| Mô phỏng lại bằng đúng bản dùng ở lần chạy board | Questa Altera Starter FPGA Edition 2025.2 | 35/35 PASS, **giống từng dòng** với ModelSim (cùng số lần kiểm tra, 0 lỗi) |
| Macro waveform `sim/do/gui/show_pc_frame.do` | ModelSim 2020.1 và Questa 2025.2 | Chạy được trên cả hai: 60 ns (parallel), 120 ns (shared) |
| Biên dịch file nạp | Quartus Prime 20.1.1 Lite | Đạt timing 50 MHz, 0 critical warning (`results/fpga/standard/results_summary.md`) |
| Phần mềm PC | Cùng giao diện và giao thức UART với bản cũ; `board/board_pc_run.py` dùng lại hàm mã hóa và giải mã của giao diện | Đồng mô phỏng với chương trình PC: 154 khung × 2 kiến trúc, 0 sai khác |

### Có cần cài Quartus 25.1 để nạp không?

Trên Windows 11 thì **nên cài**, nhưng chỉ cần gói nhỏ **Quartus Prime Programmer and Tools 25.1std** (`QuartusProgrammerSetup-25.1std.0.1129-windows.exe`, 379 MB), lấy ở tab *Individual Files* trên trang tải Quartus Prime Lite 25.1 của Altera:
- Driver USB-Blaster đi kèm Quartus 20.1 bị Windows 11 chặn vì chứng chỉ đã hết hạn. Driver của bản 25.1std thì cài được.
- Đã thử ngày 19/12/2026 trên máy Phong: Programmer 25.1std **nạp thành công** file `.sof` build bằng Quartus 20.1.1 (`board_io_test.sof`, checksum `0x0074DDE8`).

Cài tự động (PowerShell, quyền admin):

```powershell
& "$env:USERPROFILE\Downloads\QuartusProgrammerSetup-25.1std.0.1129-windows.exe" --mode unattended --unattendedmodeui minimal --installdir "C:\altera_lite\25.1std" --accept_eula 1
pnputil /add-driver "C:\altera_lite\25.1std\qprogrammer\drivers\usb-blaster\usbblstr.inf" /install
```

Khi đó lệnh nạp nằm ở `C:\altera_lite\25.1std\qprogrammer\bin64\quartus_pgm.exe`. Ở mục 7, thay `<QUARTUS>\bin64` bằng `C:\altera_lite\25.1std\qprogrammer\bin64`.

Không biên dịch lại bằng 25.1std: số tài nguyên và timing trong báo cáo là của Quartus 20.1.1.

### Bản code mới khác bản cũ ở đâu khi test

- Chân, công tắc, nút, LED, HEX và khung UART **giống hệt** bản cũ. Mô phỏng lockstep đã so 3050 điểm và 1480 byte UART cho mỗi kiến trúc, không có khác biệt. Vì vậy dây nối, phần mềm PC và kết quả mong đợi đều giữ nguyên.
- Khác biệt có chủ ý duy nhất: khung UART đến khi board không ở chế độ PC thì **bị bỏ** (bản cũ trả lời muộn).
- Bên trong, mạch shared nhận mẫu mới sau mỗi 3 chu kỳ (bản cũ: 6). Latency một mẫu vẫn là 6 chu kỳ.
