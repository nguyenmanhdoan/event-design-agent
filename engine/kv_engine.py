"""Key Visual (KV) Art Direction & Prompt Engine for Multi-Industry Events.

Builds structured, text-free 8K-style KV background prompts tailored to each
event category and brand palette, and wires approved KV artwork into event.json.
"""

from __future__ import annotations

import base64
import contextlib
import copy
import hashlib
import json
import os
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path

import composer
import ref_inspector

_HEX_PREFIX_RE = re.compile(r"^[0-9a-f]{8,64}$")
_SNAPSHOT_ASSET_KEYS = (
    "background_image",
    "brand_logo",
    "milestone_logo_image",
    "lockup_image",
    "slogan_lockup_image",
    "gala_lockup_image",
    "venue_photo",
)


@contextlib.contextmanager
def project_lock(project_dir: Path):
    """Per-project exclusive advisory file lock to serialize Gate 1 / Gate 2 state updates."""
    project_dir.mkdir(parents=True, exist_ok=True)
    lock_path = project_dir / ".eda-gate.lock"
    fh = lock_path.open("a+b")
    try:
        fh.seek(0)
        if os.name == "nt":
            import msvcrt

            if lock_path.stat().st_size == 0:
                fh.write(b"0")
                fh.flush()
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        try:
            fh.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        fh.close()


def atomic_write_json(path: Path, data: dict) -> None:
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, path)


_atomic_write_json = atomic_write_json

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
    base = tpl.format(primary=theme["primary"], accent=theme["accent"], bg=theme["bg"])
    cat_map = {
        "gala_stage_spec": ("stage", "kv", "general"),
        "gala_ballroom": ("stage", "kv", "general"),
        "gala_photobooth_spec": ("photobooth", "kv", "general"),
        "gala_foyer_experience": ("welcome-gate", "photobooth", "general"),
        "teambuilding_outdoor": ("welcome-gate", "stage", "general"),
    }
    ref_cue = ref_inspector.get_reference_prompt_snippet(event, cat_map.get(scene_key, ("stage", "general")))
    if not ref_cue:
        return base
    idx = base.rfind("ZERO text")
    if idx != -1:
        return f"{base[:idx]}{ref_cue}{base[idx:]}"
    return f"{base} {ref_cue}".strip()


