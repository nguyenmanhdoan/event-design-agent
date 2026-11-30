"""Event Agency & POSM Presets Catalog.

Defines physical dimensions (mm), bleed (mm), safe margins, avoid zones,
print DPI, dieline shapes, and layout ratio classes for event production.
"""

from __future__ import annotations


def _print_preset(
    name: str,
    category: str,
    mm_w: float,
    mm_h: float,
    dpi: int,
    bleed_mm: float = 3.0,
    safe_mm: float = 10.0,
    ratio_class: str = "standard",
    dieline: str = "none",
    avoid: dict | None = None,
    notes: str = "",
) -> dict:
    total_w_mm = mm_w + 2 * bleed_mm
    total_h_mm = mm_h + 2 * bleed_mm
    px_w = round(total_w_mm / 25.4 * dpi)
    px_h = round(total_h_mm / 25.4 * dpi)
    # Render canvas capped reasonably for Chromium while preserving exact aspect ratio
    render_scale = min(1.0, 2400 / max(px_w, px_h))
    render_w = max(320, round(px_w * render_scale))
    render_h = max(320, round(px_h * render_scale))
    inset_x = round((bleed_mm + safe_mm) / total_w_mm, 4)
    inset_y = round((bleed_mm + safe_mm) / total_h_mm, 4)
    return {
        "name": name,
        "category": category,
        "is_print": True,
        "mm": [mm_w, mm_h],
        "bleed_mm": bleed_mm,
        "safe_mm": safe_mm,
        "total_mm": [total_w_mm, total_h_mm],
        "dpi": dpi,
        "print_px": [px_w, px_h],
        "w": render_w,
        "h": render_h,
        "ratio_class": ratio_class,
        "dieline": dieline,
        "safe": [inset_x, inset_y, round(1 - 2 * inset_x, 4), round(1 - 2 * inset_y, 4)],
        "avoid": avoid or {},
        "notes": notes,
    }


def _digital_preset(
    name: str,
    category: str,
    w: int,
    h: int,
    ratio_class: str = "wide",
    safe: list[float] | None = None,
    avoid: dict | None = None,
    notes: str = "",
) -> dict:
    return {
        "name": name,
        "category": category,
        "is_print": False,
        "mm": None,
        "bleed_mm": 0.0,
        "safe_mm": 0.0,
        "total_mm": None,
        "dpi": 96,
        "print_px": [w, h],
        "w": w,
        "h": h,
        "ratio_class": ratio_class,
        "dieline": "none",
        "safe": safe or [0.05, 0.06, 0.90, 0.88],
        "avoid": avoid or {},
        "notes": notes,
    }


