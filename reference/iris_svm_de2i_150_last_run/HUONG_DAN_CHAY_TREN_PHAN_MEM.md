# HƯỚNG DẪN CHẠY DỰ ÁN IRIS SVM TRÊN TERASIC DE2i-150 (DÙNG CẢ USB BLASTER + USB-TO-UART TTL 3.3V)

Gói này dành riêng cho **Terasic DE2i-150 (`EP4CGX150DF31C7`)** khi bạn dùng **cả cáp USB Blaster** (nạp `.sof`) **và module USB-to-UART TTL 3.3V** (CP2102 / CH340 / FT232) để gửi 30/150 mẫu từ PC và **tự động xuất 3 biểu đồ (Figures) từ phần cứng DE2i-150 thật**. Tích hợp sẵn cả **On-Chip BIST (150 + 30 mẫu)** trong cùng file `.sof`!

---

## 0. Chuẩn bị & Đấu đúng 3 sợi dây USB-to-UART TTL 3.3V vào thanh GPIO (`JP3`)

1. Giải nén vào đường dẫn **KHÔNG dấu, KHÔNG khoảng trắng**, ví dụ: `C:\iris_svm_de2i_150_uart`.
2. Trên board **DE2i-150**: bật nguồn **POWER = ON**, gạt **`SW19 (RUN/PROG)` = `RUN`**, jumper **`JP2`** mặc định (nối 1–2), cắm cáp USB vuông vào cổng **`USB Blaster`**.
3. **Đấu đúng 3 sợi dây** từ module **USB-to-UART TTL 3.3V** (CP2102 / CH340 / FT232) vào thanh cắm **40-pin GPIO (`JP3`)** trên DE2i-150 *(xác minh theo Hình 3-15 & Bảng 3-11 Manual)*:

```text
   Hàng 1:  [Pin 1: GPIO[0] = FPGA RX]  ●  ●  [Pin 2: GPIO[1] = FPGA TX]
   Hàng 2:                     GPIO[2]  ●  ●  GPIO[3]
   Hàng 3:                     GPIO[4]  ●  ●  GPIO[5]
   Hàng 4:                     GPIO[6]  ●  ●  GPIO[7]
   Hàng 5:                     GPIO[8]  ●  ●  GPIO[9]
   Hàng 6:       (5V - KHÔNG CẮM!) Pin11●  ●  [Pin 12: GND]
```