def build_kv_prompt(event: dict, style_override: str | None = None, ratio: str = "16:9") -> dict:
    style_key = style_override or event.get("theme") or "corporate_tech"
    bp = STYLE_BLUEPRINTS.get(style_key, STYLE_BLUEPRINTS["corporate_tech"])
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}
    ref_cue = ref_inspector.get_reference_prompt_snippet(event, ("kv", "general"))

    prompt = (
        f"Create a high-end {ratio} Event Key Visual background artwork for '{ev.get('name', 'Corporate Event')}'. "
        f"Visual style ({bp['label']}): {bp['scene']}. "
        f"Color palette: base background {theme['bg']}, primary luminous accent {theme['primary']}, "
        f"secondary highlight {theme['accent']}. "
        f"Mood: {bp['mood']}. "
        f"{ref_cue}"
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
    ref_cue = ref_inspector.get_reference_prompt_snippet(event, ("slogan-gala", "kv", "general"))
    prompt = (
        f"Design a bespoke 3D sculptural corporate anniversary emblem logo reading '{milestone}' "
        f"for {brand_name} ({ev.get('name', 'Year End Party & Gala Dinner')}). "
        f"Style: Sleek glossy 3D metallic and layered gradient bevels in primary color {theme['primary']} "
        f"and luminous highlight {theme['accent']}, featuring an upward sweeping dynamic ribbon/leaf/wing stroke "
        f"integrated into the digits symbolizing sustainable growth, breakthrough and triumph, with subtle specular light flares. "
        f"{ref_cue}"
        f"Composition: Centered isolated emblem on a pure solid clean white background (#FFFFFF) for Concept Slide "
        f"and Key Visual compositing. Crisp professional agency logo craft, ZERO extra small text or watermarks."
    )
    return {"milestone": milestone, "prompt": prompt}


def build_slogan_lockup_prompt(
    event: dict,
    option_label: str = "Option 1",
    slogan_override: str | None = None,
    style_override: str | None = None,
) -> dict:
    """Build Art Direction prompt for a stylized 3D Program Slogan lockup matching each KV Option."""
    style_key = style_override or event.get("theme") or "yep_gala_milestone"
    bp = STYLE_BLUEPRINTS.get(style_key, STYLE_BLUEPRINTS["yep_gala_milestone"])
    theme = composer.resolve_theme(event)
    ev = event.get("event") or {}
    slogan = (slogan_override or ev.get("tagline") or "VỮNG BƯỚC VƯƠN XA").strip()
    ref_cue = ref_inspector.get_reference_prompt_snippet(event, ("slogan-gala", "kv", "general"))
    prompt = (
        f"Design a bespoke high-craft 3D event title typography lockup ({option_label}) reading '{slogan}' "
        f"with exact Vietnamese diacritics preserved sharply and legibly. "
        f"Art direction ({bp['label']}): sculptural 3D bevel lettering in luminous satin champagne gold, "
        f"clean pearl-white specular highlights, and dynamic brand accent strokes in {theme['primary']} and {theme['accent']}, "
        f"radiating a bright, prestigious, celebratory corporate atmosphere ({bp['mood']}). "
        f"{ref_cue}"
        f"Composition: Balanced horizontal typographic lockup centered on a pure clean solid dark backdrop ({theme['bg']}) "
        f"or clean isolated background with crisp edges ready for compositing onto the Master Key Visual. "
        f"CRITICAL: Render ONLY the exact words '{slogan}', ZERO extra subtext, ZERO watermarks, ZERO cluttered frames."
    )
    return {"option": option_label, "slogan": slogan, "style": style_key, "prompt": prompt}


def build_gala_lockup_prompt(
    event: dict,
    gala_text: str | None = None,
    style_override: str | None = None,
) -> dict:
    """Build Art Direction prompt for a bright, luxurious stylized 'GALA DINNER' typography emblem."""
    style_key = style_override or event.get("theme") or "luxury_gala"
    theme = composer.resolve_theme(event)
    kv = event.get("master_kv") or {}
    label = (gala_text or kv.get("gala_title") or "GALA DINNER").strip()
    ref_cue = ref_inspector.get_reference_prompt_snippet(event, ("slogan-gala", "kv", "general"))
    prompt = (
        f"Design an exquisite, bright, luxurious stylized typography lockup reading '{label}' for a flagship corporate gala banner. "
        f"Art direction: radiant champagne-gold and bright ivory-pearl metallic lettering blending modern high-fashion editorial serif "
        f"with graceful flowing light-ribbon swashes, crisp sunlit specular highlights, delicate fine stardust glints, "
        f"and harmonious accent reflections in {theme['primary']} and {theme['accent']}. "
        f"Tone: bright, fresh, celebratory, opulent and refined — never heavy, muddy, or dark. "
        f"{ref_cue}"
        f"Composition: Compact horizontal crest/lockup isolated cleanly on a pure solid backdrop ({theme['bg']}) "
        f"so it pairs effortlessly with the Master Key Visual and Program Slogan on Gala Dinner LED screens and backdrops. "
        f"CRITICAL: Render ONLY the exact text '{label}', ZERO extra words, ZERO watermarks, ZERO cheap neon glow."
    )
    return {"gala_text": label, "style": style_key, "prompt": prompt}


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


def build_gate1_identity_payload(event: dict) -> dict:
    """Extract the exact Gate 1 Slide 01-02 identity fields that freeze into a snapshot."""
    ev = event.get("event") or {}
    brand = event.get("brand") or {}
    kv = event.get("master_kv") or {}
    untra = event.get("untra_proposal") or {}
    theme = composer.resolve_theme(event)
    raw_gp = kv.get("gala_presets")
    gala_presets = sorted({str(x).strip() for x in raw_gp if str(x).strip()}) if isinstance(raw_gp, list) else []
    return {
        "theme": {
            "primary": theme.get("primary") or "",
            "accent": theme.get("accent") or "",
            "bg": theme.get("bg") or "",
            "bg_alt": theme.get("bg_alt") or "",
        },
        "brand_name": brand.get("name") or "",
        "brand_logo": brand.get("logo") or "",
        "event_kicker": ev.get("kicker") or "",
        "event_tagline": ev.get("tagline") or "",
        "milestone_badge": untra.get("milestone_badge") or "",
        "milestone_sub": untra.get("milestone_sub") or "",
        "concept_left_title": untra.get("concept_left_title") or "",
        "concept_left_body": untra.get("concept_left_body") or "",
        "concept_right_title": untra.get("concept_right_title") or "",
        "concept_right_body": untra.get("concept_right_body") or "",
        "background_image": kv.get("background_image") or "",
        "lockup_image": kv.get("lockup_image") or "",
        "slogan_lockup_image": kv.get("slogan_lockup_image") or "",
        "gala_lockup_image": kv.get("gala_lockup_image") or "",
        "gala_title": kv.get("gala_title") or "",
        "kv_variant_mode": kv.get("kv_variant_mode") or "",
        "gala_presets": gala_presets,
        "overlay": kv.get("overlay") if kv.get("overlay") is not None else "",
        "milestone_logo_image": untra.get("milestone_logo_image") or "",
        "venue_photo": untra.get("venue_photo") or "",
    }


def _has_v23_variant_fields(identity: dict) -> bool:
    return bool(
        (identity.get("slogan_lockup_image") or "")
        or (identity.get("gala_lockup_image") or "")
        or (identity.get("gala_title") or "")
        or (identity.get("kv_variant_mode") or "")
        or (identity.get("gala_presets") or [])
    )


def compute_kv_fingerprint_from_identity(
    identity: dict,
    asset_bytes: dict[str, bytes | None],
    formula: str | None = None,
) -> str:
    """Compute SHA-256 fingerprint using the exact formula for a snapshot version.

    Supported `formula` values:
    - `"v1"` (v2.2.4): base Gate 1 Slide 01-02 fields only.
    - `"v230"` (v2.3.0): base fields + slogan/gala lockup, gala_title, kv_variant_mode (no gala_presets).
    - `"v2"` (v2.3.1+): all v2.3.0 fields + gala_presets.
    """
    payload = {
        "theme": identity["theme"],
        "brand_name": identity["brand_name"],
        "brand_logo": identity["brand_logo"],
        "brand_logo_sha256": _sha256_raw_bytes(identity["brand_logo"], asset_bytes.get("brand_logo")),
        "event_kicker": identity["event_kicker"],
        "event_tagline": identity["event_tagline"],
        "milestone_badge": identity["milestone_badge"],
        "milestone_sub": identity["milestone_sub"],
        "concept_left_title": identity["concept_left_title"],
        "concept_left_body": identity["concept_left_body"],
        "concept_right_title": identity["concept_right_title"],
        "concept_right_body": identity["concept_right_body"],
        "background_image": identity["background_image"],
        "background_sha256": _sha256_raw_bytes(identity["background_image"], asset_bytes.get("background_image")),
        "lockup_image": identity["lockup_image"],
        "lockup_sha256": _sha256_raw_bytes(identity["lockup_image"], asset_bytes.get("lockup_image")),
        "overlay": identity["overlay"],
        "milestone_logo_image": identity["milestone_logo_image"],
        "milestone_logo_sha256": _sha256_raw_bytes(identity["milestone_logo_image"], asset_bytes.get("milestone_logo_image")),
        "venue_photo": identity["venue_photo"],
        "venue_photo_sha256": _sha256_raw_bytes(identity["venue_photo"], asset_bytes.get("venue_photo")),
    }
    mode = formula
    if mode is None:
        mode = "v2" if _has_v23_variant_fields(identity) else "v1"

    if mode in ("v230", "v2"):
        payload.update({
            "slogan_lockup_image": identity.get("slogan_lockup_image") or "",
            "slogan_lockup_sha256": _sha256_raw_bytes(identity.get("slogan_lockup_image"), asset_bytes.get("slogan_lockup_image")),
            "gala_lockup_image": identity.get("gala_lockup_image") or "",
            "gala_lockup_sha256": _sha256_raw_bytes(identity.get("gala_lockup_image"), asset_bytes.get("gala_lockup_image")),
            "gala_title": identity.get("gala_title") or "",
            "kv_variant_mode": identity.get("kv_variant_mode") or "",
        })
    if mode == "v2":
        raw_gp = identity.get("gala_presets")
        gp_norm = sorted({str(x).strip() for x in raw_gp if str(x).strip()}) if isinstance(raw_gp, list) else []
        payload["gala_presets"] = gp_norm

    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def compute_kv_fingerprint(
    project_dir: Path,
    event: dict,
    asset_bytes_override: dict[str, bytes | None] | None = None,
) -> str:
    """Compute a deterministic SHA-256 fingerprint for all Gate 1 Slide 01-02 assets, copy, and colors.

    When `asset_bytes_override` is supplied (e.g. from the exact bytes read into Gate 1 HTML/PDF),
    hashing uses those in-memory bytes directly to prevent TOCTOU drift during rendering.
    """
    identity = build_gate1_identity_payload(event)
    ov = asset_bytes_override or {}

    def _hash_asset(key: str, rel_or_abs: str | None) -> str:
        if key in ov:
            return _sha256_raw_bytes(rel_or_abs, ov[key])
        return _file_sha256(project_dir, rel_or_abs)

    payload = {
        "theme": identity["theme"],
        "brand_name": identity["brand_name"],
        "brand_logo": identity["brand_logo"],
        "brand_logo_sha256": _hash_asset("brand_logo", identity["brand_logo"]),
        "event_kicker": identity["event_kicker"],
        "event_tagline": identity["event_tagline"],
        "milestone_badge": identity["milestone_badge"],
        "milestone_sub": identity["milestone_sub"],
        "concept_left_title": identity["concept_left_title"],
        "concept_left_body": identity["concept_left_body"],
        "concept_right_title": identity["concept_right_title"],
        "concept_right_body": identity["concept_right_body"],
        "background_image": identity["background_image"],
        "background_sha256": _hash_asset("background_image", identity["background_image"]),
        "lockup_image": identity["lockup_image"],
        "lockup_sha256": _hash_asset("lockup_image", identity["lockup_image"]),
        "overlay": identity["overlay"],
        "milestone_logo_image": identity["milestone_logo_image"],
        "milestone_logo_sha256": _hash_asset("milestone_logo_image", identity["milestone_logo_image"]),
        "venue_photo": identity["venue_photo"],
        "venue_photo_sha256": _hash_asset("venue_photo", identity["venue_photo"]),
    }
    if _has_v23_variant_fields(identity):
        payload.update({
            "slogan_lockup_image": identity.get("slogan_lockup_image") or "",
            "slogan_lockup_sha256": _hash_asset("slogan_lockup_image", identity.get("slogan_lockup_image")),
            "gala_lockup_image": identity.get("gala_lockup_image") or "",
            "gala_lockup_sha256": _hash_asset("gala_lockup_image", identity.get("gala_lockup_image")),
            "gala_title": identity.get("gala_title") or "",
            "kv_variant_mode": identity.get("kv_variant_mode") or "",
            "gala_presets": identity.get("gala_presets") or [],
        })
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def write_gate1_snapshot(
    snapshot_dir: Path,
    event: dict,
    version: int,
    cycle_version: int,
    fingerprint: str,
    asset_bytes: dict[str, bytes | None],
    asset_exts: dict[str, str],
    pdf_name: str = "",
    pdf_sha256: str = "",
    overview_name: str = "",
    overview_sha256: str = "",
) -> Path:
    """Write an immutable snapshot of Gate 1 identity + exact rendered asset bytes + artifact checksums."""
    identity = build_gate1_identity_payload(event)
    assets_out = snapshot_dir / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)

    saved_files: dict[str, str] = {}
    for key in _SNAPSHOT_ASSET_KEYS:
        raw_bytes = asset_bytes.get(key)
        if raw_bytes is not None:
            ext = asset_exts.get(key) or ".png"
            if not ext.startswith("."):
                ext = f".{ext}"
            fname = f"{key}{ext.lower()}"
            (assets_out / fname).write_bytes(raw_bytes)
            saved_files[key] = f"assets/{fname}"
        else:
            saved_files[key] = ""

    snap_schema = "gate1-snapshot-v2" if _has_v23_variant_fields(identity) else "gate1-snapshot-v1"
    manifest = {
        "schema": snap_schema,
        "version": version,
        "cycle_version": cycle_version,
        "fingerprint": fingerprint,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "identity": identity,
        "snapshot_files": saved_files,
        "artifacts": {
            "pdf_name": pdf_name,
            "pdf_sha256": pdf_sha256,
            "overview_name": overview_name,
            "overview_sha256": overview_sha256,
        },
    }
    _atomic_write_json(snapshot_dir / "manifest.json", manifest)
    return snapshot_dir


