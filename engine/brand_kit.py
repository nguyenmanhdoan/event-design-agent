"""Multi-Client Brand Kit Manager & Color Extractor for Event Agencies.

Manages reusable client Brand Kits under `<skill_root>/brands/<client-slug>/`:
- brand.json (colors, fonts, logos light/dark, style rules nen_lam / khong_lam)
- logo/ (original light & dark logos)
- auto-extract dominant HEX colors from any client logo or KV image.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from PIL import Image

import kv_engine

SKILL_ROOT = Path(__file__).resolve().parent.parent
BRANDS_DIR = SKILL_ROOT / "brands"


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "client"


def extract_colors(image_path: Path, count: int = 5) -> list[str]:
    """Extract dominant HEX palette from a logo or reference image."""
    im = Image.open(image_path).convert("RGBA")
    im.thumbnail((200, 200))
    # Drop fully transparent pixels
    pixels = [px[:3] for px in im.getdata() if px[3] > 200]
    if not pixels:
        pixels = list(im.convert("RGB").getdata())
    sample = Image.new("RGB", (len(pixels), 1))
    sample.putdata(pixels)
    quant = sample.quantize(colors=max(2, count), method=Image.Quantize.MEDIANCUT)
    pal = quant.getpalette()[: count * 3]
    counts = sorted(quant.getcolors() or [], reverse=True)
    hexes: list[str] = []
    for _, idx in counts[:count]:
        r, g, b = pal[idx * 3 : idx * 3 + 3]
        hx = f"#{r:02X}{g:02X}{b:02X}"
        if hx not in hexes:
            hexes.append(hx)
    return hexes


def init_brand(
    slug: str,
    name: str,
    primary: str = "#169B38",
    accent: str = "#F5D042",
    bg: str = "#062214",
    bg_alt: str = "#0A3A22",
    heading_font: str = "Montserrat",
    body_font: str = "Be Vietnam Pro",
    logo_light: str | None = None,
    logo_dark: str | None = None,
) -> Path:
    key = slugify(slug)
    bdir = BRANDS_DIR / key
    (bdir / "logo").mkdir(parents=True, exist_ok=True)

    def _copy_logo(src_str: str | None, stem: str) -> str:
        if not src_str:
            return ""
        src = Path(src_str).expanduser().resolve()
        if not src.exists():
            raise FileNotFoundError(f"Không tìm thấy file logo: {src}")
        dst = bdir / "logo" / f"{stem}{src.suffix.lower() or '.png'}"
        if src != dst.resolve():
            shutil.copy2(src, dst)
        return f"logo/{dst.name}"

    cfg = {
        "slug": key,
        "name": name,
        "colors": {
            "bg": bg,
            "bg_alt": bg_alt,
            "primary": primary,
            "accent": accent,
            "text": "#F8FAFC",
            "muted": "#CBD5E1",
        },
        "fonts": {
            "heading": heading_font,
            "body": body_font,
        },
        "logos": {
            "light_bg": _copy_logo(logo_light, "logo-light-bg"),
            "dark_bg": _copy_logo(logo_dark, "logo-dark-bg"),
        },
        "rules": {
            "nen_lam": [
                "Giữ đúng bảng màu nhận diện trên mọi ấn phẩm sự kiện & POSM",
                "Đặt logo khách hàng ở vị trí trang trọng, có khoảng thở tối thiểu 20%",
            ],
            "khong_lam": [
                "Không kéo méo tỉ lệ logo",
                "Không tự ý đổi màu nhận diện chính hoặc dùng quá 2 màu nhấn",
            ],
        },
    }
    (bdir / "brand.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return bdir


def list_brands() -> list[dict]:
    if not BRANDS_DIR.exists():
        return []
    out = []
    for f in sorted(BRANDS_DIR.glob("*/brand.json")):
        out.append(json.loads(f.read_text(encoding="utf-8")))
    return out


def load_brand(slug: str) -> tuple[dict, Path]:
    bdir = BRANDS_DIR / slugify(slug)
    cfg_path = bdir / "brand.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Chưa có Brand Kit '{slug}'. Xem danh sách bằng `eda brand list`.")
    return json.loads(cfg_path.read_text(encoding="utf-8")), bdir


def apply_brand_to_project(slug: str, project_dir: Path) -> dict:
    brand, bdir = load_brand(slug)
    cfg_path = project_dir / "event.json"
    with kv_engine.project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        assets_dir = project_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        logo_rel = ""
        for k in ("dark_bg", "light_bg"):
            rel = (brand.get("logos") or {}).get(k)
            if rel and (bdir / rel).exists():
                src = bdir / rel
                dst = assets_dir / f"brand-{src.name}"
                shutil.copy2(src, dst)
                if not logo_rel:
                    logo_rel = f"assets/{dst.name}"

        event["brand"] = {
            "slug": brand["slug"],
            "name": brand["name"],
            "logo": logo_rel or (event.get("brand") or {}).get("logo", ""),
            "colors": brand["colors"],
            "fonts": brand["fonts"],
            "rules": brand.get("rules", {}),
        }
        kv_engine.atomic_write_json(cfg_path, event)
        return event["brand"]
