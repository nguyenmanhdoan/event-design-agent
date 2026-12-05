---
name: event-design-agent
description: >-
  Hệ thống thiết kế & xây dựng Pitching Proposal Sự kiện có câu chuyện xuyên suốt
  chuẩn Untra Group (từ Deep Research -> Gate 0 Concept 3 Chương -> Gate 0.1
  Duyệt ít nhất 2 Prompt Option KV 3D chi tiết -> Gate 1 Demo KV & Logo Mốc Năm
  -> Giai đoạn 3 Tuần tự Prompt-Duyệt-Render từng không gian theo Guest Journey
  -> Giai đoạn 4 Xuất 9 Slide kỹ thuật, CMYK/VDP & đẩy trực tiếp sang Canva
  Presentation chỉnh sửa được qua Canva MCP). Tương thích Google Antigravity,
  Codex và Claude Code.
---

# Event Design Agent — Quy trình Khép Kín Có Cổng Duyệt Prompt & Xuất Canva

Công cụ CLI nằm tại `bin/eda.cmd` (Windows) hoặc `bin/eda` (macOS/Linux). Nếu máy mới chưa cài `.venv`, chạy `setup.ps1` một lần duy nhất.
Đọc đầy đủ 3 tài liệu cốt lõi khi đến đúng giai đoạn:
* Cấu trúc dữ liệu CLI: `references/event-schema.md`
* Khung kể chuyện 5 Phần & 3 Chương chuẩn Untra Group: [references/storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md)
* Kiến trúc Prompt 7 lớp, chuỗi thiết kế tuần tự 3.1–3.7 & kết nối Canva MCP: [references/prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md)

## QUY TẮC BẤT BIẾN (4 CỔNG DUYỆT BẮT BUỘC — CẤM LÀM Ồ ẠT SƠ SÀI)

1. **Không viết Concept mù:** Chạy `/deep-research` (hoặc nhận đủ Brief thật) trước khi đề xuất Big Idea — mọi biểu tượng, con số và phân cảnh phải gắn với DNA thật của doanh nghiệp.
2. **Gate 0 (Chốt Câu chuyện & Concept 3 Chương):** Duyệt Big Idea, 3 Chương cảm xúc và Mood & Tone trước khi viết prompt thiết kế.
3. **Gate 0.1 (Chốt Prompt 7 Lớp — Ít Nhất 2 Option KV Khác Biệt):** Bắt buộc trình bày **ít nhất 2 Prompt chi tiết 7 lớp** cho 2 Option Key Visual khác hẳn nhau về hình tượng ẩn dụ (+ Prompt Logo Mốc Năm 3D) để người dùng **duyệt prompt trước** rồi mới sinh ảnh Gate 1.
4. **Gate 1 (Key Visual First — Khóa cứng `kv_approval.approved = true`) & Giai đoạn 3 Tuần Tự:** **TUYỆT ĐỐI KHÔNG nhảy cóc sang không gian/POSM** trước khi duyệt ảnh KV (`ExitCode=2`). Sau khi duyệt Gate 1, triển khai **tuần tự từng không gian (3.1 -> 3.7)**: *Xuất Prompt đồng bộ KV -> Duyệt Prompt -> Render ảnh -> Duyệt ảnh -> Sang mục tiếp theo*.

---

## GIAI ĐOẠN 0: NGHIÊN CỨU SÂU KHÁCH HÀNG & ĐỐI THỦ (`/deep-research`)

Chạy `/deep-research` song song 4 nhánh theo [storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md) và xuất `research-brief.md`:
1. **DNA Thương hiệu & Cột mốc:** Ngành hàng cốt lõi, số công ty thành viên, mốc năm chính xác, giá trị cốt lõi, thành tựu năm gần nhất, mã màu hex & hình khối logo.
2. **Lịch sử sự kiện 2–3 năm trước của chính khách hàng:** Khóa danh sách theme/màu/sân khấu cũ để cấm lặp lại.
3. **Benchmark 3–5 đối thủ cùng ngành:** Tìm khoảng trống khác biệt (White Space) về sân khấu, công nghệ trình diễn và trải nghiệm check-in.
4. **Địa điểm (Venue) & Khách mời:** Thông số thực tế sảnh Ballroom/Foyer, lịch trình ca sáng/tối và chân dung khách mời.

---