def verify_gate1_reusable_artifacts(out_dir: Path, snap_bundle: dict, expected_pdf_name: str) -> bool:
    """Verify Gate 1 PDF (and overview if recorded) matches the manifest SHA-256 and has valid PDF header."""
    artifacts = (snap_bundle.get("manifest") or {}).get("artifacts") or {}
    expected_pdf_sha = (artifacts.get("pdf_sha256") or "").strip().lower()
    if not expected_pdf_sha:
        return False
    pdf_path = out_dir / expected_pdf_name
    if not pdf_path.is_file():
        return False
    try:
        pdf_bytes = pdf_path.read_bytes()
    except OSError:
        return False
    if len(pdf_bytes) < 5 or not pdf_bytes.startswith(b"%PDF-"):
        return False
    if hashlib.sha256(pdf_bytes).hexdigest() != expected_pdf_sha:
        return False

    ov_name = (artifacts.get("overview_name") or "").strip()
    ov_sha = (artifacts.get("overview_sha256") or "").strip().lower()
    if ov_name and ov_sha:
        ov_path = out_dir / ov_name
        if not ov_path.is_file():
            return False
        try:
            if hashlib.sha256(ov_path.read_bytes()).hexdigest() != ov_sha:
                return False
        except OSError:
            return False
    return True


