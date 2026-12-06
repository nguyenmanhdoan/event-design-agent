# Art-Directed Prompt Architecture & Live Canva Export Workflow

Tài liệu bắt buộc dùng cho **Gate 0.1 (Duyệt Prompt KV)**, **Giai đoạn 3 (Thiết kế không gian tuần tự)** và **Giai đoạn 4B (Bàn giao thiết kế Canva có thể chỉnh sửa trên cả Google Antigravity và OpenAI Codex)**.

> **Nguyên tắc bảo toàn đa nền tảng:** Khi cập nhật công cụ Canva cho một nền tảng, chỉ chỉnh đúng tiểu mục của nền tảng đó (`3.1` cho Antigravity hoặc `3.2` cho Codex), **không xóa hoặc ghi đè nhánh còn lại**.

## 0.5. Kiểm tra Mẫu Thiết kế Tham khảo (Reference Moodboard Inspection — Bắt buộc trước Gate 0.1)

Để tránh lỗi viết prompt lệch gu khách hàng, lệch mật độ chi tiết hoặc dựng không gian xa rời chuẩn thực tế, **sau khi hoàn tất Deep Research và chốt ý tưởng ban đầu ở Gate 0**, bắt buộc kiểm tra thư mục con mẫu thiết kế trong dự án trước khi soạn bất kỳ prompt nào:

1. **Cấu trúc thư mục mẫu tham khảo trong dự án (`<project_dir>/references/`):**
   * Tự động tạo sẵn khi chạy `eda.cmd init` hoặc `eda.cmd refs init <project_dir>` (cũng tự nhận diện các thư mục có sẵn như `tham-khao/`, `mau-tham-khao/`, `moodboard/`, `assets/references/`):
     * `references/kv/` — Mẫu Key Visual, bố cục, chất liệu đồ họa 3D.
     * `references/slogan-gala/` — Mẫu chữ cách điệu Slogan, cụm `"GALA DINNER"`, Logo Mốc Năm 3D.
     * `references/stage/` — Mẫu Sân khấu 3D, cánh gà, màn LED, hệ ánh sáng Ballroom.
     * `references/photobooth/` — Mẫu Photobooth 3D, Backdrop check-in, Vách Lịch sử / Vách Tri ân.
     * `references/welcome-gate/` — Mẫu Cổng chào 3D, không gian Foyer dẫn lối, 3D Top View.
     * `references/posm/` — Mẫu Standee, Thư mời, Thẻ VIP, Voucher, Ấn phẩm in.
2. **Quy trình soi mẫu 3 nhịp (Scan -> Visual Read -> Distill):**
   * **Nhịp 1 — Quét danh mục:** Chạy `eda.cmd refs "<thư-mục-dự-án>" [--category kv|slogan-gala|stage|photobooth|welcome-gate|posm]` để xem danh sách tệp, độ phân giải, tỷ lệ, độ sáng (`bright`/`balanced`/`dark`) và 4 mã màu chủ đạo trích xuất từ mẫu.
   * **Nhịp 2 — Xem trực tiếp bằng mắt:** Mở xem trực tiếp 2–5 ảnh mẫu tiêu biểu nhất của hạng mục sắp viết prompt (`read_file` trên Antigravity hoặc công cụ xem ảnh sẵn có trên Codex). Nếu thư mục trống, hỏi nhanh người dùng có muốn thả ảnh mẫu vào trước khi viết prompt hay không.
   * **Nhịp 3 — Trích xuất Reference Visual DNA (5 trục) & Lưu vào `event.json`:**
     1. **Bố cục & Khoảng thở (Layout & Negative Space):** Đối xứng hay bất đối xứng, mật độ chi tiết, vị trí chừa trống cho chữ/logo.
     2. **Hình khối & Chất liệu (Form & Materiality):** Đường cong mềm hay mảng khối kiến trúc, chất liệu nổi bật (vàng champagne, kính rãnh, kim loại xước, LED viền, mảng xanh...).
     3. **Ánh sáng & Độ sáng (Lighting & Brightness):** Tươi sáng rực rỡ hay tối sâu sang trọng, hướng nguồn sáng, độ tương phản nền-chủ thể.
     4. **Phong cách Typography (nếu có mẫu `kv/` hoặc `slogan-gala/`):** Kiểu serif sang trọng, chữ bay bổng hay 3D bevel nổi khối.
     5. **Nguyên tắc Vàng "Học Gu, Không Sao Chép" (Adapt, Never Clone):** Học chuẩn bố cục, tỷ lệ, chất liệu và độ hoàn thiện ánh sáng từ mẫu khách thích; **thay 100% hình tượng ẩn dụ, mã màu hex thương hiệu và thông điệp bằng kết quả Deep Research + Gate 0**.
   * Lưu lại ghi chú vào dự án bằng `eda.cmd refs save "<thư-mục-dự-án>" --category <nhóm> --notes "<tóm tắt 5 trục>" --files "<danh sách ảnh đã soi>"` (an toàn, không làm hỏng `content_lock` hay dấu vân tay Gate 1).

