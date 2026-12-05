"""Production Pipeline Bridge: Agent Content, Agent Video, Canva/PPTX & Image Inspector.

1. `import_content_brief`: Imports Markdown/JSON Brief from Agent Content (CT-/TASK-) into event.json & locks content.
2. `export_video_pack`: Generates transparent RGBA PNG graphic overlays named by Scene ID (SC-01..SC-NN)
   plus `huong-dan-dat.md` for Agent Video / CapCut / Premiere.
3. `export_editable_pptx`: Exports an editable 16:9 PowerPoint/Canva PPTX (KV background + native editable text boxes).
4. `inspect_images`: Audits raw client photos for sharpness, brightness, and print DPI readiness.
"""

from __future__ import annotations

import html
import json
import re
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat
from playwright.sync_api import sync_playwright

import composer
import content_lock
import kv_engine
import vdp


def import_content_brief(project_dir: Path, brief_path: Path, auto_lock: bool = True) -> dict:
    """Parse Agent Content Markdown or JSON brief into event.json under project_lock."""
    cfg_path = project_dir / "event.json"
    if brief_path.suffix.lower() == ".json":
        parsed_json = json.loads(brief_path.read_text(encoding="utf-8"))
        parsed_txt = None
    else:
        parsed_json = None
        parsed_txt = brief_path.read_text(encoding="utf-8")

    with kv_engine.project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        ev = event.setdefault("event", {})
        source_meta = event.setdefault("content_source", {})

        if parsed_json is not None:
            for k in ("name", "kicker", "tagline", "date", "time", "venue", "hashtag"):
                if parsed_json.get(k):
                    ev[k] = parsed_json[k]
            if parsed_json.get("content_id"):
                source_meta["content_id"] = parsed_json["content_id"]
            if parsed_json.get("task_id"):
                source_meta["task_id"] = parsed_json["task_id"]
        else:
            patterns = {
                "content_id": r"(?:Content ID|CT-ID|Mã nội dung)\s*[:\-]\s*(CT-[\w-]+)",
                "task_id": r"(?:Task ID|Phiếu|Mã việc)\s*[:\-]\s*(TASK-[\w-]+)",
                "name": r"(?:Tên sự kiện|Event Name|Tiêu đề)\s*[:\-]\s*(.+)",
                "tagline": r"(?:Tagline|Thông điệp|Slogan)\s*[:\-]\s*(.+)",
                "date": r"(?:Ngày|Date)\s*[:\-]\s*(.+)",
                "time": r"(?:Giờ|Thời gian|Time)\s*[:\-]\s*(.+)",
                "venue": r"(?:Địa điểm|Venue)\s*[:\-]\s*(.+)",
                "hashtag": r"(?:Hashtag)\s*[:\-]\s*(#\S+)",
            }
            for key, rx in patterns.items():
                m = re.search(rx, parsed_txt or "", flags=re.IGNORECASE)
                if m:
                    val = m.group(1).strip().strip("*").strip()
                    if key in ("content_id", "task_id"):
                        source_meta[key] = val
                    else:
                        ev[key] = val
        source_meta["brief_file"] = str(brief_path)
        if auto_lock:
            note = f"Khóa tự động từ Brief ({source_meta.get('content_id') or brief_path.name})"
            cur_lk = event.get("content_lock") or {"locked": False, "history": []}
            hashes = content_lock.snapshot_locked_fields(event)
            history = list(cur_lk.get("history") or [])
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            history.append({"action": "LOCK", "note": note, "at": now})
            event["content_lock"] = {
                "locked": True,
                "note": note,
                "locked_at": now,
                "field_hashes": hashes,
                "history": history,
            }
        kv_engine.atomic_write_json(cfg_path, event)
    return {"event": ev, "content_source": source_meta, "locked": auto_lock}