def load_verified_snapshot(project_dir: Path, snapshot_ref: str, expected_fingerprint: str) -> dict:
    """Load an immutable Gate 1 snapshot into memory and verify its SHA-256 matches `expected_fingerprint`."""
    if not snapshot_ref:
        raise PermissionError(
            "[GATE 1 CHẶN] Thiếu hồ sơ snapshot bản xuất Gate 1 (dự án cũ hoặc chưa xuất theo chuẩn mới). "
            "Hãy chạy lại `eda gate1 <project_dir>` và duyệt bằng mã `--fingerprint` mới."
        )
    snap_dir = Path(snapshot_ref)
    if not snap_dir.is_absolute():
        snap_dir = project_dir / snap_dir
    manifest_path = snap_dir / "manifest.json"
    if not manifest_path.is_file():
        raise PermissionError(
            f"[GATE 1 CHẶN] Không tìm thấy tệp snapshot hợp lệ tại `{snapshot_ref}`. "
            "Hãy chạy lại `eda gate1 <project_dir>` và duyệt lại."
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    identity = manifest.get("identity") or {}
    saved_files = manifest.get("snapshot_files") or {}

    loaded_bytes: dict[str, bytes | None] = {}
    loaded_paths: dict[str, Path | None] = {}
    for key in _SNAPSHOT_ASSET_KEYS:
        rel_file = saved_files.get(key) or ""
        if rel_file:
            p = (snap_dir / rel_file).resolve()
            if not p.is_file():
                raise PermissionError(
                    f"[GATE 1 CHẶN] Tệp tài sản `{rel_file}` trong snapshot đã bị thiếu hoặc hỏng. "
                    "Hãy chạy lại `eda gate1 <project_dir>` và duyệt lại."
                )
            loaded_bytes[key] = p.read_bytes()
            loaded_paths[key] = p
        else:
            loaded_bytes[key] = None
            loaded_paths[key] = None

    snap_schema = (manifest.get("schema") or "gate1-snapshot-v1").strip()
    expected_low = expected_fingerprint.strip().lower()

    # Thử đúng các công thức fingerprint hợp lệ theo schema để tương thích cả v2.2.4 (v1), v2.3.0 (v230) và v2.3.1+ (v2)
    candidate_formulas = ("v2",) if snap_schema == "gate1-snapshot-v2" else ("v1", "v230")
    matched_formula: str | None = None
    computed_fp = ""
    for fm in candidate_formulas:
        cand_fp = compute_kv_fingerprint_from_identity(identity, loaded_bytes, formula=fm)
        computed_fp = cand_fp
        if cand_fp.lower() == expected_low:
            matched_formula = fm
            break

    if matched_formula is None:
        raise PermissionError(
            f"[GATE 1 CHẶN] Snapshot tại `{snapshot_ref}` bị sai lệch dấu vân tay "
            f"(`{computed_fp[:12]}` != `{expected_fingerprint[:12]}`). Hãy xuất lại `eda gate1` và duyệt mới."
        )

    # Xác định đúng tập ô ảnh nằm trong phạm vi công thức fingerprint khớp
    verified_asset_keys = (
        ("background_image", "brand_logo", "milestone_logo_image", "lockup_image", "venue_photo")
        if matched_formula == "v1"
        else _SNAPSHOT_ASSET_KEYS
    )
    # Từ chối snapshot nếu có tệp ảnh gán cho một ô đang để trống trong hồ sơ duyệt
    for key in verified_asset_keys:
        if (saved_files.get(key) or "").strip() and not (identity.get(key) or "").strip():
            raise PermissionError(
                f"[GATE 1 CHẶN] Snapshot tại `{snapshot_ref}` không hợp lệ: phát hiện tệp ảnh cho ô `{key}` "
                "trong khi ô này để trống trong hồ sơ đã duyệt. Hãy xuất lại `eda gate1` và duyệt mới."
            )

    # CHỈ chuyển sang Gate 2 đúng các trường & tài sản đã được công thức fingerprint khớp xác thực
    verified_identity = copy.deepcopy(identity)
    verified_bytes = dict(loaded_bytes)
    verified_paths = dict(loaded_paths)
    if matched_formula == "v1":
        verified_identity["slogan_lockup_image"] = ""
        verified_identity["gala_lockup_image"] = ""
        verified_identity["gala_title"] = ""
        verified_identity["kv_variant_mode"] = ""
        verified_identity["gala_presets"] = []
        verified_bytes["slogan_lockup_image"] = None
        verified_bytes["gala_lockup_image"] = None
        verified_paths["slogan_lockup_image"] = None
        verified_paths["gala_lockup_image"] = None
    elif matched_formula == "v230":
        verified_identity["gala_presets"] = []
    else:
        raw_gp = verified_identity.get("gala_presets")
        verified_identity["gala_presets"] = (
            sorted({str(x).strip() for x in raw_gp if str(x).strip()}) if isinstance(raw_gp, list) else []
        )
    for key in _SNAPSHOT_ASSET_KEYS:
        if not (verified_identity.get(key) or "").strip():
            verified_bytes[key] = None
            verified_paths[key] = None

    return {
        "snapshot_dir": str(snap_dir),
        "manifest": manifest,
        "verified_formula": matched_formula,
        "identity": verified_identity,
        "asset_bytes": verified_bytes,
        "asset_paths": verified_paths,
        "fingerprint": computed_fp,
    }


def load_verified_approved_snapshot(project_dir: Path, event: dict) -> dict:
    """Verify Gate 1 approval state and return the verified in-memory approved snapshot bundle."""
    cur = event.get("kv_approval") or {}
    if cur.get("approved") is not True:
        raise PermissionError(
            "[GATE 1 CHẶN] Chưa duyệt Key Visual! Quy trình bắt buộc:\n"
            "  1) Chạy `eda gate1 <project_dir>` để xuất Slide 01 & Slide 02 và nhận mã `--fingerprint`.\n"
            "  2) Khi khách/quản lý chốt duyệt đúng bản đã gửi, chạy `eda kv approve <project_dir> --fingerprint <mã-gate1> --note \"Đã duyệt KV\"`.\n"
            "  3) Sau đó mới chạy `eda untra-deck <project_dir>` để dựng trọn bộ 9 slide từ đúng bản đã duyệt."
        )
    approved_fp = (cur.get("approved_fingerprint") or "").strip().lower()
    snapshot_ref = (cur.get("approved_snapshot_dir") or "").strip()
    if not approved_fp or not snapshot_ref:
        raise PermissionError(
            "[GATE 1 CHẶN] Trạng thái duyệt thiếu mã hoặc hồ sơ snapshot cố định (dự án cũ). "
            "Hãy chạy lại `eda gate1 <project_dir>` và `eda kv approve <project_dir> --fingerprint <mã-gate1>`."
        )
    return load_verified_snapshot(project_dir, snapshot_ref, approved_fp)


def _bytes_to_data_uri(path: Path | None, data: bytes | None) -> str:
    if data is None:
        return ""
    ext = (path.suffix if path else ".png").lower().lstrip(".")
    mime = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "svg": "image/svg+xml",
    }.get(ext, "image/png")
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def publish_files_transactional(moves: list[tuple[Path, Path]]) -> None:
    """Atomically publish a batch of `(staged_src, final_dst)` files with full rollback on error.

    - Backs up every existing `final_dst` before modifying any destination file.
    - Records each item before replacing so partial failures roll back every touched file.
    - Preserves backup files if rollback itself fails so the last known good output is never lost.
    """
    if not moves:
        return
    run_id = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"
    records: list[dict] = []
    retained_backups: set[Path] = set()

    try:
        # Pha 1: Sao lưu toàn bộ tệp đích đang tồn tại TRƯỚC khi thay đổi bất kỳ tệp nào
        for idx, (src, dst) in enumerate(moves):
            dst.parent.mkdir(parents=True, exist_ok=True)
            existed = dst.is_file()
            bak: Path | None = None
            if existed:
                bak = dst.with_name(f".{dst.name}.bak.{run_id}.{idx}")
                shutil.copy2(dst, bak)
            records.append({
                "src": src,
                "dst": dst,
                "existed": existed,
                "bak": bak,
                "touched": False,
            })

        # Pha 2: Công bố lần lượt từng tệp đã staging
        for rec in records:
            rec["touched"] = True
            os.replace(rec["src"], rec["dst"])
    except Exception:
        # Hoàn tác ngược toàn bộ các tệp đã chạm vào
        for rec in reversed(records):
            if not rec["touched"]:
                continue
            dst = rec["dst"]
            bak = rec["bak"]
            try:
                if rec["existed"] and bak is not None and bak.is_file():
                    os.replace(bak, dst)
                elif not rec["existed"] and dst.is_file():
                    dst.unlink()
            except Exception:
                if bak is not None and bak.is_file():
                    retained_backups.add(bak)
        raise
    finally:
        for rec in records:
            bak = rec["bak"]
            if bak is not None and bak.is_file() and bak not in retained_backups:
                try:
                    bak.unlink()
                except OSError:
                    pass