## GIAI ĐOẠN 1: CHỐT STORYLINE (GATE 0) & DUYỆT PROMPT KV 2 OPTION (GATE 0.1)

### Gate 0 — Chốt Big Idea & Câu chuyện 3 Chương
* **Chiết tự Big Idea:** Mổ xẻ từng từ khóa chủ đề gắn trực tiếp với DNA doanh nghiệp (cấm khẩu hiệu sáo rỗng).
* **Câu chuyện 3 Chương xuyên suốt (3-Act Arc):** Chương 1 (Khởi nguồn / Sức mạnh Hội tụ) -> Chương 2 (Di sản / Tri ân & Vinh danh) -> Chương 3 (Bứt phá / Key Moment Tương lai).
* **Mood & Tone:** Chốt 3 từ khóa định vị cảm xúc và bảng màu hex khóa cứng.
* **DỪNG TẠI GATE 0:** Chờ người dùng chốt Big Idea & Storyline 3 Chương.

### Gate 0.1 — Tạo & Duyệt Ít Nhất 2 Prompt Option Key Visual Chi Tiết (Bắt buộc trước khi sinh ảnh)
Sau khi Gate 0 được duyệt, đọc [prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md) (Mục 1) và soạn:
* **Ít nhất 2 Prompt chi tiết 7 lớp** cho **Option 1** và **Option 2** (2 hình tượng ẩn dụ khác biệt rõ rệt, đủ 7 lớp: *Core Metaphor · 16:9 Spatial Depth · High-Craft 3D Materials · Cinematic Lighting/Camera · Brand Hex Palette Lock · Clean Negative Space · Negative Constraints*), kèm **Visual Rationale tiếng Việt** giải nghĩa từng biểu tượng.
* **Prompt riêng cho Logo Mốc Năm 3D** (nếu là sự kiện kỷ niệm 5, 10, 15, 20, 25 năm...).
* **DỪNG TẠI GATE 0.1:** Trình nguyên văn các prompt để người dùng duyệt hoặc hiệu chỉnh chi tiết trước khi bấm sinh ảnh Demo ở Gate 1.

---

## GIAI ĐOẠN 2: DEMO KEY VISUAL FIRST (GATE 1 — BẮT BUỘC DUYỆT, CÓ VÒNG LẶP)

1. **Khởi tạo dự án & Brand Kit:**
   ```powershell
   eda.cmd init "<thư-mục-dự-án>" --name "<TÊN SỰ KIỆN>" --theme yep_gala_milestone
   eda.cmd brand init "<slug>" --name "<Tên khách>" --primary "#…" --accent "#…" [--logo-toi "<logo>"]
   eda.cmd brand apply "<slug>" "<thư-mục-dự-án>"
   ```
   Cập nhật `event.json` (hoặc `eda.cmd brief-import "<thư-mục-dự-án>" --file brief.md`): thông tin sự kiện, mốc năm chính xác, ảnh sảnh thật (`--venue-photo` nếu có), thông số bàn tiệc và **diễn giải Concept 2 cột**.

2. **Sinh ảnh Demo theo đúng 2 Prompt đã chốt ở Gate 0.1 (+ Logo Mốc Năm 3D) và nạp vào dự án:**
   ```powershell
   eda.cmd kv set "<thư-mục-dự-án>" --bg "<ảnh-KV-đã-chọn>" [--milestone-logo "<ảnh-logo-năm>"] [--venue-photo "<ảnh-sảnh-thật>"]
   ```

3. **Xuất gói trình duyệt Gate 1 (Slide 01 Concept + Slide 02 Key Visual) và DỪNG CHỜ DUYỆT:**
   ```powershell
   eda.cmd gate1 "<thư-mục-dự-án>"
   ```
   * Trình cả 2 Option KV đã render cùng Slide 01–02 để người dùng chọn 1 Master KV (hoặc chạy `eda.cmd kv reject "<thư-mục-dự-án>" --note "<góp ý>"` để tinh chỉnh prompt & render lại).
   * Khi người dùng chốt Master KV, mở khóa Bước 3:
     ```powershell
     eda.cmd kv approve "<thư-mục-dự-án>" --note "<nguyên văn lời duyệt>"
     ```

---

## GIAI ĐOẠN 3: THIẾT KẾ KHÔNG GIAN TUẦN TỰ & KỊCH BẢN 5 PHẦN (PROMPT -> DUYỆT -> RENDER)

