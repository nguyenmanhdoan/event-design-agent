---
name: event-design-agent
description: >-
  Hệ thống sản xuất ấn phẩm sự kiện, Key Visual 3D, Pitching Proposal Deck 9 Slide chuẩn Untra Group (Gala Dinner, Year End Party, Lễ Vinh Danh, Teambuilding), adapt POSM đa kích thước, đổ dữ liệu biến đổi hàng loạt (VDP) từ Excel/CSV (thẻ đeo VIP có QR, slide diễn giả 16:9, phiếu Lucky Draw đánh số nhảy) và xuất PDF Vector/CMYK chuẩn nhà in (bleed, crop marks, CutContour). Bắt buộc tuân thủ quy trình 2 bước (Gate 1: Key Visual First + Logo Năm Vinh Danh -> Chờ duyệt -> Gate 2: Áp KV vào Sân khấu 3D, Layout, Phối cảnh, Photobooth & POSM). Tương thích Codex, Antigravity và Claude Code.
---

# Event Design Agent — Quy trình 2 Bước Bắt Buộc (Untra Group Standard)

Công cụ CLI nằm tại `bin/eda.cmd` (Windows) hoặc `bin/eda` (macOS/Linux). Nếu máy mới chưa cài `.venv`, chạy `setup.ps1` một lần duy nhất.
Đọc cấu trúc JSON đầy đủ tại `references/event-schema.md` trước khi cập nhật `event.json`.

## QUY TẮC BẤT BIẾN: KHÔNG BAO GIỜ NHẢY CÓC QUA BƯỚC 2 KHI CHƯA DUYỆT KEY VISUAL
Hệ thống khóa cứng Bước 2 bằng `kv_approval.approved = true` (mã thoát `2` nếu cố chạy `eda untra-deck` trước khi duyệt).

---

## BƯỚC 1: KEY VISUAL FIRST (BẮT BUỘC DUYỆT — CÓ VÒNG LẶP)

1. **Khởi tạo dự án từ Brief khách hàng:**
   ```powershell
   eda.cmd init "<thư-mục-dự-án>" --name "<TÊN SỰ KIỆN>" --theme yep_gala_milestone
   ```
   Cập nhật đầy đủ vào `event.json`: thông tin sự kiện, màu thương hiệu, logo khách hàng, ảnh sảnh nhà hàng thật (nếu khách có đính kèm → `--venue-photo`), thông số bàn tiệc và **diễn giải Concept 2 cột** (`concept_left_title/body`, `concept_right_title/body`).

2. **Thiết kế Key Visual + Logo Năm Vinh Danh (nếu là sự kiện vinh danh / kỷ niệm mốc 5, 10, 15, 20 năm...):**
   - Lấy prompt nền Key Visual 3D theo đúng ngành và màu thương hiệu:
     ```powershell
     eda.cmd kv prompt "<thư-mục-dự-án>"
     ```
   - **Nếu là sự kiện vinh danh / kỷ niệm số năm:** BẮT BUỘC thiết kế thêm **Logo Năm Vinh Danh 3D cách điệu** (VD: `10 YEARS`, `20 YEARS` như mẫu Slide Concept) bằng prompt:
     ```powershell
     eda.cmd kv logo-prompt "<thư-mục-dự-án>"
     ```
   - Sinh ảnh nền KV 3D (không chữ) và Logo Năm Vinh Danh 3D (nền trắng/trong suốt), sau đó nạp vào dự án:
     ```powershell
     eda.cmd kv set "<thư-mục-dự-án>" --bg "<ảnh-KV>" [--milestone-logo "<ảnh-logo-năm>"] [--venue-photo "<ảnh-sảnh-thật>"]
     ```

