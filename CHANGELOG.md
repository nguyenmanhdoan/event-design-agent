# Changelog

Mọi thay đổi quan trọng của bộ skill `event-design-agent` được ghi nhận tại đây theo chuẩn Semantic Versioning.

## [2.4.0] - 2026-12-06

### Added
* **Bước Kiểm tra Mẫu Thiết kế Tham khảo (Reference Moodboard Inspection) sau Gate 0 và trước mọi bước viết Prompt (`SKILL.md`, `references/prompt-architecture-and-canva.md`, `references/storytelling-proposal-playbook.md`, `references/event-schema.md`):**
  * Chuẩn hóa quy trình: *Deep Research -> Gate 0 Ý tưởng ban đầu & 3 Chương -> Soi ảnh mẫu trong thư mục con tham khảo của dự án (`references/`, `tham-khao/`, `moodboard/`...) -> Trích xuất Reference Visual DNA (5 trục, học gu thẩm mỹ không sao chép) -> Gate 0.1 Viết bộ Prompt 2 Option KV kết hợp Deep Research & Mẫu tham khảo*.
  * Mở rộng quy trình tuần tự **Giai đoạn 3 (3.1–3.7)** thành *Soi mẫu cùng hạng mục -> Viết Prompt đồng bộ KV + mẫu -> Duyệt Prompt -> Render -> Chốt*, đối chiếu từng không gian với thư mục con tương ứng (`welcome-gate/`, `photobooth/`, `stage/`, `posm/`).
* **Công cụ CLI quét & lưu Reference Visual DNA (`engine/ref_inspector.py`, `engine/eda.py`, `engine/kv_engine.py`, `install-skill.ps1`):**
  * `eda init` tự động tạo bộ thư mục `references/` gồm 6 thư mục con (`kv/`, `slogan-gala/`, `stage/`, `photobooth/`, `welcome-gate/`, `posm/`) kèm `references/README.md`.
  * Bổ sung lệnh `eda refs <project_dir> [--category …] [--dir …] [--json]`, `eda refs init <project_dir>` và `eda refs save <project_dir> --category <nhóm> --notes "…" [--files "…"]` hỗ trợ cả tên thư mục tiếng Anh và tiếng Việt (`tham-khao/Sân khấu/`, `Cổng chào/`...), trích xuất kích thước, tỷ lệ, độ sáng và 4 mã màu chủ đạo, chặn vượt phạm vi dự án (`--dir`), lưu an toàn vào `event.json["design_references"]` dưới `project_lock` mà không ảnh hưởng `content_lock` hay dấu vân tay Gate 1.
  * Tự động nối ghi chú `design_references` theo đúng danh mục vào các hàm sinh prompt (`build_kv_prompt`, `build_anniversary_logo_prompt`, `build_slogan_lockup_prompt`, `build_gala_lockup_prompt`, `build_untra_scene_prompt`).

### Tests
* **Bổ sung bộ kiểm thử `tests/test_reference_inspector.py`:** Kiểm tra khởi tạo thư mục mẫu không ghi đè README sẵn có, phân loại thư mục tiếng Anh/tiếng Việt, xử lý ảnh lỗi, chặn `--dir` thoát khỏi dự án, bảo toàn `content_lock` và `kv_approval` khi chạy `eda refs save`, và tự động nối ghi chú tham chiếu vào bộ sinh prompt.

## [2.3.6] - 2026-12-05

### Tests
* **Bổ sung ca kiểm thử đảo vai VIP và voucher (`tests/test_pitch_and_manifest_regression.py`):** Thêm `test_stale_and_malformed_vdp_optional_assets_reversed_roles` kiểm tra chiều ngược lại (`badge_vip_9x13` có `kv-manifest.json` sai cấu trúc đi cùng `voucher_dl` thuộc KV cũ và sau đó có bản mới xếp sau tệp cũ) để giữ độ phủ đối xứng cho cả hai loại ảnh VDP.

## [2.3.5] - 2026-12-05