- **Pin 1** (`GPIO[0]` = `PIN_G16`, FPGA RX 3.3V) ◄── nối chân **`TXD`** của module USB-UART 3.3V
- **Pin 2** (`GPIO[1]` = `PIN_F17`, FPGA TX 3.3V) ──► nối chân **`RXD`** của module USB-UART 3.3V
- **Pin 12** (`GND`, hàng 6 bên phải) ◄──► nối chân **`GND`** của module USB-UART 3.3V
- **CẢNH BÁO AN TOÀN:** **KHÔNG cắm Pin 11 (`5V`)**, **KHÔNG nối chân `VCC/5V/3.3V`** giữa module USB-UART và DE2i-150, đảm bảo module đang chọn mức **3.3V**.
- *(Nếu dùng cáp **USB-to-RS232 đầu DB9 9 chân** thay vì module TTL 3.3V thì cắm vào cổng DB9 và nạp file `.sof` trong thư mục `quartus\output_files\if_using_db9_rs232\`.)*

---

## 1. Nạp mạch DE2i-150 trong Quartus Prime Lite 25.1std
1. Mở **Quartus Prime Lite 25.1std** → **Tools → Programmer**.
2. Bấm **Hardware Setup...** → chọn **`USB-Blaster [USB-0]`** → **Close**.
3. Đảm bảo **Mode = JTAG** → bấm **Add File...** → chọn file `.sof` trong `quartus\output_files\`:
   - `board_de2i_150_gpio_uart_parallel_q4_12.sof` — **Parallel 12-MAC** *(3 cyc = 60 ns, 2,305 LEs, Fmax = 54.25 MHz)*
   - hoặc `board_de2i_150_gpio_uart_shared4_q4_12.sof` — **Shared 4-MAC** *(6 cyc = 120 ns, 1,185 LEs, Fmax = 54.08 MHz)*
4. Tích **Program/Configure** ở dòng **`EP4CGX150DF31`** → bấm **Start** → chờ **100% (Successful)**.

---

## 2. Chạy PC Demo gửi 30 & 150 mẫu qua UART và TỰ ĐỘNG XUẤT 3 FIGURE (100% Giao diện)
1. **Trên board DE2i-150:** Gạt **`SW[4] = 0` (XUỐNG)** và **`SW[0] = 0` (XUỐNG)** để bật chế độ PC UART (`LEDG[5]` tắt), rồi bấm **`KEY[0]`** 1 lần để Reset.
2. **Trên máy tính:** Nháy đúp (double-click) vào file **`OPEN_PC_DEMO_UART.bat`** *(không cần cài thêm thư viện — đã nhúng sẵn `pyserial`)*.
3. Trong cửa sổ **Terasic DE2i-150 Iris SVM — PC <-> FPGA UART Demo**:
   - **Mục 1:** Chọn **`Real DE2i-150 Board (COM Port)`** → chọn đúng cổng **`COMx`** của module USB-to-UART (bấm **Refresh COM Ports** nếu mới cắm).
   - **Mục 2:** Bấm lần lượt:
     1. **`Run Held-Out Test Set (30 Samples)`** → kỳ vọng **`90.00% (27/30)`**, **`Mismatches vs Q4.12 RTL = 0`**, **`FPGA On-Chip Latency = 3.0 cycles (60.0 ns)`** (Parallel) hoặc **`6.0 cycles (120.0 ns)`** (Shared-4).
     2. Bấm `KEY[0]` Reset board → bấm **`Run Full Iris Dataset (150 Samples)`** → kỳ vọng **`94.67% (142/150)`**, **`Mismatches = 0`**.
     3. *(Tùy chọn)* Dùng **`Import Custom CSV...`** hoặc mục 4 (**Send 1 Sample**).
   - **Thu hoạch 3 Figure phần cứng thật:** Sau mỗi lần chạy, bấm **`Open Exported Figures Folder`** để mở thư mục `pc_demo_outputs\<timestamp>_<dataset>\` chứa sẵn:
     - `fig1_confusion_matrix` (`.svg` + `.png` 300 DPI nếu máy có matplotlib) — ghi nhãn **`DE2i-150 Hardware`**
     - `fig2_latency_breakdown` — độ trễ lõi FPGA thật vs dây UART vs PC Round-Trip
     - `fig3_petal_classification` — phân bố phân lớp trên không gian đặc trưng cánh hoa
     - `summary_report.txt` & `results.json`

---

## 3. Tích hợp sẵn Chế độ On-Chip BIST (150 + 30 mẫu không cần PC) & 8-ROM
- **BIST 150 mẫu (`SW[4]=1, SW[5]=0, SW[3]=0`, bấm `KEY[1]`):** `HEX3..HEX0` = **`P 1 4 2`**, `LEDR = 150`.
- **BIST 30 mẫu test (`SW[4]=1, SW[5]=1, SW[3]=0`, bấm `KEY[1]`):** `HEX3..HEX0` = **`P 0 2 7`**, `LEDR = 30`.
- **Xem độ trễ phần cứng (giữ `SW[4]=1`, gạt `SW[3]=1`):** `HEX3..HEX0` = **`L - 0 3`** (Parallel) hoặc **`L - 0 6`** (Shared-4).
- **Standalone 8-ROM (`SW[4]=0, SW[0]=1`, `SW[3:1]=0..7`, bấm `KEY[1]`):** `HEX2..HEX0` = **`C - 0 / C - 1 / C - 2`**.

---

## 4. Tự biên dịch (Quartus 25.1std) & Mô phỏng (Questa 2025.2)
- **Quartus GUI:** `File → Open Project...` → `quartus\de2i_150_iris_svm.qpf` (đã gán sẵn chân GPIO `PIN_G16/F17`) → `Processing → Start Compilation`.
- **Questa 2025.2 GUI:** `File → Change Directory...` → chọn `C:\iris_svm_de2i_150_uart` → `Tools → Tcl → Execute Macro...` → chọn macro trong `sim\`.