def build_intermediate_manifest_dict(
    out_dir: Path,
    kv_fingerprint: str,
    png_paths: list[Path] | None = None,
    file_hashes: dict[str, str] | None = None,
    merge_same_kv: bool = False,
    png_dir: Path | None = None,
) -> dict:
    """Build the intermediate `kv-manifest.json` dictionary (merging intact same-KV entries when requested)."""
    mpath = out_dir / "kv-manifest.json"
    files_map: dict[str, str] = {}

    if merge_same_kv and mpath.is_file():
        try:
            existing = json.loads(mpath.read_text(encoding="utf-8"))
            if isinstance(existing, dict):
                raw_fp = existing.get("kv_fingerprint")
                existing_files = existing.get("files")
                if (
                    isinstance(raw_fp, str)
                    and raw_fp.strip().lower() == kv_fingerprint.strip().lower()
                    and isinstance(existing_files, dict)
                ):
                    base_png_dir = png_dir or (out_dir / "png")
                    for fname, fsha in existing_files.items():
                        if not isinstance(fname, str) or not isinstance(fsha, str) or not fsha.strip():
                            continue
                        cand = base_png_dir / fname
                        if not cand.is_file():
                            cand = out_dir / fname
                        if cand.is_file():
                            if hashlib.sha256(cand.read_bytes()).hexdigest() == fsha.strip().lower():
                                files_map[fname] = fsha.strip().lower()
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            pass

    if file_hashes:
        for fname, fsha in file_hashes.items():
            if fname and fsha:
                files_map[fname] = str(fsha).lower()
    elif png_paths:
        for p in png_paths:
            if p and p.is_file():
                files_map[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()

    return {
        "schema": "eda-intermediate-v1",
        "kv_fingerprint": kv_fingerprint,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "files": files_map,
    }


def write_intermediate_manifest(
    out_dir: Path,
    kv_fingerprint: str,
    png_paths: list[Path] | None = None,
    file_hashes: dict[str, str] | None = None,
    merge_same_kv: bool = False,
    png_dir: Path | None = None,
) -> Path:
    """Bind rendered intermediate PNGs (adapt/vdp/pitch) to the exact approved KV fingerprint."""
    manifest = build_intermediate_manifest_dict(
        out_dir,
        kv_fingerprint,
        png_paths=png_paths,
        file_hashes=file_hashes,
        merge_same_kv=merge_same_kv,
        png_dir=png_dir,
    )
    mpath = out_dir / "kv-manifest.json"
    atomic_write_json(mpath, manifest)
    return mpath


def load_verified_intermediate_png(
    out_dir: Path,
    png_path: Path | None,
    expected_fp: str,
    strict_on_stale: bool = False,
) -> tuple[Path, bytes] | None:
    """Read an intermediate PNG ONCE, verify it matches `expected_fp` and recorded SHA-256, and return `(path, bytes)`."""
    if not png_path or not png_path.is_file():
        return None
    mpath = out_dir / "kv-manifest.json"
    if not mpath.is_file():
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Ảnh trung gian `{png_path.name}` tại `{out_dir}` thiếu `kv-manifest.json` gắn mã duyệt KV. "
                "Hãy xuất lại bước trước cho đúng bản KV đang duyệt."
            )
        return None
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        if strict_on_stale:
            raise PermissionError(f"[GATE 2 CHẶN] Tệp `{mpath}` bị hỏng; hãy xuất lại bước trước.")
        return None
    if not isinstance(manifest, dict):
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Tệp `{mpath}` sai cấu trúc manifest (phải là JSON object); hãy xuất lại bước trước."
            )
        return None
    raw_fp = manifest.get("kv_fingerprint")
    if not isinstance(raw_fp, str):
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Tệp `{mpath}` thiếu hoặc sai kiểu trường `kv_fingerprint`; hãy xuất lại bước trước."
            )
        return None
    rec_fp = raw_fp.strip().lower()
    if rec_fp != expected_fp.strip().lower():
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Ảnh trung gian tại `{out_dir}` thuộc mã KV khác "
                f"(`{rec_fp[:12] or 'missing'}` != `{expected_fp[:12]}`). "
                "Hãy chạy lại `eda adapt` / `eda vdp` cho bản KV đang duyệt trước khi chạy `eda pitch`."
            )
        return None
    files_map = manifest.get("files")
    if not isinstance(files_map, dict):
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Tệp `{mpath}` sai cấu trúc trường `files`; hãy xuất lại bước trước."
            )
        return None
    expected_sha = files_map.get(png_path.name)
    if not isinstance(expected_sha, str) or not expected_sha.strip():
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Ảnh `{png_path.name}` không có mã kiểm tra hợp lệ trong `kv-manifest.json` tại `{out_dir}`. Hãy xuất lại."
            )
        return None
    try:
        raw_bytes = png_path.read_bytes()
    except OSError:
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Không thể đọc ảnh trung gian `{png_path.name}` tại `{out_dir}`. Hãy xuất lại bước trước."
            )
        return None
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha != expected_sha.strip().lower():
        if strict_on_stale:
            raise PermissionError(
                f"[GATE 2 CHẶN] Ảnh trung gian `{png_path.name}` đã bị sửa sau khi xuất. Hãy xuất lại bước trước."
            )
        return None
    return png_path, raw_bytes