### Fixed
* **Đồng nhất quy tắc bỏ qua an toàn cho toàn bộ ảnh phụ trợ POSM & VDP trong `eda pitch` (`engine/mockup3d.py`, `engine/eda.py`):** Thẻ VIP (`vdp-badge_vip_9x13`) và voucher (`vdp-voucher_dl`) áp dụng cùng quy tắc với ảnh POSM phụ trợ (`backdrop`, `standee`, `invitation`, `hashtag`): chỉ nạp khi khớp `kv-manifest.json` và SHA-256 của KV đang duyệt; nếu còn ảnh thuộc KV cũ hoặc manifest sai cấu trúc, hệ thống bỏ qua không đưa vào deck thay vì dừng lệnh với mã `2`, đồng thời trả về trường `skipped_optional` và in rõ `[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV]` cho từng mục bị bỏ qua.

### Tests
* **Mở rộng bộ kiểm thử hồi quy (`tests/test_pitch_and_manifest_regression.py`):** Bổ sung ca kiểm tra thư mục VDP thẻ VIP thuộc KV cũ và voucher có `kv-manifest.json` sai cấu trúc khi ảnh sân khấu đã hợp lệ (đạt mã thoát `0`, không đưa ảnh lỗi vào POSM showcase, in đủ cảnh báo mục bị bỏ qua) và ca chọn đúng ảnh VDP hợp lệ khi tồn tại song song tệp cũ trong cùng thư mục.

## [2.3.4] - 2026-12-05

### Fixed
* **Giữ trực tiếp bytes ảnh sân khấu đã xác thực trong `eda pitch` (`engine/mockup3d.py`):** Khi kiểm tra từng thư mục ứng viên (`output/adapt`, `output/adapt-gala`, `output/adapt-master` hoặc biến thể chỉ định), `_probe_stage_dir` giữ nguyên cặp `(Path, bytes)` của `holding_slide_16x9` và `led_main_8x4` ngay lúc xác thực và dùng trực tiếp khi dựng phối cảnh 3D/deck mà không đọc lại tệp từ đĩa. Nếu người dùng chỉ xuất lại 1 trong 2 preset sân khấu sau khi duyệt KV mới, ảnh cũ còn sót lại của preset kia và các ấn phẩm phụ trợ không thuộc manifest mới bị bỏ qua an toàn thay vì làm lệnh dừng với mã `2`.
* **Kiểm tra cấu trúc JSON của `kv-manifest.json` trong bộ đọc chung (`engine/kv_engine.py`):** Trong `load_verified_intermediate_png` và `build_intermediate_manifest_dict`, xác thực kiểu dữ liệu của root object, `kv_fingerprint`, `files`, và từng giá trị mã băm (cùng bắt `UnicodeDecodeError` và `OSError`) để tệp manifest hợp lệ cú pháp JSON nhưng sai cấu trúc phát `PermissionError` sạch sẽ thay vì `AttributeError`/`TypeError`, giúp chế độ `auto` bỏ qua thư mục hỏng và thử thư mục biến thể kế tiếp.

### Tests
* **Bổ sung bộ kiểm thử hồi quy (`tests/test_pitch_and_manifest_regression.py`):** Phủ đầy đủ kịch bản xuất lại 1 trong 2 preset sân khấu sau khi duyệt KV mới (`auto` và `--kv-variant gala`), 4 dạng `kv-manifest.json` sai cấu trúc JSON, xác minh ảnh sân khấu chỉ được đọc xác thực đúng 1 lần (chống TOCTOU) và bảo vệ chống chèn tệp ảnh vào ô trống của snapshot.

## [2.3.3] - 2026-12-05

### Fixed
* **Từ chối snapshot có tệp ảnh cho ô để trống trong bản duyệt (`engine/kv_engine.py`):** Trong `load_verified_snapshot`, kiểm tra mọi ô ảnh thuộc phạm vi công thức fingerprint khớp (`v1`/`v230`/`v2`) và từ chối ngay (`PermissionError`) nếu `snapshot_files` gán tệp cho một ô đang để trống trong `identity` (chặn chèn `lockup_image` ở `v1` hay `slogan_lockup_image` ở `v2`), đồng thời bảo đảm mọi ô trống luôn nhận `None`.
* **Xác thực ảnh theo fingerprint trước khi chọn thư mục trong `eda pitch` chế độ `auto` (`engine/mockup3d.py`):** Duyệt và xác thực `kv_fingerprint` + SHA-256 trên toàn bộ các thư mục biến thể được phép (`output/adapt`, `output/adapt-gala`, `output/adapt-master`) trước khi kết luận; ảnh cũ thuộc KV khác ở `output/adapt` hoặc `output/adapt-gala` không còn chặn ảnh hợp lệ ở thư mục biến thể còn lại.