3. **Xuất gói trình duyệt Gate 1 (CHỈ Slide 01 Concept + Slide 02 Key Visual) và DỪNG CHỜ DUYỆT:**
   ```powershell
   eda.cmd gate1 "<thư-mục-dự-án>"
   ```
   - Mở xem `output/gate1-kv/v<N>/slides-png/01-concept.png` và `02-key-visual.png` để kiểm tra chất lượng.
   - Trình trực tiếp 2 slide này kèm **lời diễn giải rõ ràng về Concept Key Visual** (và ý nghĩa tạo hình **Logo Năm Vinh Danh** nếu có) để người dùng xét duyệt.
   - **DỪNG HẲN TẠI ĐÂY. TUYỆT ĐỐI KHÔNG chạy Sân khấu / Photobooth / POSM trước khi người dùng duyệt.**

4. **Vòng lặp Xét duyệt (Approval Loop):**
   - **Nếu người dùng CHƯA DUYỆT:** Chạy `eda.cmd kv reject "<thư-mục-dự-án>" --note "<lý do / góp ý>"` (tự tăng version `v2`, `v3`...), thiết kế lại **Concept Key Visual + Logo Năm Vinh Danh + Diễn giải mới** rồi chạy lại `eda.cmd gate1` để trình duyệt tiếp. Lặp lại đến khi được duyệt.
   - **Nếu người dùng XÁC NHẬN DUYỆT:** Chạy lệnh mở khóa Bước 2:
     ```powershell
     eda.cmd kv approve "<thư-mục-dự-án>" --note "<nguyên văn lời duyệt>"
     ```

---

## BƯỚC 2: ÁP TOÀN BỘ KV ĐÃ DUYỆT VÀO SÂN KHẤU 3D, LAYOUT, PHOTOBOOTH & POSM

Chỉ chạy sau khi Gate 1 đã được `approve`. Áp 100% đồng bộ Key Visual (và Logo Năm Vinh Danh nếu có) vào đủ bộ 7 hạng mục tiếp theo (Slide 03 đến Slide 09):

1. **Sinh phối cảnh 3D theo đúng không gian thực tế (nếu cần):**
   - **Phối cảnh Sân khấu (Slide 04):** Nếu khách hàng có gửi ảnh sảnh nhà hàng/khách sạn thật (`venue_photo`), ưu tiên ghép sân khấu trực tiếp vào ảnh sảnh thật; nếu không có ảnh sảnh, sinh phối cảnh **Ballroom Gala Dinner bàn tiệc tròn khăn trắng nơ vàng + đèn beam** đúng màu thương hiệu.
   - **Phối cảnh Khu trải nghiệm (Slide 07):** Sinh hoặc nạp phối cảnh sảnh check-in gồm Photobooth + 5 trụ trải nghiệm (`Check-in`, `Selfie`, `Lucky Draw`, `Wish Tree`, `Feedback`) + Bảng Lời nhắn yêu thương + Quầy đổi quà + bàn cocktail lounge.