def verify_intermediate_png(
    out_dir: Path,
    png_path: Path | None,
    expected_fp: str,
    strict_on_stale: bool = False,
) -> Path | None:
    """Backward-compatible wrapper returning only the verified Path."""
    res = load_verified_intermediate_png(out_dir, png_path, expected_fp, strict_on_stale=strict_on_stale)
    return res[0] if res else None


def allowed_kv_variants(event: dict) -> set[str]:
    """Return the exact set of KV variants (`master`, `gala`) presented and approved at Gate 1."""
    kv = event.get("master_kv") or {}
    mode = (kv.get("kv_variant_mode") or "").strip().lower()
    if mode == "master_only":
        return {"master"}
    if mode == "gala_only":
        return {"gala"}
    has_gala_cfg = bool(kv.get("gala_lockup_image")) or bool((kv.get("gala_title") or "").strip())
    if mode == "both" or has_gala_cfg:
        return {"master", "gala"}
    return {"master"}


def enforce_kv_variant_allowed(event: dict, kv_variant: str) -> str:
    """Validate that an explicit `--kv-variant` request was presented and approved at Gate 1."""
    v = (kv_variant or "auto").strip().lower()
    if v not in ("auto", "master", "gala"):
        raise ValueError("`--kv-variant` chỉ nhận: auto, master, gala")
    if v == "auto":
        return "auto"
    allowed = allowed_kv_variants(event)
    if v not in allowed:
        allowed_txt = ", ".join(sorted(allowed))
        raise PermissionError(
            f"[GATE 2 CHẶN] Biến thể `{v}` chưa được trình duyệt tại Gate 1 "
            f"(bản đã duyệt chỉ cho phép: {allowed_txt}). "
            "Hãy cấu hình `--mode both` (hoặc `--mode gala_only`), xuất lại `eda gate1` và duyệt mới trước khi xuất biến thể này."
        )
    return v


def materialize_approved_event(project_dir: Path, event: dict) -> tuple[dict, dict]:
    """Return a copy of `event` whose identity/KV/logo/theme/gala_presets fields and verified asset data URIs come strictly from memory."""
    bundle = load_verified_approved_snapshot(project_dir, event)
    ident = bundle["identity"]
    paths = bundle["asset_paths"]
    raw_bytes = bundle["asset_bytes"]
    out = copy.deepcopy(event)

    ev = out.setdefault("event", {})
    brand = out.setdefault("brand", {})
    kv = out.setdefault("master_kv", {})
    untra = out.setdefault("untra_proposal", {})

    # Truyền trực tiếp data URI từ bytes đã xác thực SHA-256 trong bộ nhớ -> trình dựng KHÔNG đọc lại tệp từ đĩa
    brand["name"] = ident["brand_name"]
    brand["logo"] = _bytes_to_data_uri(paths.get("brand_logo"), raw_bytes.get("brand_logo"))
    brand.setdefault("colors", {}).update(ident["theme"])

    ev["kicker"] = ident["event_kicker"]
    ev["tagline"] = ident["event_tagline"]

    kv["background_image"] = _bytes_to_data_uri(paths.get("background_image"), raw_bytes.get("background_image"))
    kv["lockup_image"] = _bytes_to_data_uri(paths.get("lockup_image"), raw_bytes.get("lockup_image"))
    kv["slogan_lockup_image"] = _bytes_to_data_uri(
        paths.get("slogan_lockup_image"), raw_bytes.get("slogan_lockup_image")
    )
    kv["gala_lockup_image"] = _bytes_to_data_uri(
        paths.get("gala_lockup_image"), raw_bytes.get("gala_lockup_image")
    )
    kv["gala_title"] = ident.get("gala_title") or ""
    kv["kv_variant_mode"] = ident.get("kv_variant_mode") or ""
    # Khóa cứng gala_presets từ snapshot đã duyệt để tránh đổi ấn phẩm sang Gala sau khi duyệt
    kv["gala_presets"] = list(ident.get("gala_presets") or [])
    kv["overlay"] = ident["overlay"]

    untra["milestone_badge"] = ident["milestone_badge"]
    untra["milestone_sub"] = ident["milestone_sub"]
    untra["concept_left_title"] = ident["concept_left_title"]
    untra["concept_left_body"] = ident["concept_left_body"]
    untra["concept_right_title"] = ident["concept_right_title"]
    untra["concept_right_body"] = ident["concept_right_body"]
    untra["milestone_logo_image"] = _bytes_to_data_uri(
        paths.get("milestone_logo_image"), raw_bytes.get("milestone_logo_image")
    )
    untra["venue_photo"] = _bytes_to_data_uri(paths.get("venue_photo"), raw_bytes.get("venue_photo"))
    return out, bundle