## [2.3.2] - 2026-12-05

### Fixed
* **Chỉ truyền sang Gate 2 đúng các trường và tài sản đã được công thức fingerprint xác thực (`engine/kv_engine.py`):** Khi kiểm tra snapshot `v1` (`v2.2.4`), hệ thống loại bỏ hoàn toàn các trường/ảnh Gala & Slogan không nằm trong phạm vi băm `v1` trước khi cấp cho Gate 2; khi kiểm tra snapshot `v2.3.0`, loại bỏ `gala_presets` không nằm trong phạm vi băm `v2.3.0`.
* **Tương thích đủ 3 công thức fingerprint của các bản đã phát hành (`engine/kv_engine.py`):** Hỗ trợ kiểm chứng theo đúng công thức `v1` (`v2.2.4`), `v230` (`v2.3.0`, không có `gala_presets`) và `v2` (`v2.3.1+`, có `gala_presets`) để nâng cấp từ `v2.2.4` hay `v2.3.0` không làm mất hiệu lực phê duyệt hợp lệ.
* **Hỗ trợ `--kv-variant` và báo thiếu đầu vào sân khấu trong `eda pitch` (`engine/mockup3d.py`, `engine/eda.py`):** Cho phép `eda pitch` đọc đúng thư mục `output/adapt-gala` / `output/adapt-master` theo `--kv-variant` (và tự phát hiện khi `auto` nếu `output/adapt` chưa có ảnh sân khấu), đồng thời báo lỗi rõ (`FileNotFoundError`) thay vì im lặng bỏ trống mockup sân khấu.
* **Gộp toàn bộ ảnh và `event.json` vào cùng giao dịch `publish_files_transactional` trong `kv set` (`engine/kv_engine.py`):** Nếu `event.json` bị khóa hoặc lỗi ghi, toàn bộ ảnh đã thay trong `assets/` được hoàn tác tự động về nguyên trạng cũ.

## [2.3.1] - 2026-12-05

### Fixed
* **Giới hạn `--kv-variant` theo đúng biến thể đã duyệt ở Gate 1 & tách thư mục đầu ra (`engine/kv_engine.py`, `engine/composer.py`, `engine/eda.py`):**
  * Bổ sung `allowed_kv_variants` / `enforce_kv_variant_allowed` và kiểm tra trực tiếp trong `composer.should_include_gala_lockup`: chặn (`ExitCode=2`) lệnh xuất `gala` khi bản duyệt là `master_only` (hoặc chưa cấu hình Gala) và chặn xuất `master` khi bản duyệt là `gala_only`.
  * Tách thư mục đầu ra khi ép biến thể (`output/adapt-master/`, `output/adapt-gala/`) để không ghi đè chéo đầu ra biến thể khác khi dùng cùng preset.
* **Tương thích ngược 100% với hồ sơ đã duyệt từ `v2.2.4` (`engine/kv_engine.py`):** Phân biệt phiên bản schema `gate1-snapshot-v1` (v2.2.4) và `gate1-snapshot-v2` (khi có cấu hình Slogan/Gala/preset mới), chỉ đưa các trường v2.3 vào payload băm khi đang dùng v2.3 để không làm mất hiệu lực các bản duyệt hợp lệ từ `v2.2.4`.
* **Khóa cứng `gala_presets` trong snapshot đã duyệt & dấu vân tay SHA-256 (`engine/kv_engine.py`):** Lưu danh sách `gala_presets` vào `identity` của snapshot và khôi phục từ snapshot trong `materialize_approved_event` để sửa `event.json` sau khi duyệt không thể đổi ấn phẩm Master sang Banner Gala.
* **Xác thực toàn bộ tùy chọn & tệp nguồn trước khi sao chép trong `kv set` (`engine/kv_engine.py`):** Kiểm tra hợp lệ `--mode` và sự tồn tại của mọi tệp ảnh trước khi sao chép vào `assets/` (và dùng `publish_files_transactional`), tránh ghi đè ảnh đang dùng khi lệnh báo lỗi.

