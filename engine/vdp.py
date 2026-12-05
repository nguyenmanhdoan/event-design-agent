"""Variable Data Printing (VDP) & Batch Deck Engine.

Reads CSV or Excel (.xlsx) files and generates:
1. Personalized VIP / Delegate Badges (with unique QR codes) -> Multi-page Print-Ready Vector PDF + PNG previews.
2. Speaker Introduction Slide Deck (16:9) -> Multi-page PDF + individual PNG slides.
3. Numbered Lucky Draw Vouchers -> Multi-page Print-Ready Vector PDF with tear-off stub perforation line.
"""

from __future__ import annotations

import csv
import hashlib
import os
import shutil
import uuid
from pathlib import Path

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

import composer
import kv_engine
import prepress
import presets
import qa


def read_tabular_data(data_path: Path) -> list[dict]:
    ext = data_path.suffix.lower()
    if ext == ".csv":
        with open(data_path, encoding="utf-8-sig", newline="") as f:
            return [dict(r) for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]
    if ext in (".xlsx", ".xlsm"):
        wb = load_workbook(data_path, read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h or "").strip() for h in rows[0]]
        out = []
        for r in rows[1:]:
            if not any(v is not None and str(v).strip() for v in r):
                continue
            out.append({headers[i]: ("" if i >= len(r) or r[i] is None else str(r[i]).strip()) for i in range(len(headers))})
        return out
    raise ValueError(f"Chỉ hỗ trợ file .csv hoặc .xlsx (đang nhận: {ext})")


def run_vdp_batch(
    event: dict,
    project_dir: Path,
    preset_key: str,
    rows: list[dict],
    out_dir: Path,
    cmyk: bool = False,
    kv_fingerprint: str = "",
) -> dict:
    preset = presets.get_preset(preset_key)
    out_dir.mkdir(parents=True, exist_ok=True)
    png_dir = out_dir / "png"
    tmp_dir = out_dir / "_tmp"
    png_dir.mkdir(exist_ok=True)
    tmp_dir.mkdir(exist_ok=True)

    w, h = preset["w"], preset["h"]
    merged_writer = PdfWriter()
    png_files: list[tuple[str, Path]] = []
    run_stage = out_dir / f".stage-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    stage_png_dir = run_stage / "png"
    stage_png_dir.mkdir(parents=True, exist_ok=True)
    staged_png_moves: list[tuple[Path, Path, str]] = []

    try:
        with sync_playwright() as pw:
            browser = composer.launch_chromium(pw)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)

            for idx, row in enumerate(rows, 1):
                html_doc = composer.compose_item_html(event, preset_key, preset, project_dir, item_override=row)
                html_file = tmp_dir / f"{idx:03d}.html"
                html_file.write_text(html_doc, encoding="utf-8")

                page.goto(html_file.as_uri())
                page.wait_for_load_state("networkidle")
                page.evaluate("document.fonts.ready")
                page.evaluate(qa.FIT_AND_CHECK_JS)

                slug_name = (row.get("name") or row.get("serial") or f"item-{idx:03d}").replace(" ", "_")
                safe_slug = "".join(ch for ch in slug_name if ch.isalnum() or ch in ("_", "-"))[:36] or f"item-{idx:03d}"
                fname = f"{idx:03d}-{safe_slug}.png"
                stage_png_path = stage_png_dir / fname
                final_png_path = png_dir / fname
                page.locator("#page").screenshot(path=str(stage_png_path))
                png_sha = hashlib.sha256(stage_png_path.read_bytes()).hexdigest()
                staged_png_moves.append((stage_png_path, final_png_path, png_sha))
                png_files.append((f"#{idx} {row.get('name') or row.get('serial') or ''}", final_png_path))

                raw_pdf = tmp_dir / f"{idx:03d}-raw.pdf"
                page.pdf(
                    path=str(raw_pdf),
                    width=f"{w}px",
                    height=f"{h}px",
                    print_background=True,
                    margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                )
                marked_pdf = tmp_dir / f"{idx:03d}-marked.pdf"
                ev_code = (event.get("event") or {}).get("short_code") or "EVENT"
                prepress.add_prepress_marks(raw_pdf, marked_pdf, preset, f"{ev_code}-{preset_key.upper()}-{idx:03d}")

                reader = PdfReader(str(marked_pdf))
                for p in reader.pages:
                    merged_writer.add_page(p)

            browser.close()

        published_hashes = {dst_p.name: sha_val for _, dst_p, sha_val in staged_png_moves}
        stage_combined_pdf = run_stage / f"{preset_key}-batch-print.pdf"
        combined_pdf = out_dir / f"{preset_key}-batch-print.pdf"
        with open(stage_combined_pdf, "wb") as f:
            merged_writer.write(f)

        cmyk_res = None
        stage_cmyk_pdf = run_stage / f"{preset_key}-batch-cmyk.pdf"
        final_cmyk_pdf = out_dir / f"{preset_key}-batch-cmyk.pdf"
        if cmyk and preset.get("is_print"):
            cmyk_res = prepress.convert_pdf_to_cmyk(stage_combined_pdf, stage_cmyk_pdf)

        staged_preview_items = [(label, src_p) for (label, _), (src_p, _, _) in zip(png_files[:12], staged_png_moves[:12])]
        stage_sheet = qa.build_contact_sheet(staged_preview_items, run_stage / "preview-contact-sheet.png")
        final_sheet = out_dir / "preview-contact-sheet.png"

        with kv_engine.project_lock(project_dir):
            all_moves: list[tuple[Path, Path]] = [(src_p, dst_p) for src_p, dst_p, _ in staged_png_moves]
            all_moves.append((stage_combined_pdf, combined_pdf))
            if stage_cmyk_pdf.is_file():
                all_moves.append((stage_cmyk_pdf, final_cmyk_pdf))
            if stage_sheet and Path(stage_sheet).is_file():
                all_moves.append((Path(stage_sheet), final_sheet))
            if kv_fingerprint:
                manifest_dict = kv_engine.build_intermediate_manifest_dict(
                    out_dir,
                    kv_fingerprint,
                    file_hashes=published_hashes,
                    merge_same_kv=False,
                    png_dir=png_dir,
                )
                stage_manifest = run_stage / "kv-manifest.json"
                kv_engine.atomic_write_json(stage_manifest, manifest_dict)
                all_moves.append((stage_manifest, out_dir / "kv-manifest.json"))
            kv_engine.publish_files_transactional(all_moves)
            sheet_path = final_sheet if stage_sheet else None
    finally:
        if run_stage.exists():
            shutil.rmtree(run_stage, ignore_errors=True)
    return {
        "preset": preset_key,
        "count": len(rows),
        "pdf": str(combined_pdf),
        "cmyk": cmyk_res,
        "png_dir": str(png_dir),
        "contact_sheet": str(sheet_path) if sheet_path else None,
    }