def record_gate1_export(
    project_dir: Path,
    version: int,
    fingerprint: str,
    pdf_path: str = "",
    snapshot_dir: str = "",
    cycle_version: int | None = None,
) -> dict:
    """Persist each distinct Gate 1 export keyed by its unique SHA-256 fingerprint.

    Refuses to register into active `gate1_exports` if the approval cycle closed while exporting.
    """
    cfg_path = project_dir / "event.json"
    with project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        # Vòng duyệt mặc định khởi tạo ở 1, tách biệt hoàn toàn với số phiên bản hiển thị `--v N`
        cur = event.get("kv_approval") or {"approved": False, "version": 1, "note": "", "history": []}
        live_cycle = int(cur.get("version", 1))
        expected_cycle = live_cycle if cycle_version is None else int(cycle_version)
        if live_cycle != expected_cycle:
            return {
                "registered": False,
                "stale_cycle": True,
                "export_cycle": expected_cycle,
                "live_cycle": live_cycle,
                "fingerprint": fingerprint,
            }

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        raw_exports = cur.get("gate1_exports") or {}
        exports: dict[str, dict] = {}
        if isinstance(raw_exports, dict):
            for meta in raw_exports.values():
                if isinstance(meta, dict) and meta.get("fingerprint"):
                    exports[str(meta["fingerprint"])] = meta
        exports[fingerprint] = {
            "version": version,
            "cycle_version": expected_cycle,
            "fingerprint": fingerprint,
            "pdf": pdf_path,
            "snapshot_dir": snapshot_dir,
            "at": now,
        }
        cur["last_gate1_version"] = version
        cur["last_gate1_fingerprint"] = fingerprint
        cur["last_gate1_at"] = now
        cur["gate1_exports"] = exports
        event["kv_approval"] = cur
        _atomic_write_json(cfg_path, event)
        return {
            "registered": True,
            "stale_cycle": False,
            "export_cycle": expected_cycle,
            "live_cycle": live_cycle,
            "fingerprint": fingerprint,
            "kv_approval": cur,
        }


def apply_kv_assets(
    project_dir: Path,
    bg_path: str | None = None,
    lockup_path: str | None = None,
    slogan_lockup_path: str | None = None,
    gala_lockup_path: str | None = None,
    gala_title: str | None = None,
    kv_variant_mode: str | None = None,
    milestone_logo_path: str | None = None,
    venue_photo_path: str | None = None,
    overlay: str | None = None,
) -> dict:
    # Pha 1: Xác thực TOÀN BỘ tùy chọn và tệp nguồn TRƯỚC khi sao chép hay ghi đè bất kỳ tệp nào
    mode_norm: str | None = None
    if kv_variant_mode is not None:
        mode_norm = kv_variant_mode.strip().lower()
        if mode_norm not in ("", "master_only", "both", "gala_only"):
            raise ValueError("`--mode` chỉ nhận: master_only, both, gala_only")

    file_specs = [
        ("background_image", "master_kv", bg_path, "kv-bg"),
        ("lockup_image", "master_kv", lockup_path, "kv-lockup"),
        ("slogan_lockup_image", "master_kv", slogan_lockup_path, "kv-slogan-lockup"),
        ("gala_lockup_image", "master_kv", gala_lockup_path, "kv-gala-lockup"),
        ("milestone_logo_image", "untra_proposal", milestone_logo_path, "milestone-logo"),
        ("venue_photo", "untra_proposal", venue_photo_path, "venue-real-hall"),
    ]
    resolved_copies: list[tuple[str, str, Path, str]] = []
    for field_key, section, raw_path, stem in file_specs:
        if raw_path:
            src = Path(raw_path).expanduser().resolve()
            if not src.is_file():
                raise FileNotFoundError(f"Không tìm thấy file ảnh: {src}")
            resolved_copies.append((field_key, section, src, stem))

    cfg_path = project_dir / "event.json"
    with project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        assets_dir = project_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        kv = event.setdefault("master_kv", {})
        untra = event.setdefault("untra_proposal", {})

        changed_fields: list[str] = []
        stage_dir = assets_dir / f".kv-set-stage-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        staged_moves: list[tuple[Path, Path]] = []
        try:
            stage_dir.mkdir(parents=True, exist_ok=True)
            for field_key, section, src, stem in resolved_copies:
                dst_name = f"{stem}{src.suffix.lower() or '.png'}"
                dst = (assets_dir / dst_name).resolve()
                if src != dst:
                    staged = stage_dir / dst_name
                    shutil.copy2(src, staged)
                    staged_moves.append((staged, dst))
                target_dict = kv if section == "master_kv" else untra
                target_dict[field_key] = f"assets/{dst.name}"
                changed_fields.append(field_key)

            if gala_title is not None:
                kv["gala_title"] = gala_title.strip()
                changed_fields.append("gala_title")
            if mode_norm is not None:
                kv["kv_variant_mode"] = mode_norm
                changed_fields.append("kv_variant_mode")
            if overlay is not None:
                kv["overlay"] = overlay
                changed_fields.append("overlay")

            invalidated = False
            if changed_fields:
                cur = event.get("kv_approval") or {"approved": False, "version": 1, "note": "", "history": []}
                was_approved = cur.get("approved") is True
                cur["approved"] = False
                cur["approved_fingerprint"] = None
                cur["approved_snapshot_dir"] = None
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
                    cur["last_gate1_fingerprint"] = None
                    cur["gate1_exports"] = {}
                    cur["note"] = reason
                    cur["history"] = history
                event["kv_approval"] = cur

            # Đưa cả ảnh lẫn event.json vào CÙNG một giao dịch publish_files_transactional để hoàn tác toàn bộ khi lỗi
            staged_cfg = stage_dir / "event.json"
            staged_cfg.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
            staged_moves.append((staged_cfg, cfg_path))
            publish_files_transactional(staged_moves)
        finally:
            if stage_dir.exists():
                shutil.rmtree(stage_dir, ignore_errors=True)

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
        try:
            load_verified_approved_snapshot(project_dir, event)
            return True
        except PermissionError:
            return False
    return True