## [2.3.0] - 2026-12-05

### Added
* **Hệ thống 2 Option Slogan + Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng & 2 Biến thể Key Visual tùy biến (`engine/kv_engine.py`, `engine/composer.py`, `engine/untra_deck.py`, `engine/eda.py`):**
  * **Biến thể 1 — Master Key Visual tổng thể:** Chỉ kết hợp **Key Visual + Cụm Slogan chương trình** (`slogan_lockup_image` hoặc chữ slogan cách điệu) dùng cho nhận diện tổng thể, Teambuilding, thư mời và ấn phẩm truyền thông chung.
  * **Biến thể 2 — Key Visual Banner Gala Dinner:** Kết hợp **Key Visual + Cụm Slogan chương trình + Cụm `"GALA DINNER"` cách điệu sang trọng, tươi sáng** (`gala_lockup_image` hoặc huy hiệu ánh vàng champagne tươi sáng `.kv-gala-emblem` / `.kv-gala-pill`) dùng cho Màn LED Sân khấu Gala, Backdrop Gala và Photobooth đêm tiệc.
  * Bổ sung 2 lệnh sinh prompt mới: `eda.cmd kv slogan-prompt <dir> --option 1|2 --slogan "..."` và `eda.cmd kv gala-prompt <dir> --text "GALA DINNER"`.
  * Bổ sung tùy biến linh hoạt khi nạp KV và xuất ấn phẩm: `--slogan-lockup`, `--gala-lockup`, `--gala-title`, `--mode master_only|both|gala_only` trên `eda kv set` và `--kv-variant auto|master|gala` trên `eda adapt`/`resize`.
  * Khóa toàn bộ tài sản và cấu hình mới (`slogan_lockup_image`, `gala_lockup_image`, `gala_title`, `kv_variant_mode`) vào snapshot cố định & dấu vân tay SHA-256 Gate 1/Gate 2 (truyền trực tiếp in-memory data URI, giữ nguyên 100% tính toàn vẹn `v2.2.4` và tương thích ngược 2/9 slide khi không bật chế độ Gala riêng).
* **Cập nhật tài liệu quy trình (`SKILL.md`, `references/prompt-architecture-and-canva.md`, `references/storytelling-proposal-playbook.md`, `references/event-schema.md`):** Chuẩn hóa Gate 0, Gate 0.1 và Gate 1 kèm bộ 2 Option Slogan & 2 Biến thể Master KV / Banner Gala Dinner.

## [2.2.4] - 2026-12-05

### Fixed
* **Công bố giao dịch có hoàn tác tự động cho `adapt`, `vdp` và `pitch` (`engine/kv_engine.py`, `engine/eda.py`, `engine/vdp.py`, `engine/mockup3d.py`):** Bổ sung `publish_files_transactional` sao lưu toàn bộ tệp đích trước khi ghi và hoàn tác ngược khi bất kỳ tệp nào bị khóa/lỗi giữa chừng (giữ nguyên bộ PNG và `kv-manifest.json` hợp lệ trước đó, bảo toàn bản sao lưu nếu hoàn tác gặp lỗi).
* **Kiểm tra toàn vẹn PDF Gate 1 ngay khi chạy `eda kv approve` (`engine/kv_engine.py`):** Đối chiếu SHA-256 và header `%PDF-` của tệp PDF trình duyệt gắn với mã duyệt bằng `verify_gate1_reusable_artifacts` trước khi ghi nhận phê duyệt; chặn (`ExitCode=2`) nếu PDF bị rỗng, thiếu hoặc hỏng sau khi xuất.

## [2.2.3] - 2026-12-05

### Fixed
* **Công bố nguyên tử PNG + `kv-manifest.json` từ vùng staging riêng và gộp các mục cùng mã KV (`engine/eda.py`, `engine/vdp.py`, `engine/mockup3d.py`, `engine/kv_engine.py`):**
  * `adapt`/`resize`, `vdp` và `pitch` render vào thư mục `.stage-*` riêng theo từng lượt chạy, tính SHA-256 trực tiếp từ bytes riêng rồi mới công bố PNG kèm `kv-manifest.json` dưới `project_lock` (chặn hoàn toàn nguy cơ lần chạy song song ghi đè ảnh B vào danh sách của mã duyệt A).
  * `write_intermediate_manifest(..., merge_same_kv=True)` giữ lại các ảnh trung gian vẫn còn hợp lệ thuộc cùng `kv_fingerprint` khi chạy `eda resize` riêng lẻ cho một khổ, tránh làm `eda pitch` từ chối ảnh sân khấu đã xuất trước đó.