## 1. Gate 0.1 — Chuẩn Viết Prompt Key Visual 3D (Ít Nhất 2 Option Khác Biệt)

Tuyệt đối **CẤM** viết prompt ngắn 1–2 dòng chung chung rồi sinh ảnh ngay. Sau khi người dùng duyệt **Gate 0 (Big Idea + Câu chuyện 3 Chương)** và hoàn tất **Mục 0.5 (Kiểm tra Mẫu Thiết kế Tham khảo)**, bắt buộc soạn và trình duyệt **ít nhất 2 Prompt Option Key Visual độc lập** (cộng 1 Prompt **Logo Mốc Năm 3D** nếu là sự kiện kỷ niệm) kết hợp hài hòa giữa **DNA từ Deep Research** và **Reference Visual DNA từ mẫu khách mong muốn**.

### 1.1. Bắt buộc 2 Option đồng bộ đủ 3 lớp: Master KV + Cụm Slogan + Cụm `"GALA DINNER"`
* **Option 1:** Một ẩn dụ thị giác riêng gắn DNA doanh nghiệp (VD: kiến trúc tương lai + luồng năng lượng hội tụ) đi kèm **Slogan Option 1 cách điệu 3D** và **Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng** khớp chất liệu.
* **Option 2:** Một ẩn dụ thị giác khác biệt hoàn toàn (VD: đoàn tàu / cánh buồm / tinh thể ánh sáng chuyển động về phía chân trời) đi kèm **Slogan Option 2 cách điệu 3D** và **Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng** đồng bộ sắc độ.
* Mỗi Option đi kèm **Visual Rationale (3–4 dòng tiếng Việt)** giải thích từng biểu tượng (nêu rõ ảnh mẫu tham khảo nào trong `references/` đã được đối chiếu, giữ lại điểm mạnh thẩm mỹ nào và biến tấu ra sao theo DNA thương hiệu) và cách ghép **2 biến thể tùy biến**:
  1. **Master Key Visual tổng thể:** Chỉ ghép **Key Visual + Cụm Slogan chương trình** (dùng cho tổng thể chương trình, Teambuilding, POSM chung, ấn phẩm truyền thông).
  2. **Key Visual Banner Gala Dinner:** Ghép **Key Visual + Cụm Slogan chương trình + Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng** (dùng cho Màn LED Sân khấu Gala, Backdrop Gala, Photobooth Gala).

### 1.3. Chuẩn Prompt Cụm Slogan 3D & Cụm `"GALA DINNER"` Sang Trọng, Tươi Sáng
* **Cụm Slogan chương trình (Option 1 & Option 2):** Dùng `eda.cmd kv slogan-prompt <dir> --option 1|2 --slogan "<câu slogan>"` để giữ đúng dấu tiếng Việt sắc nét, chất liệu 3D ánh kim/kính nổi đồng bộ với Option KV tương ứng, tách nền sạch không lẫn chữ phụ.
* **Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng:** Dùng `eda.cmd kv gala-prompt <dir> --text "GALA DINNER"` (có thể tùy biến nhãn như `"GALA DINNER 2026"`, `"ĐÊM TIỆC TRI ÂN"`). Yêu cầu phong cách chữ serif hiện đại/calligraphy ánh vàng champagne và trắng ngọc trai tươi sáng, có tia sáng lấp lánh tinh tế và ánh phản chiếu màu nhấn thương hiệu — **tuyệt đối không nặng nề, tối xỉn hay neon rẻ tiền**.
* **Tùy biến theo loại sự kiện:** Dùng `--mode both` khi chương trình có cả tổng thể/Teambuilding lẫn đêm Gala Dinner; dùng `--mode master_only` khi chỉ có hội nghị/lễ kỷ niệm không có Gala; hoặc ép riêng từng ấn phẩm bằng `eda.cmd adapt <dir> --kv-variant master|gala|auto`.

