"""3D Event Space Mockup Compositor & 16:9 Pitching Proposal Deck Generator.

Composites exact rendered Vietnamese event artworks (LED, Backdrop, Standee,
VIP Badge, Invitation, Hashtag, Voucher) into:
1. 3D Main Stage & LED Wall Mockup (with perspective homography, LED glow & floor reflection).
2. 3D Check-in Lobby Mockup (Backdrop 4x2.5m + paired Standees with realistic framing & shadows).
3. POSM & VIP Collateral 3D Editorial Showcase Board.
4. Client-ready 6-slide 16:9 Pitching Proposal PDF Deck.
"""

from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import os
import shutil
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from playwright.sync_api import sync_playwright

import composer
import content_lock
import kv_engine
import presets


def _find_perspective_coeffs(src_pts: list[tuple[float, float]], dst_pts: list[tuple[float, float]]) -> list[float]:
    """Compute PIL Image.Transform.PERSPECTIVE coefficients mapping dst -> src."""
    matrix = []
    for (sx, sy), (dx, dy) in zip(src_pts, dst_pts):
        matrix.append([dx, dy, 1, 0, 0, 0, -sx * dx, -sx * dy])
        matrix.append([0, 0, 0, dx, dy, 1, -sy * dx, -sy * dy])
    A = np.array(matrix, dtype=np.float64)
    B = np.array([v for pt in src_pts for v in pt], dtype=np.float64)
    res = np.linalg.solve(A, B)
    return res.tolist()


