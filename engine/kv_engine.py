"""Key Visual (KV) Art Direction & Prompt Engine for Multi-Industry Events.

Builds structured, text-free 8K-style KV background prompts tailored to each
event category and brand palette, and wires approved KV artwork into event.json.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import composer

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


def apply_kv_assets(
    project_dir: Path,
    bg_path: str | None = None,
    lockup_path: str | None = None,
    overlay: str | None = None,
) -> dict:
    cfg_path = project_dir / "event.json"
    event = json.loads(cfg_path.read_text(encoding="utf-8"))
    assets_dir = project_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    kv = event.setdefault("master_kv", {})

    if bg_path:
        src = Path(bg_path).expanduser().resolve()
        if not src.exists():
            raise FileNotFoundError(f"Không tìm thấy ảnh nền KV: {src}")
        dst = (assets_dir / f"kv-bg{src.suffix.lower() or '.png'}").resolve()
        if src != dst:
            shutil.copy2(src, dst)
        kv["background_image"] = f"assets/{dst.name}"

    if lockup_path:
        src = Path(lockup_path).expanduser().resolve()
        if not src.exists():
            raise FileNotFoundError(f"Không tìm thấy ảnh Title Lockup: {src}")
        dst = (assets_dir / f"kv-lockup{src.suffix.lower() or '.png'}").resolve()
        if src != dst:
            shutil.copy2(src, dst)
        kv["lockup_image"] = f"assets/{dst.name}"

    if overlay is not None:
        kv["overlay"] = overlay

    cfg_path.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
    return kv