def set_kv_decision(
    project_dir: Path,
    approved: bool,
    note: str = "",
    expected_fingerprint: str | None = None,
) -> dict:
    cfg_path = project_dir / "event.json"
    with project_lock(project_dir):
        event = json.loads(cfg_path.read_text(encoding="utf-8"))
        cur = event.get("kv_approval") or {"approved": False, "version": 1, "history": []}
        ver = int(cur.get("version", 1))

        if approved:
            raw_exports = cur.get("gate1_exports") or {}
            active_exports: dict[str, dict] = {}
            if isinstance(raw_exports, dict):
                for meta in raw_exports.values():
                    if isinstance(meta, dict) and meta.get("fingerprint"):
                        efp = str(meta["fingerprint"]).strip().lower()
                        exp_cycle = int(meta.get("cycle_version", ver))
                        if efp and exp_cycle == ver:
                            active_exports[efp] = meta

            if not active_exports:
                raise PermissionError(
                    "[GATE 1 CHẶN] Chưa có bản xuất Gate 1 hợp lệ trong vòng duyệt hiện tại! "
                    "Bắt buộc chạy `eda gate1 <project_dir>` để xuất Slide 01 & Slide 02 và lấy mã `--fingerprint` trước khi chạy `eda kv approve`."
                )

            req = (expected_fingerprint or "").strip().lower()
            if not req:
                last_fp = (cur.get("last_gate1_fingerprint") or "").strip().lower()
                sample = (last_fp if last_fp in active_exports else next(iter(active_exports)))[:12]
                raise PermissionError(
                    "[GATE 1 CHẶN] Bắt buộc truyền mã duyệt `--fingerprint <mã-gate1>` của đúng bản đã gửi khách! "
                    f"Ví dụ: `eda kv approve <project_dir> --fingerprint {sample} --note \"Đã duyệt KV\"`."
                )
            if not _HEX_PREFIX_RE.match(req):
                raise PermissionError(
                    f"[GATE 1 CHẶN] Mã `--fingerprint` không hợp lệ (`{expected_fingerprint}`): "
                    "cần chuỗi hex hợp lệ dài ít nhất 8 ký tự (khớp mã in ra khi chạy `eda gate1`)."
                )

            matches = [efp for efp in active_exports if efp.startswith(req)]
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
            matched_meta = active_exports[matched_fp]
            snapshot_ref = (matched_meta.get("snapshot_dir") or "").strip()
            # Xác thực tính toàn vẹn của snapshot cố định VÀ tệp PDF Gate 1 trước khi ghi nhận duyệt
            snap_bundle = load_verified_snapshot(project_dir, snapshot_ref, matched_fp)
            snap_parent = Path(snap_bundle["snapshot_dir"]).parent
            artifacts_meta = (snap_bundle.get("manifest") or {}).get("artifacts") or {}
            pdf_ref = (matched_meta.get("pdf") or "").strip()
            expected_pdf_name = (artifacts_meta.get("pdf_name") or "").strip() or (Path(pdf_ref).name if pdf_ref else "")
            if not expected_pdf_name or not verify_gate1_reusable_artifacts(snap_parent, snap_bundle, expected_pdf_name):
                raise PermissionError(
                    f"[GATE 1 CHẶN] Tệp PDF trình duyệt gắn với mã `{matched_fp[:12]}` bị rỗng, thiếu hoặc không khớp mã toàn vẹn SHA-256. "
                    "Hãy chạy lại `eda gate1 <project_dir>` để dựng lại bản trình duyệt hợp lệ trước khi duyệt."
                )

            history = list(cur.get("history") or [])
            history.append({
                "version": int(matched_meta.get("version", ver)),
                "cycle_version": ver,
                "status": "APPROVED",
                "note": note,
                "fingerprint": matched_fp,
                "snapshot_dir": snapshot_ref,
                "pdf": matched_meta.get("pdf") or "",
                "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            cur["approved"] = True
            cur["approved_fingerprint"] = matched_fp
            cur["approved_snapshot_dir"] = snapshot_ref
            cur["approved_version"] = int(matched_meta.get("version", ver))
            cur["approved_pdf"] = matched_meta.get("pdf") or ""
            cur["note"] = note
            cur["history"] = history
            event["kv_approval"] = cur
            _atomic_write_json(cfg_path, event)
            return cur

        # REJECT: đóng hẳn vòng duyệt hiện tại
        fp = compute_kv_fingerprint(project_dir, event)
        history = list(cur.get("history") or [])
        history.append({
            "version": ver,
            "cycle_version": ver,
            "status": "REJECTED",
            "note": note,
            "fingerprint": fp,
            "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        cur["approved"] = False
        cur["approved_fingerprint"] = None
        cur["approved_snapshot_dir"] = None
        cur["approved_version"] = None
        cur["approved_pdf"] = None
        cur["last_gate1_fingerprint"] = None
        cur["gate1_exports"] = {}
        cur["version"] = ver + 1
        cur["note"] = note
        cur["history"] = history
        event["kv_approval"] = cur
        _atomic_write_json(cfg_path, event)
        return cur
