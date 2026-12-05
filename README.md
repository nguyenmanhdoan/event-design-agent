# event-design-agent

Skill sản xuất ấn phẩm sự kiện, Key Visual 3D, Pitching Proposal Deck 9 Slide chuẩn **Untra Group** (Gala Dinner, Year End Party, Lễ Vinh Danh, Teambuilding), adapt POSM đa kích thước, đổ dữ liệu biến đổi hàng loạt (VDP) và xuất file PDF Vector/CMYK chuẩn Pre-press. Tương thích đầy đủ với **OpenAI Codex**, **Antigravity** và **Claude Code**.

## Tính năng chính
- **Pitching Proposal Deck 9 Slide chuẩn Untra Group (`eda untra-deck`):** Tự động dựng trọn bộ 9 slide 16:9 gồm Concept, Key Visual, Sân khấu 3D kèm kích thước mm, Phối cảnh Gala Dinner, Sơ đồ bàn tiệc tự tính sức chứa, Photobooth 6×3m có chữ nổi 3D, Phối cảnh khu trải nghiệm, Bộ 3 Standee 800×2000mm và Bộ Ấn phẩm Nhận diện kèm kích thước chuẩn.
- **22 Preset Event & POSM:** Màn hình LED (8×4m, 12×4m), Backdrop (4×2.5m, 6×3m), Cổng chào, Standee X/Cuốn, Biển chỉ dẫn, Table Tent A5, Hashtag cầm tay (có `CutContour`), Wobbler tròn, Thẻ đeo VIP (90×130mm) & Thẻ BTC (60×90mm), Thư mời A5, Phiếu Lucky Draw 150×70mm có cuống xé, Giấy chứng nhận A4, Poster Online, Slide diễn giả 16:9.
- **Một nguồn dữ liệu duy nhất (`event.json`):** Đổi ngày giờ, địa điểm, số bàn tiệc hoặc logo nhà tài trợ tại một chỗ duy nhất và tái xuất đồng bộ toàn bộ ấn phẩm.
- **Đổ dữ liệu biến đổi hàng loạt (VDP):** Đọc trực tiếp `.csv` / `.xlsx` để xuất hàng loạt thẻ đeo VIP có mã QR vector, bộ slide diễn giả 16:9 và phiếu Lucky Draw đánh số nhảy.
- **Pre-press Vector & CMYK PDF:** Chữ, logo SVG và mã QR giữ nguyên dạng vector; tự động gắn tràn lề (bleed), dấu xén 4 góc (crop marks), tỉ lệ 1:10 cho khổ lớn trên 1m, lớp đường cắt `CutContour` và bản in CMYK.

## Cài đặt & đồng bộ nhanh (Windows)
```powershell
git clone https://github.com/nguyenmanhdoan/event-design-agent.git
cd event-design-agent
.\setup.ps1

# Đồng bộ chọn lọc theo nền tảng (mặc định: all; tự động giữ nguyên .venv đã cài)
.\install-skill.ps1 -Target antigravity                                     # Tự tìm .agents ở thư mục cha (báo lỗi nếu thiếu)
.\install-skill.ps1 -Target antigravity -WorkspacePath "C:\path\to\project" # Chỉ định rõ workspace Antigravity
.\install-skill.ps1 -Target codex                                           # Chỉ cập nhật ~/.codex/skills/event-design-agent
.\install-skill.ps1 -Target all                                             # Đồng bộ cả Antigravity và Codex
```
Trên Windows, có thể tái sử dụng Python và trình duyệt có sẵn thay vì cài mới bằng biến môi trường `EDA_VENV_PYTHON` (đường dẫn tới `python.exe` đã có các gói trong `requirements.txt`) và `EDA_CHROMIUM_CHANNEL` (`chrome` hoặc `msedge`).

## Lệnh CLI cơ bản
```powershell
.\bin\eda.cmd doctor
.\bin\eda.cmd presets
.\bin\eda.cmd init projects\ten-khach-hang --name "YEAR END PARTY 2026" --theme yep_gala_milestone
.\bin\eda.cmd kv prompt projects\ten-khach-hang
.\bin\eda.cmd kv set projects\ten-khach-hang --bg assets\kv-bg.jpg
.\bin\eda.cmd untra-deck projects\ten-khach-hang
.\bin\eda.cmd adapt projects\ten-khach-hang --cmyk
.\bin\eda.cmd vdp projects\ten-khach-hang --preset badge_vip_9x13 --data data\guests.csv
.\bin\eda.cmd vdp projects\ten-khach-hang --preset lucky_draw_150x70 --from 1 --to 300 --cmyk
```
