"""eda — Event Design Agent CLI v2.0 (Untra Group Standard + Brand Kit + Content Lock + Reuse + Content/Video/Canva Bridge).

Commands:
  Brand Kit & Khóa nội dung:
    eda brand init <slug> --name "…" [--primary "#…"] [--accent "#…"] [--logo-sang x.png] [--logo-toi y.png]
    eda brand list | show <slug> | apply <slug> <project_dir> | colors <ảnh>
    eda lock set|check|reset <project_dir> [--note "…"]

  Bước 1 — Key Visual First (Bắt buộc duyệt trước Bước 2):
    eda init <project_dir> --name "Tên sự kiện" [--theme yep_gala_milestone|teambuilding_outdoor|corporate_tech|luxury_gala|…]
    eda brief-import <project_dir> --file brief.md|brief.json        Nối Agent Content (nhập Brief CT-/TASK- & tự khóa chữ)
    eda refs [init|save] <project_dir> [--category …] [--dir …]      Quét & lưu Visual DNA từ thư mục mẫu thiết kế tham khảo
    eda kv prompt|logo-prompt|slogan-prompt|gala-prompt <project_dir> [--style …]
    eda kv set <project_dir> [--bg <KV>] [--milestone-logo <logo_năm>] [--venue-photo <ảnh_sảnh_thật>] [--overlay "…"]
    eda gate1 <project_dir> [--v N]                                  Xuất Slide 01 Concept + Slide 02 Master KV trình duyệt
    eda kv approve|reject <project_dir> --note "…"

  Bước 2 — Áp KV sang Sân khấu 3D, POSM, In ấn CMYK & Tái sử dụng:
    eda untra-deck <project_dir>                                     Proposal 9 Slide chuẩn Untra Group
    eda adapt <project_dir> [--presets …] [--cmyk]                   Dàn khổ & xuất PDF Vector/CMYK chuẩn in
    eda resize <project_dir> --presets story_9x16,facebook_cover,…   Đổi khổ truyền thông nhanh (không kéo giãn)
    eda batch <project_dir> --preset <khổ> --data rows.csv|rows.json Nhân bản hàng loạt biến thể (Countdown/Ads/Vinh danh)
    eda template save|list|use …                                     Thư viện mẫu đã duyệt
    eda vdp <project_dir> --preset badge_vip_9x13|badge_btc_60x90|speaker_slide_16x9|lucky_draw_150x70 [--data …] [--from 1 --to 50] [--cmyk]

  Nối Agent Video, Canva/PPTX & Tiện ích:
    eda video-pack <project_dir> [--scenes scenes.csv] [--vertical]  Xuất PNG nền trong suốt theo Scene ID + hướng dẫn đặt
    eda pptx <project_dir>                                           Xuất PPTX 16:9 chữ sửa được cho Canva/PowerPoint
    eda pitch <project_dir> [--stage-bg …] [--lobby-bg …]            Phối cảnh 3D Homography & Pitch Deck 6 Slide
    eda inspect <ảnh…> | eda presets | eda doctor
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

import brand_kit
import composer
import content_lock
import kv_engine
import mockup3d
import pipeline_bridge
import prepress
import presets
import qa
import ref_inspector
import reuse
import untra_deck
import vdp

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def _opt(args: list[str], flag: str, default: str | None = None) -> str | None:
    if flag in args:
        idx = args.index(flag)
        if idx + 1 < len(args):
            return args[idx + 1]
    return default


def cmd_doctor() -> int:
    print("EVENT DESIGN AGENT v2.0 — KIỂM TRA MÔI TRƯỜNG:")
    for mod in ("playwright", "PIL", "numpy", "reportlab", "pypdf", "qrcode", "openpyxl", "pptx"):
        try:
            __import__(mod)
            print(f"  [OK] {mod}")
        except ImportError:
            print(f"  [MISSING] {mod}")
    gs = prepress.find_ghostscript()
    print(f"  [{'OK' if gs else 'OPTIONAL'}] Ghostscript (Vector CMYK): {gs or 'chưa cài — dùng sẵn CMYK + Vector Marks tích hợp'}")
    return 0


def cmd_init(args: list[str]) -> int:
    if not args:
        print("Dùng: eda init <thư mục dự án> --name \"Tên sự kiện\" [--theme corporate_tech]")
        return 1
    pdir = Path(args[0]).resolve()
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "assets").mkdir(exist_ok=True)
    (pdir / "data").mkdir(exist_ok=True)
    (pdir / "output").mkdir(exist_ok=True)
    ref_dir = ref_inspector.ensure_reference_folders(pdir)

    name = _opt(args, "--name", "VIETNAM INNOVATION SUMMIT 2026")
    theme = _opt(args, "--theme", "corporate_tech")

    event_cfg = {
        "schema_version": 1,
        "theme": theme,
        "event": {
            "short_code": "VIS-2026",
            "kicker": "HỘI NGHỊ THƯỢNG ĐỈNH THƯỜNG NIÊN",
            "name": name,
            "tagline": "Kiến tạo Chuẩn mực Mới cho Trải nghiệm Thương hiệu & Công nghệ",
            "date": "28.11.2026",
            "time": "08:00 – 17:30",
            "venue": "GEM Center, 08 Nguyễn Bỉnh Khiêm, Q.1, TP.HCM",
            "hashtag": "#InnovationSummit2026",
            "registration_url": "https://example.com/checkin/vis-2026",
            "cta_note": "Quét mã QR nhận vé & lịch trình sự kiện",
        },
        "brand": {
            "name": "APEX EVENTS GROUP",
            "logo": "",
            "colors": {},
            "fonts": {},
        },
        "master_kv": {
            "background_image": "",
            "lockup_image": "",
            "overlay": "rgba(6, 11, 25, 0.56)",
        },
        "sponsors": [
            {"tier": "KIM CƯƠNG", "items": ["VinaTech Corp", "Aurelia Bank"]},
            {"tier": "VÀNG", "items": ["CloudNine VN", "NovaMedia"]},
            {"tier": "ĐỒNG HÀNH", "items": ["EventPro", "LuxPrint"]},
        ],
        "deliverables": list(presets.DEFAULT_EVENT_PACK),
    }
    (pdir / "event.json").write_text(json.dumps(event_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    # Sample CSVs for instant VDP testing
    (pdir / "data" / "guests.csv").write_text(
        "name,title,company,role,qr_data\n"
        "Nguyễn Minh Khôi,Tổng Giám đốc,VinaTech Corp,VIP GUEST,VIS26-VIP-001\n"
        "Trần Thị Lan Anh,Giám đốc Marketing,Aurelia Bank,VIP GUEST,VIS26-VIP-002\n"
        "Lê Hoàng Bảo,Chuyên gia AI,CloudNine VN,SPEAKER,VIS26-SPK-003\n"
        "Phạm Quỳnh Chi,Biên tập viên,Tạp chí Kinh tế,PRESS,VIS26-PRS-004\n"
        "Đặng Quốc Huy,Trưởng Ban Tổ chức,Apex Events,ORGANIZER,VIS26-BTC-005\n",
        encoding="utf-8-sig",
    )
    (pdir / "data" / "speakers.csv").write_text(
        "name,title,company,topic,time,photo\n"
        "TS. Nguyễn Minh Khôi,Tổng Giám đốc,VinaTech Corp,Ứng dụng AI trong Vận hành Doanh nghiệp Quy mô lớn,09:00 – 09:45,\n"
        "Bà Trần Thị Lan Anh,Giám đốc Marketing,Aurelia Bank,Tái định vị Thương hiệu Tài chính trong Kỷ nguyên Số,10:00 – 10:45,\n"
        "Ông Lê Hoàng Bảo,Giám đốc Công nghệ,CloudNine VN,Tự động hóa Chuỗi Cung ứng Nội dung và Sự kiện Đa kênh,11:00 – 11:45,\n",
        encoding="utf-8-sig",
    )
    print(f"[OK] Đã khởi tạo dự án sự kiện tại: {pdir}")
    print(f"     Cấu hình nguồn duy nhất: {pdir / 'event.json'}")
    print(f"     Thư mục mẫu tham khảo:   {ref_dir} (kv, slogan-gala, stage, photobooth, welcome-gate, posm)")
    print(f"     Dữ liệu mẫu VDP: {pdir / 'data' / 'guests.csv'}, {pdir / 'data' / 'speakers.csv'}")
    return 0


def cmd_adapt(args: list[str]) -> int:
    if not args:
        print("Dùng: eda adapt <thư mục dự án> [--presets p1,p2,...] [--cmyk]")
        return 1
    pdir = Path(args[0]).resolve()
    cfg_path = pdir / "event.json"
    if not cfg_path.exists():
        print(f"[ERROR] Không thấy {cfg_path}")
        return 1
    event = json.loads(cfg_path.read_text(encoding="utf-8"))
    if "--force" not in args:
        try:
            content_lock.enforce_lock(event)
        except PermissionError as e:
            print(str(e))
            return 2
    try:
        event, approved_bundle = kv_engine.materialize_approved_event(pdir, event)
    except PermissionError as e:
        print(str(e))
        return 2
    raw_presets = _opt(args, "--presets")
    target_keys = [k.strip() for k in raw_presets.split(",") if k.strip()] if raw_presets else (event.get("deliverables") or presets.DEFAULT_EVENT_PACK)
    want_cmyk = "--cmyk" in args
    try:
        kv_variant = kv_engine.enforce_kv_variant_allowed(event, _opt(args, "--kv-variant", "auto") or "auto")
    except ValueError as e:
        print(f"[ERROR] {e}")
        return 1
    except PermissionError as e:
        print(str(e))
        return 2

    # Tách đường dẫn đầu ra theo biến thể khi ép --kv-variant master|gala để không ghi đè đầu ra biến thể khác
    out_folder_name = "adapt" if kv_variant == "auto" else f"adapt-{kv_variant}"
    out_root = pdir / "output" / out_folder_name
    png_dir = out_root / "png"
    pdf_dir = out_root / "print-pdf"
    html_dir = out_root / "html"
    for d in (png_dir, pdf_dir, html_dir):
        d.mkdir(parents=True, exist_ok=True)

    run_stage = out_root / f".stage-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    stage_png_dir = run_stage / "png"
    stage_pdf_dir = run_stage / "print-pdf"
    stage_html_dir = run_stage / "html"
    for d in (stage_png_dir, stage_pdf_dir, stage_html_dir):
        d.mkdir(parents=True, exist_ok=True)

    lock_hash = qa.content_lock_hash(event)
    ev_code = (event.get("event") or {}).get("short_code") or "EVENT"
    qa_results = []
    sheet_items: list[tuple[str, Path]] = []
    staged_png_moves: list[tuple[Path, Path, str]] = []
    staged_file_moves: list[tuple[Path, Path]] = []

    try:
        with sync_playwright() as pw:
            browser = composer.launch_chromium(pw)
            for key in target_keys:
                preset = presets.get_preset(key)
                w, h = preset["w"], preset["h"]
                page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if max(w, h) <= 1600 else 1)

                html_doc = composer.compose_item_html(event, key, preset, pdir, kv_variant=kv_variant)
                stage_html_file = stage_html_dir / f"{key}.html"
                stage_html_file.write_text(html_doc, encoding="utf-8")
                staged_file_moves.append((stage_html_file, html_dir / f"{key}.html"))

                page.goto(stage_html_file.as_uri())
                page.wait_for_load_state("networkidle")
                page.evaluate("document.fonts.ready")
                dom_rep = page.evaluate(qa.FIT_AND_CHECK_JS)

                png_name = f"{ev_code}-{key}.png"
                stage_png_path = stage_png_dir / png_name
                final_png_path = png_dir / png_name
                page.locator("#page").screenshot(path=str(stage_png_path))
                png_sha = hashlib.sha256(stage_png_path.read_bytes()).hexdigest()
                staged_png_moves.append((stage_png_path, final_png_path, png_sha))
                sheet_items.append((f"{key} ({preset['name'][:26]})", final_png_path))

                pdf_info = None
                if preset["is_print"] or key.endswith("slide_16x9"):
                    raw_pdf = stage_html_dir / f"{key}-raw.pdf"
                    page.pdf(
                        path=str(raw_pdf),
                        width=f"{w}px",
                        height=f"{h}px",
                        print_background=True,
                        margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                    )
                    stage_out_pdf = stage_pdf_dir / f"{ev_code}-{key}-prepress.pdf"
                    final_out_pdf = pdf_dir / f"{ev_code}-{key}-prepress.pdf"
                    pdf_info = prepress.add_prepress_marks(raw_pdf, stage_out_pdf, preset, f"{ev_code}-{key.upper()}")
                    staged_file_moves.append((stage_out_pdf, final_out_pdf))
                    if want_cmyk and preset["is_print"]:
                        stage_cmyk_pdf = stage_pdf_dir / f"{ev_code}-{key}-cmyk.pdf"
                        final_cmyk_pdf = pdf_dir / f"{ev_code}-{key}-cmyk.pdf"
                        pdf_info["cmyk"] = prepress.convert_pdf_to_cmyk(
                            stage_out_pdf,
                            stage_cmyk_pdf,
                            fallback_png=stage_png_path,
                            preset=preset,
                            job_slug=f"{ev_code}-{key.upper()}",
                        )
                        if stage_cmyk_pdf.is_file():
                            staged_file_moves.append((stage_cmyk_pdf, final_cmyk_pdf))

                res = qa.evaluate_dom_qa(key, preset, dom_rep)
                res["png"] = str(final_png_path)
                if pdf_info:
                    res["pdf"] = pdf_info
                qa_results.append(res)
                page.close()
            browser.close()

        # Công bố nguyên tử có hoàn tác toàn bộ PNG + PDF + kv-manifest.json + qa-report.json dưới project_lock
        published_hashes = {dst_p.name: sha_val for _, dst_p, sha_val in staged_png_moves}
        staged_sheet_items = [
            (f"{label}", src_p)
            for (label, _), (src_p, _, _) in zip(sheet_items, staged_png_moves)
        ]
        stage_sheet_path = qa.build_contact_sheet(staged_sheet_items, run_stage / "overview-contact-sheet.png")
        final_sheet_path = out_root / "overview-contact-sheet.png"

        with kv_engine.project_lock(pdir):
            live_event = json.loads(cfg_path.read_text(encoding="utf-8"))
            if "--force" not in args:
                content_lock.enforce_lock(live_event)
            live_bundle = kv_engine.load_verified_approved_snapshot(pdir, live_event)
            if live_bundle["fingerprint"] != approved_bundle["fingerprint"]:
                raise PermissionError(
                    "[GATE 2 CHẶN] Bản Key Visual được duyệt đã thay đổi trong lúc chạy `eda adapt`. "
                    "Hủy công bố đầu ra cũ; hãy chạy lại `eda adapt`."
                )

            manifest_dict = kv_engine.build_intermediate_manifest_dict(
                out_root,
                approved_bundle["fingerprint"],
                file_hashes=published_hashes,
                merge_same_kv=True,
                png_dir=png_dir,
            )
            stage_manifest = run_stage / "kv-manifest.json"
            kv_engine.atomic_write_json(stage_manifest, manifest_dict)

            summary = {
                "event": (event.get("event") or {}).get("name"),
                "kv_fingerprint": approved_bundle["fingerprint"],
                "kv_variant": kv_variant,
                "content_lock_hash": lock_hash,
                "total": len(qa_results),
                "errors": sum(len(r["errors"]) for r in qa_results),
                "warnings": sum(len(r["warnings"]) for r in qa_results),
                "contact_sheet": str(final_sheet_path) if stage_sheet_path else None,
                "items": qa_results,
            }
            stage_summary = run_stage / "qa-report.json"
            kv_engine.atomic_write_json(stage_summary, summary)

            all_moves: list[tuple[Path, Path]] = [(src_p, dst_p) for src_p, dst_p, _ in staged_png_moves]
            all_moves.extend((src_f, dst_f) for src_f, dst_f in staged_file_moves if src_f.is_file())
            if stage_sheet_path and Path(stage_sheet_path).is_file():
                all_moves.append((Path(stage_sheet_path), final_sheet_path))
            all_moves.append((stage_manifest, out_root / "kv-manifest.json"))
            all_moves.append((stage_summary, out_root / "qa-report.json"))

            kv_engine.publish_files_transactional(all_moves)
            sheet_path = final_sheet_path if stage_sheet_path else None
    except PermissionError as e:
        print(str(e))
        return 2
    finally:
        if run_stage.exists():
            shutil.rmtree(run_stage, ignore_errors=True)

    print(f"[OK] Đã adapt {len(qa_results)} hạng mục sự kiện (Lock Hash: {lock_hash})")
    print(f"     Bảng duyệt tổng quan: {sheet_path}")
    print(f"     Thư mục ảnh PNG:      {png_dir}")
    print(f"     Thư mục PDF in ấn:    {pdf_dir}")
    for r in qa_results:
        status = "PASS" if r["ok"] else "FAIL"
        print(f"  - [{status}] {r['preset']} ({len(r['errors'])} lỗi, {len(r['warnings'])} cảnh báo)")
        for e in r["errors"]:
            print(f"      ERROR: {e}")
        for wmsg in r["warnings"]:
            print(f"      WARN:  {wmsg}")
    return 0 if summary["errors"] == 0 else 1


def cmd_vdp(args: list[str]) -> int:
    if not args:
        print("Dùng: eda vdp <thư mục dự án> --preset badge_vip_9x13|speaker_slide_16x9|voucher_dl [--data file.csv] [--from 1 --to 20]")
        return 1
    pdir = Path(args[0]).resolve()
    event = json.loads((pdir / "event.json").read_text(encoding="utf-8"))
    if "--force" not in args:
        try:
            content_lock.enforce_lock(event)
        except PermissionError as e:
            print(str(e))
            return 2
    try:
        event, approved_bundle = kv_engine.materialize_approved_event(pdir, event)
    except PermissionError as e:
        print(str(e))
        return 2
    preset_key = _opt(args, "--preset", "badge_vip_9x13")
    data_arg = _opt(args, "--data")
    want_cmyk = "--cmyk" in args

    if data_arg:
        data_path = Path(data_arg)
        if not data_path.is_absolute():
            data_path = pdir / data_path
        rows = vdp.read_tabular_data(data_path)
    elif preset_key == "voucher_dl":
        start_n = int(_opt(args, "--from", "1"))
        end_n = int(_opt(args, "--to", "10"))
        rows = [{"serial": f"NO. {n:04d}"} for n in range(start_n, end_n + 1)]
    else:
        default_csv = pdir / "data" / ("speakers.csv" if preset_key == "speaker_slide_16x9" else "guests.csv")
        rows = vdp.read_tabular_data(default_csv)

    out_dir = pdir / "output" / f"vdp-{preset_key}"
    res = vdp.run_vdp_batch(
        event,
        pdir,
        preset_key,
        rows,
        out_dir,
        cmyk=want_cmyk,
        kv_fingerprint=approved_bundle["fingerprint"],
    )
    print(f"[OK] Đã xuất hàng loạt {res['count']} bản '{preset_key}':")
    print(f"     PDF gộp chuẩn in: {res['pdf']}")
    print(f"     Ảnh xem trước:    {res['contact_sheet']}")
    if res.get("cmyk") and not res["cmyk"].get("ok"):
        print(f"     [LƯU Ý CMYK] {res['cmyk'].get('message')}")
    return 0


def cmd_kv(args: list[str]) -> int:
    if len(args) < 2:
        print("Dùng: eda kv prompt|logo-prompt|slogan-prompt|gala-prompt|set|approve|reject <project_dir> [options]")
        return 1
    sub, pdir = args[0], Path(args[1]).resolve()
    rest = args[2:]
    if sub == "prompt":
        event = json.loads((pdir / "event.json").read_text(encoding="utf-8"))
        res = kv_engine.build_kv_prompt(event, style_override=_opt(rest, "--style"))
        print(f"[KV ART DIRECTION — {res['label']}]")
        print(f"Overlay gợi ý: {res['recommended_overlay']}\n")
        print(res["prompt"])
        return 0
    if sub == "logo-prompt":
        event = json.loads((pdir / "event.json").read_text(encoding="utf-8"))
        res = kv_engine.build_anniversary_logo_prompt(event)
        print(f"[ANNIVERSARY / MILESTONE LOGO 3D — {res['milestone']}]\n")
        print(res["prompt"])
        return 0
    if sub == "slogan-prompt":
        event = json.loads((pdir / "event.json").read_text(encoding="utf-8"))
        opt_lbl = f"Option {_opt(rest, '--option', '1')}"
        res = kv_engine.build_slogan_lockup_prompt(
            event,
            option_label=opt_lbl,
            slogan_override=_opt(rest, "--slogan"),
            style_override=_opt(rest, "--style"),
        )
        print(f"[SLOGAN LOCKUP 3D — {res['option']}: {res['slogan']}]\n")
        print(res["prompt"])
        return 0
    if sub == "gala-prompt":
        event = json.loads((pdir / "event.json").read_text(encoding="utf-8"))
        res = kv_engine.build_gala_lockup_prompt(
            event,
            gala_text=_opt(rest, "--text"),
            style_override=_opt(rest, "--style"),
        )
        print(f"[GALA DINNER LOCKUP 3D — {res['gala_text']}]\n")
        print(res["prompt"])
        return 0
    if sub == "set":
        try:
            kv = kv_engine.apply_kv_assets(
                pdir,
                bg_path=_opt(rest, "--bg"),
                lockup_path=_opt(rest, "--lockup"),
                slogan_lockup_path=_opt(rest, "--slogan-lockup"),
                gala_lockup_path=_opt(rest, "--gala-lockup"),
                gala_title=_opt(rest, "--gala-title"),
                kv_variant_mode=_opt(rest, "--mode"),
                milestone_logo_path=_opt(rest, "--milestone-logo"),
                venue_photo_path=_opt(rest, "--venue-photo"),
                overlay=_opt(rest, "--overlay"),
            )
        except (ValueError, FileNotFoundError) as e:
            print(f"[ERROR] {e}")
            return 1
        print(f"[OK] Đã cập nhật tài nguyên KV vào {pdir / 'event.json'}: {kv}")
        if kv.get("kv_approval_invalidated"):
            print("[GATE 1 RESET] Đã tự động hủy trạng thái duyệt KV cũ vì tài sản KV thay đổi. Chạy lại `eda gate1` và `eda kv approve --fingerprint <mã-gate1>` trước khi xuất deck.")
        return 0
    if sub in ("approve", "reject"):
        note = _opt(rest, "--note", "")
        expected_fp = _opt(rest, "--fingerprint")
        try:
            st = kv_engine.set_kv_decision(
                pdir,
                approved=(sub == "approve"),
                note=note,
                expected_fingerprint=expected_fp,
            )
        except PermissionError as e:
            print(str(e))
            return 2
        if sub == "approve":
            fp_short = (st.get("approved_fingerprint") or "")[:12]
            print(f"[GATE 1 APPROVED] Đã chốt duyệt Key Visual v{st['version']} (fp: {fp_short}) ({note}). Đã mở khóa Bước 2 (`eda untra-deck`, `eda adapt`).")
        else:
            print(f"[GATE 1 REJECTED] Chưa duyệt KV ({note}). Chuyển sang vòng thiết kế v{st['version']} — sửa Concept/KV và chạy lại `eda gate1`.")
        return 0
    print("Chỉ hỗ trợ: prompt, logo-prompt, set, approve, reject.")
    return 1


def cmd_gate1(args: list[str]) -> int:
    if not args:
        print("Dùng: eda gate1 <project_dir> [--v N]")
        return 1
    pdir = Path(args[0]).resolve()
    ver = int(_opt(args, "--v")) if _opt(args, "--v") else None
    res = untra_deck.build_untra_9slide_deck(pdir, gate1_only=True, version=ver)
    print(f"[GATE 1 — KEY VISUAL FIRST (v{res['version']})] Đã xuất gói trình duyệt Concept + Master KV:")
    print(f"     PDF trình duyệt Bước 1: {res['pdf']}")
    print(f"     Ảnh tổng quan 2 Slide:  {res['overview']}")
    print(f"     Slide PNG:              {res['slides_dir']}")
    fp_short = (res.get("kv_fingerprint") or "")[:12]
    if res.get("stale_cycle"):
        print(f"[GATE 1 STALE] Vòng duyệt v{res.get('cycle_version')} đã đóng trong lúc đang xuất. Mã {fp_short} KHÔNG được đưa vào danh sách chờ duyệt.")
        return 2
    if fp_short:
        print(f"     Dấu vân tay Gate 1:     {fp_short}")
        print(f"     -> DỪNG CHỜ DUYỆT. Nếu duyệt đúng bản này: `eda kv approve <dir> --fingerprint {fp_short} --note \"...\"` | Nếu chưa duyệt: `eda kv reject <dir> --note \"...\"`")
    else:
        print("     -> DỪNG CHỜ DUYỆT. Nếu duyệt: `eda kv approve <dir> --fingerprint <mã-gate1> --note \"...\"` | Nếu chưa duyệt: `eda kv reject <dir> --note \"...\"`")
    return 0


def cmd_pitch(args: list[str]) -> int:
    if not args:
        print("Dùng: eda pitch <project_dir> [--stage-bg <ảnh_sân_khấu>] [--lobby-bg <ảnh_sảnh>] [--kv-variant auto|master|gala]")
        return 1
    pdir = Path(args[0]).resolve()
    stage_arg = _opt(args, "--stage-bg")
    lobby_arg = _opt(args, "--lobby-bg")
    kv_variant = (_opt(args, "--kv-variant", "auto") or "auto").strip().lower()
    stage_bg = Path(stage_arg).resolve() if stage_arg else None
    lobby_bg = Path(lobby_arg).resolve() if lobby_arg else None
    try:
        res = mockup3d.generate_pitch_package(
            pdir,
            stage_bg_path=stage_bg,
            lobby_bg_path=lobby_bg,
            kv_variant=kv_variant,
        )
    except (ValueError, FileNotFoundError) as e:
        print(f"[ERROR] {e}")
        return 1
    except PermissionError as e:
        print(str(e))
        return 2
    print("[OK] Đã xuất bộ Pitching Proposal 3D:")
    if res["stage_3d"]:
        print(f"     Phối cảnh Sân khấu LED 3D: {res['stage_3d']}")
    if res["lobby_3d"]:
        print(f"     Phối cảnh Sảnh Check-in:   {res['lobby_3d']}")
    print(f"     Bảng trưng bày POSM/VIP:   {res['posm_showcase']}")
    print(f"     Pitching Deck 16:9 (PDF):  {res['pitch_deck_pdf']}")
    for sk in res.get("skipped_optional") or []:
        print(f"     [BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] {sk['item']}: {sk['reason']}")
    return 0


def cmd_untra_deck(args: list[str]) -> int:
    if not args:
        print("Dùng: eda untra-deck <project_dir>")
        return 1
    pdir = Path(args[0]).resolve()
    try:
        res = untra_deck.build_untra_9slide_deck(pdir, gate1_only=False)
    except PermissionError as e:
        print(str(e))
        return 2
    print("[OK] Đã xuất bộ Pitching Proposal 9 Slide chuẩn Untra Group (Bước 2):")
    print(f"     Pitching Deck 9 Slide (PDF): {res['pdf']}")
    print(f"     Bảng tổng quan 9 Slide:      {res['overview']}")
    print(f"     Ảnh từng Slide PNG:          {res['slides_dir']}")
    return 0


def cmd_brand(args: list[str]) -> int:
    if not args:
        print("Dùng: eda brand init|list|show|apply|colors ...")
        return 1
    sub, rest = args[0], args[1:]
    if sub == "list":
        brands = brand_kit.list_brands()
        if not brands:
            print("Chưa có Brand Kit nào. Tạo mới: `eda brand init <slug> --name \"...\"`")
            return 0
        for b in brands:
            c = b.get("colors") or {}
            print(f"  - {b['slug']:20s} {b['name']:28s} primary={c.get('primary')} accent={c.get('accent')}")
        return 0
    if sub == "init" and rest:
        bdir = brand_kit.init_brand(
            slug=rest[0],
            name=_opt(rest, "--name", rest[0].upper()),
            primary=_opt(rest, "--primary", "#169B38"),
            accent=_opt(rest, "--accent", "#F5D042"),
            bg=_opt(rest, "--bg", "#062214"),
            bg_alt=_opt(rest, "--bg-alt", "#0A3A22"),
            heading_font=_opt(rest, "--font-heading", "Montserrat"),
            body_font=_opt(rest, "--font-body", "Be Vietnam Pro"),
            logo_light=_opt(rest, "--logo-sang"),
            logo_dark=_opt(rest, "--logo-toi"),
        )
        print(f"[OK] Đã tạo Brand Kit tại: {bdir}")
        return 0
    if sub == "show" and rest:
        b, bdir = brand_kit.load_brand(rest[0])
        print(json.dumps(b, ensure_ascii=False, indent=2))
        return 0
    if sub == "apply" and len(rest) >= 2:
        res = brand_kit.apply_brand_to_project(rest[0], Path(rest[1]).resolve())
        print(f"[OK] Đã nạp Brand Kit '{rest[0]}' ({res['name']}) vào {rest[1]}")
        return 0
    if sub == "colors" and rest:
        cols = brand_kit.extract_colors(Path(rest[0]).expanduser().resolve())
        print("[OK] 5 mã màu chủ đạo trích xuất từ ảnh:", ", ".join(cols))
        return 0
    print("Cú pháp `eda brand` chưa đúng.")
    return 1


def cmd_lock(args: list[str]) -> int:
    if len(args) < 2:
        print("Dùng: eda lock set|check|reset <project_dir> [--note \"...\"]")
        return 1
    sub, pdir = args[0], Path(args[1]).resolve()
    rest = args[2:]
    if sub in ("set", "reset"):
        lk = content_lock.lock_project(pdir, note=_opt(rest, "--note", "Chốt khóa nội dung"))
        print(f"[CONTENT LOCKED] Đã khóa 6 trường nội dung cốt lõi ({lk['note']}).")
        return 0
    if sub == "check":
        event = json.loads((pdir / "event.json").read_text(encoding="utf-8"))
        ok, diffs = content_lock.check_lock(event)
        if ok:
            print("[OK] Nội dung khớp 100% với bản đã khóa.")
            return 0
        print("[CONTENT DRIFT] Phát hiện thay đổi trái phép tại:", ", ".join(diffs))
        return 2
    print("Chỉ hỗ trợ: set, check, reset.")
    return 1


def cmd_template(args: list[str]) -> int:
    if not args:
        print("Dùng: eda template save <project_dir> --name <tên> | list | use <tên> <target_dir> [--event-name \"...\"]")
        return 1
    sub, rest = args[0], args[1:]
    if sub == "list":
        tpls = reuse.list_templates()
        if not tpls:
            print("Chưa có mẫu đã duyệt nào.")
            return 0
        for t in tpls:
            print(f"  - {t['name']:24s} [{t['theme']}] {t['description']} ({t['saved_at']})")
        return 0
    if sub == "save" and rest:
        tdir = reuse.save_template(Path(rest[0]).resolve(), _opt(rest, "--name", Path(rest[0]).name), _opt(rest, "--desc", ""))
        print(f"[OK] Đã lưu mẫu vào thư viện: {tdir}")
        return 0
    if sub == "use" and len(rest) >= 2:
        out = reuse.use_template(rest[0], Path(rest[1]).resolve(), _opt(rest, "--event-name"))
        print(f"[OK] Đã tạo dự án mới từ mẫu '{rest[0]}' tại: {out}")
        return 0
    print("Cú pháp `eda template` chưa đúng.")
    return 1


def cmd_batch(args: list[str]) -> int:
    if not args:
        print("Dùng: eda batch <project_dir> --preset <khổ> --data <file.csv|file.json>")
        return 1
    pdir = Path(args[0]).resolve()
    preset_key = _opt(args, "--preset", "social_square_1x1")
    data_arg = _opt(args, "--data")
    if not data_arg:
        print("Thiếu --data <file.csv|file.json>")
        return 1
    dpath = Path(data_arg)
    if not dpath.is_absolute():
        dpath = pdir / dpath
    try:
        res = reuse.run_batch_variants(pdir, preset_key, dpath)
    except PermissionError as e:
        print(str(e))
        return 2
    print(f"[OK] Đã nhân bản {res['count']} biến thể '{res['preset']}':")
    print(f"     Ảnh PNG:        {res['png_dir']}")
    print(f"     Bảng xem trước: {res['contact_sheet']}")
    return 0


def cmd_brief_import(args: list[str]) -> int:
    if not args or "--file" not in args:
        print("Dùng: eda brief-import <project_dir> --file <brief.md|brief.json> [--no-lock]")
        return 1
    pdir = Path(args[0]).resolve()
    bpath = Path(_opt(args, "--file")).expanduser().resolve()
    res = pipeline_bridge.import_content_brief(pdir, bpath, auto_lock=("--no-lock" not in args))
    print(f"[OK] Đã nhập Brief từ Agent Content ({res['content_source'].get('content_id') or bpath.name}) vào {pdir / 'event.json'}")
    if res["locked"]:
        print("     Đã tự động KHÓA nội dung đã duyệt (content_lock).")
    return 0


def cmd_video_pack(args: list[str]) -> int:
    if not args:
        print("Dùng: eda video-pack <project_dir> [--scenes scenes.csv] [--vertical]")
        return 1
    pdir = Path(args[0]).resolve()
    sc_arg = _opt(args, "--scenes")
    sc_path = Path(sc_arg).resolve() if sc_arg else None
    try:
        res = pipeline_bridge.export_video_pack(pdir, scenes_path=sc_path, vertical=("--vertical" in args))
    except PermissionError as e:
        print(str(e))
        return 2
    print(f"[OK] Đã xuất gói đồ họa Video nền trong suốt ({res['count']} Scene PNG RGBA):")
    print(f"     Thư mục PNG Alpha: {res['dir']}")
    print(f"     Hướng dẫn đặt:     {res['guide']}")
    return 0


def cmd_pptx(args: list[str]) -> int:
    if not args:
        print("Dùng: eda pptx <project_dir>")
        return 1
    pdir = Path(args[0]).resolve()
    try:
        out = pipeline_bridge.export_editable_pptx(pdir)
    except PermissionError as e:
        print(str(e))
        return 2
    print(f"[OK] Đã xuất PPTX chữ sửa được (nhập trực tiếp Canva / PowerPoint): {out}")
    return 0


def cmd_refs(args: list[str]) -> int:
    if not args:
        print(
            "Dùng:\n"
            "  eda refs <project_dir> [--category kv|slogan-gala|stage|photobooth|welcome-gate|posm|general] [--dir <thư_mục_con>] [--json]\n"
            "  eda refs init <project_dir>\n"
            "  eda refs save <project_dir> --notes \"<tóm tắt Visual DNA>\" [--category kv|...] [--files \"rel1,rel2\"]"
        )
        return 1

    sub = args[0]
    if sub == "init":
        if len(args) < 2:
            print("Dùng: eda refs init <project_dir>")
            return 1
        pdir = Path(args[1]).resolve()
        pdir.mkdir(parents=True, exist_ok=True)
        ref_dir = ref_inspector.ensure_reference_folders(pdir)
        print(f"[OK] Đã tạo bộ thư mục mẫu tham khảo tại: {ref_dir}")
        print(f"     Các thư mục con: {', '.join(ref_inspector.DEFAULT_REF_SUBDIRS)}")
        return 0

    if sub == "save":
        if len(args) < 2:
            print("Dùng: eda refs save <project_dir> --notes \"<tóm tắt Visual DNA>\" [--category kv] [--files \"rel1,rel2\"]")
            return 1
        pdir = Path(args[1]).resolve()
        rest = args[2:]
        cat = _opt(rest, "--category", "kv") or "kv"
        notes = _opt(rest, "--notes", "") or ""
        files_raw = _opt(rest, "--files", "") or ""
        files_list = [f.strip() for f in files_raw.split(",") if f.strip()] if files_raw else []
        try:
            entry = ref_inspector.save_reference_notes(pdir, cat, notes, files=files_list)
        except (ValueError, FileNotFoundError) as exc:
            print(f"[ERROR] {exc}")
            return 1
        print(f"[OK] Đã lưu Reference Visual DNA cho nhóm `{cat}` vào {pdir / 'event.json'}:")
        print(f"     Ghi chú: {entry['notes']}")
        if entry["files"]:
            print(f"     Mẫu tham chiếu: {', '.join(entry['files'])}")
        return 0

    pdir = Path(args[0]).resolve()
    rest = args[1:]
    cat = _opt(rest, "--category")
    custom_dir = _opt(rest, "--dir")
    as_json = "--json" in rest
    try:
        report = ref_inspector.scan_project_references(pdir, category=cat, custom_dir=custom_dir)
    except (ValueError, FileNotFoundError) as exc:
        print(f"[ERROR] {exc}")
        return 1

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    roots_txt = ", ".join(report["scanned_roots"]) if report["scanned_roots"] else "(chưa có thư mục tham khảo)"
    print(f"[MẪU THIẾT KẾ THAM KHẢO] Dự án: {report['project_dir']}")
    print(f"  Thư mục đã quét: {roots_txt} | Lọc danh mục: {report['category_filter']} | Tổng ảnh hợp lệ: {report['total']}")
    if not report["items"]:
        print("  -> Chưa có ảnh mẫu nào. Bỏ ảnh mẫu khách mong muốn vào `references/kv/`, `references/stage/`, `references/photobooth/`... (hoặc chạy `eda refs init <project_dir>`).")
    else:
        for group_cat, entries in report["by_category"].items():
            print(f"\n  [{group_cat.upper()}] ({len(entries)} mẫu):")
            for it in entries:
                cols = ", ".join(it["dominant_colors"])
                print(
                    f"    - {it['rel_path']} | {it['width']}x{it['height']} ({it['aspect']}, {it['orientation']}) "
                    f"| sáng={it['brightness']} ({it['tone']}) | màu={cols}"
                )
    if report["errors"]:
        print("\n  [CẢNH BÁO ẢNH KHÔNG ĐỌC ĐƯỢC]:")
        for er in report["errors"]:
            print(f"    - {er['rel_path']}: {er['error']}")
    return 0


def cmd_inspect(args: list[str]) -> int:
    if not args:
        print("Dùng: eda inspect <ảnh1> [ảnh2 ...]")
        return 1
    for r in pipeline_bridge.inspect_images(args):
        if "error" in r:
            print(f"  [ERROR] {r['file']}: {r['error']}")
        else:
            wtxt = (" | CẢNH BÁO: " + ", ".join(r["warnings"])) if r["warnings"] else " | Ổn"
            print(f"  - {r['file']}: {r['size']} | nét={r['sharpness']} | sáng={r['brightness']} | Đủ chuẩn: {', '.join(r['suitable_for'])}{wtxt}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = args[0], args[1:]
    if cmd == "presets":
        print(presets.format_table())
        return 0
    if cmd == "doctor":
        return cmd_doctor()
    if cmd == "init":
        return cmd_init(rest)
    if cmd == "brand":
        return cmd_brand(rest)
    if cmd == "lock":
        return cmd_lock(rest)
    if cmd == "kv":
        return cmd_kv(rest)
    if cmd == "gate1":
        return cmd_gate1(rest)
    if cmd in ("adapt", "resize"):
        return cmd_adapt(rest)
    if cmd == "batch":
        return cmd_batch(rest)
    if cmd == "template":
        return cmd_template(rest)
    if cmd == "vdp":
        return cmd_vdp(rest)
    if cmd == "pitch":
        return cmd_pitch(rest)
    if cmd == "untra-deck":
        return cmd_untra_deck(rest)
    if cmd == "brief-import":
        return cmd_brief_import(rest)
    if cmd == "video-pack":
        return cmd_video_pack(rest)
    if cmd == "pptx":
        return cmd_pptx(rest)
    if cmd == "refs":
        return cmd_refs(rest)
    if cmd == "inspect":
        return cmd_inspect(rest)
    print(f"Không có lệnh '{cmd}'.\n{__doc__}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