* **Truyền trực tiếp bytes ảnh trung gian đã xác thực vào `pitch` và `untra-deck` (`engine/kv_engine.py`, `engine/mockup3d.py`, `engine/untra_deck.py`):** Bổ sung `load_verified_intermediate_png` trả về `(Path, bytes)`; `mockup3d` mở Pillow trực tiếp qua `io.BytesIO(raw_bytes)` và nhúng data URI từ bytes đã xác thực mà không đọc lại tệp từ đĩa.
* **Kiểm tra SHA-256 và header `%PDF-` trước khi tái sử dụng bản xuất Gate 1 (`engine/kv_engine.py`, `engine/untra_deck.py`):** Lưu `pdf_sha256` & `overview_sha256` vào `snapshot/manifest.json` và đối chiếu bằng `verify_gate1_reusable_artifacts` trước khi tái sử dụng; tự động dựng lại sạch qua staging và swap an toàn nếu PDF bị rỗng hoặc hỏng.

## [2.2.2] - 2026-12-05

### Fixed
* **Gắn ảnh trung gian (`adapt`, `vdp`, `pitch`) với mã duyệt KV & chặn tái sử dụng ảnh KV cũ (`engine/kv_engine.py`, `engine/eda.py`, `engine/vdp.py`, `engine/mockup3d.py`, `engine/untra_deck.py`):**
  * Bổ sung `write_intermediate_manifest` / `verify_intermediate_png` ghi `kv-manifest.json` (kèm `kv_fingerprint` và SHA-256 từng ảnh PNG) tại `output/adapt`, `output/vdp-*` và `output/pitch`.
  * `eda pitch` chỉ tái sử dụng ảnh trung gian có `kv_fingerprint` và SHA-256 khớp đúng bản đang duyệt; từ chối (`ExitCode=2`) nếu phát hiện ảnh trung gian thuộc lần duyệt KV khác. `eda untra-deck` cũng chỉ dùng fallback ảnh 3D `output/pitch` khi khớp mã duyệt.
* **Truyền trực tiếp data URI từ bytes đã xác thực SHA-256 vào trình dựng (`engine/kv_engine.py`, `engine/pipeline_bridge.py`):** `materialize_approved_event` nạp thẳng `data:<mime>;base64,...` từ bộ nhớ snapshot đã kiểm tra và `export_editable_pptx` dùng `io.BytesIO(bg_bytes)`, triệt tiêu hoàn toàn nguy cơ đọc lại tệp từ đĩa bị sửa sau bước xác thực.
* **Không ghi đè trực tiếp thư mục snapshot Gate 1 đã hợp lệ (`engine/untra_deck.py`):** Khi xuất lại cùng phiên bản và mã duyệt đã có snapshot + PDF nguyên vẹn, hệ thống tái sử dụng ngay mà không chạm đĩa; khi xuất mới luôn dựng qua thư mục `.gate1-staging-*` tạm rồi mới công bố nguyên tử, tránh làm hỏng bản đã duyệt nếu lỗi giữa chừng.
* **Xác thực đủ toàn bộ thành phần bắt buộc của CLI trước khi đồng bộ (`install-skill.ps1`):** Thêm `Assert-PayloadComplete` kiểm tra đủ `SKILL.md`, `requirements.txt`, `setup.ps1`, `bin/`, `engine/` (13 module), `references/` (3 tài liệu) và `templates/` trên cả repo nguồn, bản staging lẫn đích sau cập nhật.

## [2.2.1] - 2026-12-05

