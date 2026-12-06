---
name: event-design-agent
description: >-
  Hệ thống thiết kế & xây dựng Pitching Proposal Sự kiện có câu chuyện xuyên suốt
  chuẩn Untra Group (từ Deep Research -> Gate 0 Concept 3 Chương -> Kiểm tra Mẫu
  Thiết kế Tham khảo trong thư mục dự án -> Gate 0.1 Duyệt ít nhất 2 Prompt
  Option KV 3D kết hợp Deep Research & Mẫu tham khảo -> Gate 1 Demo KV & Logo
  Mốc Năm -> Giai đoạn 3 Tuần tự Soi mẫu-Prompt-Duyệt-Render từng không gian
  theo Guest Journey -> Giai đoạn 4 Xuất 9 Slide kỹ thuật, CMYK/VDP & đẩy trực
  tiếp sang Canva Presentation chỉnh sửa được qua Canva MCP). Tương thích Google
  Antigravity, Codex và Claude Code.
---

# Event Design Agent — Quy trình Khép Kín Có Cổng Duyệt Prompt & Xuất Canva

> **Nguyên tắc đa nền tảng (Dual-Runtime):** Tài liệu này phục vụ đồng thời **Google Antigravity** và **OpenAI Codex**. Khi cập nhật cấu hình công cụ cho một nền tảng (tại Giai đoạn 0 hoặc 4B), chỉ chỉnh đúng nhánh của nền tảng đó và **cấm xóa nhánh còn lại**.

Công cụ CLI nằm tại `bin/eda.cmd` (Windows) hoặc `bin/eda` (macOS/Linux). Nếu máy chưa có môi trường, chạy `setup.ps1` với Python có sẵn. Trên Windows, dùng `EDA_VENV_PYTHON` để chọn Python đã có các gói trong `requirements.txt`. Nếu dùng Chrome hoặc Edge có sẵn thay Chromium của Playwright, đặt `EDA_CHROMIUM_CHANNEL` thành `chrome` hoặc `msedge`. Kiểm tra bằng `eda.cmd doctor`.
Đọc đầy đủ 3 tài liệu cốt lõi khi đến đúng giai đoạn:
* Cấu trúc dữ liệu CLI: `references/event-schema.md`
* Khung kể chuyện 5 Phần & 3 Chương chuẩn Untra Group: [references/storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md)
* Kiến trúc Prompt 7 lớp, chuỗi thiết kế tuần tự 3.1–3.7 & kết nối Canva MCP: [references/prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md)

## QUY TẮC BẤT BIẾN (5 CỔNG KIỂM SOÁT BẮT BUỘC — CẤM LÀM Ồ ẠT HOẶC VIẾT PROMPT MÙ)

1. **Không viết Concept mù:** Chạy `/deep-research` (hoặc nhận đủ Brief thật) trước khi đề xuất Big Idea — mọi biểu tượng, con số và phân cảnh phải gắn với DNA thật của doanh nghiệp.
2. **Gate 0 (Chốt Câu chuyện & Concept 3 Chương):** Duyệt Big Idea, 2 Option Slogan, 3 Chương cảm xúc và Mood & Tone trước khi bước vào khâu định hướng thị giác.
3. **Kiểm tra Mẫu Thiết kế Tham khảo (Reference Moodboard Check — BẮT BUỘC sau Gate 0 & trước mọi bước viết Prompt):** Quét và **xem trực tiếp bằng mắt** các ảnh mẫu trong thư mục con tham khảo của dự án (`references/`, `tham-khao/`, `moodboard/`...) mà khách hàng mong muốn; trích xuất **Reference Visual DNA** (bố cục, khoảng thở, chất liệu, ánh sáng, kiểu chữ) rồi mới tổng hợp cùng ý tưởng Deep Research để viết prompt. **Học gu thẩm mỹ & cấu trúc, tuyệt đối không sao chép y nguyên mẫu gốc.**
4. **Gate 0.1 (Chốt Prompt 7 Lớp — Ít Nhất 2 Option KV Khác Biệt):** Bắt buộc trình bày **ít nhất 2 Prompt chi tiết 7 lớp** cho 2 Option Key Visual khác hẳn nhau về hình tượng ẩn dụ (kết hợp DNA Deep Research + Reference Visual DNA, kèm Prompt 2 Option Slogan, Cụm `"GALA DINNER"` và Logo Mốc Năm 3D) để người dùng **duyệt prompt trước** rồi mới sinh ảnh Gate 1.
5. **Gate 1 (Key Visual First — Khóa cứng `kv_approval.approved = true`) & Giai đoạn 3 Tuần Tự:** **TUYỆT ĐỐI KHÔNG nhảy cóc sang không gian/POSM** trước khi duyệt ảnh KV (`ExitCode=2`). Sau khi duyệt Gate 1, triển khai **tuần tự từng không gian (3.1 -> 3.7)**: *Soi mẫu tham khảo cùng hạng mục -> Xuất Prompt đồng bộ KV + mẫu -> Duyệt Prompt -> Render ảnh -> Duyệt ảnh -> Sang mục tiếp theo*.

