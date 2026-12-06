"""Client Reference Moodboard Scanner & Visual DNA Helper.

Scans reference design subfolders inside an event project (e.g. `references/`,
`tham-khao/`, `moodboard/`), categorizes client-desired design samples by space
or deliverable (`kv`, `slogan-gala`, `stage`, `photobooth`, `welcome-gate`,
`posm`, `general`), extracts objective visual metrics (size, aspect ratio,
brightness tone, dominant HEX palette), and persists distilled Reference Visual
DNA notes in `event.json["design_references"]` without touching `content_lock`
or Gate 1 `kv_approval` fingerprints.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageStat

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

DEFAULT_REF_SUBDIRS = (
    "kv",
    "slogan-gala",
    "stage",
    "photobooth",
    "welcome-gate",
    "posm",
)

REFERENCE_CATEGORIES = DEFAULT_REF_SUBDIRS + ("general",)

REFERENCE_ROOT_CANDIDATES = (
    "references",
    "tham-khao",
    "tham_khao",
    "mau-tham-khao",
    "mau_tham_khao",
    "ref",
    "refs",
    "moodboard",
    "assets/references",
    "assets/tham-khao",
)

_CATEGORY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("slogan-gala", ("slogan-gala", "slogan", "gala-dinner", "gala_dinner", "typo", "typography", "lockup", "milestone-logo", "logo-nam")),
    ("welcome-gate", ("welcome-gate", "welcome_gate", "welcome", "cong-chao", "cong_chao", "congchao", "foyer", "entrance", "top-view", "topview")),
    ("photobooth", ("photobooth", "photo-booth", "photo_booth", "backdrop", "check-in", "checkin", "vach-lich-su", "vach-tri-an", "history-wall", "wish-tree")),
    ("stage", ("stage", "san-khau", "san_khau", "sankhau", "ballroom", "led-screen", "main-led", "key-moment")),
    ("posm", ("posm", "standee", "invitation", "thu-moi", "thumoi", "badge", "the-vip", "voucher", "lucky-draw", "poster", "hashtag")),
    ("kv", ("kv", "key-visual", "key_visual", "keyvisual", "master-kv", "master_kv", "concept")),
)

_REF_README = """# Thư mục Mẫu Thiết kế Tham khảo của Khách hàng (`references/`)

Đặt các hình ảnh mẫu (`.png`, `.jpg`, `.jpeg`, `.webp`) mà khách hàng mong muốn hoặc thích phong cách vào đúng thư mục con trước khi viết Prompt ở **Gate 0.1** và **Giai đoạn 3**:

* `kv/` — Mẫu Key Visual, bố cục đồ họa, chất liệu 3D chủ đạo.
* `slogan-gala/` — Mẫu chữ cách điệu Slogan, cụm `"GALA DINNER"`, Logo Mốc Năm 3D.
* `stage/` — Mẫu Sân khấu 3D, cánh gà, màn LED, ánh sáng Ballroom.
* `photobooth/` — Mẫu Photobooth 3D, Backdrop check-in, Vách Lịch sử / Vách Tri ân.
* `welcome-gate/` — Mẫu Cổng chào 3D, không gian Foyer dẫn lối, 3D Top View.
* `posm/` — Mẫu Standee, Thư mời, Thẻ VIP, Voucher, Ấn phẩm in ấn.