PRESETS: dict[str, dict] = {
    # --- LARGE FORMAT / STAGE ---
    "led_main_8x4": _digital_preset(
        "Màn hình LED chính 8x4m (2:1)",
        "stage",
        1920,
        960,
        ratio_class="ultra_wide",
        safe=[0.06, 0.08, 0.88, 0.82],
        avoid={"Podium / MC đứng dưới đáy": [0.0, 0.82, 1.0, 0.18]},
        notes="Khổ LED sân khấu chuẩn 2:1. Giữ chữ ở 75% trên để tránh bị bục phát biểu che.",
    ),
    "led_wide_12x4": _digital_preset(
        "Màn hình LED siêu rộng 12x4m (3:1)",
        "stage",
        2400,
        800,
        ratio_class="ultra_wide",
        safe=[0.05, 0.10, 0.90, 0.78],
        avoid={"Vùng sân khấu phía dưới": [0.0, 0.82, 1.0, 0.18]},
        notes="LED sân khấu hội nghị lớn 3:1.",
    ),
    "backdrop_4x2_5": _print_preset(
        "Backdrop Check-in 4x2.5m",
        "stage",
        4000,
        2500,
        dpi=50,
        bleed_mm=20.0,
        safe_mm=150.0,
        ratio_class="wide",
        avoid={"Chiều cao khách đứng chụp ảnh (1.4m dưới)": [0.0, 0.56, 1.0, 0.44]},
        notes="In bạt Hiflex/PP cán mờ. Đặt logo và tên sự kiện ở nửa trên để không bị người đứng chụp che.",
    ),
    "backdrop_6x3": _print_preset(
        "Backdrop Sự kiện 6x3m",
        "stage",
        6000,
        3000,
        dpi=50,
        bleed_mm=20.0,
        safe_mm=200.0,
        ratio_class="ultra_wide",
        avoid={"Vùng khách đứng chụp ảnh": [0.0, 0.55, 1.0, 0.45]},
        notes="Backdrop chụp ảnh hoặc sân khấu 6x3m.",
    ),
    "welcome_gate_4x3": _print_preset(
        "Cổng chào (Welcome Gate) 4x3m",
        "stage",
        4000,
        3000,
        dpi=50,
        bleed_mm=20.0,
        safe_mm=150.0,
        ratio_class="standard",
        avoid={"Lối đi khoét rỗng ở giữa dưới": [0.22, 0.30, 0.56, 0.70]},
        notes="Thông tin chính đặt ở thanh ngang phía trên (30% trên cùng).",
    ),
    # --- ON-SITE POSM ---
    "standee_x_60x160": _print_preset(
        "Standee chữ X 60x160cm",
        "posm",
        600,
        1600,
        dpi=100,
        bleed_mm=5.0,
        safe_mm=35.0,
        ratio_class="tall_vertical",
        avoid={"Phần chân standee dễ bị che": [0.0, 0.78, 1.0, 0.22]},
        notes="Tập trung thông điệp chính ở 2/3 phía trên.",
    ),
    "rollup_80x200": _print_preset(
        "Standee cuốn (Roll-up) 80x200cm",
        "posm",
        800,
        2000,
        dpi=72,
        bleed_mm=5.0,
        safe_mm=40.0,
        ratio_class="tall_vertical",
        avoid={"Phần cuốn vào hộp chân (10cm dưới)": [0.0, 0.90, 1.0, 0.10]},
        notes="Chừa tối thiểu 10cm đáy không đặt chữ/logo vì bị cuốn vào hộp nhôm.",
    ),
    "directional_sign": _print_preset(
        "Biển chỉ dẫn (Directional Sign) 60x90cm",
        "posm",
        600,
        900,
        dpi=100,
        bleed_mm=5.0,
        safe_mm=30.0,
        ratio_class="portrait",
        notes="In PP bồi Formex 5mm.",
    ),
    "table_tent_a5": _print_preset(
        "Tent Card đặt bàn A5 (148x210mm)",
        "posm",
        148,
        210,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=10.0,
        ratio_class="portrait",
        notes="In Couche 300gsm cán mờ, bế gấp chân.",
    ),
    "hashtag_handheld": _print_preset(
        "Hashtag cầm tay chụp ảnh (30x15cm)",
        "posm",
        300,
        150,
        dpi=300,
        bleed_mm=5.0,
        safe_mm=15.0,
        ratio_class="hashtag",
        dieline="pill",
        notes="In PP bồi Formex 5mm, xuất kèm lớp đường cắt bế CutContour.",
    ),
    "wobbler_round": _print_preset(
        "Wobbler tròn 15x15cm",
        "posm",
        150,
        150,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=12.0,
        ratio_class="round",
        dieline="circle",
        notes="In Couche 300gsm, xuất kèm đường bế tròn CutContour.",
    ),
    # --- PRINT / VIP COLLATERAL ---
    "badge_vip_9x13": _print_preset(
        "Thẻ đeo Đại biểu / VIP (90x130mm)",
        "collateral",
        90,
        130,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=7.0,
        ratio_class="badge",
        dieline="rounded_rect",
        avoid={"Lỗ đục dây đeo phía trên": [0.35, 0.0, 0.30, 0.12]},
        notes="Chừa 14mm phía trên cho lỗ bấm dây đeo. Hỗ trợ đổ tên + QR hàng loạt (VDP).",
    ),
    "invitation_a5_land": _print_preset(
        "Thư mời in A5 ngang (210x148mm)",
        "collateral",
        210,
        148,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=12.0,
        ratio_class="wide",
        notes="In giấy mỹ thuật / Couche 300gsm.",
    ),
    "voucher_dl": _print_preset(
        "Phiếu bốc thăm / Voucher (210x99mm)",
        "collateral",
        210,
        99,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=8.0,
        ratio_class="voucher",
        dieline="voucher_stub",
        notes="Có đường cấn xé cuống vé (stub) bên phải, hỗ trợ đánh số nhảy tự động.",
    ),
    "certificate_a4": _print_preset(
        "Giấy chứng nhận / Vinh danh A4 ngang",
        "collateral",
        297,
        210,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=15.0,
        ratio_class="wide",
        notes="In giấy mỹ thuật 250-300gsm.",
    ),
    # --- DIGITAL / EVENT SCREENS ---
    "holding_slide_16x9": _digital_preset(
        "Slide chờ sự kiện (Holding Slide 16:9)",
        "digital",
        1920,
        1080,
        ratio_class="wide",
        notes="Hiển thị trên màn hình chính giữa các phiên.",
    ),
    "speaker_slide_16x9": _digital_preset(
        "Slide giới thiệu Diễn giả (16:9)",
        "digital",
        1920,
        1080,
        ratio_class="speaker_slide",
        notes="Hỗ trợ đổ hàng loạt từ danh sách diễn giả CSV/Excel.",
    ),
    "e_invitation_4x5": _digital_preset(
        "Thư mời điện tử (E-Invitation 4:5)",
        "digital",
        1080,
        1350,
        ratio_class="portrait",
        notes="Gửi Zalo / Email / Facebook.",
    ),
    "social_square_1x1": _digital_preset(
        "Ảnh truyền thông sự kiện (1:1)",
        "digital",
        1080,
        1080,
        ratio_class="standard",
        notes="Đăng Facebook / LinkedIn / Instagram.",
    ),
    # --- UNTRA GROUP GALA / YEP / TEAMBUILDING COLLATERAL ---
    "lucky_draw_150x70": _print_preset(
        "Phiếu Lucky Draw (150x70mm)",
        "collateral",
        150,
        70,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=6.0,
        ratio_class="voucher",
        dieline="voucher_stub",
        notes="Phiếu bốc thăm Gala/YEP chuẩn Untra Group (mặt trước số nhảy / mặt sau thể lệ + QR).",
    ),
    "badge_btc_60x90": _print_preset(
        "Thẻ BTC / Đại biểu nhỏ (60x90mm)",
        "collateral",
        60,
        90,
        dpi=300,
        bleed_mm=3.0,
        safe_mm=5.0,
        ratio_class="badge",
        dieline="rounded_rect",
        avoid={"Lỗ bấm dây đeo trên cùng": [0.35, 0.0, 0.30, 0.14]},
        notes="Thẻ BTC / Staff chuẩn 60x90mm kèm dây đeo đồng màu.",
    ),
    "poster_online_2x3": _digital_preset(
        "Poster Online (2:3)",
        "digital",
        1000,
        1500,
        ratio_class="portrait",
        notes="Poster thông báo YEP / Gala / Teambuilding gửi nội bộ & mạng xã hội.",
    ),
    # --- SOCIAL / MULTI-CHANNEL RESIZE PRESETS ---
    "story_9x16": _digital_preset(
        "Story / Reels / TikTok (9:16)",
        "digital",
        1080,
        1920,
        ratio_class="tall_vertical",
        safe=[0.06, 0.14, 0.88, 0.66],
        avoid={"Thanh trên Story/Reels": [0.0, 0.0, 1.0, 0.14], "Vùng nút & caption dưới": [0.0, 0.78, 1.0, 0.22]},
        notes="Khổ dọc truyền thông mạng xã hội, tránh vùng UI che.",
    ),
    "youtube_thumbnail": _digital_preset(
        "Thumbnail YouTube / Recap Video (16:9)",
        "digital",
        1280,
        720,
        ratio_class="wide",
        safe=[0.05, 0.06, 0.90, 0.88],
        avoid={"Thời lượng video góc phải dưới": [0.80, 0.82, 0.20, 0.18]},
        notes="Ảnh bìa video recap sự kiện trên YouTube.",
    ),
    "facebook_cover": _digital_preset(
        "Ảnh bìa Fanpage / Event Facebook",
        "digital",
        1640,
        624,
        ratio_class="ultra_wide",
        safe=[0.14, 0.12, 0.72, 0.68],
        avoid={"Avatar trang góc trái dưới": [0.0, 0.60, 0.22, 0.40]},
        notes="Ảnh bìa trang sự kiện Facebook.",
    ),
    "zalo_cover": _digital_preset(
        "Ảnh bìa Zalo OA (3:1)",
        "digital",
        1500,
        500,
        ratio_class="ultra_wide",
        safe=[0.10, 0.12, 0.80, 0.72],
        notes="Ảnh bìa Zalo OA thông báo sự kiện.",
    ),
}