### Fixed
* **Đồng bộ nhận diện từ snapshot đã duyệt cho mọi lệnh xuất ấn phẩm (`engine/kv_engine.py`, `engine/eda.py`, `engine/reuse.py`, `engine/pipeline_bridge.py`, `engine/mockup3d.py`):** Bổ sung `materialize_approved_event` và áp dụng đồng bộ cho `adapt`/`resize`, `vdp`, `batch`, `video-pack`, `pptx` và `pitch`, bảo đảm mọi ấn phẩm cùng proposal luôn dùng đúng ảnh KV, logo và bảng màu của bản đã duyệt (không rò bản đang chỉnh B).
* **Dùng chung `project_lock` và ghi nguyên tử cho mọi lệnh cập nhật `event.json` (`engine/content_lock.py`, `engine/brand_kit.py`, `engine/pipeline_bridge.py`):** Chặn triệt để race condition khiến `lock set`, `brand apply` hoặc `brief-import` ghi đè làm khôi phục trạng thái phê duyệt vừa bị `kv reject` thu hồi.
* **Bảo toàn bản sao lưu khi khôi phục gặp lỗi (`engine/untra_deck.py`, `install-skill.ps1`):** Chỉ xóa bản sao lưu sau khi công bố thành công hoặc hoàn tác thành công 0 lỗi; nếu quá trình khôi phục bị lỗi thì giữ nguyên thư mục dự phòng để tránh mất bản tốt cuối cùng.
* **Ghi nhận mục cần hoàn tác trước khi bắt đầu sao chép (`install-skill.ps1`):** Ghi `TouchedItems` trước khi xóa/chép từng mục để dọn sạch cả các thư mục mới chép dở dang khi lỗi giữa chừng.
* **Đối chiếu dữ kiện sự kiện trước khi công bố Gate 2 (`engine/untra_deck.py`):** Bổ sung `_compute_rendered_content_digest` so sánh ngày, giờ, địa điểm, nhà tài trợ và thông số vận hành giữa thời điểm bắt đầu dựng với trạng thái hiện tại trước khi xuất từ staging; chặn công bố nếu giờ/dữ kiện sự kiện đã bị đổi và khóa lại trong lúc đang xuất.
* **Tách độc lập phiên bản hiển thị `--v N` với vòng duyệt mặc định (`engine/kv_engine.py`):** Khởi tạo `kv_approval.version = 1` độc lập với `--v N` để `eda gate1 --v 5` hoạt động chuẩn ngay trên dự án mới.

## [2.2.0] - 2026-12-05

### Added
* **Bản chụp Gate 1 cố định (Immutable Snapshot) & khóa dự án theo tiến trình (`engine/kv_engine.py`, `engine/untra_deck.py`, `engine/eda.py`):**
  * Mỗi lần xuất Gate 1 lưu vào thư mục riêng theo vòng và mã duyệt (`output/gate1-kv/v<N>-<fp12>/`), gồm PDF/PNG riêng và thư mục `snapshot/` chứa `manifest.json` cùng bản sao cố định các tệp ảnh đã dựng — xuất bản B trong cùng vòng v1 không bao giờ ghi đè tài liệu của bản A.
  * Lệnh `eda kv approve --fingerprint <mã-gate1>` xác thực toàn vẹn snapshot của đúng bản xuất khách đã xem và gắn phê duyệt cố định vào `approved_snapshot_dir`.
  * Bổ sung khóa tệp theo dự án (`project_lock`) và kiểm tra vòng duyệt `cycle_version` khi lưu bản xuất: nếu vòng duyệt đã bị từ chối trong lúc một lần xuất cũ đang chạy, lần xuất cũ không được đưa mã trở lại danh sách chờ duyệt (`stale_cycle = true`, `ExitCode=2`).
* **Gate 2 dựng trực tiếp từ snapshot đã duyệt & xác thực trước khi công bố (`engine/untra_deck.py`):**
  * `eda untra-deck` đọc toàn bộ nhận diện (ảnh KV, logo khách, logo mốc năm, màu theme, chữ Slide Concept/KV) trực tiếp từ snapshot đã xác thực SHA-256 thay vì đọc ảnh đang thay đổi trên đĩa, đồng thời cho phép cập nhật riêng thông số triển khai (`gala_layout`, phối cảnh).
  * Xuất deck vào thư mục staging tạm và xác thực lại phê duyệt dưới `project_lock` ngay trước khi thay thế thư mục đầu ra chính thức.