---

## GIAI ĐOẠN 0: NGHIÊN CỨU SÂU KHÁCH HÀNG & ĐỐI THỦ

Thu thập đủ 4 nhóm dữ kiện theo [storytelling-proposal-playbook.md](./references/storytelling-proposal-playbook.md) và xuất `research-brief.md` theo đúng nhánh nền tảng đang chạy:
* **Trên Google Antigravity:** Chạy `/deep-research` song song 4 nhánh độc lập để đối chiếu nguồn sơ cấp (nếu Brief đã đủ một phần, chỉ chạy sâu các nhánh còn thiếu).
* **Trên OpenAI Codex (hoặc phiên không có `/deep-research`):** Dùng công cụ tìm kiếm và nguồn gốc có sẵn trong phiên; nếu Brief đã đủ dữ kiện thì chỉ xác minh các điểm còn thiếu.

Bốn nhóm dữ kiện bắt buộc phải khóa trong `research-brief.md`:
1. **DNA Thương hiệu & Cột mốc:** Ngành hàng cốt lõi, số công ty thành viên, mốc năm chính xác, giá trị cốt lõi, thành tựu năm gần nhất, mã màu hex & hình khối logo.
2. **Lịch sử sự kiện 2–3 năm trước của chính khách hàng:** Khóa danh sách theme/màu/sân khấu cũ để cấm lặp lại.
3. **Benchmark 3–5 đối thủ cùng ngành:** Tìm khoảng trống khác biệt (White Space) về sân khấu, công nghệ trình diễn và trải nghiệm check-in.
4. **Địa điểm (Venue) & Khách mời:** Thông số thực tế sảnh Ballroom/Foyer, lịch trình ca sáng/tối và chân dung khách mời.

---

## GIAI ĐOẠN 1: CHỐT STORYLINE (GATE 0) & DUYỆT PROMPT KV 2 OPTION (GATE 0.1)

### Gate 0 — Chốt Big Idea, 2 Option Slogan & Câu chuyện 3 Chương
* **Chiết tự Big Idea & 2 Option Slogan chương trình:** Mổ xẻ từng từ khóa chủ đề gắn trực tiếp với DNA doanh nghiệp (cấm khẩu hiệu sáo rỗng) và đề xuất **2 Option Slogan chương trình** tương ứng với 2 hướng Master Key Visual khác biệt.
* **Câu chuyện 3 Chương xuyên suốt (3-Act Arc):** Chương 1 (Khởi nguồn / Sức mạnh Hội tụ) -> Chương 2 (Di sản / Tri ân & Vinh danh) -> Chương 3 (Bứt phá / Key Moment Tương lai).
* **Mood & Tone + Định hướng cụm `"GALA DINNER"`:** Chốt 3 từ khóa cảm xúc, bảng màu hex khóa cứng và phong cách cách điệu **sang trọng, tươi sáng** cho cụm chữ `"GALA DINNER"` (có thể bật/tắt hoặc đổi tên nhãn tùy chương trình).
* **DỪNG TẠI GATE 0:** Chờ người dùng chốt Big Idea, 2 Option Slogan & Storyline 3 Chương.

### Bước Kiểm tra Mẫu Thiết kế Tham khảo (Reference Moodboard Check — Bắt buộc trước Gate 0.1)
Ngay sau khi chốt **Gate 0** (ý tưởng ban đầu từ Deep Research) và **TRƯỚC KHI viết bất kỳ prompt thiết kế nào**, bắt buộc kiểm tra thư mục mẫu tham khảo trong dự án (`<project_dir>/references/` hoặc `tham-khao/`, `mau-tham-khao/`, `moodboard/`):
1. **Quét danh mục mẫu trong dự án:**
   ```powershell
   eda.cmd refs "<thư-mục-dự-án>"
   # Nếu dự án cũ chưa có bộ thư mục con, tạo nhanh bằng:
   eda.cmd refs init "<thư-mục-dự-án>"
   ```
   Hệ thống tự phân nhóm theo 6 thư mục con (`kv/`, `slogan-gala/`, `stage/`, `photobooth/`, `welcome-gate/`, `posm/`) và trả về kích thước, tỷ lệ, độ sáng cùng bảng màu chủ đạo của từng ảnh mẫu.
