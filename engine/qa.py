"""Automated Event Design QA Engine.

Verifies:
1. Content lock integrity (event name, date, venue hash).
2. Text auto-fit and overflow detection.
3. Safe-zone & avoid-zone (punch-hole, podium, standee bottom) collision checks.
4. Contact sheet generation so Art Directors can review all adapted items at once.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FIT_AND_CHECK_JS = r"""
() => {
  const report = { fits: [], boxes: [] };
  for (const el of document.querySelectorAll('.fit')) {
    let fs = parseFloat(getComputedStyle(el).fontSize);
    const start = fs;
    const minFs = Math.max(14, start * 0.45);
    const host = el.parentElement;
    while ((el.scrollWidth > host.clientWidth + 4) && fs > minFs) {
      fs -= Math.max(1, fs * 0.05);
      el.style.fontSize = fs + 'px';
    }
    report.fits.push({
      qa: el.dataset.qa || 'text',
      start: Math.round(start),
      final: Math.round(fs),
      overflow: el.scrollWidth > host.clientWidth + 4
    });
  }
  const page = document.getElementById('page');
  const pr = page.getBoundingClientRect();
  for (const el of document.querySelectorAll('[data-qa]')) {
    const r = el.getBoundingClientRect();
    report.boxes.push({
      qa: el.dataset.qa,
      x: (r.left - pr.left) / pr.width,
      y: (r.top - pr.top) / pr.height,
      w: r.width / pr.width,
      h: r.height / pr.height,
      text: (el.innerText || '').trim().slice(0, 80)
    });
  }
  return report;
}
"""


def content_lock_hash(event: dict) -> str:
    ev = event.get("event") or {}
    payload = "|".join(str(ev.get(k, "")).strip() for k in ("name", "date", "time", "venue", "tagline"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _overlap_area(a: list[float], b: list[float]) -> float:
    x = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y


def evaluate_dom_qa(preset_key: str, preset: dict, dom_report: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    for f in dom_report.get("fits", []):
        if f["overflow"]:
            errors.append(f"[{preset_key}] '{f['qa']}' tràn khung ngang dù đã thu nhỏ từ {f['start']}px xuống {f['final']}px.")
        elif f["final"] < f["start"] * 0.65:
            warnings.append(f"[{preset_key}] '{f['qa']}' phải tự co chữ mạnh ({f['start']}→{f['final']}px) — cân nhắc rút gọn.")

    sx, sy, sw, sh = preset["safe"]
    for b in dom_report.get("boxes", []):
        r = [b["x"], b["y"], b["w"], b["h"]]
        if r[0] < -0.005 or r[1] < -0.005 or r[0] + r[2] > 1.005 or r[1] + r[3] > 1.005:
            errors.append(f"[{preset_key}] '{b['qa']}' vượt ra ngoài khung ảnh.")
        elif r[0] < sx - 0.01 or r[1] < sy - 0.01 or r[0] + r[2] > sx + sw + 0.01 or r[1] + r[3] > sy + sh + 0.01:
            warnings.append(f"[{preset_key}] '{b['qa']}' chạm mép vùng an toàn.")
        for avoid_name, ar in (preset.get("avoid") or {}).items():
            area = max(1e-6, r[2] * r[3])
            if _overlap_area(r, ar) / area > 0.12:
                warnings.append(f"[{preset_key}] '{b['qa']}' giao với vùng hạn chế ({avoid_name}).")

    return {"preset": preset_key, "errors": errors, "warnings": warnings, "ok": len(errors) == 0}


def build_contact_sheet(image_paths: list[tuple[str, Path]], out_path: Path) -> Path | None:
    if not image_paths:
        return None
    cell_w, cell_h, pad, label_h = 460, 320, 20, 32
    cols = min(3, len(image_paths))
    rows = (len(image_paths) + cols - 1) // cols
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = rows * (cell_h + label_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 27, 36))
    draw = ImageDraw.Draw(sheet)
    font = None
    for fpath in (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if Path(fpath).exists():
            font = ImageFont.truetype(fpath, 14)
            break

    for idx, (label, path) in enumerate(image_paths):
        if not path.exists():
            continue
        im = Image.open(path).convert("RGB")
        im.thumbnail((cell_w - 16, cell_h - 16), Image.Resampling.LANCZOS)
        c = idx % cols
        r = idx // cols
        x0 = pad + c * (cell_w + pad)
        y0 = pad + r * (cell_h + label_h + pad)
        draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], fill=(14, 16, 22), outline=(60, 68, 86))
        ox = x0 + (cell_w - im.width) // 2
        oy = y0 + (cell_h - im.height) // 2
        sheet.paste(im, (ox, oy))
        draw.text((x0 + 8, y0 + cell_h + 7), label, fill=(226, 232, 240), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path
