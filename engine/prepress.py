"""Vector Print Pre-press Engine.

Takes a rendered HTML page and exports:
1. True Vector PDF (via Chromium PDF printing — text, SVG logos, QR codes stay crisp vectors).
2. Pre-press Overlay PDF with Crop Marks (trim marks), Bleed box, Job Slug,
   and Spot-style CutContour Dieline layer (pill, circle, rounded_rect, voucher perforation).
3. Optional CMYK conversion via Ghostscript (vector-preserving) or Pillow fallback.
"""

from __future__ import annotations

import io
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.colors import CMYKColor
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as rl_canvas

MM_TO_PT = 72.0 / 25.4
SLUG_MM = 14.0  # Extra outer margin for crop marks and print job slug


def find_ghostscript() -> str | None:
    for name in ("gswin64c", "gswin32c", "gs"):
        found = shutil.which(name)
        if found:
            return found
    for base in (Path(r"C:\Program Files\gs"), Path(r"C:\Program Files (x86)\gs")):
        if base.exists():
            matches = sorted(base.glob("*/bin/gswin*c.exe"), reverse=True)
            if matches:
                return str(matches[0])
    return None


def _build_marks_overlay(
    trim_w_mm: float,
    trim_h_mm: float,
    bleed_mm: float,
    dieline: str,
    job_slug: str,
    scale_ratio: float = 1.0,
) -> bytes:
    """Create a transparent PDF page containing crop marks, slug info, and dieline."""
    # For huge formats (> 1500mm like 4x2.5m backdrop), PDF max page size in Acrobat is 5080mm,
    # so we scale down to 1:10 (standard Vietnam print-house convention for large format) when needed.
    w_mm = trim_w_mm * scale_ratio
    h_mm = trim_h_mm * scale_ratio
    b_mm = bleed_mm * scale_ratio
    total_w = (w_mm + 2 * b_mm + 2 * SLUG_MM) * mm
    total_h = (h_mm + 2 * b_mm + 2 * SLUG_MM) * mm

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(total_w, total_h))

    # Trim box coordinates inside the outer slug + bleed
    tx0 = (SLUG_MM + b_mm) * mm
    ty0 = (SLUG_MM + b_mm) * mm
    tx1 = tx0 + w_mm * mm
    ty1 = ty0 + h_mm * mm

    # Registration Black (C100 M100 Y100 K100) for crop marks
    reg_black = CMYKColor(1, 1, 1, 1)
    c.setStrokeColor(reg_black)
    c.setLineWidth(0.35)

    mark_len = 6.0 * mm
    mark_gap = max(2.0 * mm, b_mm * mm + 1.0 * mm)

    # 4 corners crop marks (horizontal & vertical ticks aligned strictly to trim edges)
    corners = [
        (tx0, ty0, -1, -1),
        (tx1, ty0, 1, -1),
        (tx0, ty1, -1, 1),
        (tx1, ty1, 1, 1),
    ]
    for cx, cy, dx, dy in corners:
        c.line(cx + dx * mark_gap, cy, cx + dx * (mark_gap + mark_len), cy)
        c.line(cx, cy + dy * mark_gap, cx, cy + dy * (mark_gap + mark_len))

    # Dieline / CutContour layer (Magenta 100% hairline 0.5pt)
    cut_magenta = CMYKColor(0, 1, 0, 0)
    fold_cyan = CMYKColor(1, 0, 0, 0)

    if dieline == "circle":
        c.setStrokeColor(cut_magenta)
        c.setLineWidth(0.6)
        r = min(w_mm, h_mm) * mm / 2.0
        c.circle((tx0 + tx1) / 2.0, (ty0 + ty1) / 2.0, r, stroke=1, fill=0)
    elif dieline == "pill":
        c.setStrokeColor(cut_magenta)
        c.setLineWidth(0.6)
        rad = min(w_mm, h_mm) * mm * 0.42
        c.roundRect(tx0, ty0, w_mm * mm, h_mm * mm, rad, stroke=1, fill=0)
    elif dieline == "rounded_rect":
        c.setStrokeColor(cut_magenta)
        c.setLineWidth(0.5)
        c.roundRect(tx0, ty0, w_mm * mm, h_mm * mm, 4 * mm * scale_ratio, stroke=1, fill=0)
        # Lanyard punch hole indicator at top center for badges
        if abs(trim_w_mm - 90) < 5 and abs(trim_h_mm - 130) < 10:
            c.setStrokeColor(cut_magenta)
            pw, ph = 14 * mm * scale_ratio, 3.5 * mm * scale_ratio
            c.roundRect((tx0 + tx1) / 2.0 - pw / 2, ty1 - 9 * mm * scale_ratio, pw, ph, 1.5 * mm, stroke=1, fill=0)
    elif dieline == "voucher_stub":
        # Perforation / tear line at 72% width
        c.setStrokeColor(fold_cyan)
        c.setLineWidth(0.6)
        c.setDash(3, 3)
        px = tx0 + w_mm * mm * 0.72
        c.line(px, ty0, px, ty1)
        c.setDash()

    # Print Job Slug text at bottom left (pure K100)
    c.setFillColor(CMYKColor(0, 0, 0, 1))
    c.setFont("Helvetica", 6.5)
    scale_note = f" | SCALE 1:{round(1/scale_ratio)} (IN PHONG TO {round(1/scale_ratio)}X)" if scale_ratio < 0.99 else " | SCALE 1:1"
    dl_note = f" | DIELINE: {dieline.upper()} (MAGENTA=CUT)" if dieline != "none" else ""
    slug_line = (
        f"{job_slug} | TRIM: {trim_w_mm:g}x{trim_h_mm:g}mm | BLEED: {bleed_mm:g}mm{scale_note}{dl_note} | "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    c.drawString(tx0, 3.5 * mm, slug_line)

    c.showPage()
    c.save()
    return buf.getvalue()


def add_prepress_marks(
    raw_pdf_path: Path,
    out_pdf_path: Path,
    preset: dict,
    job_slug: str,
) -> dict:
    """Wrap every page of a vector PDF with trim/crop marks, slug, and dieline."""
    if not preset.get("is_print"):
        shutil.copy2(raw_pdf_path, out_pdf_path)
        return {"pdf": str(out_pdf_path), "scale": "1:1", "marks": False}

    trim_w_mm, trim_h_mm = preset["mm"]
    bleed_mm = preset["bleed_mm"]
    # Large format (>1000mm) uses 1:10 print-house scale so Acrobat/Illustrator handles it cleanly
    scale_ratio = 0.1 if max(trim_w_mm, trim_h_mm) > 1000 else 1.0

    w_bleed_pt = (trim_w_mm + 2 * bleed_mm) * scale_ratio * MM_TO_PT
    h_bleed_pt = (trim_h_mm + 2 * bleed_mm) * scale_ratio * MM_TO_PT
    slug_pt = SLUG_MM * MM_TO_PT
    out_w_pt = w_bleed_pt + 2 * slug_pt
    out_h_pt = h_bleed_pt + 2 * slug_pt

    marks_bytes = _build_marks_overlay(
        trim_w_mm, trim_h_mm, bleed_mm, preset.get("dieline", "none"), job_slug, scale_ratio
    )
    marks_reader = PdfReader(io.BytesIO(marks_bytes))
    marks_page_template = marks_reader.pages[0]

    src_reader = PdfReader(str(raw_pdf_path))
    writer = PdfWriter()

    for page in src_reader.pages:
        new_page = writer.add_blank_page(width=out_w_pt, height=out_h_pt)
        src_w = float(page.mediabox.width)
        src_h = float(page.mediabox.height)
        sx = w_bleed_pt / src_w
        sy = h_bleed_pt / src_h
        op = Transformation().scale(sx, sy).translate(slug_pt, slug_pt)
        new_page.merge_transformed_page(page, op)
        new_page.merge_page(marks_page_template)

    out_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_pdf_path, "wb") as f:
        writer.write(f)

    return {
        "pdf": str(out_pdf_path),
        "scale": f"1:{round(1 / scale_ratio)}",
        "marks": True,
        "dieline": preset.get("dieline", "none"),
        "pages": len(src_reader.pages),
    }