Chạy `eda refs <thư-mục-dự-án>` để quét nhanh danh sách ảnh, thông số và bảng màu chủ đạo trước khi xem trực tiếp ảnh mẫu và viết prompt.
"""


def _fold_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn").lower()


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def ensure_reference_folders(project_dir: Path) -> Path:
    """Create `<project_dir>/references/` and standard category subfolders without overwriting existing files."""
    ref_root = project_dir / "references"
    ref_root.mkdir(parents=True, exist_ok=True)
    for sub in DEFAULT_REF_SUBDIRS:
        (ref_root / sub).mkdir(parents=True, exist_ok=True)
    readme = ref_root / "README.md"
    if not readme.exists():
        readme.write_text(_REF_README, encoding="utf-8")
    return ref_root


def classify_reference_category(rel_path: str) -> str:
    """Infer reference category from relative folder names and filename (Vietnamese & English aware)."""
    folded = _fold_ascii(rel_path.replace("\\", "/"))
    parts = [re.sub(r"[\s_]+", "-", p.strip()) for p in folded.split("/") if p.strip()]
    # Check folder segments first (most reliable), then filename
    folder_segments = parts[:-1]
    fname = parts[-1] if parts else folded

    for seg in reversed(folder_segments):
        if seg in DEFAULT_REF_SUBDIRS:
            return seg
    for cat, keywords in _CATEGORY_KEYWORDS:
        if any(kw in seg for seg in folder_segments for kw in keywords):
            return cat
    for cat, keywords in _CATEGORY_KEYWORDS:
        if any(kw in fname for kw in keywords):
            return cat
    return "general"


def _extract_image_metrics(image_path: Path, color_count: int = 4) -> dict:
    with Image.open(image_path) as raw_im:
        w, h = raw_im.size
        im = raw_im.convert("RGBA")
        im.thumbnail((200, 200))
        rgb_small = im.convert("RGB")
        brightness = round(float(ImageStat.Stat(rgb_small.convert("L")).mean[0]), 1)
        raw_px = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
        pixels = [px[:3] for px in raw_px if px[3] > 200]
        if not pixels:
            rgb_px = rgb_small.get_flattened_data() if hasattr(rgb_small, "get_flattened_data") else rgb_small.getdata()
            pixels = list(rgb_px)
        sample = Image.new("RGB", (len(pixels), 1))
        sample.putdata(pixels)
        quant = sample.quantize(colors=max(2, color_count), method=Image.Quantize.MEDIANCUT)
        pal = quant.getpalette()[: color_count * 3]
        counts = sorted(quant.getcolors() or [], reverse=True)
        hexes: list[str] = []
        for _, idx in counts[:color_count]:
            r, g, b = pal[idx * 3 : idx * 3 + 3]
            hx = f"#{r:02X}{g:02X}{b:02X}"
            if hx not in hexes:
                hexes.append(hx)

    g = math.gcd(w, h) or 1
    rw, rh = w // g, h // g
    aspect = f"{rw}:{rh}" if max(rw, rh) <= 21 else f"{(w / h):.2f}:1"
    if w > h * 1.05:
        orientation = "landscape"
    elif h > w * 1.05:
        orientation = "portrait"
    else:
        orientation = "square"
    if brightness >= 165:
        tone = "bright"
    elif brightness <= 90:
        tone = "dark"
    else:
        tone = "balanced"
    return {
        "width": w,
        "height": h,
        "aspect": aspect,
        "orientation": orientation,
        "brightness": brightness,
        "tone": tone,
        "dominant_colors": hexes,
    }


def scan_project_references(
    project_dir: Path,
    category: str | None = None,
    custom_dir: str | None = None,
) -> dict:
    """Scan reference image folders inside `project_dir` and return structured metadata."""
    project_root = project_dir.resolve()
    if not project_root.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục dự án: {project_root}")

    cat_filter = (category or "").strip().lower()
    if cat_filter and cat_filter not in REFERENCE_CATEGORIES:
        raise ValueError(
            f"Danh mục tham khảo `{cat_filter}` không hợp lệ. Chọn một trong: {', '.join(REFERENCE_CATEGORIES)}"
        )

    roots_to_scan: list[Path] = []
    seen_roots: set[Path] = set()
    if custom_dir:
        cand = Path(custom_dir)
        if not cand.is_absolute():
            cand = project_root / cand
        resolved_cand = cand.resolve()
        if not _is_within(resolved_cand, project_root):
            raise ValueError(
                f"Thư mục tham khảo `--dir` phải nằm trong thư mục dự án `{project_root}`: {custom_dir}"
            )
        if not resolved_cand.is_dir():
            raise FileNotFoundError(f"Không tìm thấy thư mục tham khảo: {resolved_cand}")
        roots_to_scan.append(resolved_cand)
        seen_roots.add(resolved_cand)
    else:
        for rel in REFERENCE_ROOT_CANDIDATES:
            cand = project_root / rel
            if not cand.is_dir():
                continue
            resolved_cand = cand.resolve()
            if not _is_within(resolved_cand, project_root):
                continue
            if resolved_cand not in seen_roots:
                seen_roots.add(resolved_cand)
                roots_to_scan.append(resolved_cand)

    items: list[dict] = []
    errors: list[dict] = []
    by_category: dict[str, list[dict]] = {c: [] for c in REFERENCE_CATEGORIES}
    seen_files: set[Path] = set()

    for root in roots_to_scan:
        for fpath in sorted(root.rglob("*")):
            if not fpath.is_file() or fpath.suffix.lower() not in IMAGE_EXTS:
                continue
            resolved_file = fpath.resolve()
            if not _is_within(resolved_file, project_root) or resolved_file in seen_files:
                continue
            seen_files.add(resolved_file)
            rel_str = resolved_file.relative_to(project_root).as_posix()
            item_cat = classify_reference_category(rel_str)
            if cat_filter and item_cat != cat_filter:
                continue
            try:
                metrics = _extract_image_metrics(resolved_file)
            except Exception as exc:
                errors.append({"rel_path": rel_str, "category": item_cat, "error": str(exc)})
                continue
            entry = {
                "rel_path": rel_str,
                "abs_path": str(resolved_file),
                "category": item_cat,
                **metrics,
            }
            items.append(entry)
            by_category[item_cat].append(entry)

    return {
        "project_dir": str(project_root),
        "scanned_roots": [r.relative_to(project_root).as_posix() for r in roots_to_scan],
        "category_filter": cat_filter or "all",
        "total": len(items),
        "by_category": {k: v for k, v in by_category.items() if v},
        "items": items,
        "errors": errors,
    }


def save_reference_notes(
    project_dir: Path,
    category: str,
    notes: str,
    files: list[str] | None = None,
) -> dict:
    """Persist distilled Reference Visual DNA notes into `event.json['design_references']` safely under project_lock."""
    cat = (category or "general").strip().lower()
    if cat not in REFERENCE_CATEGORIES:
        raise ValueError(
            f"Danh mục tham khảo `{cat}` không hợp lệ. Chọn một trong: {', '.join(REFERENCE_CATEGORIES)}"
        )
    clean_notes = " ".join((notes or "").split()).strip()
    if not clean_notes:
        raise ValueError("Cần truyền `--notes \"<mô tả gu thẩm mỹ / bố cục / ánh sáng rút ra từ mẫu>\"` không rỗng.")

    cfg_path = project_dir / "event.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy tệp cấu hình dự án: {cfg_path}")

    clean_files = [f.strip().replace("\\", "/") for f in (files or []) if f and f.strip()]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    import kv_engine

    with kv_engine.project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        refs_block = event.get("design_references")
        if not isinstance(refs_block, dict):
            refs_block = {}
        by_cat = refs_block.get("by_category")
        if not isinstance(by_cat, dict):
            by_cat = {}
        entry = {
            "notes": clean_notes,
            "files": clean_files,
            "updated_at": now_str,
        }
        by_cat[cat] = entry
        refs_block["updated_at"] = now_str
        refs_block["by_category"] = by_cat
        event["design_references"] = refs_block
        kv_engine.atomic_write_json(cfg_path, event)
        return entry


def get_reference_prompt_snippet(event: dict, categories: tuple[str, ...]) -> str:
    """Format saved client reference moodboard cues for prompt builders without overriding brand DNA."""
    refs_block = event.get("design_references")
    if not isinstance(refs_block, dict):
        return ""
    by_cat = refs_block.get("by_category")
    if not isinstance(by_cat, dict):
        return ""
    snippets: list[str] = []
    seen_notes: set[str] = set()
    for cat in categories:
        rec = by_cat.get(cat)
        if not isinstance(rec, dict):
            continue
        note = " ".join(str(rec.get("notes") or "").split()).strip()
        if note and note not in seen_notes:
            seen_notes.add(note)
            snippets.append(f"[{cat}] {note}")
    if not snippets:
        return ""
    return (
        "Client reference moodboard cues (match composition density, lighting craft, and material polish while "
        "keeping metaphor, brand colors, and copy 100% original to the client DNA): "
        + "; ".join(snippets)
        + ". "
    )