* **Đồng bộ skill an toàn giao dịch và bảo vệ qua liên kết Windows (`install-skill.ps1`):**
  * Dùng Win32 `GetFinalPathNameByHandleW` phân giải đường dẫn vật lý thật qua junction, symlink và ổ `subst`; chặn tuyệt đối nếu đích trỏ về/lồng với repo nguồn hoặc hai đích trỏ về cùng vị trí vật lý.
  * Triển khai đồng bộ 3 pha (Xác thực -> Staging cạnh đích -> Sao lưu & Hoàn tác tự động): với `-Target all`, nếu đích thứ hai lỗi sau khi đích thứ nhất đã cập nhật, đích thứ nhất được khôi phục nguyên trạng từ bản dự phòng và `.venv` ở cả hai đích vẫn giữ nguyên.

## [2.1.4] - 2026-12-05

### Fixed
* **Lưu hồ sơ Gate 1 riêng theo từng mã SHA-256 và bắt buộc truyền `--fingerprint` khi duyệt (`engine/kv_engine.py`, `engine/eda.py`, `SKILL.md`):**
  * Chuyển `gate1_exports` từ khóa theo `v<N>` sang khóa theo từng `fingerprint` duy nhất để bản xuất mới (B) không ghi đè hồ sơ bản đã gửi khách (A).
  * Bắt buộc truyền `--fingerprint <mã-gate1>` hợp lệ (tối thiểu 8 ký tự hex, không chấp nhận chuỗi rỗng/chỉ chứa khoảng trắng và phải xác định duy nhất 1 bản xuất đang hiệu lực) mới được duyệt; tự động xóa `gate1_exports` hiệu lực khi chạy `eda kv reject`.
* **Tính dấu vân tay Gate 1 từ chính dữ liệu ảnh nạp vào HTML/PDF (`engine/untra_deck.py`, `engine/kv_engine.py`):** Đọc raw bytes tài sản đúng 1 lần trước khi dựng HTML và truyền trực tiếp vào `compute_kv_fingerprint(..., asset_bytes_override=...)`, triệt tiêu hoàn toàn nguy cơ lệch mã duyệt nếu tệp ảnh bị thay đổi trên đĩa trong lúc Playwright đang xuất PDF.
* **Kiểm tra toàn bộ thư mục cha trước khi sao chép (`install-skill.ps1`):** Mở rộng `Validate-SyncTarget` duyệt ngược mọi thư mục cha (`.agents`, `.agents\skills`, `.codex\skills`...) và từ chối ngay trước khi sao chép bất kỳ đích nào nếu phát hiện tệp chắn đường, bảo đảm `-Target all` không cập nhật dở dang.

## [2.1.3] - 2026-12-05

### Fixed
* **Chặn duyệt nhầm bản KV khác với gói đã xuất ở Gate 1 (`engine/kv_engine.py`, `engine/untra_deck.py`, `engine/eda.py`):**
  * Lưu `last_gate1_fingerprint`, `last_gate1_version` và lịch sử `gate1_exports` ngay khi chạy `eda gate1`.
  * Lệnh `eda kv approve` bắt buộc đối chiếu dấu vân tay hiện tại với bản xuất Gate 1 gần nhất (hỗ trợ thêm tùy chọn `--fingerprint <prefix>`); từ chối (`ExitCode=2`) nếu chưa chạy `eda gate1` hoặc nếu ảnh/nội dung đã bị thay đổi sau thời điểm xuất trình duyệt.
* **Mở rộng dấu vân tay Gate 1 bao phủ 100% nội dung Slide 01 Concept & Slide 02 Key Visual (`engine/kv_engine.py`):** Đưa tệp `brand.logo` (đường dẫn + SHA-256), bảng màu theme (`primary`, `accent`, `bg`, `bg_alt`) và toàn bộ chữ hiển thị trên 2 slide (`brand.name`, `event.kicker`, `event.tagline`, `milestone_badge`, `milestone_sub`, tiêu đề & nội dung 2 cột Concept) vào `compute_kv_fingerprint`.
* **Xác thực toàn bộ đích trước khi sao chép với `-Target all` (`install-skill.ps1`):** Kiểm tra hợp lệ cả hai đích Codex và Antigravity trước khi ghi bất kỳ tệp nào để tránh trạng thái cập nhật nửa vời khi một đích bị lỗi.
* **Chống mở rộng wildcard `[...]` trên đường dẫn Windows (`install-skill.ps1`):** Dùng `-LiteralPath` và `[System.IO.Directory]::CreateDirectory()` xuyên suốt quá trình xác thực, sao chép và dọn `__pycache__`.