2. **Xem trực tiếp ảnh mẫu bằng mắt (Visual Inspection — Dual-Runtime):**
   * Mở xem trực tiếp 2–5 ảnh mẫu sát nhất trong nhóm `kv/` và `slogan-gala/` bằng công cụ đọc ảnh sẵn có trong phiên (`read_file` trên Antigravity hoặc công cụ xem ảnh tương ứng trên Codex).
   * Nếu thư mục tham khảo đang **trống**, thông báo rõ đường dẫn `<project_dir>/references/` và **hỏi nhanh người dùng** có muốn bổ sung ảnh mẫu khách hàng mong muốn trước khi viết prompt hay tiếp tục thuần theo Deep Research.
3. **Chốt Reference Visual DNA (5 trục) & lưu vào dự án:**
   * Phân tích ngắn gọn 5 trục từ mẫu đã xem: *(1) Bố cục & khoảng thở · (2) Ngôn ngữ hình khối & chất liệu · (3) Ánh sáng & độ sáng tổng thể · (4) Phong cách Typography · (5) Điểm giữ theo gu khách vs. Điểm biến tấu 100% theo DNA thương hiệu từ Deep Research (không sao chép mẫu gốc)*.
   * Lưu tóm tắt để các lệnh sinh prompt tự động nối vào đúng hạng mục (không ảnh hưởng `content_lock` hay dấu vân tay Gate 1):
     ```powershell
     eda.cmd refs save "<thư-mục-dự-án>" --category kv --notes "<tóm tắt bố cục, chất liệu, ánh sáng từ mẫu>" --files "references/kv/mau-1.jpg,references/kv/mau-2.jpg"
     ```

### Gate 0.1 — Tạo & Duyệt Bộ Prompt 2 Option KV + 2 Option Slogan + Cụm `"GALA DINNER"` (Bắt buộc trước khi sinh ảnh)
Sau khi Gate 0 được duyệt và đã hoàn tất **Kiểm tra Mẫu Thiết kế Tham khảo**, đọc [prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md) (Mục 0.5 & Mục 1) và soạn đầy đủ cho **Option 1** và **Option 2** trên nền kết hợp **Ý tưởng sau Deep Research + Reference Visual DNA của mẫu khách chọn**:
* **2 Prompt Key Visual 3D nền (7 lớp + Tham chiếu mẫu):** Hai hình tượng ẩn dụ khác biệt rõ rệt, đủ 7 lớp (*Core Metaphor · 16:9 Spatial Depth · High-Craft 3D Materials · Cinematic Lighting/Camera · Brand Hex Palette Lock · Clean Negative Space · Negative Constraints*), bám sát chuẩn bố cục/ánh sáng/chất liệu từ ảnh mẫu đã soi nhưng độc bản theo DNA doanh nghiệp, kèm **Visual Rationale tiếng Việt** (nêu rõ ảnh mẫu nào đã tham chiếu và phần nào đã biến tấu).
* **2 Prompt Cụm Slogan chương trình cách điệu 3D:** Tương ứng với 2 Option Slogan đã chốt ở Gate 0 (có thể gọi nhanh `eda.cmd kv slogan-prompt <dir> --option 1|2 --slogan "..."`), tách nền sạch để ghép lên KV.
* **Prompt Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng:** Chữ 3D ánh vàng champagne / ngọc trai sáng sang trọng đồng bộ màu nhấn thương hiệu (`eda.cmd kv gala-prompt <dir> --text "GALA DINNER"`), chỉ bật cho các hạng mục đêm tiệc Gala Dinner (tùy biến tắt khi chương trình không có Gala).
* **Prompt riêng cho Logo Mốc Năm 3D** (nếu là sự kiện kỷ niệm 5, 10, 15, 20, 25 năm...).
* **DỪNG TẠI GATE 0.1:** Trình nguyên văn toàn bộ prompt để người dùng duyệt hoặc hiệu chỉnh chi tiết trước khi bấm sinh ảnh Demo ở Gate 1.

---

