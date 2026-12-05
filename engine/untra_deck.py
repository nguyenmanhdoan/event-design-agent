"""Untra Group 9-Slide Gala Dinner / Year End Party / Teambuilding Pitching Deck Generator.

Produces a client-ready 9-slide 16:9 Proposal PDF + PNG previews matching
Untra Group's exact visual standard:
  1. CONCEPT (Milestone/Event Emblem + KV Mood + 2-column Concept Rationale)
  2. KEY VISUAL (Center-Hero Master KV)
  3. SÂN KHẤU (3D Front & 3/4 Perspective Stage with LED wings + mm dimension lines)
  4. PHỐI CẢNH (Grand Ballroom Gala Dinner Stage Reality View)
  5. LAYOUT (SAMPLE) (Auto-calculated Banquet Floor Plan with round tables, aisle, photobooth & specs)
  6. PHOTOBOOTH (Front & 3/4 Perspective 6x3m Photobooth with 3D letters + mm dimension lines)
  7. PHỐI CẢNH KHU TRẢI NGHIỆM (Foyer Photobooth + Totems + Wish Wall + Gift Counter)
  8. STANDEE (3 Functional Standees 800x2000mm: Welcome, Event Guide, Event Map + mm dimension lines)
  9. BỘ ẤN PHẨM NHẬN DIỆN (Lucky Draw Front/Back 150x70mm, Badge 60x90mm, Poster, E-Invite, A5 Invite + Envelope)
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import shutil
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

import composer
import content_lock
import kv_engine
import qa


def _read_asset_bytes(path: Path | None) -> bytes | None:
    if not path or not path.is_file():
        return None
    return path.read_bytes()


def _b64_bytes(path: Path | None, data: bytes | None) -> str:
    if not path or data is None:
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}.get(ext, "image/png")
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _b64(path: Path | None) -> str:
    return _b64_bytes(path, _read_asset_bytes(path))


def _resolve_asset(project_dir: Path, rel_or_abs: str | None) -> Path | None:
    if not rel_or_abs:
        return None
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = project_dir / p
    return p if p.exists() else None


def _dim_h(label: str, width_css: str = "100%") -> str:
    return (
        f'<div class="dim-h" style="width:{width_css}">'
        f'  <span class="dim-cap-l"></span><span class="dim-line"></span>'
        f'  <span class="dim-txt">{html.escape(label)}</span>'
        f'  <span class="dim-line"></span><span class="dim-cap-r"></span>'
        f'</div>'
    )


def _dim_v(label: str, height_css: str = "100%") -> str:
    return (
        f'<div class="dim-v" style="height:{height_css}">'
        f'  <span class="dim-cap-t"></span><span class="dim-vline"></span>'
        f'  <span class="dim-vtxt">{html.escape(label)}</span>'
        f'  <span class="dim-vline"></span><span class="dim-cap-b"></span>'
        f'</div>'
    )


def _banquet_svg(layout_cfg: dict, primary: str, accent: str) -> str:
    """Parametric isometric-style Ballroom Banquet Floor Plan SVG."""
    tables = int(layout_cfg.get("tables", 30))
    guests_per = int(layout_cfg.get("guests_per_table", 10))
    cols_per_side = 3
    rows = max(3, (tables + (cols_per_side * 2) - 1) // (cols_per_side * 2))

    # Draw crisp architectural ballroom floor plan inside 1060x540 viewBox
    elems = [
        # Outer hall floor & walls
        '<rect x="60" y="36" width="940" height="468" rx="8" fill="#2A261E" stroke="#E2E8F0" stroke-width="4"/>',
        # Stage top center (10m x 5m)
        f'<rect x="330" y="38" width="400" height="106" fill="{primary}" fill-opacity="0.28" stroke="{accent}" stroke-width="2.5"/>',
        f'<rect x="370" y="42" width="320" height="18" fill="{accent}"/>',
        '<text x="530" y="55" text-anchor="middle" font-size="11" font-weight="800" fill="#0B1220">MÀN HÌNH LED CHÍNH (8.000 × 4.000 mm)</text>',
        '<text x="530" y="102" text-anchor="middle" font-size="14" font-weight="800" fill="#FFFFFF">SÂN KHẤU CHÍNH (10.000 × 5.000 mm)</text>',
        # Center carpet aisle (2.0m wide)
        f'<rect x="492" y="144" width="76" height="358" fill="{primary}" fill-opacity="0.55" stroke="{accent}" stroke-width="1.5"/>',
        '<text x="530" y="235" text-anchor="middle" font-size="22" font-weight="900" fill="#FFFFFF">▲</text>',
        '<text x="530" y="330" text-anchor="middle" font-size="22" font-weight="900" fill="#FFFFFF">▲</text>',
        '<text x="530" y="425" text-anchor="middle" font-size="22" font-weight="900" fill="#FFFFFF">▲</text>',
        # Photobooth top-left (6x3m)
        f'<rect x="78" y="48" width="165" height="62" rx="6" fill="{primary}" fill-opacity="0.72" stroke="{accent}" stroke-width="2"/>',
        '<text x="160" y="76" text-anchor="middle" font-size="12" font-weight="800" fill="#FFFFFF">PHOTOBOOTH</text>',
        '<text x="160" y="94" text-anchor="middle" font-size="11" fill="#E2E8F0">6.000 × 3.000 mm</text>',
        # Gift / Check-in counter top-right (2x3m)
        f'<rect x="855" y="48" width="128" height="62" rx="6" fill="{primary}" fill-opacity="0.72" stroke="{accent}" stroke-width="2"/>',
        '<text x="919" y="76" text-anchor="middle" font-size="12" font-weight="800" fill="#FFFFFF">QUẦY ĐỔI QUÀ</text>',
        '<text x="919" y="94" text-anchor="middle" font-size="11" fill="#E2E8F0">2.000 × 3.000 mm</text>',
    ]

    # Round banquet tables symmetric on left & right of center aisle
    placed = 0
    left_xs = [150, 275, 400]
    right_xs = [660, 785, 910]
    y_start, y_end = 195, 455
    y_step = (y_end - y_start) / max(1, rows - 1) if rows > 1 else 0

    for r in range(rows):
        cy = y_start + r * y_step
        for cx in left_xs + right_xs:
            if placed >= tables:
                break
            placed += 1
            # Chairs ring + table circle
            elems.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="27" fill="none" stroke="#D4B87A" stroke-width="4" stroke-dasharray="5 5"/>')
            elems.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="19" fill="#F8F5EE" stroke="{accent}" stroke-width="1.5"/>')
            elems.append(f'<text x="{cx:.0f}" y="{cy + 4:.0f}" text-anchor="middle" font-size="10" font-weight="800" fill="#1E293B">{placed:02d}</text>')

    return f'<svg viewBox="0 0 1060 540" style="width:100%;height:100%;display:block">{"".join(elems)}</svg>'


def _compute_rendered_content_digest(event: dict) -> str:
    """Hash all non-identity event & operational fields rendered on Gate 2 slides."""
    ev = event.get("event") or {}
    untra = event.get("untra_proposal") or {}
    payload = {
        "locked_fields": content_lock.snapshot_locked_fields(event),
        "short_code": ev.get("short_code") or "",
        "registration_url": ev.get("registration_url") or "",
        "gala_layout": untra.get("gala_layout") or {},
        "experience_steps": untra.get("experience_steps") or [],
        "ballroom_3d": untra.get("ballroom_3d") or "",
        "foyer_3d": untra.get("foyer_3d") or "",
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def build_untra_9slide_deck(project_dir: Path, gate1_only: bool = False, version: int | None = None) -> dict:
    event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
    content_lock.enforce_lock(event)
    rendered_content_digest = _compute_rendered_content_digest(event)
    cycle_version = int((event.get("kv_approval") or {}).get("version", 1))

    ev = event.get("event") or {}
    brand = event.get("brand") or {}
    kv = event.get("master_kv") or {}
    untra = event.get("untra_proposal") or {}
    gala = untra.get("gala_layout") or {
        "hall_size": "30.000 × 20.000 mm",
        "stage_size": "10.000 × 5.000 mm",
        "led_size": "8.000 × 4.000 mm",
        "photobooth_size": "6.000 × 3.000 mm",
        "tables": 30,
        "guests_per_table": 10,
        "aisle_center": "2.0 m",
        "aisle_side": "1.5 m",
        "table_gap": "1.2 m",
    }

    approved_bundle: dict | None = None
    rendered_asset_bytes: dict[str, bytes | None] = {}
    rendered_asset_exts: dict[str, str] = {}

    if not gate1_only:
        # Gate 2: lấy toàn bộ nhận diện trực tiếp từ snapshot đã duyệt (không đọc ảnh đang thay đổi trên đĩa)
        approved_bundle = kv_engine.load_verified_approved_snapshot(project_dir, event)
        ident = approved_bundle["identity"]
        theme = dict(composer.resolve_theme(event))
        theme.update(ident["theme"])
        kv_bg_path = approved_bundle["asset_paths"]["background_image"]
        kv_bg_bytes = approved_bundle["asset_bytes"]["background_image"]
        logo_path = approved_bundle["asset_paths"]["brand_logo"]
        logo_bytes = approved_bundle["asset_bytes"]["brand_logo"]
        milestone_logo_path = approved_bundle["asset_paths"]["milestone_logo_image"]
        milestone_logo_bytes = approved_bundle["asset_bytes"]["milestone_logo_image"]
        slogan_lockup_path = approved_bundle["asset_paths"].get("slogan_lockup_image")
        slogan_lockup_bytes = approved_bundle["asset_bytes"].get("slogan_lockup_image")
        gala_lockup_path = approved_bundle["asset_paths"].get("gala_lockup_image")
        gala_lockup_bytes = approved_bundle["asset_bytes"].get("gala_lockup_image")
        venue_photo_path = approved_bundle["asset_paths"]["venue_photo"]
        venue_photo_bytes = approved_bundle["asset_bytes"]["venue_photo"]
        rendered_gate1_fp = approved_bundle["fingerprint"]

        brand_name_raw = ident["brand_name"]
        kicker_raw = ident["event_kicker"]
        tagline_raw = ident["event_tagline"] or "VỮNG BƯỚC VƯƠN XA"
        milestone_raw = ident["milestone_badge"] or "2026"
        milestone_sub_raw = ident["milestone_sub"]
        concept_left_title_raw = ident["concept_left_title"]
        concept_left_body_raw = ident["concept_left_body"]
        concept_right_title_raw = ident["concept_right_title"]
        concept_right_body_raw = ident["concept_right_body"]
        overlay_css = ident["overlay"] or "rgba(6,11,25,0.28)"
        gala_title_raw = (ident.get("gala_title") or "").strip()
        kv_variant_mode = (ident.get("kv_variant_mode") or "").strip().lower()
    else:
        # Gate 1: đọc raw bytes đúng 1 lần để HTML/PDF, snapshot và dấu vân tay dùng cùng dữ liệu (chống TOCTOU)
        theme = composer.resolve_theme(event)
        kv_bg_path = _resolve_asset(project_dir, kv.get("background_image"))
        kv_bg_bytes = _read_asset_bytes(kv_bg_path)
        logo_path = _resolve_asset(project_dir, brand.get("logo"))
        logo_bytes = _read_asset_bytes(logo_path)
        milestone_logo_path = _resolve_asset(project_dir, untra.get("milestone_logo_image"))
        milestone_logo_bytes = _read_asset_bytes(milestone_logo_path)
        lockup_path = _resolve_asset(project_dir, kv.get("lockup_image"))
        lockup_bytes = _read_asset_bytes(lockup_path)
        slogan_lockup_path = _resolve_asset(project_dir, kv.get("slogan_lockup_image"))
        slogan_lockup_bytes = _read_asset_bytes(slogan_lockup_path)
        gala_lockup_path = _resolve_asset(project_dir, kv.get("gala_lockup_image"))
        gala_lockup_bytes = _read_asset_bytes(gala_lockup_path)
        venue_photo_path = _resolve_asset(project_dir, untra.get("venue_photo"))
        venue_photo_bytes = _read_asset_bytes(venue_photo_path)

        rendered_asset_bytes = {
            "background_image": kv_bg_bytes,
            "brand_logo": logo_bytes,
            "milestone_logo_image": milestone_logo_bytes,
            "lockup_image": lockup_bytes,
            "slogan_lockup_image": slogan_lockup_bytes,
            "gala_lockup_image": gala_lockup_bytes,
            "venue_photo": venue_photo_bytes,
        }
        rendered_asset_exts = {
            "background_image": kv_bg_path.suffix if kv_bg_path else ".png",
            "brand_logo": logo_path.suffix if logo_path else ".png",
            "milestone_logo_image": milestone_logo_path.suffix if milestone_logo_path else ".png",
            "lockup_image": lockup_path.suffix if lockup_path else ".png",
            "slogan_lockup_image": slogan_lockup_path.suffix if slogan_lockup_path else ".png",
            "gala_lockup_image": gala_lockup_path.suffix if gala_lockup_path else ".png",
            "venue_photo": venue_photo_path.suffix if venue_photo_path else ".png",
        }
        rendered_gate1_fp = kv_engine.compute_kv_fingerprint(project_dir, event, asset_bytes_override=rendered_asset_bytes)

        brand_name_raw = brand.get("name") or ""
        kicker_raw = ev.get("kicker") or ""
        tagline_raw = ev.get("tagline") or "VỮNG BƯỚC VƯƠN XA"
        milestone_raw = untra.get("milestone_badge") or "2026"
        milestone_sub_raw = untra.get("milestone_sub") or ""
        concept_left_title_raw = untra.get("concept_left_title") or ""
        concept_left_body_raw = untra.get("concept_left_body") or ""
        concept_right_title_raw = untra.get("concept_right_title") or ""
        concept_right_body_raw = untra.get("concept_right_body") or ""
        overlay_css = kv.get("overlay") or "rgba(6,11,25,0.28)"
        gala_title_raw = (kv.get("gala_title") or "").strip()
        kv_variant_mode = (kv.get("kv_variant_mode") or "").strip().lower()

    ev_code = ev.get("short_code") or "YEP"
    client_name = html.escape(brand_name_raw or "CLIENT")
    ev_name = html.escape(ev.get("name") or "YEAR END PARTY 2026")
    kicker = html.escape(kicker_raw or "YEAR END PARTY | GALA DINNER")
    tagline = html.escape(tagline_raw)
    milestone = html.escape(milestone_raw)
    milestone_sub = html.escape(milestone_sub_raw or "GALA NIGHT")
    concept_left_title = html.escape(concept_left_title_raw or f"BIỂU TƯỢNG {milestone_raw} — NHẬN DIỆN ĐÊM TIỆC")
    concept_left_body = html.escape(
        concept_left_body_raw
        or "Biểu tượng chủ đề được cách điệu 3D với đường nét chuyển động vươn lên và sắc màu nhận diện thương hiệu, tạo dấu ấn tự hào xuyên suốt từ sân khấu chính đến từng ấn phẩm cầm tay."
    )
    concept_right_title = html.escape(concept_right_title_raw or f"CONCEPT — {tagline_raw}")
    concept_right_body = html.escape(
        concept_right_body_raw
        or "Chương trình là cột mốc tri ân tập thể, vinh danh những cá nhân xuất sắc và khẳng định tinh thần đồng lòng bứt phá chinh phục mục tiêu mới trong năm tiếp theo."
    )

    kv_bg_uri = _b64_bytes(kv_bg_path, kv_bg_bytes)
    logo_uri = _b64_bytes(logo_path, logo_bytes)
    milestone_logo_uri = _b64_bytes(milestone_logo_path, milestone_logo_bytes)
    slogan_lockup_uri = _b64_bytes(slogan_lockup_path, slogan_lockup_bytes)
    gala_lockup_uri = _b64_bytes(gala_lockup_path, gala_lockup_bytes)
    gala_label = html.escape(gala_title_raw or "GALA DINNER")
    has_gala_variant = (kv_variant_mode in ("both", "gala_only")) or (
        kv_variant_mode != "master_only" and (bool(gala_lockup_uri) or bool(gala_title_raw))
    )
    show_gala_banner_slide = (kv_variant_mode == "both") or (
        kv_variant_mode not in ("master_only", "gala_only") and (bool(gala_lockup_uri) or bool(gala_title_raw))
    )
    show_gala_on_stage = has_gala_variant
    default_venues = Path(__file__).resolve().parent.parent / "templates" / "venues"
    pitch_dir = project_dir / "output" / "pitch"
    ballroom_3d_path = _resolve_asset(project_dir, untra.get("ballroom_3d"))
    if ballroom_3d_path:
        stage_uri = _b64(ballroom_3d_path)
    elif venue_photo_bytes is not None:
        stage_uri = _b64_bytes(venue_photo_path, venue_photo_bytes)
    else:
        verified_pitch_stage = kv_engine.load_verified_intermediate_png(
            pitch_dir,
            pitch_dir / f"{ev_code}-pitch-stage-3d.png",
            rendered_gate1_fp,
            strict_on_stale=False,
        )
        if verified_pitch_stage is not None:
            stage_uri = _b64_bytes(verified_pitch_stage[0], verified_pitch_stage[1])
        else:
            stage_uri = _b64(default_venues / "stage-auditorium.jpg")
    foyer_override = _resolve_asset(project_dir, untra.get("foyer_3d"))
    if foyer_override:
        foyer_uri = _b64(foyer_override)
    else:
        verified_pitch_lobby = kv_engine.load_verified_intermediate_png(
            pitch_dir,
            pitch_dir / f"{ev_code}-pitch-lobby-3d.png",
            rendered_gate1_fp,
            strict_on_stale=False,
        )
        if verified_pitch_lobby is not None:
            foyer_uri = _b64_bytes(verified_pitch_lobby[0], verified_pitch_lobby[1])
        else:
            foyer_uri = _b64(default_venues / "lobby-luxury.jpg")

    primary = theme["primary"]
    accent = theme["accent"]
    bg_dark = theme["bg"]
    qr_svg = composer.make_qr_svg(ev.get("registration_url") or f"https://untragroup.vn/{ev_code}")

    brand_logo_html = (
        f'<img src="{logo_uri}" style="max-height:58px;object-fit:contain;">'
        if logo_uri
        else f'<div class="client-mark">{client_name}</div>'
    )
    concept_emblem_html = (
        f'<img src="{milestone_logo_uri}" style="max-width:440px;max-height:280px;object-fit:contain;filter:drop-shadow(0 12px 24px rgba(0,0,0,0.18));">'
        if milestone_logo_uri
        else f'<div class="big-emblem">{milestone}<span>{milestone_sub}</span></div>'
    )

    kv_bg_css = f"background-image:linear-gradient({overlay_css}, {overlay_css}), url('{kv_bg_uri}');background-size:cover;background-position:center;" if kv_bg_uri else f"background:linear-gradient(135deg,{bg_dark},{theme['bg_alt']});"

    def kv_mini_artwork(compact: bool = False, include_gala: bool = False) -> str:
        sz_m = "54px" if compact else "112px"
        sz_t = "14px" if compact else "28px"
        sz_k = "10px" if compact else "16px"
        sz_g = "12px" if compact else "26px"
        emblem_block = (
            f'<img src="{milestone_logo_uri}" style="max-height:{"110px" if compact else "240px"};max-width:70%;object-fit:contain;filter:drop-shadow(0 10px 28px rgba(0,0,0,0.55));">'
            if milestone_logo_uri
            else (
                ""
                if slogan_lockup_uri
                else f'<div class="kv-emblem" style="font-size:{sz_m}">{milestone}</div><div class="kv-emblem-sub" style="font-size:{sz_k}">{milestone_sub}</div>'
            )
        )
        slogan_block = (
            f'<img src="{slogan_lockup_uri}" style="max-height:{"84px" if compact else "190px"};max-width:78%;object-fit:contain;filter:drop-shadow(0 10px 26px rgba(0,0,0,0.5));" alt="{tagline}">'
            if slogan_lockup_uri
            else f'<div class="kv-slogan" style="font-size:{sz_t}">{tagline}</div>'
        )
        gala_block = ""
        if include_gala:
            if gala_lockup_uri:
                gala_block = (
                    f'<div class="kv-gala-row" data-kv-variant="gala">'
                    f'<img src="{gala_lockup_uri}" style="max-height:{"46px" if compact else "110px"};max-width:58%;object-fit:contain;filter:drop-shadow(0 8px 24px rgba(255,244,196,0.45));" alt="{gala_label}">'
                    f"</div>"
                )
            else:
                gala_block = (
                    f'<div class="kv-gala-row" data-kv-variant="gala">'
                    f'<div class="kv-gala-pill" style="font-size:{sz_g}">'
                    f'<span>✦</span><span>{gala_label}</span><span>✦</span>'
                    f"</div></div>"
                )
        return (
            f'<div class="kv-art" data-kv-variant="{"gala" if include_gala else "master"}" style="{kv_bg_css}">'
            f'  <div class="kv-top" style="font-size:{sz_k}"><strong>{client_name}</strong> <span>|</span> {kicker}</div>'
            f'  <div class="kv-mid">'
            f'    {emblem_block}'
            f'    {slogan_block}'
            f'    {gala_block}'
            f'  </div>'
            f'</div>'
        )

    total_guests = int(gala.get("tables", 30)) * int(gala.get("guests_per_table", 10))
    guide_steps = untra.get("experience_steps") or ["CHECK-IN", "ĐỔI QUÀ", "SELFIE", "LUCKY DRAW", "WISH TREE", "FEEDBACK"]
    guide_rows = "".join(f'<div class="st-pill"><span>{s}</span><i>›</i></div>' for s in guide_steps)

    slides_html = [
        # SLIDE 1: CONCEPT
        f"""<section class="slide slide-light" id="s1">
          <div class="top-bar">{client_name} PRESENTS</div>
          <div class="s1-body">
            <div class="s1-hero">
              <div class="s1-left">
                {brand_logo_html}
                {concept_emblem_html}
              </div>
              <div class="s1-right" style="{kv_bg_css}"></div>
            </div>
            <div class="s1-cols">
              <div>
                <h3>{concept_left_title}</h3>
                <p>{concept_left_body}</p>
              </div>
              <div class="s1-div"></div>
              <div>
                <h3>{concept_right_title}</h3>
                <p>{concept_right_body}</p>
              </div>
            </div>
          </div>
          <div class="pill-tag">CONCEPT</div>
          <div class="bot-bar"></div>
        </section>""",

        # SLIDE 2: MASTER KEY VISUAL TỔNG THỂ (KV + CỤM SLOGAN CHƯƠNG TRÌNH)
        f"""<section class="slide slide-light" id="s2">
          <div class="top-bar">{client_name} PRESENTS</div>
          <div class="s2-frame">{kv_mini_artwork(compact=False, include_gala=(kv_variant_mode == "gala_only"))}</div>
          <div class="pill-tag">{"KEY VISUAL — GALA DINNER" if kv_variant_mode == "gala_only" else "MASTER KEY VISUAL"}</div>
          <div class="bot-bar"></div>
        </section>""",

        # SLIDE 3: SÂN KHẤU (3D Front + 3/4 Spec with Dimensions)
        f"""<section class="slide slide-studio" id="s3">
          <div class="left-rail"><span>SÂN KHẤU</span></div>
          <div class="studio-main s3-stack">
            <div class="stage-block">
              <div class="stage-top-dim">{_dim_h(gala.get("led_size","8.000 × 4.000 mm").split("×")[0].strip() + " mm", "58%")}</div>
              <div class="stage-row">
                <div class="stage-vdim">{_dim_v("4.000 mm", "250px")}</div>
                <div class="stage-rig">
                  <div class="wing wing-l"><i></i><i></i><i></i></div>
                  <div class="led-screen">{kv_mini_artwork(compact=True, include_gala=show_gala_on_stage)}</div>
                  <div class="wing wing-r"><i></i><i></i><i></i></div>
                </div>
              </div>
              <div class="stage-deck">
                <div class="stair s-1"></div><div class="stair s-2"></div><div class="stair s-3"></div>
              </div>
              <div class="stage-bot-dim">{_dim_h("10.000 mm (Rộng) · Sâu 5.000 mm · Cao 600 mm", "78%")}</div>
            </div>
            <div class="stage-block iso">
              <div class="stage-rig iso-rig">
                <div class="wing wing-l"><i></i><i></i><i></i></div>
                <div class="led-screen">{kv_mini_artwork(compact=True, include_gala=show_gala_on_stage)}</div>
                <div class="wing wing-r"><i></i><i></i><i></i></div>
              </div>
              <div class="stage-deck iso-deck">
                <div class="stair s-1"></div><div class="stair s-2"></div><div class="stair s-3"></div>
              </div>
              <div class="view-badge">3/4 PERSPECTIVE VIEW · SÂN KHẤU GALA DINNER</div>
            </div>
          </div>
        </section>""",

        # SLIDE 4: PHỐI CẢNH SÂN KHẤU GALA DINNER
        f"""<section class="slide slide-full" id="s4">
          <img class="full-img" src="{stage_uri}" alt="Phối cảnh sân khấu">
          <div class="pill-tag float">PHỐI CẢNH SÂN KHẤU</div>
        </section>""",

        # SLIDE 5: LAYOUT (SAMPLE) — BANQUET FLOOR PLAN
        f"""<section class="slide slide-studio" id="s5">
          <div class="left-rail"><span>LAYOUT<br>(SAMPLE)</span></div>
          <div class="studio-main s5-grid">
            <div class="s5-top">
              <div class="s5-plan">
                <div style="display:flex;align-items:center;gap:12px;height:100%;">
                  {_dim_v(gala.get("hall_size","30.000 × 20.000 mm").split("×")[1].strip(), "88%")}
                  <div style="flex:1;display:flex;flex-direction:column;gap:8px;">
                    {_dim_h(gala.get("stage_size","10.000 × 5.000 mm").split("×")[0].strip() + " (Sân khấu)", "46%")}
                    <div class="svg-wrap">{_banquet_svg(gala, primary, accent)}</div>
                    {_dim_h(gala.get("hall_size","30.000 × 20.000 mm").split("×")[0].strip() + " (Chiều rộng sảnh)", "96%")}
                  </div>
                </div>
              </div>
              <div class="spec-card">
                <div class="spec-hdr">THÔNG SỐ CHUNG</div>
                <div class="spec-row"><span>Kích thước sảnh:</span><strong>{html.escape(gala.get("hall_size",""))}</strong></div>
                <div class="spec-row"><span>Sân khấu chính:</span><strong>{html.escape(gala.get("stage_size",""))}</strong></div>
                <div class="spec-row"><span>Màn hình LED:</span><strong>{html.escape(gala.get("led_size",""))}</strong></div>
                <div class="spec-row"><span>Photobooth:</span><strong>{html.escape(gala.get("photobooth_size",""))}</strong></div>
                <div class="spec-row"><span>Số bàn tiệc:</span><strong>{gala.get("tables",30)} bàn tròn</strong></div>
                <div class="spec-row"><span>Sức chứa:</span><strong>{total_guests} khách</strong></div>
              </div>
            </div>
            <div class="s5-cards">
              <div class="info-card">
                <div class="ic-hdr">CƠ CẤU BÀN TIỆC</div>
                <p><strong>{gala.get("tables",30)} bàn × {gala.get("guests_per_table",10)} khách/bàn = {total_guests} khách</strong><br>Đường kính bàn tròn tiêu chuẩn: 1.8m</p>
              </div>
              <div class="info-card">
                <div class="ic-hdr">KHOẢNG CÁCH BỐ TRÍ</div>
                <p>Lối đi giữa (thảm sự kiện): <strong>{html.escape(gala.get("aisle_center","2.0 m"))}</strong><br>Lối đi hai bên: <strong>{html.escape(gala.get("aisle_side","1.5 m"))}</strong> · Giữa các bàn: <strong>{html.escape(gala.get("table_gap","1.2 m"))}</strong></p>
              </div>
              <div class="info-card">
                <div class="ic-hdr">GHI CHÚ THI CÔNG</div>
                <p>✓ Bố trí bàn tiệc đối xứng, đảm bảo tầm nhìn 100% hướng sân khấu.<br>✓ Lối di chuyển thông thoáng cho nghi thức vinh danh &amp; phục vụ tiệc.</p>
              </div>
            </div>
          </div>
        </section>""",

        # SLIDE 6: PHOTOBOOTH (Front + 3/4 Perspective with 3D Letters)
        f"""<section class="slide slide-studio" id="s6">
          <div class="studio-main s6-wrap">
            <div class="pb-col">
              <div class="pb-row">
                {_dim_v("3.000 mm", "430px")}
                <div class="pb-unit">
                  <div class="pb-wall">
                    {kv_mini_artwork(compact=True, include_gala=show_gala_on_stage)}
                    <div class="letters-3d">{client_name}</div>
                  </div>
                  <div class="pb-platform"></div>
                </div>
              </div>
              {_dim_h("6.000 mm · Bục sâu 1.000 mm", "86%")}
              <div class="view-badge">FRONT VIEW</div>
            </div>
            <div class="pb-col">
              <div class="pb-unit pb-iso">
                <div class="pb-wall">
                  {kv_mini_artwork(compact=True, include_gala=show_gala_on_stage)}
                  <div class="letters-3d">{client_name}</div>
                </div>
                <div class="pb-platform"></div>
              </div>
              <div class="view-badge">3/4 PERSPECTIVE VIEW</div>
            </div>
          </div>
          <div class="pill-tag float">PHOTOBOOTH</div>
        </section>""",

        # SLIDE 7: PHỐI CẢNH KHU VỰC CHECK-IN & TRẢI NGHIỆM
        f"""<section class="slide slide-full" id="s7">
          <img class="full-img" src="{foyer_uri}" alt="Phối cảnh sảnh check-in">
          <div class="pill-tag float">PHỐI CẢNH KHU TRẢI NGHIỆM</div>
        </section>""",

        # SLIDE 8: STANDEE (3 Functional Standees 800 x 2000 mm)
        f"""<section class="slide slide-studio" id="s8">
          <div class="left-rail"><span>STANDEE</span></div>
          <div class="studio-main s8-row">
            <div class="st-vdim">{_dim_v("2000 mm", "720px")}</div>
            <div class="st-card">
              <div class="st-body" style="{kv_bg_css}">
                <div class="st-brand">{client_name}<small>{kicker}</small></div>
                <div class="st-emb">{milestone}<span>{tagline}</span></div>
                <div class="st-main-ttl">WELCOME<small>CHÀO MỪNG QUÝ KHÁCH</small></div>
              </div>
              <div class="st-foot"></div>
              {_dim_h("800 mm", "100%")}
            </div>
            <div class="st-card">
              <div class="st-body" style="{kv_bg_css}">
                <div class="st-brand">{client_name}<small>{kicker}</small></div>
                <div class="st-emb">{milestone}<span>{tagline}</span></div>
                <div class="st-sub-ttl">HƯỚNG DẪN<small>EVENT GUIDE</small></div>
                <div class="st-list">{guide_rows}</div>
              </div>
              <div class="st-foot"></div>
              {_dim_h("800 mm", "100%")}
            </div>
            <div class="st-card">
              <div class="st-body" style="{kv_bg_css}">
                <div class="st-brand">{client_name}<small>{kicker}</small></div>
                <div class="st-emb">{milestone}<span>{tagline}</span></div>
                <div class="st-sub-ttl">SƠ ĐỒ KHU VỰC<small>EVENT MAP</small></div>
                <div class="st-map-box">
                  <div class="st-map-bar">KHU VỰC TRẢI NGHIỆM &amp; PHOTOBOOTH</div>
                  <div class="st-map-grid"><span>CHECK-IN</span><span>SELFIE</span><span>LUCKY DRAW</span><span>ĐỔI QUÀ</span></div>
                  <div class="st-map-lounge">KHU VỰC CHỜ · LOUNGE</div>
                </div>
              </div>
              <div class="st-foot"></div>
              {_dim_h("800 mm", "100%")}
            </div>
          </div>
        </section>""",

        # SLIDE 9: BỘ ẤN PHẨM NHẬN DIỆN (Collateral Spec Sheet)
        f"""<section class="slide slide-studio" id="s9">
          <div class="left-rail"><span>BỘ ẤN PHẨM<br>NHẬN DIỆN</span></div>
          <div class="studio-main s9-grid">
            <div class="s9-top">
              <div class="col-group">
                <div class="item-chip">Phiếu Lucky Draw — Mặt trước</div>
                <div class="dim-wrap">{_dim_v("70 mm", "155px")}<div class="ld-card" style="{kv_bg_css}"><div><small>{client_name}</small><strong>{milestone}</strong><span>{tagline}</span></div><div class="ld-right">LUCKY<br>DRAW</div></div></div>
                {_dim_h("150 mm", "92%")}
                <div class="item-chip" style="margin-top:10px;">Phiếu Lucky Draw — Mặt sau</div>
                <div class="dim-wrap">{_dim_v("70 mm", "155px")}<div class="ld-card back" style="{kv_bg_css}"><div class="ld-rules"><strong>THỂ LỆ CHƯƠNG TRÌNH</strong><br>1. Phiếu hợp lệ có đầy đủ thông tin &amp; dấu BTC.<br>2. Mỗi phiếu chỉ tham gia quay số 01 lần.<br>3. Quyết định của BTC là quyết định cuối cùng.</div><div class="qr-mini">{qr_svg}</div></div></div>
                {_dim_h("150 mm", "92%")}
              </div>
              <div class="col-group center">
                <div class="item-chip">Thẻ BTC / VIP</div>
                <div class="lanyard-strap"></div>
                <div class="dim-wrap">{_dim_v("90 mm", "320px")}<div class="btc-card" style="{kv_bg_css}"><small>{client_name}</small><div class="btc-m">{milestone}</div><div class="btc-role">BTC / VIP</div></div></div>
                {_dim_h("60 mm", "210px")}
              </div>
              <div class="col-group center">
                <div class="item-chip">Poster Online</div>
                <div class="dim-wrap">{_dim_v("600 px", "370px")}<div class="poster-card" style="{kv_bg_css}"><small>{client_name}</small><div class="p-sub">{kicker}</div><div class="p-m">{milestone}</div><div class="p-sl">{tagline}</div></div></div>
                {_dim_h("400 px", "250px")}
              </div>
            </div>
            <div class="s9-bot">
              <div class="col-group">
                <div class="item-chip">Thư mời Online</div>
                <div class="dim-wrap">{_dim_v("1080 px", "250px")}<div class="inv-card wide" style="{kv_bg_css}"><div class="inv-l"><strong>{milestone}</strong><span>{tagline}</span></div><div class="inv-r"><small>TRÂN TRỌNG KÍNH MỜI</small><h4>{ev_name}</h4><p>{html.escape(ev.get("time",""))} | {html.escape(ev.get("date",""))}<br>{html.escape(ev.get("venue",""))}</p></div></div></div>
                {_dim_h("1920 px", "94%")}
              </div>
              <div class="col-group">
                <div class="item-chip">Thư mời Giấy (A5) &amp; Bao thư đồng bộ</div>
                <div style="display:flex;gap:18px;align-items:flex-end;">
                  <div style="flex:1;">
                    <div class="dim-wrap">{_dim_v("148 mm", "250px")}<div class="inv-card" style="{kv_bg_css}"><div class="inv-l"><strong>{milestone}</strong></div><div class="inv-r"><small>THƯ MỜI</small><h4>{ev_name}</h4><p>{html.escape(ev.get("date",""))} · {html.escape(ev.get("venue","")[:36])}</p></div></div></div>
                    {_dim_h("210 mm", "94%")}
                  </div>
                  <div style="flex:1;">
                    <div class="envelope" style="background:linear-gradient(155deg,{primary},{bg_dark});"><div class="env-flap"></div></div>
                    {_dim_h("228 mm", "100%")}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>""",
    ]

    doc_head = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800;900&family=Montserrat:wght@800;900&display=swap">
    <style>
      @page {{ size: 1920px 1080px; margin: 0; }}
      *{{margin:0;padding:0;box-sizing:border-box}}
      html,body{{font-family:'Be Vietnam Pro',sans-serif;background:#111;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
      .slide{{width:1920px;height:1080px;position:relative;overflow:hidden;page-break-after:always;display:flex;}}
      .slide-light{{flex-direction:column;background:linear-gradient(180deg,#FFFFFF 0%,#F1F5F9 100%);color:#0F172A;}}
      .slide-studio{{flex-direction:row;background:linear-gradient(180deg,#A6ACB4 0%,#B8BDC4 65%,#989EA7 100%);color:#FFFFFF;}}
      .slide-full{{background:#000;}}
      .full-img{{width:100%;height:100%;object-fit:cover;display:block;}}
      .top-bar{{height:54px;background:{primary};color:#FFFFFF;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:20px;letter-spacing:0.14em;text-transform:uppercase;flex:none;}}
      .bot-bar{{height:16px;background:{primary};flex:none;}}
      .pill-tag{{position:absolute;left:0;bottom:34px;background:{primary};color:#FFFFFF;padding:16px 52px 16px 42px;border-radius:0 22px 22px 0;font-family:'Montserrat',sans-serif;font-size:34px;font-weight:900;letter-spacing:0.06em;box-shadow:0 12px 28px rgba(0,0,0,0.3);z-index:20;}}
      .left-rail{{width:265px;flex:none;background:linear-gradient(180deg,{primary} 0%,{bg_dark} 100%);display:flex;align-items:center;justify-content:center;padding:24px;text-align:center;box-shadow:6px 0 24px rgba(0,0,0,0.22);z-index:10;}}
      .left-rail span{{font-family:'Montserrat',sans-serif;font-size:40px;font-weight:900;line-height:1.2;letter-spacing:0.04em;color:#FFFFFF;}}
      .studio-main{{flex:1;padding:34px 48px;display:flex;flex-direction:column;justify-content:space-between;position:relative;}}
      /* Slide 1 */
      .s1-body{{flex:1;padding:36px 64px 96px;display:flex;flex-direction:column;justify-content:space-between;gap:28px;}}
      .s1-hero{{display:grid;grid-template-columns:42% 58%;gap:32px;height:520px;align-items:center;}}
      .s1-left{{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:24px;}}
      .client-mark{{font-family:'Montserrat',sans-serif;font-size:32px;font-weight:900;letter-spacing:0.12em;color:{primary};}}
      .big-emblem{{font-family:'Montserrat',sans-serif;font-size:128px;font-weight:900;line-height:0.95;color:{primary};text-shadow:0 12px 24px rgba(0,0,0,0.14);display:flex;flex-direction:column;align-items:center;}}
      .big-emblem span{{font-size:28px;letter-spacing:0.22em;color:#0F172A;margin-top:8px;}}
      .s1-right{{height:100%;border-radius:14px;box-shadow:0 20px 44px rgba(0,0,0,0.22);}}
      .s1-cols{{display:grid;grid-template-columns:1fr 2px 1fr;gap:36px;align-items:start;}}
      .s1-div{{height:100%;background:#CBD5E1;}}
      .s1-cols h3{{font-size:20px;font-weight:800;color:{primary};margin-bottom:10px;text-transform:uppercase;}}
      .s1-cols p{{font-size:18px;line-height:1.58;color:#334155;}}
      /* Slide 2 & KV artwork */
      .s2-frame{{flex:1;margin:24px 36px 110px;border-radius:16px;overflow:hidden;box-shadow:0 24px 56px rgba(0,0,0,0.25);}}
      .kv-art{{width:100%;height:100%;display:flex;flex-direction:column;justify-content:space-between;align-items:center;padding:4% 5%;color:#FFFFFF;text-align:center;position:relative;}}
      .kv-top{{font-weight:700;letter-spacing:0.08em;text-transform:uppercase;text-shadow:0 2px 12px rgba(0,0,0,0.6);}}
      .kv-top span{{color:{accent};margin:0 10px;}}
      .kv-mid{{margin:auto;display:flex;flex-direction:column;align-items:center;gap:6px;}}
      .kv-emblem{{font-family:'Montserrat',sans-serif;font-weight:900;line-height:0.95;color:#FFFFFF;text-shadow:0 10px 34px rgba(0,0,0,0.65), 0 0 28px {primary};}}
      .kv-emblem-sub{{font-weight:800;letter-spacing:0.24em;color:{accent};text-transform:uppercase;}}
      .kv-slogan{{font-family:'Montserrat',sans-serif;font-weight:900;letter-spacing:0.08em;color:#FFFFFF;margin-top:6px;text-shadow:0 4px 20px rgba(0,0,0,0.75);}}
      .kv-gala-row{{margin-top:8px;display:flex;justify-content:center;align-items:center;width:100%;}}
      .kv-gala-pill{{display:inline-flex;align-items:center;gap:0.45em;padding:0.22em 0.95em;border-radius:999px;font-family:'Montserrat',sans-serif;font-weight:900;letter-spacing:0.22em;text-transform:uppercase;background:linear-gradient(135deg,#FFFDF2 0%,#FCE79E 52%,#FFF6D4 100%);color:#3D2806;border:1.5px solid rgba(255,255,255,0.92);box-shadow:0 8px 26px rgba(246,226,127,0.45);}}
      /* Dimension lines */
      .dim-h{{display:flex;align-items:center;gap:8px;margin:0 auto;color:#FFFFFF;font-size:16px;font-weight:700;}}
      .dim-line{{flex:1;height:2px;background:rgba(255,255,255,0.88);}}
      .dim-cap-l,.dim-cap-r{{width:2px;height:14px;background:#FFFFFF;}}
      .dim-txt{{white-space:nowrap;text-shadow:0 1px 4px rgba(0,0,0,0.45);}}
      .dim-v{{display:flex;flex-direction:column;align-items:center;gap:6px;color:#FFFFFF;font-size:15px;font-weight:700;flex:none;}}
      .dim-vline{{flex:1;width:2px;background:rgba(255,255,255,0.88);}}
      .dim-cap-t,.dim-cap-b{{width:14px;height:2px;background:#FFFFFF;}}
      .dim-vtxt{{writing-mode:vertical-rl;transform:rotate(180deg);white-space:nowrap;text-shadow:0 1px 4px rgba(0,0,0,0.45);}}
      /* Slide 3: Stage */
      .s3-stack{{justify-content:space-around;align-items:center;gap:18px;}}
      .stage-block{{width:100%;display:flex;flex-direction:column;align-items:center;gap:8px;}}
      .stage-row{{display:flex;align-items:center;justify-content:center;gap:16px;width:100%;}}
      .stage-rig{{display:flex;align-items:flex-end;justify-content:center;gap:6px;}}
      .led-screen{{width:720px;height:260px;box-shadow:0 16px 40px rgba(0,0,0,0.45);border:3px solid #1E293B;overflow:hidden;}}
      .wing{{display:flex;gap:5px;align-items:flex-end;height:260px;}}
      .wing i{{display:block;width:44px;background:linear-gradient(180deg,{primary},{bg_dark});border-right:3px solid {accent};box-shadow:0 10px 24px rgba(0,0,0,0.35);}}
      .wing-l i:nth-child(1){{height:215px;transform:skewY(-6deg);}} .wing-l i:nth-child(2){{height:240px;transform:skewY(-4deg);}} .wing-l i:nth-child(3){{height:262px;}}
      .wing-r i:nth-child(1){{height:262px;}} .wing-r i:nth-child(2){{height:240px;transform:skewY(4deg);}} .wing-r i:nth-child(3){{height:215px;transform:skewY(6deg);}}
      .stage-deck{{width:1160px;display:flex;flex-direction:column;align-items:center;}}
      .stair{{height:16px;background:linear-gradient(90deg,{bg_dark},{primary},{bg_dark});border-bottom:2px solid {accent};box-shadow:0 6px 16px rgba(0,0,0,0.35);}}
      .s-1{{width:96%;}} .s-2{{width:98%;}} .s-3{{width:100%;}}
      .iso-rig{{transform:perspective(1200px) rotateY(-12deg) rotateX(3deg);}}
      .iso-deck{{transform:perspective(1200px) rotateY(-12deg) rotateX(8deg);}}
      .view-badge{{margin-top:8px;padding:7px 24px;border-radius:999px;background:rgba(15,23,42,0.72);font-size:15px;font-weight:700;letter-spacing:0.12em;}}
      /* Slide 5: Layout */
      .s5-grid{{gap:20px;}}
      .s5-top{{display:grid;grid-template-columns:1fr 330px;gap:24px;flex:1;align-items:center;}}
      .s5-plan{{height:100%;}}
      .svg-wrap{{background:rgba(15,23,42,0.18);border-radius:12px;padding:10px;box-shadow:0 16px 36px rgba(0,0,0,0.28);}}
      .spec-card{{background:rgba(15,23,42,0.82);border-radius:14px;overflow:hidden;border:1px solid rgba(255,255,255,0.2);box-shadow:0 16px 34px rgba(0,0,0,0.3);}}
      .spec-hdr{{background:{primary};padding:14px 18px;font-weight:900;font-size:18px;letter-spacing:0.08em;text-align:center;}}
      .spec-row{{display:flex;justify-content:space-between;padding:12px 18px;border-bottom:1px solid rgba(255,255,255,0.1);font-size:16px;}}
      .s5-cards{{display:grid;grid-template-columns:1fr 1fr 1.25fr;gap:22px;}}
      .info-card{{background:rgba(15,23,42,0.82);border-radius:14px;overflow:hidden;border:1px solid rgba(255,255,255,0.2);}}
      .ic-hdr{{background:{primary};padding:10px 18px;font-weight:800;font-size:16px;letter-spacing:0.08em;}}
      .info-card p{{padding:14px 18px;font-size:16px;line-height:1.55;color:#E2E8F0;}}
      /* Slide 6: Photobooth */
      .s6-wrap{{flex-direction:row;align-items:center;justify-content:space-around;gap:40px;padding:60px 64px 120px;}}
      .pb-col{{display:flex;flex-direction:column;align-items:center;gap:14px;flex:1;}}
      .pb-row{{display:flex;align-items:center;gap:14px;width:100%;justify-content:center;}}
      .pb-unit{{display:flex;flex-direction:column;align-items:center;}}
      .pb-wall{{width:680px;height:400px;position:relative;box-shadow:0 24px 48px rgba(0,0,0,0.45);border:3px solid rgba(255,255,255,0.25);overflow:hidden;}}
      .letters-3d{{position:absolute;bottom:14px;left:50%;transform:translateX(-50%);font-family:'Montserrat',sans-serif;font-size:48px;font-weight:900;color:#FFFFFF;letter-spacing:0.12em;text-shadow:0 4px 0 #CBD5E1, 0 10px 22px rgba(0,0,0,0.75);white-space:nowrap;}}
      .pb-platform{{width:740px;height:34px;background:linear-gradient(180deg,{primary},{bg_dark});border-top:3px solid {accent};box-shadow:0 16px 32px rgba(0,0,0,0.45);border-radius:0 0 8px 8px;}}
      .pb-iso{{transform:perspective(1100px) rotateY(-22deg) rotateX(2deg) scale(0.92);}}
      /* Slide 8: 3 Standees */
      .s8-row{{flex-direction:row;align-items:center;justify-content:center;gap:42px;padding:42px 56px;}}
      .st-card{{display:flex;flex-direction:column;align-items:center;gap:12px;width:360px;}}
      .st-body{{width:340px;height:740px;border-radius:8px;padding:26px 22px;display:flex;flex-direction:column;align-items:center;text-align:center;justify-content:space-between;box-shadow:0 24px 48px rgba(0,0,0,0.45);border:3px solid #1E293B;}}
      .st-brand{{font-weight:900;font-size:20px;letter-spacing:0.1em;display:flex;flex-direction:column;gap:4px;}}
      .st-brand small{{font-size:11px;font-weight:600;opacity:0.85;}}
      .st-emb{{font-family:'Montserrat',sans-serif;font-size:66px;font-weight:900;line-height:1;display:flex;flex-direction:column;align-items:center;gap:8px;text-shadow:0 6px 20px rgba(0,0,0,0.6);}}
      .st-emb span{{font-size:16px;letter-spacing:0.12em;color:{accent};}}
      .st-main-ttl{{font-family:'Montserrat',sans-serif;font-size:44px;font-weight:900;margin-bottom:70px;display:flex;flex-direction:column;gap:8px;}}
      .st-main-ttl small{{font-size:17px;font-weight:700;letter-spacing:0.08em;}}
      .st-sub-ttl{{font-family:'Montserrat',sans-serif;font-size:28px;font-weight:900;display:flex;flex-direction:column;gap:2px;}}
      .st-sub-ttl small{{font-size:13px;letter-spacing:0.2em;color:{accent};}}
      .st-list{{width:100%;display:flex;flex-direction:column;gap:10px;margin-bottom:24px;}}
      .st-pill{{display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border-radius:999px;background:rgba(15,23,42,0.72);border:1.5px solid {accent};font-size:15px;font-weight:800;}}
      .st-map-box{{width:100%;background:rgba(255,255,255,0.92);color:#0F172A;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px;margin-bottom:24px;}}
      .st-map-bar{{background:{primary};color:#FFF;padding:10px;border-radius:8px;font-size:13px;font-weight:800;}}
      .st-map-grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px;}}
      .st-map-grid span{{padding:10px 6px;border-radius:8px;background:#E2E8F0;font-size:12px;font-weight:800;}}
      .st-map-lounge{{padding:12px;border-radius:8px;border:1.5px dashed {primary};font-size:12px;font-weight:800;}}
      .st-foot{{width:360px;height:14px;background:linear-gradient(90deg,#94A3B8,#E2E8F0,#94A3B8);border-radius:4px;box-shadow:0 8px 14px rgba(0,0,0,0.45);}}
      /* Slide 9: Collateral */
      .s9-grid{{gap:22px;}}
      .s9-top{{display:grid;grid-template-columns:1.25fr 0.72fr 0.85fr;gap:28px;align-items:start;}}
      .s9-bot{{display:grid;grid-template-columns:1fr 1.35fr;gap:28px;align-items:end;}}
      .col-group{{display:flex;flex-direction:column;gap:8px;}}
      .col-group.center{{align-items:center;}}
      .item-chip{{align-self:center;padding:6px 22px;border-radius:999px;background:{primary};font-size:15px;font-weight:800;box-shadow:0 4px 12px rgba(0,0,0,0.25);}}
      .dim-wrap{{display:flex;align-items:center;gap:10px;}}
      .ld-card{{flex:1;height:155px;border-radius:8px;padding:16px 22px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 12px 28px rgba(0,0,0,0.35);border:2px dashed rgba(255,255,255,0.35);}}
      .ld-card:not(.back) strong{{display:block;font-family:'Montserrat',sans-serif;font-size:38px;font-weight:900;}}
      .ld-right{{font-family:'Montserrat',sans-serif;font-size:28px;font-weight:900;color:{accent};text-align:right;line-height:1.1;}}
      .ld-rules{{font-size:13px;line-height:1.55;max-width:74%;}}
      .ld-rules strong{{display:inline-block;font-size:15px;font-weight:800;color:{accent};margin-bottom:4px;}}
      .qr-mini{{width:92px;height:92px;background:#FFF;padding:5px;border-radius:6px;flex:none;}}
      .lanyard-strap{{width:34px;height:44px;background:linear-gradient(180deg,{primary},{bg_dark});border-radius:6px 6px 0 0;margin-bottom:-8px;border:2px solid #CBD5E1;}}
      .btc-card{{width:210px;height:320px;border-radius:12px;padding:24px 16px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;box-shadow:0 18px 36px rgba(0,0,0,0.42);border:2px solid rgba(255,255,255,0.25);}}
      .btc-m{{font-family:'Montserrat',sans-serif;font-size:52px;font-weight:900;}}
      .btc-role{{width:100%;background:#FFFFFF;color:{primary};padding:12px;border-radius:8px;text-align:center;font-family:'Montserrat',sans-serif;font-size:24px;font-weight:900;}}
      .poster-card{{width:250px;height:370px;border-radius:10px;padding:22px 18px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;text-align:center;box-shadow:0 18px 36px rgba(0,0,0,0.42);}}
      .p-sub{{font-size:11px;font-weight:700;letter-spacing:0.08em;}}
      .p-m{{font-family:'Montserrat',sans-serif;font-size:64px;font-weight:900;}}
      .p-sl{{font-size:15px;font-weight:800;color:{accent};}}
      .inv-card{{flex:1;height:250px;border-radius:10px;padding:24px;display:grid;grid-template-columns:42% 58%;gap:16px;align-items:center;box-shadow:0 16px 34px rgba(0,0,0,0.38);}}
      .inv-l strong{{display:block;font-family:'Montserrat',sans-serif;font-size:48px;font-weight:900;}}
      .inv-l span{{font-size:13px;font-weight:800;color:{accent};}}
      .inv-r small{{font-size:12px;font-weight:800;color:{accent};letter-spacing:0.12em;}}
      .inv-r h4{{font-family:'Montserrat',sans-serif;font-size:20px;font-weight:900;margin:6px 0 8px;}}
      .inv-r p{{font-size:13px;line-height:1.45;color:#E2E8F0;}}
      .envelope{{height:250px;border-radius:10px;position:relative;overflow:hidden;box-shadow:0 16px 34px rgba(0,0,0,0.38);border:2px solid rgba(255,255,255,0.2);}}
      .env-flap{{position:absolute;top:0;left:0;right:0;height:55%;background:rgba(255,255,255,0.12);clip-path:polygon(0 0, 100% 0, 50% 100%);border-bottom:2px solid rgba(255,255,255,0.25);}}
    </style></head><body>"""

    gala_banner_slide_html = f"""<section class="slide slide-light" id="s2g">
          <div class="top-bar">{client_name} PRESENTS · {gala_label}</div>
          <div class="s2-frame">{kv_mini_artwork(compact=False, include_gala=True)}</div>
          <div class="pill-tag">KEY VISUAL — BANNER {gala_label}</div>
          <div class="bot-bar"></div>
        </section>"""

    ver_num = version or cycle_version
    fp_short = rendered_gate1_fp[:12]
    if gate1_only:
        if show_gala_banner_slide:
            slides_to_render = [slides_html[0], slides_html[1], gala_banner_slide_html]
            slide_names = ["01-concept", "02-master-kv", "03-gala-banner-kv"]
        else:
            slides_to_render = slides_html[:2]
            slide_names = ["01-concept", "02-key-visual"]
        out_dir = project_dir / "output" / "gate1-kv" / f"v{ver_num}-{fp_short}"
        pdf_name = f"{ev_code}-gate1-kv-v{ver_num}-{fp_short}.pdf"
        overview_name = f"gate1-kv-v{ver_num}-{fp_short}-overview.png"

        # Nếu thư mục bản xuất này đã có snapshot hợp lệ VÀ PDF nguyên vẹn đúng SHA-256 -> tái sử dụng
        existing_pdf = out_dir / pdf_name
        existing_snap = out_dir / "snapshot"
        if existing_pdf.is_file() and (existing_snap / "manifest.json").is_file():
            try:
                existing_bundle = kv_engine.load_verified_snapshot(project_dir, str(existing_snap), rendered_gate1_fp)
                if kv_engine.verify_gate1_reusable_artifacts(out_dir, existing_bundle, pdf_name):
                    rel_snap = str(existing_snap.relative_to(project_dir)).replace("\\", "/")
                    reg = kv_engine.record_gate1_export(
                        project_dir,
                        version=ver_num,
                        fingerprint=rendered_gate1_fp,
                        pdf_path=str(existing_pdf),
                        snapshot_dir=rel_snap,
                        cycle_version=cycle_version,
                    )
                    existing_ov = out_dir / overview_name
                    return {
                        "mode": "gate1_kv",
                        "version": ver_num,
                        "cycle_version": cycle_version,
                        "pdf": str(existing_pdf),
                        "overview": str(existing_ov) if existing_ov.is_file() else None,
                        "slides_dir": str(out_dir / "slides-png"),
                        "snapshot_dir": str(existing_snap),
                        "kv_fingerprint": rendered_gate1_fp,
                        "registered": reg["registered"],
                        "stale_cycle": reg["stale_cycle"],
                        "reused_existing": True,
                    }
            except PermissionError:
                pass

        work_dir = out_dir.parent / f".gate1-staging-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    else:
        if show_gala_banner_slide:
            slides_to_render = [slides_html[0], slides_html[1], gala_banner_slide_html, *slides_html[2:]]
            slide_names = [
                "01-concept", "02-master-kv", "03-gala-banner-kv", "04-san-khau-spec", "05-phoi-canh-gala",
                "06-layout-ban-tiec", "07-photobooth-spec", "08-phoi-canh-foyer",
                "09-standee-3-mau", "10-bo-an-pham-nhan-dien",
            ]
        else:
            slides_to_render = slides_html
            slide_names = [
                "01-concept", "02-key-visual", "03-san-khau-spec", "04-phoi-canh-gala",
                "05-layout-ban-tiec", "06-photobooth-spec", "07-phoi-canh-foyer",
                "08-standee-3-mau", "09-bo-an-pham-nhan-dien",
            ]
        out_dir = project_dir / "output" / "untra-proposal"
        pdf_name = f"{ev_code}-untra-proposal-9slides.pdf"
        overview_name = "untra-9slides-overview.png"
        work_dir = out_dir.parent / f".untra-proposal-staging-{os.getpid()}-{uuid.uuid4().hex[:8]}"

    # Đánh số id="s1"..id="sN" tuần tự để locator Playwright khớp cả chế độ 2/9 slide lẫn 3/10 slide (có Banner Gala)
    normalized_slides = [
        re.sub(r'id="s[^"]+"', f'id="s{idx}"', sl, count=1)
        for idx, sl in enumerate(slides_to_render, 1)
    ]
    doc = doc_head + "".join(normalized_slides) + "</body></html>"
    png_dir = work_dir / "slides-png"
    png_dir.mkdir(parents=True, exist_ok=True)
    html_path = work_dir / "proposal.html"
    html_path.write_text(doc, encoding="utf-8")
    pdf_path = work_dir / pdf_name

    try:
        slide_pngs: list[tuple[str, Path]] = []
        with sync_playwright() as pw:
            br = composer.launch_chromium(pw)
            pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            pg.goto(html_path.as_uri(), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            for idx, sname in enumerate(slide_names, 1):
                p_out = png_dir / f"{sname}.png"
                pg.locator(f"#s{idx}").screenshot(path=str(p_out))
                slide_pngs.append((sname, p_out))
            pg.pdf(
                path=str(pdf_path),
                width="1920px",
                height="1080px",
                print_background=True,
                margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            )
            br.close()

        sheet = qa.build_contact_sheet(slide_pngs, work_dir / overview_name)

        if gate1_only:
            pdf_bytes = pdf_path.read_bytes()
            if len(pdf_bytes) < 5 or not pdf_bytes.startswith(b"%PDF-"):
                raise RuntimeError(f"PDF Gate 1 xuất ra không hợp lệ hoặc rỗng: {pdf_path}")
            pdf_sha = hashlib.sha256(pdf_bytes).hexdigest()
            ov_sha = hashlib.sha256(sheet.read_bytes()).hexdigest() if (sheet and Path(sheet).is_file()) else ""
            staged_snap = work_dir / "snapshot"
            kv_engine.write_gate1_snapshot(
                snapshot_dir=staged_snap,
                event=event,
                version=ver_num,
                cycle_version=cycle_version,
                fingerprint=rendered_gate1_fp,
                asset_bytes=rendered_asset_bytes,
                asset_exts=rendered_asset_exts,
                pdf_name=pdf_name,
                pdf_sha256=pdf_sha,
                overview_name=overview_name if ov_sha else "",
                overview_sha256=ov_sha,
            )
            staged_bundle = kv_engine.load_verified_snapshot(project_dir, str(staged_snap), rendered_gate1_fp)
            if not kv_engine.verify_gate1_reusable_artifacts(work_dir, staged_bundle, pdf_name):
                raise RuntimeError("Kiểm tra toàn vẹn PDF Gate 1 trong staging thất bại.")

            with kv_engine.project_lock(project_dir):
                reused = False
                if (out_dir / pdf_name).is_file() and (out_dir / "snapshot" / "manifest.json").is_file():
                    try:
                        live_snap = kv_engine.load_verified_snapshot(project_dir, str(out_dir / "snapshot"), rendered_gate1_fp)
                        if kv_engine.verify_gate1_reusable_artifacts(out_dir, live_snap, pdf_name):
                            reused = True
                    except PermissionError:
                        reused = False
                if reused:
                    shutil.rmtree(work_dir, ignore_errors=True)
                else:
                    g1_backup = out_dir.parent / f".gate1-backup-{os.getpid()}-{uuid.uuid4().hex[:8]}"
                    moved_old = False
                    published_g1 = False
                    restored_g1 = False
                    try:
                        if out_dir.exists():
                            os.replace(out_dir, g1_backup)
                            moved_old = True
                        os.replace(work_dir, out_dir)
                        published_g1 = True
                    except Exception:
                        if moved_old and g1_backup.exists() and not out_dir.exists():
                            try:
                                os.replace(g1_backup, out_dir)
                                restored_g1 = True
                            except Exception:
                                restored_g1 = False
                        raise
                    finally:
                        if (published_g1 or restored_g1) and g1_backup.exists():
                            shutil.rmtree(g1_backup, ignore_errors=True)

            final_pdf = out_dir / pdf_name
            final_snap = out_dir / "snapshot"
            final_ov = out_dir / overview_name
            rel_snap = str(final_snap.relative_to(project_dir)).replace("\\", "/")
            reg = kv_engine.record_gate1_export(
                project_dir,
                version=ver_num,
                fingerprint=rendered_gate1_fp,
                pdf_path=str(final_pdf),
                snapshot_dir=rel_snap,
                cycle_version=cycle_version,
            )
            return {
                "mode": "gate1_kv",
                "version": ver_num,
                "cycle_version": cycle_version,
                "pdf": str(final_pdf),
                "overview": str(final_ov) if final_ov.is_file() else None,
                "slides_dir": str(out_dir / "slides-png"),
                "snapshot_dir": str(final_snap),
                "kv_fingerprint": rendered_gate1_fp,
                "registered": reg["registered"],
                "stale_cycle": reg["stale_cycle"],
                "reused_existing": reused,
            }

        # Gate 2: xác thực lại phê duyệt KV lẫn dữ kiện sự kiện vẫn khớp bản đã dựng trước khi công bố
        assert approved_bundle is not None
        with kv_engine.project_lock(project_dir):
            live_event = json.loads((project_dir / "event.json").read_text(encoding="utf-8"))
            content_lock.enforce_lock(live_event)
            live_bundle = kv_engine.load_verified_approved_snapshot(project_dir, live_event)
            if live_bundle["fingerprint"] != approved_bundle["fingerprint"]:
                raise PermissionError(
                    "[GATE 2 CHẶN] Bản Key Visual được duyệt đã thay đổi trong lúc đang dựng deck. "
                    "Hủy công bố đầu ra cũ; hãy chạy lại `eda untra-deck <project_dir>`."
                )
            if _compute_rendered_content_digest(live_event) != rendered_content_digest:
                raise PermissionError(
                    "[GATE 2 CHẶN] Dữ kiện sự kiện (ngày/giờ/địa điểm/thông số vận hành) đã thay đổi trong lúc đang dựng deck. "
                    "Hủy công bố đầu ra cũ; hãy chạy lại `eda untra-deck <project_dir>`."
                )

            backup_dir = out_dir.parent / f".untra-proposal-backup-{os.getpid()}-{uuid.uuid4().hex[:8]}"
            moved_old = False
            published = False
            restored_ok = False
            try:
                if out_dir.exists():
                    os.replace(out_dir, backup_dir)
                    moved_old = True
                os.replace(work_dir, out_dir)
                published = True
            except Exception:
                if moved_old and backup_dir.exists() and not out_dir.exists():
                    try:
                        os.replace(backup_dir, out_dir)
                        restored_ok = True
                    except Exception:
                        restored_ok = False
                raise
            finally:
                # Chỉ dọn bản sao lưu sau khi công bố thành công hoặc khôi phục thành công
                if (published or restored_ok) and backup_dir.exists():
                    shutil.rmtree(backup_dir, ignore_errors=True)

        final_pdf = out_dir / pdf_name
        final_overview = out_dir / overview_name
        final_png_dir = out_dir / "slides-png"
        return {
            "mode": "full_9slides",
            "version": int((approved_bundle["manifest"] or {}).get("version", ver_num)),
            "pdf": str(final_pdf),
            "overview": str(final_overview) if final_overview.exists() else None,
            "slides_dir": str(final_png_dir),
            "kv_fingerprint": approved_bundle["fingerprint"],
            "approved_snapshot_dir": approved_bundle["snapshot_dir"],
        }
    except Exception:
        if work_dir.exists() and work_dir != out_dir:
            shutil.rmtree(work_dir, ignore_errors=True)
        raise