def export_video_pack(
    project_dir: Path,
    scenes_path: Path | None = None,
    vertical: bool = False,
) -> dict:
    """Export transparent PNG alpha overlays by Scene ID (SC-01...) + huong-dan-dat.md for Video Editors."""
    event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
    content_lock.enforce_lock(event)
    event, _ = kv_engine.materialize_approved_event(project_dir, event)
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}
    ev_code = ev.get("short_code") or "EVENT"
    primary, accent, bg = theme["primary"], theme["accent"], theme["bg"]

    if scenes_path and scenes_path.exists():
        scenes = vdp.read_tabular_data(scenes_path)
    else:
        scenes = [
            {"scene_id": "SC-01", "type": "title_card", "title": ev.get("name", "EVENT 2026"), "subtitle": ev.get("tagline", ""), "note": "Intro mở màn video recap (00:00 – 00:05)"},
            {"scene_id": "SC-02", "type": "lower_third", "title": "NGUYỄN MINH KHÔI", "subtitle": "Tổng Giám đốc · Phát biểu khai mạc", "note": "Lower-third góc trái dưới khi phỏng vấn/phát biểu"},
            {"scene_id": "SC-03", "type": "award_banner", "title": "VINH DANH NHÂN VIÊN XUẤT SẮC", "subtitle": "HẠNG MỤC CỐNG HIẾN 2026", "note": "Banner vinh danh chạy trên màn hình LED & video highlight"},
            {"scene_id": "SC-04", "type": "outro_cta", "title": ev.get("hashtag", "#EVENT2026"), "subtitle": f"{ev.get('date','')} · {ev.get('venue','')}", "note": "Outro kết thúc video (5 giây cuối)"},
        ]

    w, h = (1080, 1920) if vertical else (1920, 1080)
    out_dir = project_dir / "output" / "video-pack"
    out_dir.mkdir(parents=True, exist_ok=True)
    guide_lines = [
        f"# HƯỚNG DẪN ĐẶT ĐỒ HỌA VIDEO — {ev.get('name', ev_code)}",
        f"- Khổ xuất: **{w}×{h}px** (PNG nền trong suốt Alpha RGBA)",
        f"- Tương thích: Premiere Pro, CapCut, DaVinci Resolve, Agent Video (`video-edit`)",
        "",
        "| Scene ID | File PNG | Loại đồ họa | Ghi chú đặt timeline |",
        "|---|---|---|---|",
    ]
    made = []

    with sync_playwright() as pw:
        br = composer.launch_chromium(pw)
        pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        for sc in scenes:
            sid = (sc.get("scene_id") or "SC-01").strip()
            stype = (sc.get("type") or "lower_third").strip().lower()
            t1 = html.escape(sc.get("title") or "")
            t2 = html.escape(sc.get("subtitle") or "")
            note = sc.get("note") or ""

            if stype == "lower_third":
                inner = f"""
                <div style="position:absolute;left:{round(w*0.05)}px;bottom:{round(h*(0.24 if vertical else 0.12))}px;
                  display:flex;align-items:stretch;border-radius:14px;overflow:hidden;box-shadow:0 16px 40px rgba(0,0,0,0.45);">
                  <div style="width:12px;background:{accent};"></div>
                  <div style="background:linear-gradient(90deg,{bg}EE,{primary}DD);padding:20px 36px;color:#FFF;">
                    <div style="font-family:'Montserrat',sans-serif;font-size:{round(min(w,h)*0.036)}px;font-weight:900;letter-spacing:0.04em;">{t1}</div>
                    <div style="font-size:{round(min(w,h)*0.022)}px;color:{accent};font-weight:600;margin-top:4px;">{t2}</div>
                  </div>
                </div>"""
            elif stype == "award_banner":
                inner = f"""
                <div style="position:absolute;left:50%;bottom:{round(h*(0.26 if vertical else 0.10))}px;transform:translateX(-50%);
                  text-align:center;padding:24px 56px;border-radius:999px;background:linear-gradient(90deg,{bg}F2,{primary}E8,{bg}F2);
                  border:2px solid {accent};box-shadow:0 18px 48px rgba(0,0,0,0.55);min-width:62%;">
                  <div style="font-size:{round(min(w,h)*0.020)}px;font-weight:800;letter-spacing:0.18em;color:{accent};">{t2}</div>
                  <div style="font-family:'Montserrat',sans-serif;font-size:{round(min(w,h)*0.038)}px;font-weight:900;color:#FFF;margin-top:4px;">{t1}</div>
                </div>"""
            else:
                inner = f"""
                <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:8%;">
                  <div style="padding:32px 64px;border-radius:22px;background:{bg}E6;border:2px solid {accent};box-shadow:0 24px 64px rgba(0,0,0,0.55);">
                    <div style="font-family:'Montserrat',sans-serif;font-size:{round(min(w,h)*0.056)}px;font-weight:900;color:#FFF;line-height:1.15;">{t1}</div>
                    <div style="font-size:{round(min(w,h)*0.026)}px;font-weight:700;color:{accent};margin-top:12px;">{t2}</div>
                  </div>
                </div>"""

            doc = (
                '<!doctype html><html lang="vi"><head><meta charset="utf-8">'
                '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@600;700;800&family=Montserrat:wght@800;900&display=swap">'
                f'<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{w}px;height:{h}px;background:transparent!important;font-family:"Be Vietnam Pro",sans-serif;overflow:hidden}}</style>'
                f'</head><body><div id="sc" style="position:relative;width:{w}px;height:{h}px;background:transparent;">{inner}</div></body></html>'
            )
            pg.set_content(doc, wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            fname = f"{ev_code}-{sid}.png"
            out_png = out_dir / fname
            pg.locator("#sc").screenshot(path=str(out_png), omit_background=True)
            made.append(str(out_png))
            guide_lines.append(f"| `{sid}` | `{fname}` | `{stype}` | {note} |")
        br.close()

    guide_path = out_dir / "huong-dan-dat.md"
    guide_path.write_text("\n".join(guide_lines) + "\n", encoding="utf-8")
    return {"count": len(made), "dir": str(out_dir), "guide": str(guide_path), "files": made}


def export_editable_pptx(project_dir: Path) -> Path:
    """Export an editable 16:9 PPTX (for Canva / PowerPoint / Google Slides) with real editable text boxes."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
    content_lock.enforce_lock(event)
    event, _ = kv_engine.materialize_approved_event(project_dir, event)
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}
    brand = event.get("brand") or {}
    untra = event.get("untra_proposal") or {}
    kv = event.get("master_kv") or {}

    def _hex(h: str) -> RGBColor:
        s = h.lstrip("#")
        return RGBColor(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)) if len(s) == 6 else RGBColor(255, 255, 255)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    bg_path = None
    if kv.get("background_image"):
        p = Path(kv["background_image"])
        if not p.is_absolute():
            p = project_dir / p
        if p.exists():
            bg_path = p

    def _add_bg(slide):
        if bg_path:
            slide.shapes.add_picture(str(bg_path), Inches(0), Inches(0), prs.slide_width, prs.slide_height)
        else:
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = _hex(theme["bg"])

    def _add_text(slide, left, top, width, height, text, size_pt, bold=False, color="#FFFFFF", align=PP_ALIGN.LEFT):
        tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.name = theme["font_heading"] if bold else theme["font_body"]
        run.font.color.rgb = _hex(color)

    # Slide 1: Editable Master KV
    s1 = prs.slides.add_slide(blank)
    _add_bg(s1)
    _add_text(s1, 0.8, 0.55, 11.7, 0.6, f"{brand.get('name', 'AGENCY')}  |  {ev.get('kicker', '')}", 16, True, theme["accent"])
    _add_text(s1, 0.8, 2.0, 8.6, 2.2, ev.get("name", "EVENT 2026"), 46, True, "#FFFFFF")
    _add_text(s1, 0.8, 4.3, 8.2, 1.0, ev.get("tagline", ""), 20, False, "#E2E8F0")
    _add_text(s1, 0.8, 5.8, 11.5, 0.8, f"{ev.get('date', '')}  ·  {ev.get('time', '')}  ·  {ev.get('venue', '')}", 16, True, theme["primary"])

    # Slide 2: Editable Concept & Rationale
    s2 = prs.slides.add_slide(blank)
    _add_bg(s2)
    _add_text(s2, 0.8, 0.6, 11.5, 0.7, "CONCEPT & ĐỊNH HƯỚNG SÁNG TẠO", 28, True, theme["accent"])
    _add_text(s2, 0.8, 1.7, 5.5, 0.6, untra.get("concept_left_title", "BIỂU TƯỢNG CHỦ ĐỀ"), 18, True, theme["primary"])
    _add_text(s2, 0.8, 2.4, 5.5, 3.8, untra.get("concept_left_body", "Mô tả biểu tượng và nhận diện sự kiện..."), 15, False, "#F1F5F9")
    _add_text(s2, 6.9, 1.7, 5.5, 0.6, untra.get("concept_right_title", f"CONCEPT — {ev.get('tagline', '')}"), 18, True, theme["primary"])
    _add_text(s2, 6.9, 2.4, 5.5, 3.8, untra.get("concept_right_body", "Mô tả thông điệp và tinh thần chương trình..."), 15, False, "#F1F5F9")

    # Slide 3: Editable Event Spec Summary
    s3 = prs.slides.add_slide(blank)
    _add_bg(s3)
    gala = untra.get("gala_layout") or {}
    _add_text(s3, 0.8, 0.6, 11.5, 0.7, "THÔNG SỐ SÂN KHẤU & BÀN TIỆC", 28, True, theme["accent"])
    spec_txt = (
        f"• Kích thước sảnh: {gala.get('hall_size', '30.000 × 20.000 mm')}\n"
        f"• Sân khấu chính: {gala.get('stage_size', '10.000 × 5.000 mm')}\n"
        f"• Màn hình LED: {gala.get('led_size', '8.000 × 4.000 mm')}\n"
        f"• Photobooth: {gala.get('photobooth_size', '6.000 × 3.000 mm')}\n"
        f"• Cơ cấu bàn tiệc: {gala.get('tables', 30)} bàn × {gala.get('guests_per_table', 10)} khách"
    )
    _add_text(s3, 0.8, 1.9, 11.0, 4.5, spec_txt, 20, False, "#FFFFFF")

    out_dir = project_dir / "output" / "pptx"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{ev.get('short_code', 'EVENT')}-editable-canva.pptx"
    prs.save(str(out_file))
    return out_file


def inspect_images(paths: list[str]) -> list[dict]:
    """Audit image dimensions, sharpness, brightness & print DPI suitability."""
    results = []
    for pstr in paths:
        p = Path(pstr).expanduser()
        if not p.exists():
            results.append({"file": pstr, "error": "Không tìm thấy file"})
            continue
        im = Image.open(p)
        gray = im.convert("L")
        small = gray.copy()
        small.thumbnail((800, 800))
        sharp = ImageStat.Stat(small.filter(ImageFilter.FIND_EDGES)).var[0]
        bright = ImageStat.Stat(small).mean[0]
        has_alpha = im.mode == "RGBA" and im.getextrema()[3][0] < 255
        fits = []
        for label, (mw, mh) in (
            ("Digital 16:9", (1280, 720)),
            ("A5 300dpi", (1750, 1240)),
            ("Standee 80x200cm", (1400, 3200)),
            ("Backdrop 4x2.5m", (3000, 1800)),
        ):
            if im.width >= mw * 0.65 and im.height >= mh * 0.65:
                fits.append(label)
        warnings = []
        if sharp < 60:
            warnings.append("ảnh mờ/thiếu nét")
        if bright < 45:
            warnings.append("ảnh tối")
        if bright > 220:
            warnings.append("ảnh cháy sáng")
        results.append({
            "file": p.name,
            "size": f"{im.width}×{im.height}",
            "alpha": has_alpha,
            "sharpness": round(sharp, 1),
            "brightness": round(bright, 1),
            "suitable_for": fits or ["CHỈ DÙNG NHỎ / CẦN UPSCALE"],
            "warnings": warnings,
        })
    return results
