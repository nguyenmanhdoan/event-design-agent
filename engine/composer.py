"""Adaptive Master KV & Event Collateral HTML/CSS Composer.

Generates crisp, print-ready and screen-ready HTML from a single event.json
(Single Source of Truth) across all Event Agency & POSM ratio classes:
- ultra_wide (LED 8x4m, 12x4m, Backdrop 6x3m)
- wide (Backdrop 4x2.5m, Holding Slide 16:9, Invitation A5, Certificate A4)
- tall_vertical (Standee 60x160cm, Roll-up 80x200cm — top 2/3 focus)
- portrait (E-invitation 4:5, Table Tent A5, Directional Sign)
- standard (Social 1:1, Welcome Gate)
- hashtag (Die-cut handheld photo prop)
- round (Circular wobbler)
- badge (VIP / Delegate lanyard badge with QR & punch-hole clearance)
- speaker_slide (16:9 speaker intro slide)
- voucher (Lucky draw / voucher with tear-off stub)
"""

from __future__ import annotations

import base64
import html
import io
import os
from pathlib import Path

import qrcode
import qrcode.image.svg


def launch_chromium(playwright):
    return playwright.chromium.launch(channel=os.environ.get("EDA_CHROMIUM_CHANNEL") or None)


THEMES = {
    "luxury_gala": {
        "bg": "#0A0D18",
        "bg_alt": "#13182B",
        "primary": "#D4AF37",
        "accent": "#F6E27F",
        "text": "#F8FAFC",
        "muted": "#CBD5E1",
        "surface": "rgba(255,255,255,0.06)",
        "border": "rgba(212,175,55,0.45)",
        "font_heading": "Playfair Display",
        "font_body": "Be Vietnam Pro",
        "glow_1": "radial-gradient(circle at 20% 20%, rgba(212,175,55,0.22), transparent 55%)",
        "glow_2": "radial-gradient(circle at 82% 75%, rgba(56,189,248,0.14), transparent 55%)",
    },
    "corporate_tech": {
        "bg": "#060B19",
        "bg_alt": "#0F172A",
        "primary": "#38BDF8",
        "accent": "#818CF8",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "surface": "rgba(15,23,42,0.72)",
        "border": "rgba(56,189,248,0.38)",
        "font_heading": "Montserrat",
        "font_body": "Be Vietnam Pro",
        "glow_1": "radial-gradient(circle at 18% 25%, rgba(56,189,248,0.26), transparent 52%)",
        "glow_2": "radial-gradient(circle at 84% 78%, rgba(129,140,248,0.24), transparent 52%)",
    },
    "real_estate_grand": {
        "bg": "#1A0B0E",
        "bg_alt": "#2B1116",
        "primary": "#E5B85B",
        "accent": "#F5D08A",
        "text": "#FFFBF0",
        "muted": "#E2D2C0",
        "surface": "rgba(229,184,91,0.09)",
        "border": "rgba(229,184,91,0.50)",
        "font_heading": "Playfair Display",
        "font_body": "Be Vietnam Pro",
        "glow_1": "radial-gradient(circle at 50% 18%, rgba(229,184,91,0.28), transparent 58%)",
        "glow_2": "radial-gradient(circle at 85% 85%, rgba(185,28,28,0.24), transparent 55%)",
    },
    "fmcg_festival": {
        "bg": "#13072E",
        "bg_alt": "#220B4E",
        "primary": "#FF4D8D",
        "accent": "#FFD166",
        "text": "#FFFFFF",
        "muted": "#E9D5FF",
        "surface": "rgba(255,255,255,0.09)",
        "border": "rgba(255,209,102,0.55)",
        "font_heading": "Montserrat",
        "font_body": "Be Vietnam Pro",
        "glow_1": "radial-gradient(circle at 15% 20%, rgba(255,77,141,0.34), transparent 52%)",
        "glow_2": "radial-gradient(circle at 85% 80%, rgba(255,209,102,0.28), transparent 52%)",
    },
    "medical_summit": {
        "bg": "#F4F8FB",
        "bg_alt": "#E6F0F8",
        "primary": "#0369A1",
        "accent": "#0D9488",
        "text": "#0F172A",
        "muted": "#475569",
        "surface": "rgba(255,255,255,0.88)",
        "border": "rgba(3,105,161,0.28)",
        "font_heading": "Montserrat",
        "font_body": "Be Vietnam Pro",
        "glow_1": "radial-gradient(circle at 85% 15%, rgba(13,148,136,0.14), transparent 50%)",
        "glow_2": "radial-gradient(circle at 10% 85%, rgba(3,105,161,0.12), transparent 50%)",
    },
}


