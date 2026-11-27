---
name: event-design-agent
description: >-
  Hệ thống sản xuất ấn phẩm sự kiện, Key Visual 3D, Pitching Proposal Deck 9 Slide chuẩn Untra Group (Gala Dinner, Year End Party, Lễ Vinh Danh, Teambuilding), adapt POSM đa kích thước, đổ dữ liệu biến đổi hàng loạt (VDP) từ Excel/CSV (thẻ đeo VIP có QR, slide diễn giả 16:9, phiếu Lucky Draw đánh số nhảy) và xuất PDF Vector/CMYK chuẩn nhà in (bleed, crop marks, CutContour). Tương thích đầy đủ với Codex, Antigravity và Claude Code.
---

# Event Design Agent — Portable Agency Production Skill

Skill này đóng gói trọn bộ động cơ Python sản xuất ấn phẩm sự kiện & pitching 3D cho Event Agency đa ngành (tối ưu sẵn chuẩn 9 Slide của Untra Group).

## 1. Xác định công cụ CLI (`eda`)
Thư mục gốc của skill chứa `bin/eda.cmd` (Windows) và `bin/eda` (macOS/Linux).
- Trên Windows: gọi `<SKILL_DIR>\bin\eda.cmd <lệnh>`
- Nếu chạy lần đầu trên máy mới chưa cài môi trường Python: chạy `<SKILL_DIR>\setup.ps1` (tự tạo `.venv` và cài Playwright Chromium).
- Kiểm tra môi trường bất cứ lúc nào: `eda.cmd doctor`.

Đọc thêm cấu trúc JSON chi tiết tại `references/event-schema.md` trước khi chỉnh sửa `event.json`.

## 2. Quy trình vận hành chuẩn cho mỗi dự án sự kiện mới

### Bước 1 — Khởi tạo dự án (5 giây / 1 khách hàng)
```powershell
eda.cmd init "<thư-mục-dự-án>" --name "<TÊN SỰ KIỆN>" --theme <theme>
```
Các bộ `theme` có sẵn theo phân khúc:
- `yep_gala_milestone`: Year End Party, Gala Dinner, Lễ Vinh Danh, Kỷ niệm thành lập
- `teambuilding_outdoor`: Teambuilding bãi biển, sân cỏ ngoài trời
- `corporate_tech`: Hội nghị công nghệ, diễn đàn doanh nghiệp
- `luxury_gala`: Tiệc tối sang trọng ánh kim đen-vàng
- `real_estate_grand`: Lễ khởi công, mở bán, kick-off bất động sản
- `fmcg_festival`: Ra mắt sản phẩm FMCG, lễ hội, activation
- `medical_summit`: Hội nghị y khoa, dược phẩm

### Bước 2 — Cập nhật nguồn dữ liệu duy nhất (`event.json`)
Cập nhật đầy đủ vào `<thư-mục-dự-án>/event.json`:
- `event`: tên sự kiện, kicker, tagline, ngày, giờ, địa điểm, hashtag, link đăng ký QR.
- `brand`: tên khách hàng, đường dẫn file `logo` (trong `assets/`), bảng màu `colors` (`bg`, `bg_alt`, `primary`, `accent`), font chữ `fonts`.
- `sponsors`: danh sách nhà tài trợ phân hạng (Kim cương, Vàng, Đồng hành).
- `untra_proposal`: dấu mốc (`milestone_badge`, `milestone_sub`), nội dung giải thích Concept 2 cột, và thông số bàn tiệc `gala_layout` (kích thước sảnh, sân khấu, LED, số bàn tròn, số khách/bàn).

**Quy tắc Single Source of Truth:** Mọi thay đổi phút chót (đổi giờ, thêm nhà tài trợ, đổi số bàn) chỉ sửa duy nhất trong `event.json`, sau đó chạy lại các lệnh xuất để đồng bộ toàn bộ ấn phẩm.

