---
name: event-design-agent
description: >-
  Hệ thống thiết kế & xây dựng Pitching Proposal Sự kiện có câu chuyện xuyên suốt
  chuẩn Untra Group (từ Deep Research khách hàng/đối thủ -> Concept 3 Chương ->
  2 Option Key Visual 3D & Logo Mốc Năm -> Thiết kế không gian theo hành trình
  khách mời -> Storyboard Tiết mục Mở màn & Key Moment -> Xuất bộ 9 Slide kỹ
  thuật, PPTX, VDP và Pre-press CMYK). Tương thích Google Antigravity, Codex và
  Claude Code.
---

# Event Design Agent — Quy trình 5 Giai đoạn (Research -> Story -> KV -> Full Proposal -> Production)

Công cụ CLI nằm tại `bin/eda.cmd` (Windows) hoặc `bin/eda` (macOS/Linux). Nếu máy mới chưa cài `.venv`, chạy `setup.ps1` một lần duy nhất.
Đọc cấu trúc JSON đầy đủ tại `references/event-schema.md` và khung kể chuyện chuẩn Untra Group tại [references/storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md) trước khi triển khai.

## QUY TẮC BẤT BIẾN (3 CỔNG DUYỆT BẮT BUỘC)

1. **Không viết Concept mù (Bắt buộc có Dữ kiện thật):** Chạy `/deep-research` (hoặc nhận đủ Brief thật) trước khi đề xuất Big Idea — mọi biểu tượng, con số và phân cảnh phải gắn với DNA thật của doanh nghiệp.
2. **Gate 0 (Chốt Câu chuyện & Concept 3 Chương) trước khi vẽ:** Chỉ sinh ảnh Key Visual 3D sau khi người dùng duyệt Big Idea, 3 Chương cảm xúc và 2 hướng tạo hình KV.
3. **Gate 1 (Key Visual First — Khóa cứng bằng `kv_approval.approved = true`):** **TUYỆT ĐỐI KHÔNG nhảy cóc sang Sân khấu / Photobooth / POSM / `eda untra-deck`** trước khi Key Visual được duyệt (`ExitCode=2` nếu vượt rào).

---

## GIAI ĐOẠN 0: NGHIÊN CỨU SÂU KHÁCH HÀNG & ĐỐI THỦ (`/deep-research`)

Chạy `/deep-research` song song 4 nhánh theo [storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md) và xuất `research-brief.md`:
1. **DNA Thương hiệu & Cột mốc:** Ngành hàng cốt lõi, số công ty thành viên, mốc năm chính xác, giá trị cốt lõi, thành tựu năm gần nhất, màu & hình khối logo.
2. **Lịch sử sự kiện 2–3 năm trước của chính khách hàng:** Khóa danh sách theme/màu/sân khấu cũ để cấm lặp lại.
3. **Benchmark 3–5 đối thủ cùng ngành:** Tìm khoảng trống khác biệt (White Space) về sân khấu, công nghệ trình diễn và trải nghiệm check-in.
4. **Địa điểm (Venue) & Khách mời:** Thông số thực tế sảnh Ballroom/Foyer, lịch trình ca sáng/tối và chân dung khách mời.

---

## GIAI ĐOẠN 1: ĐỀ XUẤT CÂU CHUYỆN & CONCEPT 3 CHƯƠNG (GATE 0 — CHỜ DUYỆT)

Từ `research-brief.md` (hoặc brief khách hàng), trình bày khung Proposal cốt lõi cho người dùng chốt trước khi tạo ảnh 3D:
* **Chiết tự Big Idea:** Mổ xẻ từng từ khóa chủ đề gắn trực tiếp với doanh nghiệp (cấm khẩu hiệu sáo rỗng).
* **Câu chuyện 3 Chương xuyên suốt (3-Act Arc):** Chương 1 (Khởi nguồn / Sức mạnh Hội tụ) -> Chương 2 (Di sản / Tri ân & Vinh danh) -> Chương 3 (Bứt phá / Key Moment Tương lai).
* **Mood & Tone:** Chốt 3 từ khóa định vị cảm xúc.
* **2 hướng ý tưởng Key Visual (Option 1 & Option 2):** Nêu rõ hình tượng ẩn dụ và diễn giải ý nghĩa gắn với doanh nghiệp của từng Option.
* **DỪNG TẠI GATE 0:** Chờ người dùng chốt Big Idea, 3 Chương và hướng KV trước khi sang Giai đoạn 2.

---

## GIAI ĐOẠN 2: DEMO KEY VISUAL FIRST (GATE 1 — BẮT BUỘC DUYỆT, CÓ VÒNG LẶP)

1. **Khởi tạo dự án & Brand Kit:**
   ```powershell
   eda.cmd init "<thư-mục-dự-án>" --name "<TÊN SỰ KIỆN>" --theme yep_gala_milestone
   eda.cmd brand init "<slug>" --name "<Tên khách>" --primary "#…" --accent "#…" [--logo-toi "<logo>"]
   eda.cmd brand apply "<slug>" "<thư-mục-dự-án>"
   ```
   Cập nhật `event.json` (hoặc nạp `eda.cmd brief-import "<thư-mục-dự-án>" --file brief.md`): thông tin sự kiện, mốc năm chính xác, địa điểm thật (`--venue-photo` nếu có), thông số bàn tiệc và **diễn giải Concept 2 cột** (`concept_left_title/body`, `concept_right_title/body`).

