"""Reuse Engine: Approved Template Library & High-Speed Batch Variant Production.

- `template save/list/use`: Save any approved event design into `<skill_root>/templates/approved/`
  and spin up new client projects from it in 1 second.
- `batch`: Generate dozens of event variants (Countdown D-7..D-1, Award categories, Ads A/B tests)
  from a single CSV or JSON table.
"""

from __future__ import annotations

import copy
import json
import shutil
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

import brand_kit
import composer
import content_lock
import kv_engine
import presets
import qa
import vdp

SKILL_ROOT = Path(__file__).resolve().parent.parent
APPROVED_TPL_DIR = SKILL_ROOT / "templates" / "approved"


def save_template(project_dir: Path, name: str, description: str = "") -> Path:
    event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
    slug = brand_kit.slugify(name)
    tdir = APPROVED_TPL_DIR / slug
    if tdir.exists():
        shutil.rmtree(tdir)
    tdir.mkdir(parents=True, exist_ok=True)

    # Copy event.json (reset approval & lock for future reuse) and assets/
    clean = copy.deepcopy(event)
    clean["kv_approval"] = {"approved": False, "version": 1, "note": "", "history": []}
    clean["content_lock"] = {"locked": False, "note": "", "field_hashes": {}, "history": []}
    (tdir / "event.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    if (project_dir / "assets").exists():
        shutil.copytree(project_dir / "assets", tdir / "assets", dirs_exist_ok=True)
    meta = {
        "name": slug,
        "description": description or (event.get("event") or {}).get("name", slug),
        "theme": event.get("theme", "yep_gala_milestone"),
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    (tdir / "template.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return tdir


def list_templates() -> list[dict]:
    if not APPROVED_TPL_DIR.exists():
        return []
    out = []
    for f in sorted(APPROVED_TPL_DIR.glob("*/template.json")):
        out.append(json.loads(f.read_text(encoding="utf-8")))
    return out


def use_template(name: str, target_dir: Path, new_event_name: str | None = None) -> Path:
    slug = brand_kit.slugify(name)
    tdir = APPROVED_TPL_DIR / slug
    if not (tdir / "event.json").exists():
        raise FileNotFoundError(f"Không có mẫu '{slug}'. Xem danh sách bằng `eda template list`.")
    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "data").mkdir(exist_ok=True)
    (target_dir / "output").mkdir(exist_ok=True)
    if (tdir / "assets").exists():
        shutil.copytree(tdir / "assets", target_dir / "assets", dirs_exist_ok=True)
    ev = json.loads((tdir / "event.json").read_text(encoding="utf-8"))
    if new_event_name:
        ev.setdefault("event", {})["name"] = new_event_name
    (target_dir / "event.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
    return target_dir


def run_batch_variants(
    project_dir: Path,
    preset_key: str,
    data_path: Path,
    out_name: str | None = None,
) -> dict:
    """Render multiple variants (e.g. Countdown, Award slides, Ads tests) from CSV or JSON."""
    event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
    content_lock.enforce_lock(event)
    event, _ = kv_engine.materialize_approved_event(project_dir, event)
    preset = presets.get_preset(preset_key)

    if data_path.suffix.lower() == ".json":
        rows = json.loads(data_path.read_text(encoding="utf-8"))
    else:
        rows = vdp.read_tabular_data(data_path)

    out_dir = project_dir / "output" / (out_name or f"batch-{preset_key}")
    png_dir = out_dir / "png"
    tmp_dir = out_dir / "_tmp"
    png_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(exist_ok=True)

    w, h = preset["w"], preset["h"]
    sheet_items: list[tuple[str, Path]] = []

    with sync_playwright() as pw:
        br = composer.launch_chromium(pw)
        pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if max(w, h) <= 1600 else 1)
        for idx, row in enumerate(rows, 1):
            ev_copy = copy.deepcopy(event)
            ev_meta = ev_copy.setdefault("event", {})
            for field in ("kicker", "name", "tagline", "date", "time", "venue", "hashtag", "cta_note"):
                if row.get(field):
                    ev_meta[field] = row[field]
            html_doc = composer.compose_item_html(ev_copy, preset_key, preset, project_dir, item_override=row)
            hf = tmp_dir / f"{idx:03d}.html"
            hf.write_text(html_doc, encoding="utf-8")
            pg.goto(hf.as_uri(), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.evaluate(qa.FIT_AND_CHECK_JS)
            label = row.get("label") or row.get("kicker") or row.get("name") or f"variant-{idx:02d}"
            slug = brand_kit.slugify(str(label))[:32]
            p_out = png_dir / f"{idx:02d}-{slug}.png"
            pg.locator("#page").screenshot(path=str(p_out))
            sheet_items.append((f"#{idx} {str(label)[:28]}", p_out))
        br.close()

    sheet = qa.build_contact_sheet(sheet_items, out_dir / "batch-contact-sheet.png")
    return {"preset": preset_key, "count": len(rows), "png_dir": str(png_dir), "contact_sheet": str(sheet) if sheet else None}