def warp_artwork_onto_scene(
    scene: Image.Image,
    artwork: Image.Image,
    quad_rel: list[tuple[float, float]],
    add_glow: bool = False,
    add_floor_reflection: bool = False,
    brightness: float = 1.0,
) -> Image.Image:
    """Warp rectangular artwork onto 4 normalized corners [(x,y) TL, TR, BR, BL] of scene."""
    base = scene.convert("RGBA")
    sw, sh = base.size
    art = artwork.convert("RGBA")
    if brightness != 1.0:
        art = ImageEnhance.Brightness(art).enhance(brightness)
    aw, ah = art.size

    dst_pts = [(x * sw, y * sh) for (x, y) in quad_rel]
    src_pts = [(0.0, 0.0), (float(aw), 0.0), (float(aw), float(ah)), (0.0, float(ah))]
    coeffs = _find_perspective_coeffs(src_pts, dst_pts)

    warped = art.transform((sw, sh), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

    if add_glow:
        glow = warped.filter(ImageFilter.GaussianBlur(radius=max(10, sw // 65)))
        glow_r, glow_g, glow_b, glow_a = glow.split()
        glow_a = glow_a.point(lambda a: int(a * 0.45))
        base = Image.alpha_composite(base, Image.merge("RGBA", (glow_r, glow_g, glow_b, glow_a)))

    if add_floor_reflection:
        # Subtle glossy floor reflection directly underneath the bottom edge of the screen/backdrop
        bl_x, bl_y = dst_pts[3]
        br_x, br_y = dst_pts[2]
        top_y = (dst_pts[0][1] + dst_pts[1][1]) / 2.0
        bot_y = (bl_y + br_y) / 2.0
        refl_h = max(20.0, (bot_y - top_y) * 0.42)
        refl_dst = [
            (bl_x, bot_y + 4),
            (br_x, bot_y + 4),
            (br_x + (br_x - bl_x) * 0.04, min(sh - 1, bot_y + refl_h)),
            (bl_x - (br_x - bl_x) * 0.04, min(sh - 1, bot_y + refl_h)),
        ]
        flipped = art.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        rcoeffs = _find_perspective_coeffs(src_pts, refl_dst)
        refl = flipped.transform((sw, sh), Image.Transform.PERSPECTIVE, rcoeffs, Image.Resampling.BICUBIC)
        refl = refl.filter(ImageFilter.GaussianBlur(radius=max(6, sw // 140)))
        # Fade reflection alpha vertically
        grad = Image.new("L", (sw, sh), 0)
        gdraw = ImageDraw.Draw(grad)
        y_start = int(bot_y)
        y_end = int(min(sh, bot_y + refl_h))
        for yy in range(y_start, y_end):
            t = 1.0 - (yy - y_start) / max(1, (y_end - y_start))
            val = int(95 * (t ** 1.8))
            gdraw.line([(0, yy), (sw, yy)], fill=val)
        rr, rg, rb, ra = refl.split()
        ra = Image.fromarray(np.minimum(np.array(ra), np.array(grad)))
        base = Image.alpha_composite(base, Image.merge("RGBA", (rr, rg, rb, ra)))

    # Crisp dark bezel around the screen/wall
    bezel = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(bezel)
    bdraw.polygon(dst_pts, outline=(15, 20, 30, 235), width=max(2, sw // 420))

    base = Image.alpha_composite(base, warped)
    base = Image.alpha_composite(base, bezel)
    return base.convert("RGB")


def _place_standee(
    scene: Image.Image,
    standee_img: Image.Image,
    center_x_rel: float,
    bottom_y_rel: float,
    height_rel: float,
) -> Image.Image:
    """Composite a realistic vertical Roll-up Standee with aluminum base cassette & shadow."""
    base = scene.convert("RGBA")
    sw, sh = base.size
    st_h = round(sh * height_rel)
    st_w = round(st_h * (standee_img.width / standee_img.height))
    art = standee_img.convert("RGBA").resize((st_w, st_h), Image.Resampling.LANCZOS)

    x0 = round(sw * center_x_rel - st_w / 2)
    y0 = round(sh * bottom_y_rel - st_h)

    # Soft ground contact shadow
    shadow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.ellipse([x0 - 14, y0 + st_h - 4, x0 + st_w + 14, y0 + st_h + 18], fill=(0, 0, 0, 135))
    sdraw.rectangle([x0 - 4, y0 + 4, x0 + st_w + 8, y0 + st_h + 4], fill=(0, 0, 0, 65))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=8))
    base = Image.alpha_composite(base, shadow)

    # Subtle aluminum roll-up base cassette & top rail
    frame = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(frame)
    fdraw.rounded_rectangle([x0 - 6, y0 + st_h - 2, x0 + st_w + 6, y0 + st_h + 12], radius=4, fill=(175, 185, 200, 255), outline=(60, 70, 85, 255))
    fdraw.rectangle([x0 - 2, y0 - 4, x0 + st_w + 2, y0], fill=(160, 170, 185, 255))
    base.paste(art, (x0, y0), art)
    base = Image.alpha_composite(base, frame)
    return base.convert("RGB")


def _b64_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _media_to_data_uri(item) -> str:
    """Convert Path, `(Path, bytes)`, or raw `bytes` into a data URI without re-reading disk when bytes are provided."""
    if not item:
        return ""
    if isinstance(item, tuple) and len(item) == 2:
        p, raw = item
        if raw is None:
            return ""
        ext = (p.suffix if isinstance(p, Path) else ".png").lower().lstrip(".")
        mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
        return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")
    if isinstance(item, (bytes, bytearray)):
        return "data:image/png;base64," + base64.b64encode(bytes(item)).decode("ascii")
    if isinstance(item, Path) and item.exists():
        return _b64_uri(item)
    return ""


def build_posm_showcase(
    event: dict,
    project_dir: Path,
    artworks: dict,
    out_path: Path,
) -> Path:
    """Render a 16:9 3D-angled editorial showcase of all POSM & VIP Collateral items."""
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}

    cards = []
    specs = [
        ("invitation_a5_land", "THƯ MỜI IN A5", "Couche 300gsm · Tràn lề 3mm", "inv"),
        ("badge_vip_9x13", "THẺ ĐEO VIP + QR", "90×130mm · Bấm lỗ dây đeo", "badge"),
        ("hashtag_handheld", "HASHTAG CẦM TAY", "Formex 5mm · Bế CutContour", "hash"),
        ("voucher_dl", "PHIẾU BỐC THĂM", "210×99mm · Đường xé cuống + Số nhảy", "vouch"),
    ]
    for key, title, meta, cls in specs:
        uri = _media_to_data_uri(artworks.get(key))
        if uri:
            cards.append(
                f'<div class="item {cls}">'
                f'  <div class="card-3d"><img src="{uri}" alt="{title}"></div>'
                f'  <div class="cap"><strong>{title}</strong><span>{meta}</span></div>'
                f'</div>'
            )

    doc = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@500;700;800&family=Montserrat:wght@800;900&display=swap">
    <style>
      *{{margin:0;padding:0;box-sizing:border-box}}
      html,body{{width:1920px;height:1080px;overflow:hidden;font-family:'Be Vietnam Pro',sans-serif;color:{theme['text']};
        background:radial-gradient(circle at 20% 20%, {theme['bg_alt']}, {theme['bg']} 70%);}}
      .wrap{{width:100%;height:100%;padding:56px 72px;display:flex;flex-direction:column;justify-content:space-between;position:relative;}}
      .hdr{{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:1px solid {theme['border']};padding-bottom:20px;}}
      .kicker{{font-size:15px;font-weight:800;letter-spacing:0.18em;color:{theme['primary']};text-transform:uppercase;margin-bottom:6px;}}
      h1{{font-family:'Montserrat',sans-serif;font-size:40px;font-weight:900;}}
      .sub{{font-size:18px;color:{theme['muted']};}}
      .stage{{display:grid;grid-template-columns:1.25fr 0.72fr 1.15fr;grid-template-rows:1fr 0.82fr;gap:34px 40px;
        flex:1;padding-top:34px;align-items:center;perspective:1600px;}}
      .item{{display:flex;flex-direction:column;gap:14px;align-items:center;}}
      .inv{{grid-column:1;grid-row:1;}}
      .badge{{grid-column:2;grid-row:1 / span 2;}}
      .hash{{grid-column:3;grid-row:1;}}
      .vouch{{grid-column:1 / span 1;grid-row:2;}}
      .card-3d{{padding:10px;border-radius:16px;background:rgba(255,255,255,0.04);border:1px solid {theme['border']};
        box-shadow:0 28px 60px rgba(0,0,0,0.55);transition:transform .2s;}}
      .inv .card-3d{{transform:rotateY(9deg) rotateX(4deg);}}
      .badge .card-3d{{transform:rotateY(-4deg) rotateX(3deg);}}
      .hash .card-3d{{transform:rotateY(-9deg) rotateX(4deg);border-radius:999px;padding:14px 22px;}}
      .hash .card-3d img{{border-radius:999px;}}
      .vouch .card-3d{{transform:rotateY(7deg) rotateX(5deg);}}
      .card-3d img{{display:block;max-width:100%;max-height:360px;border-radius:8px;object-fit:contain;}}
      .badge .card-3d img{{max-height:540px;}}
      .vouch .card-3d img{{max-height:250px;}}
      .cap{{text-align:center;display:flex;flex-direction:column;gap:3px;}}
      .cap strong{{font-size:16px;letter-spacing:0.1em;color:{theme['accent']};}}
      .cap span{{font-size:14px;color:{theme['muted']};}}
    </style></head><body>
      <div class="wrap">
        <div class="hdr">
          <div>
            <div class="kicker">POSM &amp; VIP COLLATERAL SUITE</div>
            <h1>{html.escape(ev.get('name', 'EVENT PROPOSAL'))}</h1>
          </div>
          <div class="sub">Bộ ấn phẩm đồng bộ 100% từ Master KV · Sẵn sàng xuất PDF Vector Pre-press</div>
        </div>
        <div class="stage">{"".join(cards)}</div>
      </div>
    </body></html>"""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = composer.launch_chromium(pw)
        pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.set_content(doc, wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.screenshot(path=str(out_path))
        br.close()
    return out_path


def build_pitch_deck(
    event: dict,
    project_dir: Path,
    stage_3d: Path | None,
    lobby_3d: Path | None,
    posm_board: Path | None,
    kv_hero: Path | None,
    out_pdf: Path,
) -> Path:
    """Compile a 6-slide 16:9 Event Pitching Proposal PDF Deck."""
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}
    brand = event.get("brand") or {}
    deliverables = event.get("deliverables") or presets.DEFAULT_EVENT_PACK

    rows_html = []
    for k in deliverables:
        p = presets.PRESETS.get(k)
        if not p:
            continue
        dim = f"{p['mm'][0]:g}×{p['mm'][1]:g} mm" if p["is_print"] else f"{p['w']}×{p['h']} px"
        spec = f"Bleed {p['bleed_mm']:g}mm · {p['dpi']} DPI · Vector PDF" if p["is_print"] else "Digital Screen RGB"
        dl = p["dieline"].upper() if p["dieline"] != "none" else "—"
        rows_html.append(f"<tr><td><strong>{html.escape(p['name'])}</strong></td><td>{dim}</td><td>{spec}</td><td>{dl}</td></tr>")

    slides = [
        # Slide 1: Cover
        f"""<section class="slide cover">
          <div class="kicker">EVENT VISUAL &amp; POSM PITCHING PROPOSAL</div>
          <h1 class="cover-title">{html.escape(ev.get('name', 'EVENT PROPOSAL'))}</h1>
          <p class="cover-sub">{html.escape(ev.get('tagline', ''))}</p>
          <div class="meta-strip">
            <span>{html.escape(ev.get('date', ''))}</span>
            <span>{html.escape(ev.get('venue', ''))}</span>
            <span>Đơn vị đề xuất: {html.escape(brand.get('name', 'Event Agency'))}</span>
          </div>
        </section>""",
        # Slide 2: Master KV
        f"""<section class="slide">
          <div class="shdr"><span>01 · MASTER KEY VISUAL</span><h2>Định hướng Thị giác Chủ đạo (Master KV)</h2></div>
          <div class="media-box">{f'<img src="{_media_to_data_uri(kv_hero)}">' if _media_to_data_uri(kv_hero) else ''}</div>
          <div class="swatch-row">
            <div class="sw"><i style="background:{theme['bg']}"></i><span>Nền chủ đạo {theme['bg']}</span></div>
            <div class="sw"><i style="background:{theme['primary']}"></i><span>Màu nhận diện {theme['primary']}</span></div>
            <div class="sw"><i style="background:{theme['accent']}"></i><span>Màu nhấn {theme['accent']}</span></div>
            <div class="sw"><span>Typography: {theme['font_heading']} / {theme['font_body']}</span></div>
          </div>
        </section>""",
        # Slide 3: 3D Stage & LED
        f"""<section class="slide">
          <div class="shdr"><span>02 · 3D MAIN STAGE VISUALIZATION</span><h2>Phối cảnh Sân khấu Chính &amp; Màn hình LED 8×4m</h2></div>
          <div class="media-box full">{f'<img src="{_media_to_data_uri(stage_3d)}">' if _media_to_data_uri(stage_3d) else ''}</div>
        </section>""",
        # Slide 4: 3D Lobby
        f"""<section class="slide">
          <div class="shdr"><span>03 · 3D CHECK-IN FOYER &amp; POSM</span><h2>Phối cảnh Sảnh Check-in (Backdrop 4×2.5m &amp; Standee)</h2></div>
          <div class="media-box full">{f'<img src="{_media_to_data_uri(lobby_3d)}">' if _media_to_data_uri(lobby_3d) else ''}</div>
        </section>""",
        # Slide 5: POSM Showcase
        f"""<section class="slide">
          <div class="shdr"><span>04 · ON-SITE POSM &amp; VIP COLLATERAL</span><h2>Bộ Ấn phẩm Đại biểu &amp; POSM Tại điểm</h2></div>
          <div class="media-box full">{f'<img src="{_media_to_data_uri(posm_board)}">' if _media_to_data_uri(posm_board) else ''}</div>
        </section>""",
        # Slide 6: Production Specs
        f"""<section class="slide">
          <div class="shdr"><span>05 · PRODUCTION &amp; PRE-PRESS MATRIX</span><h2>Bảng Quy chuẩn Sản xuất &amp; Bàn giao Nhà in</h2></div>
          <table>
            <thead><tr><th>Hạng mục ấn phẩm</th><th>Kích thước thành phẩm</th><th>Tiêu chuẩn xuất file</th><th>Khuôn bế (Dieline)</th></tr></thead>
            <tbody>{"".join(rows_html)}</tbody>
          </table>
          <div class="foot-note">Toàn bộ ấn phẩm đồng bộ từ 1 nguồn dữ liệu duy nhất (event.json), xuất PDF Vector kèm dấu xén Crop Marks, khuôn bế CutContour và CMYK chuẩn in.</div>
        </section>""",
    ]

    doc = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;700;800&family=Montserrat:wght@800;900&display=swap">
    <style>
      @page {{ size: 1920px 1080px; margin: 0; }}
      *{{margin:0;padding:0;box-sizing:border-box}}
      html,body{{background:{theme['bg']};color:{theme['text']};font-family:'Be Vietnam Pro',sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
      .slide{{width:1920px;height:1080px;padding:64px 84px;display:flex;flex-direction:column;justify-content:space-between;
        background:radial-gradient(circle at 82% 20%, {theme['bg_alt']}, {theme['bg']} 70%);page-break-after:always;position:relative;overflow:hidden;}}
      .cover{{justify-content:center;gap:28px;}}
      .kicker{{font-size:18px;font-weight:800;letter-spacing:0.2em;color:{theme['primary']};}}
      .cover-title{{font-family:'Montserrat',sans-serif;font-size:86px;font-weight:900;line-height:1.05;max-width:85%;}}
      .cover-sub{{font-size:28px;color:{theme['muted']};max-width:72%;line-height:1.4;}}
      .meta-strip{{display:flex;gap:24px;margin-top:24px;flex-wrap:wrap;}}
      .meta-strip span{{padding:12px 22px;border-radius:999px;background:{theme['surface']};border:1px solid {theme['border']};font-size:18px;font-weight:600;}}
      .shdr{{display:flex;flex-direction:column;gap:6px;border-bottom:1px solid {theme['border']};padding-bottom:16px;}}
      .shdr span{{font-size:15px;font-weight:800;letter-spacing:0.18em;color:{theme['primary']};}}
      .shdr h2{{font-family:'Montserrat',sans-serif;font-size:38px;font-weight:900;}}
      .media-box{{flex:1;display:flex;align-items:center;justify-content:center;padding:24px 0;overflow:hidden;}}
      .media-box img{{max-width:100%;max-height:100%;border-radius:16px;border:1px solid {theme['border']};box-shadow:0 24px 60px rgba(0,0,0,0.5);object-fit:contain;}}
      .swatch-row{{display:flex;gap:28px;align-items:center;padding:16px 24px;border-radius:14px;background:{theme['surface']};border:1px solid {theme['border']};}}
      .sw{{display:flex;align-items:center;gap:12px;font-size:16px;font-weight:600;}}
      .sw i{{width:28px;height:28px;border-radius:50%;border:1px solid rgba(255,255,255,0.3);display:inline-block;}}
      table{{width:100%;border-collapse:collapse;margin-top:24px;font-size:19px;}}
      th,td{{padding:16px 20px;text-align:left;border-bottom:1px solid {theme['border']};}}
      th{{color:{theme['primary']};font-size:16px;text-transform:uppercase;letter-spacing:0.1em;}}
      .foot-note{{padding:18px 24px;border-radius:12px;background:{theme['surface']};border:1px solid {theme['border']};font-size:17px;color:{theme['muted']};}}
    </style></head><body>{"".join(slides)}</body></html>"""

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = composer.launch_chromium(pw)
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        pg.set_content(doc, wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.pdf(
            path=str(out_pdf),
            width="1920px",
            height="1080px",
            print_background=True,
            margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
        )
        br.close()
    return out_pdf


def generate_pitch_package(
    project_dir: Path,
    stage_bg_path: Path | None = None,
    lobby_bg_path: Path | None = None,
    stage_quad: list[tuple[float, float]] | None = None,
    backdrop_quad: list[tuple[float, float]] | None = None,
    kv_variant: str = "auto",
) -> dict:
    event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
    content_lock.enforce_lock(event)
    event, approved_bundle = kv_engine.materialize_approved_event(project_dir, event)
    kv_variant = kv_engine.enforce_kv_variant_allowed(event, kv_variant)
    approved_fp = approved_bundle["fingerprint"]
    ev_code = (event.get("event") or {}).get("short_code") or "EVENT"

    holding_name = f"{ev_code}-holding_slide_16x9.png"
    led_name = f"{ev_code}-led_main_8x4.png"

    def _probe_stage_dir(
        cand_root: Path,
    ) -> tuple[
        tuple[Path, bytes] | None,
        tuple[Path, bytes] | None,
        PermissionError | None,
        list[dict[str, str]],
    ]:
        cand_png = cand_root / "png"
        found_holding: tuple[Path, bytes] | None = None
        found_led: tuple[Path, bytes] | None = None
        first_err: PermissionError | None = None
        stage_skipped: list[dict[str, str]] = []
        for slot, preset_label, fname in (
            ("holding", "holding_slide_16x9", holding_name),
            ("led", "led_main_8x4", led_name),
        ):
            fpath = cand_png / fname
            if not fpath.is_file():
                continue
            try:
                res = kv_engine.load_verified_intermediate_png(
                    cand_root, fpath, approved_fp, strict_on_stale=True
                )
                if res is not None:
                    if slot == "holding":
                        found_holding = res
                    else:
                        found_led = res
            except PermissionError as err:
                stage_skipped.append({"item": preset_label, "path": str(fpath), "reason": str(err)})
                if first_err is None:
                    first_err = err
        return found_holding, found_led, first_err, stage_skipped

    holding_art: tuple[Path, bytes] | None = None
    led_art: tuple[Path, bytes] | None = None
    skipped_optional: list[dict[str, str]] = []
    if kv_variant == "auto":
        allowed = kv_engine.allowed_kv_variants(event)
        candidates = [project_dir / "output" / "adapt"] + [
            project_dir / "output" / f"adapt-{v}" for v in ("gala", "master") if v in allowed
        ]
        selected_root: Path | None = None
        last_stale_err: PermissionError | None = None
        for cand_root in candidates:
            h_art, l_art, cand_err, stage_skipped = _probe_stage_dir(cand_root)
            if h_art is not None or l_art is not None:
                selected_root = cand_root
                holding_art = h_art
                led_art = l_art
                skipped_optional.extend(stage_skipped)
                break
            if cand_err is not None and last_stale_err is None:
                last_stale_err = cand_err

        if selected_root is None:
            if last_stale_err is not None:
                raise last_stale_err
            raise FileNotFoundError(
                f"[PITCH THIẾU ĐẦU VÀO] Không tìm thấy ảnh sân khấu (holding_slide_16x9 hoặc led_main_8x4) hợp lệ "
                f"trong các thư mục được phép cho mã KV `{approved_fp[:12]}`. Hãy chạy `eda adapt <project_dir>` trước khi chạy `eda pitch`."
            )
        adapt_root = selected_root
        pitch_dir = project_dir / "output" / "pitch"
    else:
        adapt_root = project_dir / "output" / f"adapt-{kv_variant}"
        pitch_dir = project_dir / "output" / f"pitch-{kv_variant}"
        holding_art, led_art, stage_err, stage_skipped = _probe_stage_dir(adapt_root)
        if holding_art is None and led_art is None:
            if stage_err is not None:
                raise stage_err
            raise FileNotFoundError(
                f"[PITCH THIẾU ĐẦU VÀO] Không tìm thấy ảnh sân khấu (holding_slide_16x9 hoặc led_main_8x4) hợp lệ tại `{adapt_root}` "
                f"cho mã KV `{approved_fp[:12]}`. Hãy chạy `eda adapt <project_dir> --kv-variant {kv_variant}` trước khi chạy `eda pitch`."
            )
        skipped_optional.extend(stage_skipped)

    adapt_png = adapt_root / "png"
    stage_art = holding_art or led_art

    # Các ấn phẩm phụ trợ (POSM & VDP) chỉ được nạp khi khớp manifest của KV đang duyệt;
    # bỏ qua an toàn các tệp cũ hoặc manifest hỏng và ghi nhận rõ mục bị bỏ qua.
    def _optional_adapt_art(label: str, filename: str) -> tuple[Path, bytes] | None:
        fpath = adapt_png / filename
        if not fpath.is_file():
            return None
        try:
            return kv_engine.load_verified_intermediate_png(
                adapt_root, fpath, approved_fp, strict_on_stale=True
            )
        except PermissionError as err:
            skipped_optional.append({"item": label, "path": str(fpath), "reason": str(err)})
            return None

    def _optional_vdp_art(label: str, vdp_root: Path) -> tuple[Path, bytes] | None:
        png_dir = vdp_root / "png"
        if not png_dir.is_dir():
            return None
        first_err: tuple[Path, PermissionError] | None = None
        for cand in sorted(png_dir.glob("*.png")):
            if not cand.is_file():
                continue
            try:
                res = kv_engine.load_verified_intermediate_png(
                    vdp_root, cand, approved_fp, strict_on_stale=True
                )
                if res is not None:
                    return res
            except PermissionError as err:
                if first_err is None:
                    first_err = (cand, err)
        if first_err is not None:
            skipped_optional.append({"item": label, "path": str(first_err[0]), "reason": str(first_err[1])})
        return None

    pitch_dir.mkdir(parents=True, exist_ok=True)
    backdrop_art = _optional_adapt_art("backdrop_4x2_5", f"{ev_code}-backdrop_4x2_5.png")
    standee_art = _optional_adapt_art("standee_x_60x160", f"{ev_code}-standee_x_60x160.png")
    inv_art = _optional_adapt_art("invitation_a5_land", f"{ev_code}-invitation_a5_land.png")
    hash_art = _optional_adapt_art("hashtag_handheld", f"{ev_code}-hashtag_handheld.png")

    # Chỉ tái sử dụng ảnh VDP nếu mã KV trong kv-manifest.json khớp; bỏ qua an toàn nếu cũ/lỗi manifest và báo rõ
    badge_art = _optional_vdp_art("badge_vip_9x13", project_dir / "output" / "vdp-badge_vip_9x13")
    vouch_art = _optional_vdp_art("voucher_dl", project_dir / "output" / "vdp-voucher_dl")

    default_venues = Path(__file__).resolve().parent.parent / "templates" / "venues"
    if not (stage_bg_path and stage_bg_path.exists()):
        for cand in (project_dir / "assets" / "venue-stage.jpg", project_dir / "assets" / "venue-stage.png", default_venues / "stage-auditorium.jpg"):
            if cand.exists():
                stage_bg_path = cand
                break
    if not (lobby_bg_path and lobby_bg_path.exists()):
        for cand in (project_dir / "assets" / "venue-lobby.jpg", project_dir / "assets" / "venue-lobby.png", default_venues / "lobby-luxury.jpg"):
            if cand.exists():
                lobby_bg_path = cand
                break

    run_stage = pitch_dir / f".stage-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    run_stage.mkdir(parents=True, exist_ok=True)
    try:
        stage_out = None
        stage_stage = None
        stage_out_bytes = None
        if stage_bg_path and stage_bg_path.exists() and stage_art is not None:
            q = stage_quad or [(0.317, 0.281), (0.682, 0.281), (0.682, 0.668), (0.317, 0.668)]
            scene = Image.open(stage_bg_path)
            art = Image.open(io.BytesIO(stage_art[1]))
            comp = warp_artwork_onto_scene(scene, art, q, add_glow=True, add_floor_reflection=True, brightness=1.06)
            stage_stage = run_stage / f"{ev_code}-pitch-stage-3d.png"
            stage_out = pitch_dir / f"{ev_code}-pitch-stage-3d.png"
            comp.save(stage_stage)
            stage_out_bytes = stage_stage.read_bytes()

        lobby_out = None
        lobby_stage = None
        lobby_out_bytes = None
        if lobby_bg_path and lobby_bg_path.exists() and backdrop_art is not None:
            q = backdrop_quad or [(0.376, 0.355), (0.623, 0.355), (0.623, 0.667), (0.376, 0.667)]
            scene = Image.open(lobby_bg_path)
            art = Image.open(io.BytesIO(backdrop_art[1]))
            comp = warp_artwork_onto_scene(scene, art, q, add_glow=False, add_floor_reflection=True, brightness=0.96)
            if standee_art is not None:
                st = Image.open(io.BytesIO(standee_art[1]))
                comp = _place_standee(comp, st, center_x_rel=0.295, bottom_y_rel=0.71, height_rel=0.33)
                comp = _place_standee(comp, st, center_x_rel=0.705, bottom_y_rel=0.71, height_rel=0.33)
            lobby_stage = run_stage / f"{ev_code}-pitch-lobby-3d.png"
            lobby_out = pitch_dir / f"{ev_code}-pitch-lobby-3d.png"
            comp.save(lobby_stage)
            lobby_out_bytes = lobby_stage.read_bytes()

        posm_stage = run_stage / f"{ev_code}-pitch-posm-showcase.png"
        posm_out = pitch_dir / f"{ev_code}-pitch-posm-showcase.png"
        build_posm_showcase(
            event,
            project_dir,
            {
                "invitation_a5_land": inv_art,
                "badge_vip_9x13": badge_art,
                "hashtag_handheld": hash_art,
                "voucher_dl": vouch_art,
            },
            posm_stage,
        )
        posm_out_bytes = posm_stage.read_bytes()

        deck_stage = run_stage / f"{ev_code}-pitching-deck.pdf"
        deck_pdf = pitch_dir / f"{ev_code}-pitching-deck.pdf"
        build_pitch_deck(
            event,
            project_dir,
            (stage_stage, stage_out_bytes) if stage_out_bytes is not None else None,
            (lobby_stage, lobby_out_bytes) if lobby_out_bytes is not None else None,
            (posm_stage, posm_out_bytes),
            led_art or holding_art,
            deck_stage,
        )

        published_hashes: dict[str, str] = {}
        all_moves: list[tuple[Path, Path]] = []
        if stage_stage and stage_out and stage_out_bytes is not None:
            all_moves.append((stage_stage, stage_out))
            published_hashes[stage_out.name] = hashlib.sha256(stage_out_bytes).hexdigest()
        if lobby_stage and lobby_out and lobby_out_bytes is not None:
            all_moves.append((lobby_stage, lobby_out))
            published_hashes[lobby_out.name] = hashlib.sha256(lobby_out_bytes).hexdigest()
        all_moves.append((posm_stage, posm_out))
        published_hashes[posm_out.name] = hashlib.sha256(posm_out_bytes).hexdigest()
        all_moves.append((deck_stage, deck_pdf))

        with kv_engine.project_lock(project_dir):
            live_event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
            content_lock.enforce_lock(live_event)
            live_bundle = kv_engine.load_verified_approved_snapshot(project_dir, live_event)
            if live_bundle["fingerprint"] != approved_fp:
                raise PermissionError(
                    "[GATE 2 CHẶN] Bản Key Visual được duyệt đã thay đổi trong lúc chạy `eda pitch`. "
                    "Hủy công bố đầu ra cũ; hãy chạy lại `eda pitch`."
                )
            manifest_dict = kv_engine.build_intermediate_manifest_dict(
                pitch_dir,
                approved_fp,
                file_hashes=published_hashes,
                merge_same_kv=False,
                png_dir=pitch_dir,
            )
            stage_manifest = run_stage / "kv-manifest.json"
            kv_engine.atomic_write_json(stage_manifest, manifest_dict)
            all_moves.append((stage_manifest, pitch_dir / "kv-manifest.json"))
            kv_engine.publish_files_transactional(all_moves)
    finally:
        if run_stage.exists():
            shutil.rmtree(run_stage, ignore_errors=True)

    return {
        "stage_3d": str(stage_out) if stage_out else None,
        "lobby_3d": str(lobby_out) if lobby_out else None,
        "posm_showcase": str(posm_out),
        "pitch_deck_pdf": str(deck_pdf),
        "skipped_optional": skipped_optional,
    }