## [2.1.2] - 2026-12-05

### Fixed
* **Khóa chặt phê duyệt Gate 1 theo dấu vân tay SHA-256 của tài sản KV (`engine/kv_engine.py`, `engine/untra_deck.py`, `engine/eda.py`):**
  * Tự động hủy trạng thái duyệt (`approved = false`, xóa `approved_fingerprint`, tăng vòng `version` và ghi nhật ký `INVALIDATED`) ngay khi gọi `eda kv set` cập nhật bất kỳ ảnh KV, lockup, logo mốc năm, ảnh sảnh hoặc overlay nào.
  * Gắn `approved_fingerprint` (SHA-256 nội dung tệp + đường dẫn + overlay) vào `kv_approval` khi `eda kv approve` và đối chiếu trực tiếp trong `is_kv_approved(event, project_dir)` khi chạy `eda untra-deck`, chặn cả trường hợp ghi đè ảnh trực tiếp trên đĩa sau khi đã duyệt.
* **Bảo toàn môi trường `.venv` khi cập nhật skill (`install-skill.ps1`):** Chuyển `Copy-SkillPayload` sang cập nhật từng tệp/thư mục thuộc bộ skill thay vì xóa toàn bộ thư mục gốc, đồng thời chỉ dọn `__pycache__` trong payload để giữ nguyên `.venv` và dữ liệu cục bộ.
* **Xác thực đường dẫn workspace và báo lỗi chuẩn khi đồng bộ Antigravity (`install-skill.ps1`):** Bổ sung tham số `-WorkspacePath` cho phép chỉ định rõ workspace đích và trả lỗi (exit code khác `0`) thay vì chỉ cảnh báo khi không tìm thấy `.agents` hoặc đường dẫn workspace không hợp lệ.

## [2.1.1] - 2026-12-05

### Added
* **Hỗ trợ Dual-Runtime (Google Antigravity + OpenAI Codex) không xung đột:** Tách rõ hai nhánh thực thi tại Giai đoạn 0 (`/deep-research` 4 nhánh trên Antigravity vs công cụ tìm kiếm có sẵn trên Codex) và Giai đoạn 4B (`canva_canva` MCP chi tiết cho Antigravity vs Canva connector cho Codex), kèm nguyên tắc cấm xóa nhánh còn lại trong `SKILL.md` và `references/prompt-architecture-and-canva.md`.
* **Tái sử dụng trình duyệt & Python có sẵn trên Windows:** Bổ sung hàm `composer.launch_chromium()` hỗ trợ `EDA_CHROMIUM_CHANNEL` (`chrome` / `msedge`) trên 6 module render (`eda.py`, `mockup3d.py`, `pipeline_bridge.py`, `reuse.py`, `untra_deck.py`, `vdp.py`) và ưu tiên `EDA_VENV_PYTHON` trong `bin/eda.cmd`.
* **Đồng bộ chọn đích trong `install-skill.ps1`:** Thêm tham số `-Target antigravity | codex | all` (mặc định `all`) để chủ động đẩy bản cập nhật từ repo nguồn sang từng môi trường mà không ghi đè ngoài ý muốn.

### Fixed
* **Siết chặt khóa duyệt Gate 1 (`eda untra-deck`):** Gỡ cờ `--force` khỏi lệnh xuất 9 slide kỹ thuật và sửa kiểm tra trạng thái duyệt trong `engine/kv_engine.py` sang so sánh chặt `is True`, chặn tuyệt đối việc xuất deck khi KV chưa được duyệt hoặc bị từ chối.
* **Làm rõ đầu ra CLI:** Ghi chú chính xác `eda.cmd pptx` xuất 3 slide tóm tắt chỉnh sửa được (KV, Concept, Thông số), còn `eda.cmd untra-deck` xuất bộ kỹ thuật 9 slide định dạng PDF.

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