### Bước 3 — Nạp Key Visual 3D & Phối cảnh Không gian (Tùy chọn nâng cao)
- Lấy prompt Art Direction chuẩn ngành + màu thương hiệu:
  ```powershell
  eda.cmd kv prompt "<thư-mục-dự-án>"
  ```
- Sinh ảnh nền KV 3D không chữ (bằng công cụ tạo ảnh có sẵn của agent hiện tại hoặc ảnh khách hàng/designer gửi), rồi gắn vào dự án:
  ```powershell
  eda.cmd kv set "<thư-mục-dự-án>" --bg "<đường-dẫn-ảnh-KV>" --overlay "rgba(6, 11, 25, 0.28)"
  ```

### Bước 4 — Xuất Pitching Proposal Deck 16:9 trình khách hàng
- **Cho Gala Dinner / Year End Party / Lễ Vinh Danh / Teambuilding (Chuẩn Untra Group 9 Slide):**
  ```powershell
  eda.cmd untra-deck "<thư-mục-dự-án>"
  ```
  Xuất ra `<thư-mục-dự-án>/output/untra-proposal/*-untra-proposal-9slides.pdf` và bảng duyệt `untra-9slides-overview.png` gồm: (1) Concept, (2) Key Visual, (3) Sân khấu 3D kèm kích thước mm, (4) Phối cảnh sân khấu, (5) Sơ đồ bàn tiệc tự tính sức chứa, (6) Photobooth 6×3m có chữ nổi 3D, (7) Phối cảnh khu trải nghiệm, (8) Bộ 3 Standee 800×2000mm, (9) Bộ Ấn phẩm Nhận diện kèm kích thước chuẩn.
- **Cho Hội nghị / Corporate Pitching (6 Slide + Mockup 3D Homography):**
  ```powershell
  eda.cmd pitch "<thư-mục-dự-án>"
  ```

### Bước 5 — Adapt hàng loạt ấn phẩm & xuất PDF Pre-press CMYK
```powershell
eda.cmd adapt "<thư-mục-dự-án>" --cmyk
```
- Xuất toàn bộ ảnh PNG, báo cáo QA tự động (`qa-report.json`), bảng tổng quan (`overview-contact-sheet.png`), file PDF Vector có dấu xén 4 góc (crop marks), tràn lề (bleed), tỉ lệ 1:10 cho khổ lớn trên 1m, lớp khuôn bế `CutContour` (Magenta) và bản in CMYK (`*-cmyk.pdf`).

### Bước 6 — Đổ dữ liệu biến đổi hàng loạt (VDP) từ Excel/CSV
- **Thẻ đeo VIP / BTC có mã QR riêng từng người:**
  ```powershell
  eda.cmd vdp "<thư-mục-dự-án>" --preset badge_vip_9x13 --data data/guests.csv
  ```
  (hoặc `--preset badge_btc_60x90` cho thẻ BTC nhỏ 60×90mm)
- **Bộ Slide giới thiệu Diễn giả 16:9:**
  ```powershell
  eda.cmd vdp "<thư-mục-dự-án>" --preset speaker_slide_16x9 --data data/speakers.csv
  ```
- **Phiếu bốc thăm / Lucky Draw đánh số nhảy (có đường cấn xé cuống):**
  ```powershell
  eda.cmd vdp "<thư-mục-dự-án>" --preset lucky_draw_150x70 --from 1 --to 300 --cmyk
  ```

## 3. Kiểm tra chất lượng bắt buộc trước khi bàn giao
1. Luôn kiểm tra báo cáo `qa-report.json` (đảm bảo 0 lỗi tràn khung).
2. Luôn mở xem ảnh `untra-9slides-overview.png` hoặc `overview-contact-sheet.png` để rà soát dấu tiếng Việt, độ tương phản và căn lề trước khi gửi cho khách hàng hoặc xưởng in.