## GIAI ĐOẠN 2: DEMO KEY VISUAL FIRST (GATE 1 — BẮT BUỘC DUYỆT, CÓ VÒNG LẶP)

1. **Khởi tạo dự án & Brand Kit:**
   ```powershell
   eda.cmd init "<thư-mục-dự-án>" --name "<TÊN SỰ KIỆN>" --theme yep_gala_milestone
   eda.cmd brand init "<slug>" --name "<Tên khách>" --primary "#…" --accent "#…" [--logo-toi "<logo>"]
   eda.cmd brand apply "<slug>" "<thư-mục-dự-án>"
   ```
   Cập nhật `event.json` (hoặc `eda.cmd brief-import "<thư-mục-dự-án>" --file brief.md`): thông tin sự kiện, mốc năm chính xác, ảnh sảnh thật (`--venue-photo` nếu có), thông số bàn tiệc và **diễn giải Concept 2 cột**.

2. **Sinh ảnh Demo theo đúng bộ Prompt đã chốt ở Gate 0.1 (2 Option KV + 2 Option Cụm Slogan + Cụm `"GALA DINNER"` + Logo Mốc Năm nếu có) và nạp 2 biến thể ghép chuẩn vào dự án:**
   * **Biến thể 1 — Master Key Visual tổng thể:** Chỉ kết hợp **Key Visual + Cụm Slogan chương trình** (dùng cho nhận diện tổng thể, Teambuilding, thư mời chung, POSM chung).
   * **Biến thể 2 — Key Visual Banner Gala Dinner:** Kết hợp **Key Visual + Cụm Slogan chương trình + Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng** (dùng cho Màn LED sân khấu Gala, Backdrop Gala, Photobooth đêm tiệc).
   * Tùy biến linh hoạt qua `--mode both` (xuất đủ cả 2 biến thể), `--mode master_only` (chỉ tổng thể, ẩn cụm Gala) hoặc `--mode gala_only`, và đổi nhãn cụm Gala bằng `--gala-title`:
   ```powershell
   eda.cmd kv set "<thư-mục-dự-án>" --bg "<ảnh-KV>" --slogan-lockup "<ảnh-cụm-slogan>" --gala-lockup "<ảnh-cụm-gala-dinner>" --gala-title "GALA DINNER" --mode both [--milestone-logo "<ảnh-logo-năm>"] [--venue-photo "<ảnh-sảnh-thật>"]
   ```

3. **Xuất gói trình duyệt Gate 1 (Slide 01 Concept + Slide 02 Master KV + Slide 03 Banner Gala Dinner khi bật `--mode both`) và DỪNG CHỜ DUYỆT:**
   ```powershell
   eda.cmd gate1 "<thư-mục-dự-án>"
   ```
   * Trình cả 2 Option KV đã render cùng Slide 01–02 để người dùng chọn 1 Master KV (hoặc chạy `eda.cmd kv reject "<thư-mục-dự-án>" --note "<góp ý>"` để tinh chỉnh prompt & render lại).
   * Khi người dùng chốt Master KV, mở khóa Bước 3 bằng đúng mã `--fingerprint` do lệnh `eda.cmd gate1` in ra cho bản đã gửi khách:
     ```powershell
     eda.cmd kv approve "<thư-mục-dự-án>" --fingerprint "<mã-gate1>" --note "<nguyên văn lời duyệt>"
     ```

---

## GIAI ĐOẠN 3: THIẾT KẾ KHÔNG GIAN TUẦN TỰ & KỊCH BẢN 5 PHẦN (SOI MẪU -> PROMPT -> DUYỆT -> RENDER)

Khóa chặt **Visual Anchor** của Master KV đã duyệt. **Tuyệt đối không sinh ảnh ồ ạt một lượt.** Trước mỗi không gian, chạy `eda.cmd refs "<thư-mục-dự-án>" --category <nhóm>` và xem trực tiếp ảnh mẫu khách bỏ trong thư mục con tương ứng (`welcome-gate/`, `photobooth/`, `stage/`, `posm/`) nếu có, sau đó chạy cuốn chiếu **Done-Before-Next** theo đúng [prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md) (Mục 2) — mỗi mục đều trình **Prompt chi tiết đồng bộ KV + Mẫu tham khảo -> Chờ duyệt Prompt -> Render hình -> Chờ chốt -> Sang mục kế**:

