---
slug: bo-nho
title: Bộ nhớ ROM và RAM
group: B. Ngôn ngữ Verilog
brief: Mảng reg, đọc, ghi, nạp từ file
slides: L2.17, L6.18–19
---
**Nói ngắn gọn:** `reg [7:0] mem [0:15];` là 16 ô, mỗi ô 8 bit. Ghi ở cạnh clock. Đọc có clock thì FPGA dùng được khối RAM có sẵn.

## Lý thuyết

### Khai báo

```verilog
reg [7:0] mem [0:15];
//   │          └ địa chỉ từ 0 đến 15: 16 ô
//   └ mỗi ô 8 bit
```

`mem[3]` là cả ô số 3. `mem[3][7]` là bit 7 của ô đó. Không đọc hay ghi cả mảng cùng một lúc được.

```hinh memory
```

### RAM

```verilog
always @(posedge clk) begin
  if (we) mem[addr] <= din;
  dout <= mem[addr];
end
```

`dout` ra **sau một cạnh clock** kể từ khi đưa `addr`. Mạch dùng RAM phải tính thêm một chu kỳ này.

### Đọc không có clock

`assign dout = mem[addr];` cho dữ liệu ngay, nhưng khối RAM có sẵn trên FPGA Cyclone IV chỉ đọc theo clock. Viết kiểu này, Quartus phải dùng flip-flop và mux, tốn rất nhiều logic. Chỉ dùng cho bộ nhớ nhỏ.

### ROM

Hằng số nhỏ thì viết bằng `case`:

```mach ROM 4 ô bằng case
module rom4 (input [1:0] addr, output reg [7:0] data);
  always @(*)
    case (addr)
      2'd0:    data = 8'h12;
      2'd1:    data = 8'h34;
      2'd2:    data = 8'hAB;
      default: data = 8'hFF;
    endcase
endmodule
```

Bảng lớn thì để trong file và nạp bằng `$readmemh` (hex) hoặc `$readmemb` (nhị phân):

```verilog
initial $readmemh("table.hex", mem);
```

Đây là trường hợp đặc biệt được dùng `initial` trong thiết kế: Quartus đọc file lúc compile và ghi nội dung vào ROM.

### Định dạng file hex

Mỗi giá trị cách nhau bằng khoảng trắng hoặc xuống dòng. `@A` nghĩa là nhảy tới địa chỉ A (hex). Comment `//` được phép.

## Thử ngay

File thứ ba là dữ liệu. Sửa nó rồi chạy lại.

```chay [out] ROM nạp từ file
//== rom.v
module rom #(parameter FILE = "table.hex") (
  input            clk,
  input      [2:0] addr,
  output reg [7:0] data
);
  reg [7:0] mem [0:7];
  initial $readmemh(FILE, mem);

  always @(posedge clk)
    data <= mem[addr];
endmodule
//== tb.v
module tb;
  reg clk = 0;
  reg [2:0] addr = 0;
  wire [7:0] data;
  integer i;

  rom dut (.clk(clk), .addr(addr), .data(data));
  always #5 clk = ~clk;

  initial begin
    for (i = 0; i < 8; i = i + 1) begin
      @(negedge clk) addr = i;
      @(negedge clk) $display("mem[%0d] = %h", addr, data);
    end
    $finish;
  end
endmodule
//== table.hex
// 8 giá trị hex
10 21 32 43
@5
5A 6B 7C
```

Ô số 4 không có trong file nên vẫn là `xx`.

```hoi
Cần RAM 1024 ô, mỗi ô 16 bit. Địa chỉ cần bao nhiêu bit và tổng dung lượng là bao nhiêu?
- 16 bit địa chỉ, 1024 bit
* 10 bit địa chỉ, 16.384 bit
- 10 bit địa chỉ, 1024 bit
> 2 mũ 10 = 1024 ô. 1024 × 16 = 16.384 bit.
```
