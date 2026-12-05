# Changelog

Mọi thay đổi quan trọng của bộ skill `event-design-agent` được ghi nhận tại đây theo chuẩn Semantic Versioning.

## [2.1.0] - 2026-12-05

### Added
* **Tệp mới `references/prompt-architecture-and-canva.md`:** Chuẩn hóa kiến trúc Prompt 7 lớp, quy trình thiết kế không gian tuần tự và luồng xuất trực tiếp sang Canva chỉnh sửa được:
  * **Gate 0.1 — Duyệt Prompt KV 7 lớp trước khi vẽ:** Bắt buộc tạo ít nhất **2 Prompt Option Key Visual khác biệt hoàn toàn về hình tượng ẩn dụ** (+ Prompt Logo Mốc Năm 3D) đầy đủ 7 lớp (*Core Metaphor · 16:9 Spatial Depth · High-Craft 3D Materials · Cinematic Lighting/Camera · Brand Hex Palette Lock · Clean Negative Space · Negative Constraints*) để người dùng duyệt trước rồi mới sinh ảnh demo Gate 1.
  * **Giai đoạn 3 Tuần tự theo Guest Journey (`3.1` -> `3.7`):** Cấm render ồ ạt 1 lượt gây sơ sài; khóa chặt **Visual Anchor** từ Master KV và đi cuốn chiếu *Prompt chi tiết -> Duyệt Prompt -> Render -> Duyệt ảnh* qua 7 mục (Foyer/Top View -> Cổng chào -> Vách Lịch sử/Tri ân -> Photobooth -> Sân khấu/Ballroom -> Storyboard Mở màn & Key Moment -> Standee/POSM).
  * **Giai đoạn 4B — Kết nối Canva MCP (`canva_canva`):** Upload toàn bộ ảnh 3D/tài sản đã duyệt qua `create-upload-url` và xuất thẳng **Canva Presentation chỉnh sửa trực tiếp 100%** qua `create-design` (hỗ trợ sửa tiếp bằng `edit-design` và rà soát thương hiệu bằng `canva-brand-check`).

## [2.0.0] - 2026-12-04

### Added
* **Tệp mới `references/storytelling-proposal-playbook.md`:** Chuẩn hóa kiến trúc **Master Pitching Proposal 5 Phần có Câu chuyện xuyên suốt** (tham chiếu từ mẫu thực tế 86 slide *Lễ kỷ niệm 25 năm Kim Tín Group* của Untra Group):
  * **Stage 0 (`/deep-research` 4 nhánh song song):** Nghiên cứu DNA thương hiệu & mốc năm thật, lịch sử sự kiện 2–3 năm cũ (chống lặp), benchmark đối thủ cùng ngành (tìm White Space) và thông số sảnh Ballroom/Foyer thực tế.
  * **Gate 0 (Storytelling Concept):** Chiết tự Big Idea gắn DNA thật + Câu chuyện **3 Chương cảm xúc (3-Act Arc)** + 3 từ khóa Mood & Tone + **2 Option Key Visual** có diễn giải biểu tượng (Visual Rationale).
  * **Thiết kế Không gian theo Hành trình Khách mời (Guest Journey):** 3D Top View -> Foyer dẫn lối -> Cổng chào -> Vách Lịch sử & Vách Tri ân tương tác -> Photobooth -> Sân khấu & Đạo cụ tương tác phục vụ thẳng cho Key Moment.
  * **Storyboard 3–4 Hồi cho Tiết mục Mở màn & Key Moment (kèm 2 Option ngân sách):** Chi tiết 3 lớp *(Nội dung · Visual LED/Laser/Hiệu ứng · Vũ công/MC)*.
  * **Fact & Consistency Lock + `viet-humanize`:** Chống sáo ngữ AI và bắt buộc rà soát 100% nhất quán mốc năm kỷ niệm, tên thương hiệu, ngày giờ, địa điểm trên toàn bộ deck.

### Changed
* Nâng cấp `SKILL.md` từ quy trình 2 bước thuần mockup lên **Quy trình 5 Giai đoạn khép kín** (`Stage 0 Research` -> `Gate 0 Story & 3-Act Concept` -> `Gate 1 Key Visual First` -> `Stage 3 Master Proposal 5 Phần & Storyboard` -> `Stage 4 Production Deck/PPTX/CMYK/VDP`), giữ nguyên 100% lệnh CLI `eda.cmd`.