### 1.2. Cấu trúc 7 lớp bắt buộc trong mỗi Prompt (Art-Directed Prompt Spec)
Mỗi prompt tiếng Anh dùng để sinh ảnh phải ghi đủ 7 lớp chi tiết sau:
1. **Subject & Core Metaphor:** Mô tả rõ vật thể/biểu tượng trung tâm gắn với DNA ngành hàng của khách.
2. **Spatial Composition (16:9):** Phân rõ 3 tầng chiều sâu *Foreground – Midground – Background* và hướng dẫn ánh nhìn.
3. **High-Craft 3D Materials & Textures:** Chỉ rõ chất liệu cao cấp (*brushed champagne gold, fluted sculptural glass, matte architectural stone, silk light ribbons, botanical greenery, subtle volumetric light rays*) — cấm mô tả chung chung kiểu *"3D modern background"*.
4. **Cinematic Lighting & Camera:** Kiểu ánh sáng (*rim lighting, warm key light, atmospheric haze, crisp specular reflections*) và góc máy (*wide architectural 24mm–35mm lens, shallow depth of field*).
5. **Exact Brand Color Lock:** Ghi rõ mã màu thương hiệu đã chốt ở Gate 0 (VD: deep navy `#0A1E3F`, champagne gold `#D4AF37`, emerald `#0F766E`) — **zero off-palette colors**.
6. **Clean Negative Space:** Chỉ định rõ vùng thoáng (trung tâm hoặc 1/3 trái/phải) để đặt **Logo khách hàng, Tên chủ đề và Logo Mốc Năm** sắc nét không bị rối nền.
7. **Negative Constraints:** Bắt buộc kết thúc bằng lệnh cấm: `No text, no typography, no letters, no numbers (except milestone logo prompt), no watermarks, no flat clipart, no cheap neon gradients, no cluttered borders.`

**DỪNG TẠI GATE 0.1:** Trình bày nguyên văn bộ Prompt 2 Option (**2 Prompt KV nền 7 lớp + 2 Prompt Cụm Slogan 3D + Prompt Cụm `"GALA DINNER"` sang trọng, tươi sáng** + Prompt Logo Mốc Năm nếu có) kèm Visual Rationale để người dùng **duyệt hoặc chỉnh sửa câu chữ prompt** -> sau khi duyệt mới chạy sinh ảnh **Gate 1**.

## 2. Giai đoạn 3 — Quy trình Tuần tự Không gian (Prompt -> Duyệt -> Render -> Duyệt)

Sau khi **Gate 1 (KV + Logo Mốc Năm)** được duyệt đúng mã (`eda.cmd kv approve <dir> --fingerprint <mã-gate1>`), khóa chặt **Visual Anchor** (bảng màu hex, chất liệu chủ đạo, đường cong/hình khối kiến trúc, nguồn sáng của KV đã chọn).

**Cấm render ồ ạt tất cả không gian trong 1 lượt.** Trước mỗi không gian, quét và xem trực tiếp mẫu tham khảo trong thư mục con tương ứng (`eda.cmd refs "<dir>" --category <nhóm>`) để bám đúng gu cấu trúc/tỷ lệ khách mong muốn song song với Visual Anchor của Master KV. Triển khai tuần tự từng hạng mục theo đúng **Guest Journey** — mỗi bước bắt buộc đi qua đủ 2 nhịp *(A: Soi mẫu cùng hạng mục + Trình Prompt chi tiết đồng bộ Visual Anchor -> Chờ duyệt -> B: Render hình & chốt xong mới sang bước kế)*:

* **Bước 3.1 — 3D Top View & Không gian Foyer dẫn lối (`references/welcome-gate/`):** Toàn cảnh mặt bằng 3D và đường ánh sáng/đường cong dẫn khách từ cửa vào sảnh.
* **Bước 3.2 — Cổng chào 3D (Welcome Gate — `references/welcome-gate/`):** Khối kiến trúc hộp đèn logo thương hiệu ngay đầu tuyến ánh sáng, đúng tỷ lệ người đi qua.
* **Bước 3.3 — Vách Lịch sử nối liền Vách Tri ân tương tác (`references/photobooth/`):** Các cột mốc năm lịch sử trên đường cong đồng bộ KV + khu vực khách dán ảnh lấy liền.
* **Bước 3.4 — Photobooth 3D (6.000 × 3.000 × 1.000 mm — `references/photobooth/`):** Bục thảm phát sáng, mảng chất liệu chủ đạo, Logo Mốc Năm 3D nổi và vùng đứng chụp ảnh chuẩn sáng.
* **Bước 3.5 — Sân khấu 3D & Phối cảnh Ballroom / Sảnh thật (`references/stage/`):** Góc chính diện & 3/4 có cánh gà 3D, bậc thang LED, màn LED hiển thị Master KV đã duyệt, kết hợp đạo cụ tương tác phục vụ Key Moment (VD: hệ bóng Kinetic trần + quả cầu LED trên từng bàn tiệc). Nếu khách cung cấp ảnh sảnh thật (`venue_photo`), bám sát kiến trúc trần/cột của sảnh đó.
* **Bước 3.6 — Minh họa Storyboard Tiết mục Mở màn & 2 Option Key Moment (`references/stage/`):** Sinh hình minh họa sân khấu cho các hồi cao trào (Mở màn 3–4 Hồi + Option 1 & Option 2 Key Moment) đồng bộ 100% thiết kế Sân khấu ở Bước 3.5.
* **Bước 3.7 — Standee (3 mẫu 800×2000mm) & Bộ POSM đồng bộ (`references/posm/`):** Áp Master KV và hệ typography đã chốt sang Standee Welcome/Guide/Map, Phiếu Lucky Draw, Thẻ BTC, Poster và Thư mời.