2. **Xuất trọn bộ Pitching Proposal Deck 9 Slide chuẩn Untra Group:**
   ```powershell
   eda.cmd untra-deck "<thư-mục-dự-án>"
   ```
   Bộ 9 slide đầu ra bắt buộc đủ:
   - **Slide 01 — CONCEPT:** Logo khách hàng + Logo Năm Vinh Danh 3D (nếu có) + Mood KV + Diễn giải 2 cột.
   - **Slide 02 — KEY VISUAL:** Master KV đã duyệt.
   - **Slide 03 — SÂN KHẤU 3D:** Góc chính diện & góc 3/4 trên nền xám studio kèm cánh gà 3D, bậc thang LED và đường kích thước mm (`8.000`, `4.000`, `10.000`, `5.000`, `600 mm`).
   - **Slide 04 — PHỐI CẢNH SÂN KHẤU:** Phối cảnh ghép vào sảnh nhà hàng thật (nếu có) hoặc Ballroom Gala Dinner bàn tròn.
   - **Slide 05 — LAYOUT SÂN KHẤU & BÀN TIỆC:** Sơ đồ mặt bằng tổng thể (sân khấu, LED, bàn tròn chia lối đi giữa, khu Photobooth, Quầy đổi quà) kèm bảng Thông số chung, Cơ cấu bàn tiệc, Khoảng cách bố trí, Ghi chú.
   - **Slide 06 — PHOTOBOOTH 3D:** Góc chính diện & 3/4 (6.000 × 3.000 × 1.000 mm) có bục thảm phát sáng và chữ nổi 3D.
   - **Slide 07 — PHỐI CẢNH KHU TRẢI NGHIỆM:** Toàn cảnh sảnh check-in & trải nghiệm.
   - **Slide 08 — STANDEE (BỘ 3 MẪU 800×2000mm):** Welcome, Hướng dẫn (Event Guide), Sơ đồ khu vực (Event Map) kèm đường kích thước mm.
   - **Slide 09 — BỘ ẤN PHẨM NHẬN DIỆN (POSM):** Phiếu Lucky Draw mặt trước & mặt sau (150×70mm có QR thể lệ), Thẻ BTC (60×90mm có dây đeo), Poster Online (400×600px), Thư mời Online (1920×1080px), Thư mời Giấy A5 (210×148mm) + Bao thư đồng bộ (228mm).

3. **Xuất bộ file in Pre-press CMYK, Đổi khổ nhanh, Nhân bản, Video Pack & Canva PPTX:**
   - **Adapt chuẩn in CMYK & Đổi khổ đa kênh:**
     ```powershell
     eda.cmd adapt "<thư-mục-dự-án>" --cmyk
     eda.cmd resize "<thư-mục-dự-án>" --presets story_9x16,facebook_cover,youtube_thumbnail,zalo_cover
     ```
   - **Quản trị Brand Kit đa khách hàng & Khóa nội dung (`content_locked`):**
     ```powershell
     eda.cmd brand colors "<logo-khách.png>"
     eda.cmd brand init "<slug>" --name "<Tên khách>" --primary "#…" --accent "#…" [--logo-toi "<logo>"]
     eda.cmd brand apply "<slug>" "<thư-mục-dự-án>"
     eda.cmd lock set "<thư-mục-dự-án>" --note "Chốt nội dung Brief"
     ```
     (Mọi thay đổi trái phép trên chữ/ngày/địa điểm/nhà tài trợ đã khóa sẽ bị chặn cứng với `ExitCode=2` cho đến khi chạy `eda.cmd lock reset`.)
   - **Nối Agent Content, Agent Video, Canva/PowerPoint & Nhân bản mẫu:**
     ```powershell
     eda.cmd brief-import "<thư-mục-dự-án>" --file brief.md            # Nhập Brief CT-/TASK- & tự khóa chữ
     eda.cmd video-pack "<thư-mục-dự-án>" [--scenes scenes.csv]        # Xuất PNG trong suốt theo Scene ID + huong-dan-dat.md
     eda.cmd pptx "<thư-mục-dự-án>"                                    # Xuất PPTX 16:9 chữ sửa được cho Canva/PowerPoint
     eda.cmd batch "<thư-mục-dự-án>" --preset social_square_1x1 --data data/countdown.csv
     eda.cmd template save "<thư-mục-dự-án>" --name "<ten-mau>"
     eda.cmd inspect "<ảnh-khách-gửi.jpg>"                             # Kiểm tra độ nét & DPI khổ in
     ```
   - **Đổ dữ liệu biến đổi hàng loạt (VDP):**
     ```powershell
     eda.cmd vdp "<thư-mục-dự-án>" --preset badge_btc_60x90 --data data/guests.csv
     eda.cmd vdp "<thư-mục-dự-án>" --preset lucky_draw_150x70 --from 1 --to 300 --cmyk
     ```
   Mở `untra-9slides-overview.png` kiểm tra toàn bộ 9 slide trước khi bàn giao.