def make_qr_svg(data: str, fill: str = "#0F172A") -> str:
    """Return crisp inline vector SVG QR code (never blurs in print PDF)."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode("utf-8")
    svg = svg.replace('fill="#000000"', f'fill="{fill}"')
    svg = svg.replace("<svg ", '<svg style="width:100%;height:100%;display:block" ')
    return svg


def file_to_data_uri(path_str: str | None, project_dir: Path) -> str | None:
    if not path_str:
        return None
    if path_str.startswith(("http://", "https://", "data:")):
        return path_str
    p = Path(path_str)
    if not p.is_absolute():
        p = project_dir / p
    if not p.exists():
        return None
    ext = p.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}.get(ext, "image/png")
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def resolve_theme(event: dict) -> dict:
    base = dict(THEMES.get(event.get("theme", "corporate_tech"), THEMES["corporate_tech"]))
    brand = event.get("brand") or {}
    colors = brand.get("colors") or {}
    for k in ("bg", "bg_alt", "primary", "accent", "text", "muted"):
        if colors.get(k):
            base[k] = colors[k]
    fonts = brand.get("fonts") or {}
    if fonts.get("heading"):
        base["font_heading"] = fonts["heading"]
    if fonts.get("body"):
        base["font_body"] = fonts["body"]
    return base


def _google_fonts_link(theme: dict) -> str:
    fams = []
    for f in dict.fromkeys([theme["font_heading"], theme["font_body"]]):
        q = f.replace(" ", "+")
        fams.append(f"family={q}:wght@400;500;600;700;800;900")
    return f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{"&".join(fams)}&display=swap">'


def _render_logo(event: dict, project_dir: Path, max_h_px: float) -> str:
    brand = event.get("brand") or {}
    uri = file_to_data_uri(brand.get("logo"), project_dir)
    if uri:
        return f'<img class="brand-logo" src="{uri}" style="max-height:{max_h_px:.0f}px;max-width:100%;object-fit:contain;" alt="Logo">'
    name = html.escape(brand.get("name") or "EVENT AGENCY")
    return f'<div class="brand-wordmark" style="font-size:{max(14, max_h_px * 0.48):.0f}px">{name}</div>'


def _render_sponsors(event: dict, project_dir: Path, compact: bool = False) -> str:
    sponsors = event.get("sponsors") or []
    if not sponsors:
        return ""
    tier_blocks = []
    for group in sponsors:
        tier = html.escape(group.get("tier", "ĐỐI TÁC"))
        items = group.get("items") or []
        if not items:
            continue
        chips = []
        for it in items:
            if isinstance(it, dict):
                uri = file_to_data_uri(it.get("logo"), project_dir)
                label = html.escape(it.get("name", ""))
                if uri:
                    chips.append(f'<img class="sp-logo" src="{uri}" alt="{label}">')
                else:
                    chips.append(f'<span class="sp-chip">{label}</span>')
            else:
                chips.append(f'<span class="sp-chip">{html.escape(str(it))}</span>')
        tier_blocks.append(
            f'<div class="sp-group"><span class="sp-tier">{tier}</span><div class="sp-list">{"".join(chips)}</div></div>'
        )
    cls = "sponsor-bar compact" if compact else "sponsor-bar"
    return f'<div class="{cls}" data-qa="sponsors">{"".join(tier_blocks)}</div>'


def _bg_layer_html(event: dict, project_dir: Path, theme: dict) -> str:
    kv = event.get("master_kv") or {}
    bg_uri = file_to_data_uri(kv.get("background_image"), project_dir)
    if bg_uri:
        overlay = kv.get("overlay", "rgba(6, 11, 25, 0.56)")
        return (
            f'<div class="bg-img" style="background-image:url(\'{bg_uri}\')"></div>'
            f'<div class="bg-overlay" style="background:{overlay}"></div>'
        )
    return (
        f'<div class="bg-grad" style="background:linear-gradient(135deg, {theme["bg"]} 0%, {theme["bg_alt"]} 100%)"></div>'
        f'<div class="bg-glow" style="background:{theme["glow_1"]}"></div>'
        f'<div class="bg-glow" style="background:{theme["glow_2"]}"></div>'
        '<div class="bg-grid"></div>'
    )


DEFAULT_GALA_BANNER_PRESETS = {
    "led_main_8x4",
    "led_wide_12x4",
    "backdrop_6x3",
    "backdrop_4x2_5",
    "holding_slide_16x9",
}


def should_include_gala_lockup(event: dict, preset_key: str, kv_variant: str = "auto") -> bool:
    """Decide whether to render Master KV (KV + Slogan) or Gala Banner KV (KV + Slogan + Gala Dinner).

    Enforces that explicit `--kv-variant` overrides cannot emit a variant that was not approved at Gate 1.
    """
    v = (kv_variant or "auto").strip().lower()
    if v not in ("auto", "master", "gala"):
        raise ValueError("`kv_variant` chỉ nhận: auto, master, gala")

    kv = event.get("master_kv") or {}
    mode = (kv.get("kv_variant_mode") or "").strip().lower()
    has_gala_cfg = bool(kv.get("gala_lockup_image")) or bool((kv.get("gala_title") or "").strip())

    if mode == "master_only":
        allowed = {"master"}
    elif mode == "gala_only":
        allowed = {"gala"}
    elif mode == "both" or has_gala_cfg:
        allowed = {"master", "gala"}
    else:
        allowed = {"master"}

    if v == "master":
        if "master" not in allowed:
            raise PermissionError(
                "[GATE 2 CHẶN] Biến thể `master` chưa được trình duyệt tại Gate 1 (chế độ đã duyệt chỉ cho phép: gala)."
            )
        return False
    if v == "gala":
        if "gala" not in allowed:
            raise PermissionError(
                "[GATE 2 CHẶN] Biến thể `gala` chưa được trình duyệt tại Gate 1 (chế độ đã duyệt chỉ cho phép: master)."
            )
        return True

    if mode == "master_only":
        return False
    if mode == "gala_only":
        return True
    if not (mode == "both" or has_gala_cfg):
        return False
    custom_presets = kv.get("gala_presets")
    gala_set = set(custom_presets) if isinstance(custom_presets, list) and custom_presets else DEFAULT_GALA_BANNER_PRESETS
    return preset_key in gala_set


def _gala_emblem_html(event: dict, project_dir: Path, title_px: float, align: str = "left") -> str:
    kv = event.get("master_kv") or {}
    gala_uri = file_to_data_uri(kv.get("gala_lockup_image"), project_dir)
    gala_label = html.escape((kv.get("gala_title") or "GALA DINNER").strip() or "GALA DINNER")
    if gala_uri:
        return (
            f'<div class="kv-gala-wrap align-{align}" data-kv-variant="gala">'
            f'<img class="kv-gala-img" src="{gala_uri}" style="max-width:78%;max-height:{max(44, title_px * 1.15):.0f}px;object-fit:contain;" alt="{gala_label}">'
            f"</div>"
        )
    return (
        f'<div class="kv-gala-wrap align-{align}" data-kv-variant="gala">'
        f'<div class="kv-gala-emblem" style="font-size:{max(18, title_px * 0.46):.0f}px">'
        f'<span class="kv-gala-spark">✦</span><span>{gala_label}</span><span class="kv-gala-spark">✦</span>'
        f"</div></div>"
    )


def _kv_lockup_html(
    event: dict,
    project_dir: Path,
    title_px: float,
    sub_px: float,
    align: str = "left",
    include_gala: bool = False,
) -> str:
    kv = event.get("master_kv") or {}
    slogan_uri = file_to_data_uri(kv.get("slogan_lockup_image"), project_dir)
    lockup_uri = file_to_data_uri(kv.get("lockup_image"), project_dir)
    ev = event.get("event") or {}
    kicker = html.escape(ev.get("kicker") or "")
    title = html.escape(ev.get("name") or "TÊN SỰ KIỆN")
    tagline = html.escape(ev.get("tagline") or "")
    gala_block = _gala_emblem_html(event, project_dir, title_px, align=align) if include_gala else ""

    if slogan_uri:
        kicker_html = f'<div class="kv-kicker" style="font-size:{max(12, sub_px * 0.72):.0f}px">{kicker}</div>' if kicker else ""
        return (
            f'<div class="kv-lockup align-{align}" data-qa="title" data-locked="1" data-kv-variant="{"gala" if include_gala else "master"}">'
            f'{kicker_html}'
            f'<img class="kv-slogan-img" src="{slogan_uri}" style="max-width:100%;max-height:{title_px * 2.8:.0f}px;object-fit:contain" alt="{tagline or title}">'
            f'{gala_block}'
            f"</div>"
        )
    if lockup_uri:
        return (
            f'<div class="kv-lockup align-{align}" data-qa="title" data-locked="1" data-kv-variant="{"gala" if include_gala else "master"}">'
            f'<img src="{lockup_uri}" style="max-width:100%;max-height:{title_px * 3.2:.0f}px;object-fit:contain">'
            + (f'<p class="kv-tagline" style="font-size:{sub_px:.0f}px">{tagline}</p>' if tagline else "")
            + gala_block
            + "</div>"
        )
    kicker_html = f'<div class="kv-kicker" style="font-size:{max(12, sub_px * 0.72):.0f}px">{kicker}</div>' if kicker else ""
    tagline_html = f'<p class="kv-tagline" style="font-size:{sub_px:.0f}px">{tagline}</p>' if tagline else ""
    return (
        f'<div class="kv-lockup align-{align}" data-kv-variant="{"gala" if include_gala else "master"}">'
        f'{kicker_html}'
        f'<h1 class="kv-title fit" data-qa="title" data-locked="1" style="font-size:{title_px:.0f}px">{title}</h1>'
        f'{tagline_html}'
        f'{gala_block}'
        f'</div>'
    )


def _meta_pills_html(event: dict, font_px: float, align: str = "left") -> str:
    ev = event.get("event") or {}
    parts = []
    if ev.get("date"):
        parts.append(f'<div class="meta-item" data-qa="date" data-locked="1"><span class="meta-dot"></span><span>{html.escape(ev["date"])}</span></div>')
    if ev.get("time"):
        parts.append(f'<div class="meta-item"><span class="meta-dot"></span><span>{html.escape(ev["time"])}</span></div>')
    if ev.get("venue"):
        parts.append(f'<div class="meta-item" data-qa="venue" data-locked="1"><span class="meta-dot"></span><span>{html.escape(ev["venue"])}</span></div>')
    return f'<div class="meta-row align-{align}" style="font-size:{font_px:.0f}px">{"".join(parts)}</div>'


def _base_css(theme: dict, w: int, h: int, is_print: bool) -> str:
    page_rule = f"@page {{ size: {w}px {h}px; margin: 0; }}" if is_print else f"@page {{ size: {w}px {h}px; margin: 0; }}"
    return f"""
{page_rule}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{
  width: {w}px; height: {h}px; overflow: hidden;
  font-family: '{theme["font_body"]}', sans-serif;
  color: {theme["text"]};
  background: {theme["bg"]};
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
.canvas {{
  position: relative; width: {w}px; height: {h}px; overflow: hidden;
}}
.bg-img, .bg-grad, .bg-glow, .bg-overlay, .bg-grid {{
  position: absolute; inset: 0;
}}
.bg-img {{ background-size: cover; background-position: center; }}
.bg-grid {{
  background-image: linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px);
  background-size: {max(28, w // 28)}px {max(28, w // 28)}px;
}}
.safe-stage {{
  position: relative; z-index: 5; width: 100%; height: 100%;
  display: flex; flex-direction: column; justify-content: space-between;
}}
.brand-wordmark {{
  font-family: '{theme["font_heading"]}', sans-serif;
  font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase;
  color: {theme["primary"]};
}}
.kv-kicker {{
  display: inline-block; padding: 0.35em 0.9em; border-radius: 999px;
  border: 1px solid {theme["border"]}; background: {theme["surface"]};
  color: {theme["accent"]}; font-weight: 700; letter-spacing: 0.14em;
  text-transform: uppercase; margin-bottom: 0.8em;
}}
.kv-title {{
  font-family: '{theme["font_heading"]}', sans-serif;
  font-weight: 900; line-height: 1.08; letter-spacing: -0.02em;
  color: {theme["text"]};
  text-shadow: 0 6px 28px rgba(0,0,0,0.35);
}}
.kv-tagline {{
  margin-top: 0.65em; line-height: 1.4; color: {theme["muted"]}; font-weight: 500;
}}
.kv-slogan-img {{
  display: block; filter: drop-shadow(0 10px 26px rgba(0,0,0,0.42));
}}
.kv-gala-wrap {{
  margin-top: 0.75em; display: flex; width: 100%;
}}
.kv-gala-img {{
  display: block; filter: drop-shadow(0 8px 22px rgba(255,245,200,0.35));
}}
.kv-gala-emblem {{
  display: inline-flex; align-items: center; gap: 0.55em;
  padding: 0.28em 1.05em; border-radius: 999px;
  font-family: '{theme["font_heading"]}', sans-serif;
  font-weight: 900; letter-spacing: 0.22em; text-transform: uppercase;
  background: linear-gradient(135deg, rgba(255,252,240,0.96) 0%, rgba(252,231,158,0.96) 52%, rgba(255,248,220,0.98) 100%);
  color: #3D2806;
  border: 1.5px solid rgba(255,255,255,0.88);
  box-shadow: 0 10px 30px rgba(246,226,127,0.38), inset 0 1px 0 rgba(255,255,255,0.95);
}}
.kv-gala-spark {{
  color: {theme["primary"]}; font-size: 0.78em;
}}
.align-center {{ text-align: center; align-items: center; justify-content: center; }}
.align-left {{ text-align: left; align-items: flex-start; justify-content: flex-start; }}
.meta-row {{
  display: flex; flex-wrap: wrap; gap: 0.55em 1.2em; font-weight: 600; color: {theme["text"]};
}}
.meta-item {{
  display: inline-flex; align-items: center; gap: 0.45em;
  padding: 0.35em 0.8em; border-radius: 999px;
  background: {theme["surface"]}; border: 1px solid {theme["border"]};
}}
.meta-dot {{
  width: 0.45em; height: 0.45em; border-radius: 50%; background: {theme["primary"]}; flex: none;
}}
.sponsor-bar {{
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 12px 24px; padding: 12px 18px; border-radius: 14px;
  background: {theme["surface"]}; border: 1px solid {theme["border"]};
}}
.sponsor-bar.compact {{ padding: 8px 12px; gap: 8px 14px; }}
.sp-group {{ display: flex; align-items: center; gap: 10px; }}
.sp-tier {{
  font-size: 11px; font-weight: 700; letter-spacing: 0.1em;
  text-transform: uppercase; color: {theme["accent"]}; white-space: nowrap;
}}
.sp-list {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
.sp-chip {{
  font-size: 13px; font-weight: 700; padding: 4px 10px; border-radius: 6px;
  background: rgba(255,255,255,0.08); color: {theme["text"]}; white-space: nowrap;
}}
.sp-logo {{ height: 24px; max-width: 90px; object-fit: contain; }}
.accent-bar {{
  width: 64px; height: 4px; border-radius: 4px;
  background: linear-gradient(90deg, {theme["primary"]}, {theme["accent"]});
}}
.qr-card {{
  background: #FFFFFF; padding: 8px; border-radius: 10px;
  display: inline-flex; flex-direction: column; align-items: center; gap: 4px;
  color: #0F172A; font-weight: 700;
}}
.hero-art-ring {{
  position: absolute; border-radius: 50%; border: 1px solid {theme["border"]};
  pointer-events: none; opacity: 0.45;
}}
"""


def compose_item_html(
    event: dict,
    preset_key: str,
    preset: dict,
    project_dir: Path,
    item_override: dict | None = None,
    kv_variant: str = "auto",
) -> str:
    """Compose an adaptive HTML document for a single event preset."""
    theme = resolve_theme(event)
    w, h = preset["w"], preset["h"]
    sx, sy, sw, sh = preset["safe"]
    pad_l, pad_t = round(w * sx), round(h * sy)
    pad_r, pad_b = round(w * (1 - sx - sw)), round(h * (1 - sy - sh))
    rc = preset["ratio_class"]
    ev = event.get("event") or {}
    min_dim = min(w, h)
    ov = item_override or {}
    include_gala = should_include_gala_lockup(event, preset_key, kv_variant=kv_variant)

    bg_html = _bg_layer_html(event, project_dir, theme)
    qr_url = ev.get("registration_url") or ev.get("website") or ""
    qr_svg = make_qr_svg(qr_url) if qr_url else ""

    if rc == "ultra_wide":
        # LED 8x4m, 12x4m, Backdrop 6x3m — keep bottom 18-22% clear for podium/guests
        extra_bottom = round(h * 0.14)
        body = f"""
        <div class="safe-stage" style="padding:{pad_t}px {pad_r}px {pad_b + extra_bottom}px {pad_l}px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            {_render_logo(event, project_dir, min_dim * 0.09)}
            {_meta_pills_html(event, max(16, min_dim * 0.024), 'left')}
          </div>
          <div style="max-width:78%;margin:auto 0;">
            {_kv_lockup_html(event, project_dir, min_dim * 0.095, min_dim * 0.032, 'left', include_gala=include_gala)}
          </div>
          {_render_sponsors(event, project_dir, compact=False)}
        </div>
        <div class="hero-art-ring" style="width:{min_dim*0.95:.0f}px;height:{min_dim*0.95:.0f}px;right:-{min_dim*0.2:.0f}px;top:-{min_dim*0.12:.0f}px;"></div>
        <div class="hero-art-ring" style="width:{min_dim*0.65:.0f}px;height:{min_dim*0.65:.0f}px;right:{min_dim*0.02:.0f}px;top:{min_dim*0.06:.0f}px;"></div>
        """
    elif rc == "tall_vertical":
        # Standee 60x160cm, Roll-up 80x200cm — keep primary message in top 68%
        extra_bottom = round(h * 0.14)
        qr_block = (
            f'<div style="display:flex;align-items:center;gap:14px;background:{theme["surface"]};border:1px solid {theme["border"]};padding:12px 16px;border-radius:14px;">'
            f'<div class="qr-card" style="width:{round(w*0.20)}px;height:{round(w*0.20)}px;">{qr_svg}</div>'
            f'<div style="font-size:{max(14, w*0.026):.0f}px;line-height:1.35;"><strong>Quét mã Check-in</strong><br><span style="color:{theme["muted"]}">{html.escape(ev.get("cta_note", "Nhận lịch trình & quà tặng"))}</span></div>'
            f'</div>'
            if qr_svg else ""
        )
        body = f"""
        <div class="safe-stage" style="padding:{pad_t}px {pad_r}px {pad_b + extra_bottom}px {pad_l}px;gap:{round(h*0.025)}px;">
          <div style="display:flex;justify-content:center;">{_render_logo(event, project_dir, w * 0.14)}</div>
          <div style="display:flex;flex-direction:column;align-items:center;gap:{round(h*0.02)}px;margin-top:{round(h*0.03)}px;">
            {_kv_lockup_html(event, project_dir, w * 0.115, w * 0.038, 'center', include_gala=include_gala)}
            <div class="accent-bar"></div>
            {_meta_pills_html(event, max(15, w * 0.028), 'center')}
          </div>
          <div style="margin-top:auto;display:flex;flex-direction:column;gap:14px;">
            {qr_block}
            {_render_sponsors(event, project_dir, compact=True)}
          </div>
        </div>
        """
    elif rc == "hashtag":
        # Die-cut handheld photo prop (30x15cm)
        tag = html.escape(ov.get("hashtag") or ev.get("hashtag") or f"#{ev.get('short_code', 'EVENT2026')}")
        sub = html.escape(ov.get("sub") or ev.get("name") or "")
        body = f"""
        <div class="safe-stage align-center" style="padding:{pad_t}px {pad_r}px {pad_b}px {pad_l}px;justify-content:center;gap:{round(h*0.06)}px;">
          <div style="font-size:{max(14, h*0.09):.0f}px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:{theme["accent"]};">{sub}</div>
          <div class="kv-title fit" data-qa="title" style="font-size:{h*0.26:.0f}px;color:{theme["text"]};">{tag}</div>
          <div class="accent-bar" style="width:120px;height:6px;"></div>
        </div>
        """
    elif rc == "round":
        # Circular wobbler
        promo = html.escape(ov.get("headline") or ev.get("short_name") or ev.get("name") or "SPECIAL EVENT")
        sub = html.escape(ev.get("date") or "")
        body = f"""
        <div class="safe-stage align-center" style="padding:{round(w*0.16)}px;justify-content:center;gap:{round(h*0.04)}px;">
          {_render_logo(event, project_dir, h * 0.10)}
          <div class="kv-title fit" data-qa="title" style="font-size:{h*0.12:.0f}px;">{promo}</div>
          <div class="accent-bar"></div>
          <div style="font-size:{h*0.06:.0f}px;font-weight:700;color:{theme["accent"]};">{sub}</div>
        </div>
        """
    elif rc == "voucher":
        # Lucky draw / Voucher with right tear-off stub (72% / 28%)
        serial = html.escape(str(ov.get("serial") or "NO. 0001"))
        vtitle = html.escape(ov.get("voucher_title") or "PHIẾU BỐC THĂM MAY MẮN")
        body = f"""
        <div class="safe-stage" style="flex-direction:row;padding:{pad_t}px {pad_r}px {pad_b}px {pad_l}px;">
          <div style="width:71%;padding-right:{round(w*0.03)}px;display:flex;flex-direction:column;justify-content:space-between;gap:8px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
              {_render_logo(event, project_dir, h * 0.10)}
              <span style="font-size:{h*0.044:.0f}px;font-weight:800;color:{theme["accent"]};letter-spacing:0.1em;white-space:nowrap;">{vtitle}</span>
            </div>
            {_kv_lockup_html(event, project_dir, h * 0.112, h * 0.044, 'left', include_gala=include_gala)}
            {_meta_pills_html(event, max(11, h * 0.036), 'left')}
          </div>
          <div style="width:29%;padding-left:{round(w*0.03)}px;border-left:2px dashed {theme["border"]};display:flex;flex-direction:column;justify-content:space-between;align-items:center;text-align:center;">
            <div style="font-size:{h*0.042:.0f}px;font-weight:700;color:{theme["muted"]};text-transform:uppercase;letter-spacing:0.1em;">CUỐNG LƯU BTC</div>
            <div style="font-family:'{theme["font_heading"]}',sans-serif;font-size:{h*0.105:.0f}px;font-weight:900;color:{theme["primary"]};line-height:1.05;">{serial}</div>
            <div class="qr-card" style="width:{round(h*0.36)}px;height:{round(h*0.36)}px;padding:6px;">{make_qr_svg(f"{ev.get('short_code','EV')}-{serial}")}</div>
            <div style="font-size:{h*0.034:.0f}px;color:{theme["muted"]};">Giữ cuống để đối chiếu</div>
          </div>
        </div>
        """
    elif rc == "badge":
        # VIP / Delegate Badge (90x130mm) — top 14mm reserved for lanyard punch hole
        guest_name = html.escape(ov.get("name") or "NGUYỄN MINH ĐOÀN")
        guest_title = html.escape(ov.get("title") or "Giám đốc Điều hành")
        guest_org = html.escape(ov.get("company") or "Đối tác Chiến lược")
        role_label = html.escape(ov.get("role") or "VIP GUEST")
        qr_payload = ov.get("qr_data") or f"{ev.get('short_code','EV')}|{guest_name}|{role_label}"
        top_hole_clear = round(h * 0.12)
        body = f"""
        <div class="safe-stage" style="padding:{pad_t + top_hole_clear}px {pad_r}px {pad_b}px {pad_l}px;align-items:center;text-align:center;gap:{round(h*0.022)}px;">
          <div style="display:flex;flex-direction:column;align-items:center;gap:6px;">
            {_render_logo(event, project_dir, h * 0.055)}
            <div style="font-size:{h*0.022:.0f}px;font-weight:700;letter-spacing:0.08em;color:{theme["muted"]};text-transform:uppercase;">{html.escape(ev.get("name",""))}</div>
          </div>
          <div style="padding:0.35em 1.2em;border-radius:999px;background:{theme["primary"]};color:#0A0D18;font-weight:900;font-size:{h*0.028:.0f}px;letter-spacing:0.14em;text-transform:uppercase;">
            {role_label}
          </div>
          <div style="width:100%;padding:{round(h*0.03)}px {round(w*0.04)}px;border-radius:16px;background:{theme["surface"]};border:1px solid {theme["border"]};display:flex;flex-direction:column;gap:6px;">
            <div class="kv-title fit" data-qa="guest_name" style="font-size:{w*0.085:.0f}px;line-height:1.15;">{guest_name}</div>
            <div style="font-size:{w*0.044:.0f}px;font-weight:600;color:{theme["accent"]};">{guest_title}</div>
            <div style="font-size:{w*0.040:.0f}px;color:{theme["muted"]};">{guest_org}</div>
          </div>
          <div style="margin-top:auto;display:flex;flex-direction:column;align-items:center;gap:8px;">
            <div class="qr-card" style="width:{round(w*0.30)}px;height:{round(w*0.30)}px;padding:6px;">{make_qr_svg(qr_payload)}</div>
            <div style="font-size:{w*0.032:.0f}px;color:{theme["muted"]};font-weight:600;">{html.escape(ev.get("date",""))}</div>
          </div>
        </div>
        """
    elif rc == "speaker_slide":
        # 16:9 Speaker Introduction Slide
        sp_name = html.escape(ov.get("name") or "TS. TRẦN HOÀNG NAM")
        sp_title = html.escape(ov.get("title") or "Chuyên gia Chiến lược Thương hiệu")
        sp_org = html.escape(ov.get("company") or "Viện Nghiên cứu Marketing")
        sp_topic = html.escape(ov.get("topic") or "Tương lai của Trải nghiệm Khách hàng tại Sự kiện 2026")
        sp_time = html.escape(ov.get("time") or "09:30 – 10:15")
        sp_photo = file_to_data_uri(ov.get("photo"), project_dir)
        initials = "".join(p[0] for p in sp_name.split()[:2]).upper()
        avatar_html = (
            f'<img src="{sp_photo}" style="width:100%;height:100%;object-fit:cover;object-position:center top;">'
            if sp_photo
            else f'<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;font-family:\'{theme["font_heading"]}\',sans-serif;font-size:{h*0.14:.0f}px;font-weight:800;color:{theme["primary"]};background:{theme["surface"]};">{initials}</div>'
        )
        body = f"""
        <div class="safe-stage" style="padding:{pad_t}px {pad_r}px {pad_b}px {pad_l}px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            {_render_logo(event, project_dir, h * 0.06)}
            <div class="meta-item" style="font-size:{h*0.022:.0f}px;"><span class="meta-dot"></span><span>DIỄN GIẢ · {sp_time}</span></div>
          </div>
          <div style="display:grid;grid-template-columns:36% 1fr;gap:{round(w*0.045)}px;align-items:center;margin:auto 0;">
            <div style="aspect-ratio:4/5;width:100%;border-radius:24px;overflow:hidden;border:2px solid {theme["border"]};box-shadow:0 24px 60px rgba(0,0,0,0.45);">
              {avatar_html}
            </div>
            <div style="display:flex;flex-direction:column;gap:{round(h*0.024)}px;">
              <div class="kv-kicker" style="font-size:{h*0.020:.0f}px;align-self:flex-start;margin:0;">KEYNOTE SPEAKER</div>
              <div class="kv-title fit" data-qa="speaker_name" style="font-size:{h*0.072:.0f}px;">{sp_name}</div>
              <div style="font-size:{h*0.030:.0f}px;font-weight:600;color:{theme["accent"]};">{sp_title} · {sp_org}</div>
              <div class="accent-bar"></div>
              <div style="padding:{round(h*0.03)}px;border-radius:16px;background:{theme["surface"]};border:1px solid {theme["border"]};">
                <div style="font-size:{h*0.018:.0f}px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:{theme["muted"]};margin-bottom:8px;">CHỦ ĐỀ TRÌNH BÀY</div>
                <div style="font-size:{h*0.034:.0f}px;font-weight:700;line-height:1.35;color:{theme["text"]};">{sp_topic}</div>
              </div>
            </div>
          </div>
          {_render_sponsors(event, project_dir, compact=True)}
        </div>
        """
    elif rc == "portrait":
        # E-invitation 4:5, Table Tent A5, Directional Sign
        qr_block = (
            f'<div style="display:flex;align-items:center;justify-content:space-between;gap:14px;background:{theme["surface"]};border:1px solid {theme["border"]};padding:12px 16px;border-radius:14px;">'
            f'<div style="font-size:{max(14, w*0.024):.0f}px;line-height:1.4;"><strong>Xác nhận tham dự</strong><br><span style="color:{theme["muted"]}">{html.escape(ev.get("cta_note", "Quét mã QR để nhận vé điện tử"))}</span></div>'
            f'<div class="qr-card" style="width:{round(w*0.16)}px;height:{round(w*0.16)}px;flex:none;">{qr_svg}</div>'
            f'</div>'
            if qr_svg else ""
        )
        body = f"""
        <div class="safe-stage" style="padding:{pad_t}px {pad_r}px {pad_b}px {pad_l}px;gap:{round(h*0.025)}px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            {_render_logo(event, project_dir, h * 0.055)}
            <span style="font-size:{max(12, w*0.020):.0f}px;font-weight:700;color:{theme["accent"]};letter-spacing:0.12em;text-transform:uppercase;">{html.escape(ev.get("short_code",""))}</span>
          </div>
          <div style="margin:auto 0;display:flex;flex-direction:column;gap:{round(h*0.024)}px;">
            {_kv_lockup_html(event, project_dir, w * 0.088, w * 0.032, 'left', include_gala=include_gala)}
            <div class="accent-bar"></div>
            {_meta_pills_html(event, max(14, w * 0.024), 'left')}
          </div>
          <div style="display:flex;flex-direction:column;gap:12px;">
            {qr_block}
            {_render_sponsors(event, project_dir, compact=True)}
          </div>
        </div>
        """
    else:
        # wide & standard: Backdrop 4x2.5m, Invitation A5, Holding Slide 16:9, Social 1:1
        is_backdrop = preset_key.startswith("backdrop")
        extra_bottom = round(h * 0.16) if is_backdrop else 0
        qr_side = (
            f'<div class="qr-card" style="width:{round(min_dim*0.19)}px;height:{round(min_dim*0.19)}px;flex:none;">{qr_svg}</div>'
            if (qr_svg and not is_backdrop) else ""
        )
        body = f"""
        <div class="safe-stage" style="padding:{pad_t}px {pad_r}px {pad_b + extra_bottom}px {pad_l}px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            {_render_logo(event, project_dir, min_dim * 0.075)}
            <span style="font-size:{max(12, min_dim*0.022):.0f}px;font-weight:700;letter-spacing:0.12em;color:{theme["accent"]};text-transform:uppercase;">{html.escape(ev.get("short_code",""))}</span>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:24px;margin:auto 0;">
            <div style="flex:1;display:flex;flex-direction:column;gap:{round(min_dim*0.028)}px;">
              {_kv_lockup_html(event, project_dir, min_dim * 0.095, min_dim * 0.032, 'left', include_gala=include_gala)}
              <div class="accent-bar"></div>
              {_meta_pills_html(event, max(14, min_dim * 0.024), 'left')}
            </div>
            {qr_side}
          </div>
          {_render_sponsors(event, project_dir, compact=(min_dim < 900))}
        </div>
        <div class="hero-art-ring" style="width:{min_dim*0.85:.0f}px;height:{min_dim*0.85:.0f}px;right:-{min_dim*0.25:.0f}px;top:-{min_dim*0.20:.0f}px;"></div>
        """

    return (
        f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
        f'{_google_fonts_link(theme)}'
        f'<style>{_base_css(theme, w, h, preset["is_print"])}</style></head>'
        f'<body><div class="canvas" id="page">{bg_html}{body}</div></body></html>'
    )