## 3. Giai đoạn 4B — Bàn giao Canva Chỉnh Sửa Được (Dual-Runtime)

Chọn đúng nhánh công cụ tương ứng với môi trường đang chạy, sau đó thực hiện bước kiểm duyệt chung ở mục 3.3.

### 3.1. Nhánh Google Antigravity (MCP `canva_canva`)
Sử dụng trực tiếp MCP **`canva_canva`** đã đăng nhập trên Google Antigravity để xuất bản **Canva Presentation** cho phép người dùng mở lên sửa chữ, đổi ảnh, chỉnh bố cục ngay lập tức:

1. **Xác minh tài khoản & Brand Kit:**
   * Gọi `get-logged-in-account-details` (xác nhận phiên Canva đang đăng nhập) và `list-brand-kits` (lấy `brand_kit_id` của Untra Group hoặc khách hàng nếu có).
2. **Tải toàn bộ tài nguyên đã duyệt lên thư viện Canva (`create-upload-url`):**
   * Với mỗi tệp cục bộ cần đưa vào deck (Master KV đã duyệt, Logo Mốc Năm 3D, ảnh phối cảnh 3.1–3.6, logo khách hàng, hoặc file `.pptx` xuất từ `eda.cmd pptx`):
     1. Gọi MCP tool `create-upload-url` để nhận `upload_url` dùng 1 lần.
     2. Gửi HTTP POST chứa **raw file bytes** tới `upload_url` với header `Content-Type: application/octet-stream` (không dùng multipart form hay JSON wrapper) để nhận `resource_id`.
3. **Khởi tạo Canva Presentation chỉnh sửa 100% (`create-design`):**
   * Gọi MCP tool `create-design` với:
     * `format`: `"Presentation"`
     * `brand_kit_id`: ID Brand Kit phù hợp (nếu có)
     * `outline`: Danh sách slide theo đúng cấu trúc **5 Phần – 3 Chương** đã chốt và đã qua `viet-humanize` + Fact Lock
     * `references`: Mảng các `resource_id` hình ảnh/file đã upload ở Bước 2 (theo đúng thứ tự slide, tối đa 10 reference mỗi lượt; nếu nhiều hơn, tạo thêm trang hoặc chèn bằng `edit-design`)
     * `brief`: Mô tả rõ phong cách, bảng màu hex, Mood & Tone và ngôn ngữ tiếng Việt của sự kiện.
4. **Chỉnh sửa tinh & Kiểm duyệt thương hiệu ngay trên Canva:**
   * Trả trực tiếp **đường link Canva** cho người dùng kiểm tra và chỉnh sửa tay bất kỳ lúc nào.
   * Khi cần sửa hàng loạt chữ, đổi ảnh slide hoặc cập nhật tiêu đề bằng AI -> dùng MCP `edit-design` (hoặc skill `canva-edit-design`).
   * Khi cần rà soát độ lệch màu/font -> dùng skill `canva-brand-check`; khi cần nhân bản nhanh ra các khổ mạng xã hội -> dùng `canva-resize-for-social-media`.

### 3.2. Nhánh OpenAI Codex (Canva Connector)
Sử dụng kết nối Canva có sẵn trong phiên Codex:

1. Xác định đúng tài khoản Canva đang kết nối. Dùng công cụ nhập thiết kế Canva khi cần giữ nguyên nội dung của tệp PPTX.
2. Truyền tệp dưới dạng tham chiếu tệp được connector hỗ trợ; chỉ dùng URL khi tệp đã có URL công khai được phép sử dụng.
3. Nếu người dùng yêu cầu dựng thiết kế Canva mới từ brief, dùng công cụ tạo thiết kế `Presentation`, đưa đầy đủ nội dung, thứ tự slide và hướng thiết kế vào `brief`, đồng thời truyền Brand Kit hoặc tài nguyên qua các trường công cụ hiện tại công bố.

### 3.3. Kiểm duyệt bàn giao chung (Bắt buộc trên mọi nền tảng)
* Mở bản Canva để kiểm tra dấu tiếng Việt, độ khớp bố cục và phần văn bản có thể sửa trước khi bàn giao link cho người dùng.
* Hình phối cảnh 3D và ảnh Master KV được giữ nguyên dưới dạng lớp hình ảnh sắc nét.
* Nếu phiên hiện tại không thể nhập hoặc khởi tạo tệp trên Canva, bàn giao ngay tệp PPTX và bộ PDF đã kiểm tra.
