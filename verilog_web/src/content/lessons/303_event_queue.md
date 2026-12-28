---
slug: event-queue
title: Trình mô phỏng chạy thế nào
group: C. Mô phỏng và kiểm thử
brief: Thứ tự các việc trong cùng một thời điểm
slides: L3.4–6, L4.26–31
---
**Nói ngắn gọn:** trình mô phỏng nhảy từ sự kiện này sang sự kiện kế tiếp. Ở mỗi thời điểm, nó chạy hết các câu lệnh `=`, sau đó mới gán các giá trị đang chờ của `<=`.

## Lý thuyết

### Mô phỏng theo sự kiện

Máy tính chỉ có vài nhân, còn mạch có hàng nghìn cổng chạy cùng lúc. Trình mô phỏng giải quyết bằng cách:

1. Chỉ tính lại những khối có input vừa đổi.
2. Giữ thời gian đứng yên cho đến khi không còn gì để tính.
3. Nhảy tới thời điểm có sự kiện tiếp theo.

### Các vùng trong một thời điểm

```hinh eventq
```

Trong cùng một vùng, các khối chạy theo thứ tự **không xác định**. Chuẩn Verilog cho phép mỗi trình mô phỏng chọn thứ tự riêng. Code đúng phải cho cùng kết quả với mọi thứ tự.

### Hệ quả

- `$display` ngay sau `q <= d` in ra giá trị cũ. Muốn giá trị mới thì dùng `$strobe`.
- Hai khối `always @(posedge clk)` trao đổi dữ liệu với nhau bằng `<=` thì luôn đúng, vì không khối nào thấy giá trị mới của khối kia.
- Hai khối trao đổi bằng `=` thì kết quả phụ thuộc thứ tự chạy.

## Thử ngay

```chay [out] $display và $strobe
module tb;
  reg clk = 0;
  reg [3:0] q = 0;

  always @(posedge clk) begin
    q <= q + 1;
    $display("t=%0t  $display q=%0d", $time, q);
    $strobe ("t=%0t  $strobe  q=%0d", $time, q);
  end

  initial begin
    repeat (4) #5 clk = ~clk;
    #1 $finish;
  end
endmodule
```

Đoạn dưới có race: hai khối dùng `=`. Trên trang này khối viết trước chạy trước. Đổi chỗ hai khối `always`, giá trị của `b` sẽ khác, dù mạch không đổi. Sau đó sửa thành `<=` và thử lại.

```chay [out] Race giữa hai khối always
module tb;
  reg clk = 0;
  reg [3:0] a = 1, b = 0;

  always @(posedge clk) a = a + 1;
  always @(posedge clk) b = a;

  initial begin
    #5 clk = 1;
    #1 $display("a=%0d b=%0d", a, b);
    $finish;
  end
endmodule
```

```hoi
Trong cùng một thời điểm, câu nào được thực hiện trước?
* Các câu gán = trong mọi khối
- Phần gán của các câu <=
- $strobe
> Vùng Active (có gán =) chạy trước, rồi tới NBA (gán của <=), cuối cùng mới tới $strobe và $monitor.
```