DEFAULT_EVENT_PACK = [
    "led_main_8x4",
    "backdrop_4x2_5",
    "standee_x_60x160",
    "invitation_a5_land",
    "hashtag_handheld",
    "e_invitation_4x5",
    "holding_slide_16x9",
]


def get_preset(key: str) -> dict:
    if key not in PRESETS:
        raise KeyError(f"Preset '{key}' không tồn tại. Xem danh sách bằng `eda presets`.")
    return PRESETS[key]


def format_table() -> str:
    lines = ["DANH SÁCH PRESET SỰ KIỆN & POSM (Event Design Agent):"]
    by_cat: dict[str, list[tuple[str, dict]]] = {}
    for k, v in PRESETS.items():
        by_cat.setdefault(v["category"], []).append((k, v))
    labels = {
        "stage": "SÂN KHẤU & KHỔ LỚN (STAGE / LARGE FORMAT)",
        "posm": "POSM TẠI ĐIỂM (ON-SITE POSM)",
        "collateral": "ẤN PHẨM ĐẠI BIỂU & IN ẤN (PRINT COLLATERAL)",
        "digital": "MÀN HÌNH & TRUYỀN THÔNG SỐ (DIGITAL)",
    }
    for cat in ("stage", "posm", "collateral", "digital"):
        items = by_cat.get(cat, [])
        if not items:
            continue
        lines.append(f"\n[{labels[cat]}]")
        for k, v in items:
            if v["is_print"]:
                dim = f"{v['mm'][0]:g}x{v['mm'][1]:g}mm (+{v['bleed_mm']:g}mm bleed, {v['dpi']}dpi)"
            else:
                dim = f"{v['w']}x{v['h']}px"
            dl = f" [Dieline: {v['dieline']}]" if v["dieline"] != "none" else ""
            lines.append(f"  {k:22s} {v['name']:40s} {dim}{dl}")
    return "\n".join(lines)
