---
slug: module
title: Verilog và module
group: B. Ngôn ngữ Verilog
brief: Khung của mọi file Verilog
slides: L1.19–27, L1.38–43, L2.3–5
---
**Nói ngắn gọn:** Verilog là ngôn ngữ mô tả phần cứng. Code Verilog không phải danh sách lệnh chạy lần lượt, mà là bản mô tả các khối mạch cùng hoạt động một lúc. Mỗi khối là một `module`.

## Lý thuyết

### Khác gì ngôn ngữ lập trình

| | C, Python | Verilog |
|---|---|---|
| Kết quả | chương trình chạy trên CPU | mạch điện |
| Các dòng | chạy lần lượt | các khối hoạt động song song |
| `y = a + b` | tính một lần khi chạy tới | một bộ cộng luôn nối vào `a`, `b`, `y` |
| Gọi 4 lần | dùng lại cùng một đoạn code | 4 mạch riêng trên chip |

### Từ code đến chip

```hinh flow
```

### Các phần của module

```hinh anatomy
```

Ba loại cổng:

- `input`: tín hiệu đi vào
- `output`: tín hiệu đi ra
- `inout`: hai chiều, chỉ dùng cho chân chip nối bus ngoài

### Comment và tên

```verilog
// comment một dòng
/* comment
   nhiều dòng */
```

Tên gồm chữ, số và `_`, không bắt đầu bằng số. Verilog phân biệt chữ hoa và chữ thường: `Clk` và `clk` là hai tên khác nhau. Từ khóa luôn viết thường.

### Thứ tự các dòng không quan trọng

Hai câu `assign` dưới đây đổi chỗ cho nhau thì mạch vẫn y như cũ, vì chúng là hai cổng nối với nhau bằng dây `t`, không phải hai lệnh chạy lần lượt.

```mach {a=1} Hai assign, thứ tự nào cũng được
module order (input a, input b, input c, output y);
  wire t;
  assign y = t | c;
  assign t = a & b;
endmodule
```

## Thử ngay

Bấm **Chạy**. Code này chưa có testbench nên trang mở *Bảng công tắc* để bạn tự đổi input. Thử xóa một dấu `;` rồi chạy lại để xem thông báo lỗi.

```chay [live] Module đầu tiên
module my_first (
  input  a,
  input  b,
  output y_and,
  output y_or
);
  assign y_and = a & b;
  assign y_or  = a | b;
endmodule
```

## Lỗi hay gặp

- Quên `;` sau dấu `)` của danh sách cổng. Trình biên dịch thường báo lỗi ở **dòng kế tiếp**.
- Thừa dấu phẩy sau cổng cuối cùng.
- Viết `endmodule;`. Sau `endmodule` không có dấu chấm phẩy.

```hoi
Trong một module có 3 câu assign. Trên chip chúng hoạt động thế nào?
- Lần lượt từ trên xuống
* Cùng lúc, lúc nào cũng hoạt động
- Chỉ chạy một lần khi bật nguồn
> Mỗi assign là một mạch riêng, luôn nối dây sẵn.
```