* **3.1:** 3D Top View & Không gian Foyer dẫn lối *(soi `references/welcome-gate/` nếu có)*
* **3.2:** Cổng chào 3D (Welcome Gate) *(soi `references/welcome-gate/` nếu có)*
* **3.3:** Vách Lịch sử nối liền Vách Tri ân tương tác *(soi `references/photobooth/` nếu có)*
* **3.4:** Photobooth 3D (6.000 × 3.000 × 1.000 mm) *(soi `references/photobooth/` nếu có)*
* **3.5:** Sân khấu 3D & Phối cảnh Ballroom / Sảnh thật (kèm đạo cụ Kinetic / cầu LED bàn tiệc nối vào Key Moment) *(soi `references/stage/` nếu có)*
* **3.6:** Storyboard chi tiết 3–4 Hồi *(Nội dung · LED/Laser · Vũ công/MC)* + ảnh minh họa cho **Tiết mục Mở màn** & **2 Option Key Moment** theo ngân sách *(soi `references/stage/` nếu có)*
* **3.7:** Bộ Standee (3 mẫu 800×2000mm), Bộ POSM đồng bộ, đề xuất **Nhân sự/Nghệ sĩ** (MC, Ca sĩ, Band, DJ) & Hồ sơ năng lực Untra Group *(soi `references/posm/` nếu có)*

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
   eda.cmd pptx "<thư-mục-dự-án>"                                       # PPTX 16:9 chỉnh sửa được gồm 3 slide tóm tắt
   eda.cmd adapt "<thư-mục-dự-án>" --cmyk [--kv-variant auto|master|gala] # File in Pre-press CMYK (tự chọn Master KV hoặc Banner Gala theo khổ)
   eda.cmd resize "<thư-mục-dự-án>" --presets story_9x16,facebook_cover,youtube_thumbnail,zalo_cover
   eda.cmd video-pack "<thư-mục-dự-án>" [--scenes scenes.csv]           # PNG trong suốt theo Scene ID
   eda.cmd vdp "<thư-mục-dự-án>" --preset badge_btc_60x90 --data data/guests.csv
   eda.cmd vdp "<thư-mục-dự-án>" --preset lucky_draw_150x70 --from 1 --to 300 --cmyk
   ```

Nếu brief yêu cầu toàn bộ deck chỉnh sửa được, dùng công cụ soạn trình chiếu có sẵn để dựng đủ số slide và kiểm tra bản xuất. Lệnh `eda pptx` chỉ tạo bản tóm tắt 3 slide gồm Key Visual, Concept và thông số sự kiện.

### 4B. Bàn giao Canva chỉnh sửa được (Dual-Runtime)
Thực hiện đúng nhánh theo nền tảng đang chạy theo [prompt-architecture-and-canva.md](./references/prompt-architecture-and-canva.md) (Mục 3):
* **Nhánh Google Antigravity (MCP `canva_canva`):**
  1. Xác minh tài khoản & Brand Kit (`get-logged-in-account-details`, `list-brand-kits`).
  2. Upload toàn bộ ảnh KV/3D đã duyệt (từ Gate 1 & 3.1–3.6) và tài sản thương hiệu lên Canva qua `create-upload-url` (HTTP POST raw bytes `application/octet-stream`).
  3. Gọi `create-design` (`format: "Presentation"`, `outline` đúng 5 Phần – 3 Chương, `references` chứa các asset ID đã upload, `brand_kit_id` nếu có) để sinh **Canva Presentation chỉnh sửa trực tiếp 100%** và gửi link Canva cho người dùng.
  4. Chỉnh sửa tinh trực tiếp bằng `edit-design` (`canva-edit-design`) và kiểm tra chuẩn thương hiệu bằng `canva-brand-check`.
* **Nhánh OpenAI Codex (Canva connector):**
  1. Xác định đúng tài khoản Canva và dùng công cụ nhập thiết kế Canva có sẵn trong phiên khi cần giữ nội dung của PPTX (truyền tệp qua tham chiếu tệp được connector hỗ trợ; chỉ dùng URL khi đã có URL công khai hợp lệ).
  2. Nếu dựng thiết kế Canva mới từ brief, gọi công cụ tạo `Presentation`, đưa nội dung, thứ tự slide và định hướng vào `brief`, kèm Brand Kit/tài nguyên theo trường công cụ công bố.
* **Kiểm tra chung & phương án dự phòng:** Mở bản Canva kiểm tra dấu tiếng Việt, bố cục và lớp văn bản chỉnh sửa được trước khi bàn giao; nếu phiên hiện tại không thể chuyển tệp vào Canva thì bàn giao bộ PPTX và PDF đã kiểm tra.
