"""eda — Event Design Agent CLI (Phase 1: Adapt Master KV + POSM + Pre-press PDF + VDP).

Commands:
  eda presets
  eda init <project_dir> --name "Tên sự kiện" [--theme luxury_gala|corporate_tech|real_estate_grand|fmcg_festival|medical_summit|yep_gala_milestone|teambuilding_outdoor]
  eda kv prompt|logo-prompt <project_dir> [--style ...]
  eda kv set <project_dir> [--bg <ảnh_KV>] [--milestone-logo <logo_năm>] [--venue-photo <ảnh_sảnh_thật>] [--overlay "rgba(...)"]
  eda gate1 <project_dir> [--v N]    BƯỚC 1 (Bắt buộc): Xuất Slide 01 Concept (+Logo năm vinh danh) & Slide 02 Master KV để duyệt
  eda kv approve|reject <project_dir> --note "<lời duyệt / góp ý đổi concept>"
  eda untra-deck <project_dir>       BƯỚC 2 (Sau khi duyệt KV): Xuất trọn bộ 9 Slide (Sân khấu 3D, Layout, Phối cảnh, Photobooth, Standee, POSM)
  eda adapt <project_dir> [--presets led_main_8x4,backdrop_4x2_5,...] [--cmyk]
  eda vdp <project_dir> --preset badge_vip_9x13|badge_btc_60x90|speaker_slide_16x9|lucky_draw_150x70 [--data file.csv] [--from 1 --to 20] [--cmyk]
  eda pitch <project_dir> [--stage-bg <ảnh_sân_khấu>] [--lobby-bg <ảnh_sảnh>]
  eda doctor
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

import composer
import kv_engine
import mockup3d
import prepress
import presets
import qa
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
    print("EVENT DESIGN AGENT — KIỂM TRA MÔI TRƯỜNG:")
    for mod in ("playwright", "PIL", "reportlab", "pypdf", "qrcode", "openpyxl"):
        try:
            __import__(mod)
            print(f"  [OK] {mod}")
        except ImportError:
            print(f"  [MISSING] {mod}")
    gs = prepress.find_ghostscript()
    print(f"  [{'OK' if gs else 'OPTIONAL'}] Ghostscript (Vector CMYK): {gs or 'chưa cài — chạy `winget install ArtifexSoftware.Ghostscript`'}")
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
    raw_presets = _opt(args, "--presets")
    target_keys = [k.strip() for k in raw_presets.split(",") if k.strip()] if raw_presets else (event.get("deliverables") or presets.DEFAULT_EVENT_PACK)
    want_cmyk = "--cmyk" in args

    out_root = pdir / "output" / "adapt"
    png_dir = out_root / "png"
    pdf_dir = out_root / "print-pdf"
    html_dir = out_root / "html"
    for d in (png_dir, pdf_dir, html_dir):
        d.mkdir(parents=True, exist_ok=True)

    lock_hash = qa.content_lock_hash(event)
    ev_code = (event.get("event") or {}).get("short_code") or "EVENT"
    qa_results = []
    sheet_items: list[tuple[str, Path]] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for key in target_keys:
            preset = presets.get_preset(key)
            w, h = preset["w"], preset["h"]
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if max(w, h) <= 1600 else 1)

            html_doc = composer.compose_item_html(event, key, preset, pdir)
            html_file = html_dir / f"{key}.html"
            html_file.write_text(html_doc, encoding="utf-8")

            page.goto(html_file.as_uri())
            page.wait_for_load_state("networkidle")
            page.evaluate("document.fonts.ready")
            dom_rep = page.evaluate(qa.FIT_AND_CHECK_JS)

            png_path = png_dir / f"{ev_code}-{key}.png"
            page.locator("#page").screenshot(path=str(png_path))
            sheet_items.append((f"{key} ({preset['name'][:26]})", png_path))

            pdf_info = None
            if preset["is_print"] or key.endswith("slide_16x9"):
                raw_pdf = html_dir / f"{key}-raw.pdf"
                page.pdf(
                    path=str(raw_pdf),
                    width=f"{w}px",
                    height=f"{h}px",
                    print_background=True,
                    margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                )
                out_pdf = pdf_dir / f"{ev_code}-{key}-prepress.pdf"
                pdf_info = prepress.add_prepress_marks(raw_pdf, out_pdf, preset, f"{ev_code}-{key.upper()}")
                if want_cmyk and preset["is_print"]:
                    pdf_info["cmyk"] = prepress.convert_pdf_to_cmyk(
                        out_pdf,
                        pdf_dir / f"{ev_code}-{key}-cmyk.pdf",
                        fallback_png=png_path,
                        preset=preset,
                        job_slug=f"{ev_code}-{key.upper()}",
                    )

            res = qa.evaluate_dom_qa(key, preset, dom_rep)
            res["png"] = str(png_path)
            if pdf_info:
                res["pdf"] = pdf_info
            qa_results.append(res)
            page.close()
        browser.close()

    sheet_path = qa.build_contact_sheet(sheet_items, out_root / "overview-contact-sheet.png")
    summary = {
        "event": (event.get("event") or {}).get("name"),
        "content_lock_hash": lock_hash,
        "total": len(qa_results),
        "errors": sum(len(r["errors"]) for r in qa_results),
        "warnings": sum(len(r["warnings"]) for r in qa_results),
        "contact_sheet": str(sheet_path) if sheet_path else None,
        "items": qa_results,
    }
    (out_root / "qa-report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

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
    res = vdp.run_vdp_batch(event, pdir, preset_key, rows, out_dir, cmyk=want_cmyk)
    print(f"[OK] Đã xuất hàng loạt {res['count']} bản '{preset_key}':")
    print(f"     PDF gộp chuẩn in: {res['pdf']}")
    print(f"     Ảnh xem trước:    {res['contact_sheet']}")
    if res.get("cmyk") and not res["cmyk"].get("ok"):
        print(f"     [LƯU Ý CMYK] {res['cmyk'].get('message')}")
    return 0


def cmd_kv(args: list[str]) -> int:
    if len(args) < 2:
        print("Dùng: eda kv prompt|logo-prompt|set|approve|reject <project_dir> [options]")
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
    if sub == "set":
        kv = kv_engine.apply_kv_assets(
            pdir,
            bg_path=_opt(rest, "--bg"),
            lockup_path=_opt(rest, "--lockup"),
            milestone_logo_path=_opt(rest, "--milestone-logo"),
            venue_photo_path=_opt(rest, "--venue-photo"),
            overlay=_opt(rest, "--overlay"),
        )
        print(f"[OK] Đã cập nhật tài nguyên KV vào {pdir / 'event.json'}: {kv}")
        return 0
    if sub in ("approve", "reject"):
        note = _opt(rest, "--note", "")
        st = kv_engine.set_kv_decision(pdir, approved=(sub == "approve"), note=note)
        if sub == "approve":
            print(f"[GATE 1 APPROVED] Đã chốt duyệt Key Visual v{st['version']} ({note}). Đã mở khóa Bước 2 (`eda untra-deck`, `eda adapt`).")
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
    print("     -> DỪNG CHỜ DUYỆT. Nếu duyệt: `eda kv approve <dir> --note \"...\"` | Nếu chưa duyệt: `eda kv reject <dir> --note \"...\"`")
    return 0


def cmd_pitch(args: list[str]) -> int:
    if not args:
        print("Dùng: eda pitch <project_dir> [--stage-bg <ảnh_sân_khấu>] [--lobby-bg <ảnh_sảnh>]")
        return 1
    pdir = Path(args[0]).resolve()
    stage_arg = _opt(args, "--stage-bg")
    lobby_arg = _opt(args, "--lobby-bg")
    stage_bg = Path(stage_arg).resolve() if stage_arg else None
    lobby_bg = Path(lobby_arg).resolve() if lobby_arg else None
    res = mockup3d.generate_pitch_package(pdir, stage_bg_path=stage_bg, lobby_bg_path=lobby_bg)
    print("[OK] Đã xuất bộ Pitching Proposal 3D:")
    if res["stage_3d"]:
        print(f"     Phối cảnh Sân khấu LED 3D: {res['stage_3d']}")
    if res["lobby_3d"]:
        print(f"     Phối cảnh Sảnh Check-in:   {res['lobby_3d']}")
    print(f"     Bảng trưng bày POSM/VIP:   {res['posm_showcase']}")
    print(f"     Pitching Deck 16:9 (PDF):  {res['pitch_deck_pdf']}")
    return 0


def cmd_untra_deck(args: list[str]) -> int:
    if not args:
        print("Dùng: eda untra-deck <project_dir> [--force]")
        return 1
    pdir = Path(args[0]).resolve()
    try:
        res = untra_deck.build_untra_9slide_deck(pdir, gate1_only=False, force=("--force" in args))
    except PermissionError as e:
        print(str(e))
        return 2
    print("[OK] Đã xuất bộ Pitching Proposal 9 Slide chuẩn Untra Group (Bước 2):")
    print(f"     Pitching Deck 9 Slide (PDF): {res['pdf']}")
    print(f"     Bảng tổng quan 9 Slide:      {res['overview']}")
    print(f"     Ảnh từng Slide PNG:          {res['slides_dir']}")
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
    if cmd == "kv":
        return cmd_kv(rest)
    if cmd == "gate1":
        return cmd_gate1(rest)
    if cmd == "adapt":
        return cmd_adapt(rest)
    if cmd == "vdp":
        return cmd_vdp(rest)
    if cmd == "pitch":
        return cmd_pitch(rest)
    if cmd == "untra-deck":
        return cmd_untra_deck(rest)
    print(f"Không có lệnh '{cmd}'.\n{__doc__}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