def convert_pdf_to_cmyk(
    src_pdf: Path,
    out_cmyk_pdf: Path,
    icc_profile: Path | None = None,
    fallback_png: Path | None = None,
    preset: dict | None = None,
    job_slug: str = "EVENT",
) -> dict:
    """Convert PDF to CMYK using Ghostscript (vector-preserving) or Pillow CMYK + Vector Marks fallback."""
    gs = find_ghostscript()
    if gs:
        cmd = [
            gs,
            "-dSAFER",
            "-dBATCH",
            "-dNOPAUSE",
            "-dNOCACHE",
            "-sDEVICE=pdfwrite",
            "-sColorConversionStrategy=CMYK",
            "-dProcessColorModel=/DeviceCMYK",
            "-dOverrideICC=true",
            "-dPDFSETTINGS=/prepress",
            f"-sOutputFile={out_cmyk_pdf}",
        ]
        if icc_profile and icc_profile.exists():
            cmd.append(f"-sOutputICCProfile={icc_profile}")
        cmd.append(str(src_pdf))

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0:
            return {"ok": True, "mode": "ghostscript_vector_cmyk", "pdf": str(out_cmyk_pdf)}

    # Built-in fallback: High-res CMYK image layer + crisp Vector Crop Marks, CutContour & K100 Slug
    if fallback_png and fallback_png.exists() and preset and preset.get("is_print"):
        from PIL import Image

        im_cmyk = Image.open(fallback_png).convert("CMYK")
        tmp_cmyk_raw = out_cmyk_pdf.with_suffix(".tmp-cmyk.pdf")
        im_cmyk.save(tmp_cmyk_raw, "PDF", resolution=float(preset.get("dpi", 300)))
        add_prepress_marks(tmp_cmyk_raw, out_cmyk_pdf, preset, f"{job_slug}-CMYK")
        tmp_cmyk_raw.unlink(missing_ok=True)
        return {
            "ok": True,
            "mode": "cmyk_with_vector_marks",
            "pdf": str(out_cmyk_pdf),
            "note": "Đã xuất PDF CMYK + dấu xén & khuôn bế Vector (cài thêm Ghostscript nếu cần giữ text ở dạng Vector CMYK thuần).",
        }

    return {
        "ok": False,
        "mode": "missing_ghostscript",
        "message": "Chưa có Ghostscript để tách màu Vector CMYK cho file PDF nhiều trang.",
    }
