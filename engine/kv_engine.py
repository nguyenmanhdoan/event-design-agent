"""Key Visual (KV) Art Direction & Prompt Engine for Multi-Industry Events.

Builds structured, text-free 8K-style KV background prompts tailored to each
event category and brand palette, and wires approved KV artwork into event.json.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

import composer

_HEX_PREFIX_RE = re.compile(r"^[0-9a-f]{8,64}$")

STYLE_BLUEPRINTS = {
    "corporate_tech": {
        "label": "Corporate / Tech Summit",
        "scene": (
            "photorealistic 3D abstract architectural light sculpture, sweeping luminous glass ribbons, "
            "precision geometric light waves, subtle holographic depth and bokeh particles"
        ),
        "mood": "futuristic, authoritative, crisp, high-contrast executive keynote atmosphere",
        "overlay": "rgba(6, 11, 25, 0.42)",
    },
    "luxury_gala": {
        "label": "Luxury Gala Dinner / Awards Night",
        "scene": (
            "photorealistic 3D luxury gold silk ribbons and champagne metallic light streams, "
            "warm volumetric stage spotlights, fine stardust shimmer on deep velvet obsidian backdrop"
        ),
        "mood": "opulent, black-tie prestigious, cinematic warm gold reflections",
        "overlay": "rgba(10, 13, 24, 0.38)",
    },
    "real_estate_grand": {
        "label": "Real Estate / Groundbreaking / Opening",
        "scene": (
            "monumental 3D golden architectural skyline rays, dramatic crimson and champagne gold "
            "rising light pillars, grand ceremonial perspective with warm luxury glow"
        ),
        "mood": "prestigious, prosperous, monumental, celebratory milestone",
        "overlay": "rgba(26, 11, 14, 0.42)",
    },
    "fmcg_festival": {
        "label": "FMCG / Brand Activation / Music Festival",
        "scene": (
            "vibrant 3D dynamic fluid waves, neon magenta and electric amber light trails, "
            "energetic festival stage laser haze, glossy 3D floating geometric prisms"
        ),
        "mood": "high-energy, youthful, bold, pop-culture activation spectacle",
        "overlay": "rgba(19, 7, 46, 0.36)",
    },
    "medical_summit": {
        "label": "Medical / Healthcare / Pharmaceutical Summit",
        "scene": (
            "clean 3D translucent frosted glass molecular waves, soft teal and clinical sky-blue "
            "luminous light arcs on a bright pearlescent white-silver studio environment"
        ),
        "mood": "trustworthy, scientific, serene, precision modern healthcare",
        "overlay": "rgba(244, 248, 251, 0.30)",
    },
    "product_launch": {
        "label": "Flagship Product Launch",
        "scene": (
            "cinematic dark studio monolith stage with dramatic rim lighting, sleek reflective glass "
            "horizon, concentrated spotlight beam creating sculptural shadow and mist"
        ),
        "mood": "iconic, dramatic reveal, Apple/automotive launch keynote aesthetic",
        "overlay": "rgba(6, 10, 20, 0.40)",
    },
    "yep_gala_milestone": {
        "label": "Year End Party / Gala Dinner / Lễ Vinh Danh (Untra Group)",
        "scene": (
            "grand futuristic illuminated city skyline horizon with dynamic sweeping golden and brand-colored "
            "light waves converging toward the center, celebratory sparkling bokeh particles, dramatic luminous "
            "perspective road symbolizing growth and breakthrough"
        ),
        "mood": "triumphant, celebratory, prestigious corporate milestone, vibrant gala night energy",
        "overlay": "rgba(6, 20, 14, 0.25)",
    },
    "teambuilding_outdoor": {
        "label": "Teambuilding Bãi Biển / Ngoài Trời (Untra Group)",
        "scene": (
            "vibrant sunny tropical resort beachfront and lush green lawn festival atmosphere, "
            "dynamic energetic curved ribbon streaks, bright geometric energy waves, crisp daylight clarity"
        ),
        "mood": "energetic, team spirit, bold outdoor adventure, high-impact corporate bonding",
        "overlay": "rgba(10, 22, 48, 0.28)",
    },
}

UNTRA_3D_SCENE_PROMPTS = {
    "gala_stage_spec": (
        "3D architectural studio render on clean neutral grey background (#A3A8B0), front elevation view of a "
        "luxury corporate Gala Dinner / Year End Party stage (10m wide x 5m deep x 0.6m high): centered blank "
        "8m x 4m rectangular LED screen framed symmetrically on left and right by layered angular 3D wing panels "
        "in {primary} with glowing {accent} LED strip edges, 3 stepped LED-lit stage stairs along the front, "
        "4 moving-head beam lights on stage floor. ZERO text on the LED screen."
    ),
    "gala_ballroom": (
        "Photorealistic 3D interior render of a 5-star grand hotel ballroom (Adora / White Palace / GEM Center style) "
        "set up for a corporate Gala Dinner & Year End Party: round banquet tables for 10 guests with crisp white "
        "tablecloths, white chair covers with golden satin bows, warm chandeliers, dramatic {primary} and {accent} "
        "moving-head spotlight beams from ceiling truss, centered grand stage with 3D layered {primary} wings and "
        "a completely blank dark central 8m x 4m LED screen ready for KV compositing. ZERO text."
    ),
    "gala_photobooth_spec": (
        "3D architectural studio render on clean neutral grey background (#A3A8B0) of a 6m x 3m corporate Gala Dinner "
        "check-in photobooth on a sleek 1m-deep raised {primary} carpet platform with glowing LED perimeter strip "
        "and soft floor reflection. The backdrop wall is completely flat and blank solid dark {bg} ready for KV compositing. ZERO text."
    ),
    "gala_foyer_experience": (
        "Photorealistic 3D architectural render of a luxury 5-star hotel ballroom foyer / pre-function area for a "
        "Year End Party: marble reflective floor, 6m x 3m check-in photobooth on a {primary} carpet platform on the left, "
        "5 sleek illuminated standing experience totems in the center, a modern backlit Wish Tree / message wall board, "
        "a branded gift redemption counter on the right, and white cocktail tables with round pouf seating in the foreground. "
        "Color theme: {primary} and {accent}. ZERO text."
    ),
    "teambuilding_outdoor": (
        "Photorealistic 3D wide-angle render of a luxury resort beachfront teambuilding arena in Vietnam: "
        "sunny blue sky, golden sand and green lawn, large inflatable arch welcome gate and outdoor stage backdrop "
        "framed in {primary} and {accent} flags and feather banners, team activity zone cones and obstacles in foreground. ZERO text."
    ),
}


def build_untra_scene_prompt(event: dict, scene_key: str) -> str:
    theme = composer.resolve_theme(event)
    tpl = UNTRA_3D_SCENE_PROMPTS.get(scene_key, UNTRA_3D_SCENE_PROMPTS["gala_ballroom"])
    return tpl.format(primary=theme["primary"], accent=theme["accent"], bg=theme["bg"])


def build_kv_prompt(event: dict, style_override: str | None = None, ratio: str = "16:9") -> dict:
    style_key = style_override or event.get("theme") or "corporate_tech"
    bp = STYLE_BLUEPRINTS.get(style_key, STYLE_BLUEPRINTS["corporate_tech"])
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}

    prompt = (
        f"Create a high-end {ratio} Event Key Visual background artwork for '{ev.get('name', 'Corporate Event')}'. "
        f"Visual style ({bp['label']}): {bp['scene']}. "
        f"Color palette: base background {theme['bg']}, primary luminous accent {theme['primary']}, "
        f"secondary highlight {theme['accent']}. "
        f"Mood: {bp['mood']}. "
        f"Composition: Keep the left 58% cleaner and calmer with smooth atmospheric depth as negative space "
        f"for typography overlay; concentrate the richest 3D light sculpture and focal energy on the right 42%. "
        f"CRITICAL: ZERO text, ZERO letters, ZERO numbers, ZERO logos, ZERO watermarks."
    )
    return {
        "style": style_key,
        "label": bp["label"],
        "recommended_overlay": bp["overlay"],
        "prompt": prompt,
    }


def build_anniversary_logo_prompt(event: dict) -> dict:
    """Build Art Direction prompt for a 3D Anniversary / Milestone Logo (e.g. 10 YEARS, 20 YEARS)."""
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}
    untra = event.get("untra_proposal") or {}
    milestone = untra.get("milestone_badge") or "20 YEARS"
    brand_name = (event.get("brand") or {}).get("name") or ev.get("name") or "CORPORATE"
    prompt = (
        f"Design a bespoke 3D sculptural corporate anniversary emblem logo reading '{milestone}' "
        f"for {brand_name} ({ev.get('name', 'Year End Party & Gala Dinner')}). "
        f"Style: Sleek glossy 3D metallic and layered gradient bevels in primary color {theme['primary']} "
        f"and luminous highlight {theme['accent']}, featuring an upward sweeping dynamic ribbon/leaf/wing stroke "
        f"integrated into the digits symbolizing sustainable growth, breakthrough and triumph, with subtle specular light flares. "
        f"Composition: Centered isolated emblem on a pure solid clean white background (#FFFFFF) for Concept Slide "
        f"and Key Visual compositing. Crisp professional agency logo craft, ZERO extra small text or watermarks."
    )
    return {"milestone": milestone, "prompt": prompt}


def _sha256_raw_bytes(rel_or_abs: str | None, data: bytes | None) -> str:
    if not rel_or_abs:
        return ""
    if data is None:
        return f"missing:{rel_or_abs}"
    return hashlib.sha256(data).hexdigest()


def _file_sha256(project_dir: Path, rel_or_abs: str | None) -> str:
    if not rel_or_abs:
        return ""
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = project_dir / p
    try:
        resolved = p.resolve()
        if not resolved.is_file():
            return f"missing:{rel_or_abs}"
        h = hashlib.sha256()
        with resolved.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return f"unreadable:{rel_or_abs}"


def compute_kv_fingerprint(
    project_dir: Path,
    event: dict,
    asset_bytes_override: dict[str, bytes | None] | None = None,
) -> str:
    """Compute a deterministic SHA-256 fingerprint for all Gate 1 Slide 01-02 assets, copy, and colors.

    When `asset_bytes_override` is supplied (e.g. from the exact bytes read into Gate 1 HTML/PDF),
    hashing uses those in-memory bytes directly to prevent TOCTOU drift during rendering.
    """
    ev = event.get("event") or {}
    brand = event.get("brand") or {}
    kv = event.get("master_kv") or {}
    untra = event.get("untra_proposal") or {}
    theme = composer.resolve_theme(event)
    ov = asset_bytes_override or {}

    def _hash_asset(key: str, rel_or_abs: str | None) -> str:
        if key in ov:
            return _sha256_raw_bytes(rel_or_abs, ov[key])
        return _file_sha256(project_dir, rel_or_abs)

    payload = {
        "theme": {
            "primary": theme.get("primary") or "",
            "accent": theme.get("accent") or "",
            "bg": theme.get("bg") or "",
            "bg_alt": theme.get("bg_alt") or "",
        },
        "brand_name": brand.get("name") or "",
        "brand_logo": brand.get("logo") or "",
        "brand_logo_sha256": _hash_asset("brand_logo", brand.get("logo")),
        "event_kicker": ev.get("kicker") or "",
        "event_tagline": ev.get("tagline") or "",
        "milestone_badge": untra.get("milestone_badge") or "",
        "milestone_sub": untra.get("milestone_sub") or "",
        "concept_left_title": untra.get("concept_left_title") or "",
        "concept_left_body": untra.get("concept_left_body") or "",
        "concept_right_title": untra.get("concept_right_title") or "",
        "concept_right_body": untra.get("concept_right_body") or "",
        "background_image": kv.get("background_image") or "",
        "background_sha256": _hash_asset("background_image", kv.get("background_image")),
        "lockup_image": kv.get("lockup_image") or "",
        "lockup_sha256": _hash_asset("lockup_image", kv.get("lockup_image")),
        "overlay": kv.get("overlay") if kv.get("overlay") is not None else "",
        "milestone_logo_image": untra.get("milestone_logo_image") or "",
        "milestone_logo_sha256": _hash_asset("milestone_logo_image", untra.get("milestone_logo_image")),
        "venue_photo": untra.get("venue_photo") or "",
        "venue_photo_sha256": _hash_asset("venue_photo", untra.get("venue_photo")),
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def record_gate1_export(
    project_dir: Path,
    version: int,
    fingerprint: str,
    pdf_path: str = "",
) -> dict:
    """Persist each distinct Gate 1 export keyed by its unique SHA-256 fingerprint."""
    cfg_path = project_dir / "event.json"
    event = json.loads(cfg_path.read_text(encoding="utf-8"))
    cur = event.get("kv_approval") or {"approved": False, "version": version, "note": "", "history": []}
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    raw_exports = cur.get("gate1_exports") or {}
    exports: dict[str, dict] = {}
    if isinstance(raw_exports, dict):
        for meta in raw_exports.values():
            if isinstance(meta, dict) and meta.get("fingerprint"):
                exports[str(meta["fingerprint"])] = meta
    exports[fingerprint] = {
        "version": version,
        "fingerprint": fingerprint,
        "pdf": pdf_path,
        "at": now,
    }
    cur["last_gate1_version"] = version
    cur["last_gate1_fingerprint"] = fingerprint
    cur["last_gate1_at"] = now
    cur["gate1_exports"] = exports
    event["kv_approval"] = cur
    cfg_path.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
    return cur


def apply_kv_assets(
    project_dir: Path,
    bg_path: str | None = None,
    lockup_path: str | None = None,
    milestone_logo_path: str | None = None,
    venue_photo_path: str | None = None,
    overlay: str | None = None,
) -> dict:
    cfg_path = project_dir / "event.json"
    event = json.loads(cfg_path.read_text(encoding="utf-8"))
    assets_dir = project_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    kv = event.setdefault("master_kv", {})
    untra = event.setdefault("untra_proposal", {})

    def _copy_in(src_str: str, target_stem: str) -> str:
        src = Path(src_str).expanduser().resolve()
        if not src.exists():
            raise FileNotFoundError(f"Không tìm thấy file ảnh: {src}")
        dst = (assets_dir / f"{target_stem}{src.suffix.lower() or '.png'}").resolve()
        if src != dst:
            shutil.copy2(src, dst)
        return f"assets/{dst.name}"

    changed_fields: list[str] = []
    if bg_path:
        kv["background_image"] = _copy_in(bg_path, "kv-bg")
        changed_fields.append("background_image")
    if lockup_path:
        kv["lockup_image"] = _copy_in(lockup_path, "kv-lockup")
        changed_fields.append("lockup_image")
    if milestone_logo_path:
        untra["milestone_logo_image"] = _copy_in(milestone_logo_path, "milestone-logo")
        changed_fields.append("milestone_logo_image")
    if venue_photo_path:
        untra["venue_photo"] = _copy_in(venue_photo_path, "venue-real-hall")
        changed_fields.append("venue_photo")
    if overlay is not None:
        kv["overlay"] = overlay
        changed_fields.append("overlay")

    invalidated = False
    if changed_fields:
        cur = event.get("kv_approval") or {"approved": False, "version": 1, "note": "", "history": []}
        was_approved = cur.get("approved") is True
        cur["approved"] = False
        cur["approved_fingerprint"] = None
        if was_approved:
            invalidated = True
            ver = int(cur.get("version", 1))
            history = list(cur.get("history") or [])
            reason = f"Tự động hủy duyệt do cập nhật tài sản KV ({', '.join(changed_fields)})"
            history.append({
                "version": ver,
                "status": "INVALIDATED",
                "note": reason,
                "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            cur["version"] = ver + 1
            cur["note"] = reason
            cur["history"] = history
        event["kv_approval"] = cur

    cfg_path.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "master_kv": kv,
        "untra_proposal_assets": {k: untra.get(k) for k in ("milestone_logo_image", "venue_photo") if untra.get(k)},
        "kv_approval_invalidated": invalidated,
        "kv_fingerprint": compute_kv_fingerprint(project_dir, event),
    }


def is_kv_approved(event: dict, project_dir: Path | None = None) -> bool:
    cur = event.get("kv_approval") or {}
    if cur.get("approved") is not True:
        return False
    if project_dir is not None:
        approved_fp = cur.get("approved_fingerprint")
        if not approved_fp:
            return False
        return approved_fp == compute_kv_fingerprint(project_dir, event)
    return True


def set_kv_decision(
    project_dir: Path,
    approved: bool,
    note: str = "",
    expected_fingerprint: str | None = None,
) -> dict:
    cfg_path = project_dir / "event.json"
    event = json.loads(cfg_path.read_text(encoding="utf-8"))
    cur = event.get("kv_approval") or {"approved": False, "version": 1, "history": []}
    ver = int(cur.get("version", 1))
    fp = compute_kv_fingerprint(project_dir, event)

    if approved:
        raw_exports = cur.get("gate1_exports") or {}
        active_fps: list[str] = []
        if isinstance(raw_exports, dict):
            for meta in raw_exports.values():
                if isinstance(meta, dict) and meta.get("fingerprint"):
                    efp = str(meta["fingerprint"]).strip().lower()
                    if efp and efp not in active_fps:
                        active_fps.append(efp)
        last_gate1_fp = (cur.get("last_gate1_fingerprint") or "").strip().lower()
        if last_gate1_fp and last_gate1_fp not in active_fps:
            active_fps.append(last_gate1_fp)

        if not active_fps:
            raise PermissionError(
                "[GATE 1 CHẶN] Chưa có bản xuất Gate 1 để duyệt! "
                "Bắt buộc chạy `eda gate1 <project_dir>` để xuất Slide 01 & Slide 02 và lấy mã `--fingerprint` trước khi chạy `eda kv approve`."
            )

        req = (expected_fingerprint or "").strip().lower()
        if not req:
            sample = (last_gate1_fp or active_fps[-1])[:12]
            raise PermissionError(
                "[GATE 1 CHẶN] Bắt buộc truyền mã duyệt `--fingerprint <mã-gate1>` của đúng bản đã gửi khách! "
                f"Ví dụ: `eda kv approve <project_dir> --fingerprint {sample} --note \"Đã duyệt KV\"`."
            )
        if not _HEX_PREFIX_RE.match(req):
            raise PermissionError(
                f"[GATE 1 CHẶN] Mã `--fingerprint` không hợp lệ (`{expected_fingerprint}`): "
                "cần chuỗi hex hợp lệ dài ít nhất 8 ký tự (khớp mã in ra khi chạy `eda gate1`)."
            )

        matches = [efp for efp in active_fps if efp.startswith(req)]
        if not matches:
            raise PermissionError(
                f"[GATE 1 CHẶN] Không tìm thấy bản xuất Gate 1 đang hiệu lực nào khớp mã `{req}`."
            )
        if len(matches) > 1:
            raise PermissionError(
                f"[GATE 1 CHẶN] Tiền tố `{req}` khớp nhiều hơn một bản xuất Gate 1 ({len(matches)} bản). "
                "Hãy truyền mã dài hơn hoặc đủ 12–64 ký tự để xác định duy nhất một bản xuất."
            )
        matched_fp = matches[0]
        if fp.lower() != matched_fp:
            raise PermissionError(
                f"[GATE 1 CHẶN] Tài sản/nội dung Slide Concept & KV hiện tại (`{fp[:12]}`) KHÔNG khớp với bản Gate 1 được chọn duyệt (`{matched_fp[:12]}`)! "
                "Hãy khôi phục đúng bản đã gửi khách hoặc chạy `eda gate1 <project_dir>` cho bản hiện tại rồi duyệt bằng mã mới."
            )

    history = list(cur.get("history") or [])
    history.append({
        "version": ver,
        "status": "APPROVED" if approved else "REJECTED",
        "note": note,
        "fingerprint": fp,
        "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    cur["approved"] = approved
    cur["approved_fingerprint"] = fp if approved else None
    if not approved:
        cur["last_gate1_fingerprint"] = None
        cur["gate1_exports"] = {}
    cur["version"] = ver if approved else ver + 1
    cur["note"] = note
    cur["history"] = history
    event["kv_approval"] = cur
    cfg_path.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
    return cur
