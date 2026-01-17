# Anki Auto Cloze Creator (Qt6 – Anki 25+)

Addon này cho phép **tạo thẻ Cloze mới từ các thẻ Anki đã có**, hỗ trợ sao chép dữ liệu giữa các field, chọn deck lưu trữ, và tự động tạo **mỗi note gốc → 1 note Cloze**.

Hoạt động ổn định trên **Anki 25+ (Qt6, Python 3.9+)**.

---

## 🎯 Chức năng chính

### 1. Tạo thẻ Cloze từ thẻ đã chọn
- Chọn **một hoặc nhiều note** trong Browser
- Mỗi note được chọn sẽ tạo ra **1 note Cloze mới**
- Nội dung Cloze được tạo bằng cú pháp:
  ```
  {{c1::từ_vựng}}
  ```

---

### 2. Chọn Note Type Cloze
- Cho phép:
  - Chọn **Cloze note type có sẵn**
  - Hoặc dùng **note type Cloze mặc định**
- Addon **không chỉnh sửa template gốc**
- Nội dung Cloze được ghi vào:
  - Ưu tiên field `Text` (chuẩn của Cloze)
  - Nếu không có `Text`, sẽ fallback sang `cloze_sentence`

---

### 3. Chọn field để tạo Cloze
Người dùng có thể cấu hình:
- **Field chứa từ vựng cần ẩn**
- **Field chứa câu ví dụ**

Addon sẽ:
- Tìm từ vựng trong câu
- Thay thế **lần xuất hiện đầu tiên** bằng Cloze

Ví dụ:
```
The sun was shining intensely.
→ The sun was shining {{c1::intensely}}.
```

---

### 4. Sao chép dữ liệu field linh hoạt
- Toàn bộ field của note gốc có thể được:
  - Copy sang note Cloze
  - Map field nguồn → field đích
- Giữ nguyên HTML / định dạng gốc

---

### 5. Chọn Deck lưu thẻ mới
- Có thể chọn:
  - Deck hiện tại của note gốc (mặc định)
  - Hoặc deck khác
- Deck được set **đúng tại thời điểm add note**

---

### 6. Hiển thị tiến trình & kết quả
- Hiển thị:
  - Số note đã xử lý
  - Số Cloze được tạo thành công
- Note lỗi sẽ được **bỏ qua**, không làm dừng tiến trình

---

## 🧭 Cách sử dụng

1. Mở **Browser**
2. Chọn một hoặc nhiều note
3. Menu **Edit → Auto Cloze Creator**
4. Cấu hình:
   - Cloze Note Type
   - Deck lưu note mới
   - Field chứa từ vựng
   - Field chứa câu
   - Mapping field (nếu cần)
5. Nhấn **Create Cloze**

---

## ⚠️ Lưu ý quan trọng

- Cloze **chỉ được tạo nếu**:
  - Field câu **không rỗng**
  - Field từ vựng **xuất hiện trong câu**
- Addon **không tự strip HTML**
- Mỗi note gốc → **chỉ tạo 1 Cloze**
- Addon **không chỉnh sửa note gốc**

---

## 🧪 Môi trường kiểm thử

- Anki: **25.02.5**
- Python: **3.9.18**
- Qt: **6.6.2**
- OS: Windows 10 / 11

---

## 📌 Định hướng nâng cấp

- Multi‑cloze (c1, c2…)
- Strip / normalize HTML
- Preview trước khi tạo
- Undo batch
