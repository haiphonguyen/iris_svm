# Thử độ bền core shared (19/12/2026)

- `stress_run1_failed_switches.json`: lần 1, KHÔNG HỢP LỆ. Công tắc còn ở chế độ độc lập (SW0 = 1) sau lần
  kiểm tra bằng mắt, nên board bỏ qua khung UART (thiết kế đúng: khung ngoài chế độ PC bị bỏ).
  15.961 khung không trả lời và 42 câu trả lời sai đều do Phong gạt công tắc trong lúc test đang chạy.
  Chẩn đoán ngay sau đó (SW về 0): 8 lượt dồn 150 khung và 150 yêu cầu lẻ đều đúng.
- `stress.json`: lần 2, công tắc ở chế độ PC (SW4 = 0, SW0 = 0): 45.000 khung, 0 sai, 0 mất,
  1.136 mẫu/s, tỉ lệ lỗi khung < 6,7e-5 (95 %).