Khóa chặt **Visual Anchor** của Master KV đã duyệt. **Tuyệt đối không sinh ảnh ồ ạt một lượt.** Chạy cuốn chiếu **Done-Before-Next** theo đúng [prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md) (Mục 2) — mỗi mục đều trình **Prompt chi tiết đồng bộ KV -> Chờ duyệt Prompt -> Render hình -> Chờ chốt -> Sang mục kế**:

* **3.1:** 3D Top View & Không gian Foyer dẫn lối
* **3.2:** Cổng chào 3D (Welcome Gate)
* **3.3:** Vách Lịch sử nối liền Vách Tri ân tương tác
* **3.4:** Photobooth 3D (6.000 × 3.000 × 1.000 mm)
* **3.5:** Sân khấu 3D & Phối cảnh Ballroom / Sảnh thật (kèm đạo cụ Kinetic / cầu LED bàn tiệc nối vào Key Moment)
* **3.6:** Storyboard chi tiết 3–4 Hồi *(Nội dung · LED/Laser · Vũ công/MC)* + ảnh minh họa cho **Tiết mục Mở màn** & **2 Option Key Moment** theo ngân sách
* **3.7:** Bộ Standee (3 mẫu 800×2000mm), Bộ POSM đồng bộ, đề xuất **Nhân sự/Nghệ sĩ** (MC, Ca sĩ, Band, DJ) & Hồ sơ năng lực Untra Group

---

## GIAI ĐOẠN 4: XUẤT DECK KỸ THUẬT, CANVA CHỈNH SỬA TRỰC TIẾP & CMYK/VDP

### 4A. Khóa dữ kiện, Khử giọng văn AI & Xuất bộ kỹ thuật CLI
1. Biên tập toàn bộ nội dung bằng **`viet-humanize`** và kiểm tra **Fact & Consistency Lock** (100% khớp mốc năm kỷ niệm, tên khách, ngày giờ, địa chỉ Venue trên mọi slide), sau đó khóa chữ:
   ```powershell
   eda.cmd lock set "<thư-mục-dự-án>" --note "Chốt nội dung Brief & Storyboard"
   ```
2. Xuất bộ kỹ thuật, PPTX, Pre-press CMYK & VDP:
   ```powershell
   eda.cmd untra-deck "<thư-mục-dự-án>"                                 # Bộ 9 slide kỹ thuật chuẩn Untra Group
   eda.cmd pptx "<thư-mục-dự-án>"                                       # File PPTX 16:9 sửa được
   eda.cmd adapt "<thư-mục-dự-án>" --cmyk                               # File in Pre-press CMYK + bleed/crop marks
   eda.cmd resize "<thư-mục-dự-án>" --presets story_9x16,facebook_cover,youtube_thumbnail,zalo_cover
   eda.cmd video-pack "<thư-mục-dự-án>" [--scenes scenes.csv]           # PNG trong suốt theo Scene ID
   eda.cmd vdp "<thư-mục-dự-án>" --preset badge_btc_60x90 --data data/guests.csv
   eda.cmd vdp "<thư-mục-dự-án>" --preset lucky_draw_150x70 --from 1 --to 300 --cmyk
   ```

### 4B. Đẩy trực tiếp sang Canva để chỉnh sửa ngay (qua MCP `canva_canva`)
Thực hiện theo [prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md) (Mục 3):
1. Xác minh kết nối Canva (`get-logged-in-account-details`, `list-brand-kits`).
2. Upload toàn bộ ảnh KV/3D đã duyệt (từ Gate 1 & 3.1–3.6) và tài sản thương hiệu lên thư viện Canva qua **`create-upload-url`** (HTTP POST raw bytes `application/octet-stream`).
3. Gọi **`create-design`** (`format: "Presentation"`, `outline` đúng 5 Phần – 3 Chương, `references` chứa các asset ID đã upload, `brand_kit_id` nếu có) để sinh **Canva Presentation chỉnh sửa trực tiếp 100%** và gửi link Canva cho người dùng.
4. Hỗ trợ chỉnh sửa tiếp trực tiếp trên link Canva bằng `edit-design` (`canva-edit-design`) và kiểm tra chuẩn thương hiệu bằng `canva-brand-check`.
