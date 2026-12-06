# Schema `event.json` — Nguồn dữ liệu duy nhất (Single Source of Truth)

Mỗi dự án sự kiện lưu toàn bộ cấu hình trong `<project_dir>/event.json`.

```json
{
  "schema_version": 1,
  "theme": "yep_gala_milestone",
  "event": {
    "short_code": "LHC-20Y",
    "kicker": "YEAR END PARTY | DẤU ẤN 20 NĂM PHÁT TRIỂN",
    "name": "CÔNG TY CỔ PHẦN LONG HẬU",
    "tagline": "VỮNG BƯỚC VƯƠN XA",
    "date": "16.01.2026",
    "time": "18:00 – 22:00",
    "venue": "Adora Center, TP.HCM",
    "hashtag": "#VungBuocVuonXa2026",
    "registration_url": "https://example.com/checkin/lhc-20y",
    "cta_note": "Quét mã QR nhận vé & lịch trình"
  },
  "brand": {
    "name": "LONG HAU CORP",
    "logo": "assets/logo-client.png",
    "colors": {
      "bg": "#062214",
      "bg_alt": "#0A3A22",
      "primary": "#169B38",
      "accent": "#F5D042"
    },
    "fonts": {
      "heading": "Montserrat",
      "body": "Be Vietnam Pro"
    }
  },
  "master_kv": {
    "background_image": "assets/kv-bg.jpg",
    "lockup_image": "",
    "slogan_lockup_image": "assets/kv-slogan-lockup.png",
    "gala_lockup_image": "assets/kv-gala-lockup.png",
    "gala_title": "GALA DINNER",
    "kv_variant_mode": "both",
    "gala_presets": ["led_main_8x4", "led_wide_12x4", "backdrop_6x3", "backdrop_4x2_5", "holding_slide_16x9"],
    "overlay": "rgba(6, 22, 14, 0.25)"
  },
  "sponsors": [
    { "tier": "KIM CƯƠNG", "items": ["Đối tác A", "Đối tác B"] },
    { "tier": "ĐỒNG HÀNH", "items": ["Đối tác C"] }
  ],
  "deliverables": [
    "led_main_8x4",
    "backdrop_4x2_5",
    "standee_x_60x160",
    "invitation_a5_land",
    "hashtag_handheld",
    "e_invitation_4x5",
    "holding_slide_16x9"
  ],
  "kv_approval": {
    "approved": false,
    "version": 1,
    "note": "",
    "history": []
  },
  "untra_proposal": {
    "milestone_badge": "20 YEARS",
    "milestone_sub": "YEAR END PARTY",
    "milestone_logo_image": "assets/milestone-logo.png",
    "concept_left_title": "LOGO 20 NĂM YEAR END PARTY",
    "concept_left_body": "Mô tả ý nghĩa biểu tượng kỷ niệm...",
    "concept_right_title": "CONCEPT — VỮNG BƯỚC VƯƠN XA",
    "concept_right_body": "Mô tả thông điệp và tinh thần đêm tiệc...",
    "venue_photo": "assets/venue-real-hall.jpg",
    "ballroom_3d": "",
    "foyer_3d": "",
    "experience_steps": ["CHECK-IN", "ĐỔI QUÀ", "SELFIE", "LUCKY DRAW", "WISH TREE", "FEEDBACK"],
    "gala_layout": {
      "hall_size": "30.000 × 20.000 mm",
      "stage_size": "10.000 × 5.000 mm",
      "led_size": "8.000 × 4.000 mm",
      "photobooth_size": "6.000 × 3.000 mm",
      "tables": 30,
      "guests_per_table": 10,
      "aisle_center": "2.0 m",
      "aisle_side": "1.5 m",
      "table_gap": "1.2 m"
    }
  },
  "design_references": {
    "updated_at": "2026-12-06 21:30:00",
    "by_category": {
      "kv": {
        "notes": "Bố cục thoáng trung tâm, chất liệu vàng champagne sáng và kính rãnh 3D, ánh sáng rim light sang trọng",
        "files": ["references/kv/mau-01.jpg", "references/kv/mau-02.png"],
        "updated_at": "2026-12-06 21:30:00"
      },
      "stage": {
        "notes": "Cánh gà đa tầng đối xứng, cầu thang LED 3 bậc, ánh sáng beam ấm",
        "files": ["references/stage/san-khau-mau.jpg"],
        "updated_at": "2026-12-06 21:30:00"
      }
    }
  }
}
```

> **Lưu ý:** Trường `design_references` (tùy chọn, tạo qua `eda refs save`) chỉ phục vụ bước định hướng viết prompt ở Gate 0.1 và Giai đoạn 3; cập nhật trường này **không** làm sai lệch `content_lock` và **không** làm mất hiệu lực dấu vân tay `kv_approval` đã duyệt.