2. **Sinh Key Visual 3D (Option 1 / Option 2) + Logo Năm Vinh Danh 3D:**
   ```powershell
   eda.cmd kv prompt "<thư-mục-dự-án>"
   eda.cmd kv logo-prompt "<thư-mục-dự-án>"   # Bắt buộc nếu có mốc 5, 10, 15, 20, 25 năm
   eda.cmd kv set "<thư-mục-dự-án>" --bg "<ảnh-KV>" [--milestone-logo "<ảnh-logo-năm>"] [--venue-photo "<ảnh-sảnh-thật>"]
   ```

3. **Xuất gói trình duyệt Gate 1 (Slide 01 Concept + Slide 02 Key Visual) và DỪNG CHỜ DUYỆT:**
   ```powershell
   eda.cmd gate1 "<thư-mục-dự-án>"
   ```
   * Mở xem `output/gate1-kv/v<N>/slides-png/01-concept.png` và `02-key-visual.png`, trình bày kèm **Visual Rationale** (ý nghĩa từng biểu tượng KV & Logo Mốc Năm).
   * **Vòng lặp duyệt:** Chưa duyệt -> chạy `eda.cmd kv reject "<thư-mục-dự-án>" --note "<góp ý>"` và làm lại. Đã duyệt -> mở khóa:
     ```powershell
     eda.cmd kv approve "<thư-mục-dự-án>" --note "<nguyên văn lời duyệt>"
     ```

---

## GIAI ĐOẠN 3: TRIỂN KHAI MASTER PROPOSAL 5 PHẦN & STORYBOARD (SAU KHI DUYỆT KV)

Áp 100% đồng bộ Key Visual đã duyệt và câu chuyện **3 Chương** vào trọn bộ 5 Phần theo [storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md):

1. **Phần 01 & 02 — Thông tin chung, Ý nghĩa, Concept 3 Chương & Mood/Tone.**
2. **Phần 03 — Thiết kế Không gian theo Hành trình Khách mời (Guest Journey):**
   * `3D Top View` -> `Không gian Foyer dẫn lối` -> `Cổng chào` -> `Vách Lịch sử nối liền Vách Tri ân tương tác` -> `Photobooth 3D` -> `Sân khấu 3D & Đạo cụ tương tác` (như bóng Kinetic / cầu LED bàn tiệc gắn trực tiếp vào kịch bản Key Moment) -> `Standee (3 mẫu 800×2000mm)` & `Bộ POSM`.
3. **Phần 04 — Kịch bản Chương trình & Storyboard 3–4 Hồi (Không viết chung chung):**
   * Lịch trình tách rõ **Phần Lễ** (gắn đúng Chương 1 -> 2 -> 3) và **Phần Tiệc**.
   * Trải nghiệm **Đón khách** (Check-in QR -> Photobooth -> Ảnh lấy liền dán Vách Tri ân -> Âm nhạc đón khách).
   * **Storyboard 3–4 Hồi cho Tiết mục Mở màn & Key Moment:** Trình bày bảng chi tiết 3 lớp *(Nội dung câu chuyện · Kịch bản Visual LED/Laser/Hiệu ứng · Diễn xuất Vũ công/MC)* gắn trực tiếp vào các mảng kinh doanh/giá trị cốt lõi thật của khách; đề xuất **2 Option Key Moment** theo ngân sách.
4. **Phần 05 — Nhân sự Nghệ sĩ & Hồ sơ Năng lực Untra Group:** Đề xuất MC, Ca sĩ, Band nhạc, DJ khớp Mood & Tone + Profile năng lực và Portfolio Untra Group.

---

## GIAI ĐOẠN 4: XUẤT DECK KỸ THUẬT, FILE IN CMYK/VDP & KIỂM DUYỆT NHẤT QUÁN

1. **Khóa dữ kiện & Khử giọng văn AI (Fact Lock + `viet-humanize`):**
   * Biên tập toàn bộ lời bình theo chuẩn `viet-humanize` (sắc sảo, giàu hình ảnh, không sáo rỗng AI).
   * Kiểm tra 100% nhất quán **mốc năm kỷ niệm, tên thương hiệu, ngày giờ, địa điểm, số lượng lĩnh vực** trên toàn bộ slide (chống lỗi sót số năm cũ khi copy mẫu), sau đó khóa nội dung:
     ```powershell
     eda.cmd lock set "<thư-mục-dự-án>" --note "Chốt nội dung Brief & Storyboard"
     ```
2. **Xuất bộ 9 Slide kỹ thuật, PPTX chỉnh sửa, CMYK & VDP:**
   ```powershell
   eda.cmd untra-deck "<thư-mục-dự-án>"                                 # Bộ 9 slide kỹ thuật chuẩn Untra Group
   eda.cmd pptx "<thư-mục-dự-án>"                                       # Xuất PPTX 16:9 sửa được cho Canva/PowerPoint
   eda.cmd adapt "<thư-mục-dự-án>" --cmyk                               # File in Pre-press CMYK + bleed/crop marks
   eda.cmd resize "<thư-mục-dự-án>" --presets story_9x16,facebook_cover,youtube_thumbnail,zalo_cover
   eda.cmd video-pack "<thư-mục-dự-án>" [--scenes scenes.csv]           # PNG trong suốt theo Scene ID
   eda.cmd vdp "<thư-mục-dự-án>" --preset badge_btc_60x90 --data data/guests.csv
   eda.cmd vdp "<thư-mục-dự-án>" --preset lucky_draw_150x70 --from 1 --to 300 --cmyk
   ```
3. Mở `untra-9slides-overview.png` kiểm duyệt tổng thể trước khi bàn giao.
