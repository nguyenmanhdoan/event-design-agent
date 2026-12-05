import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ENGINE_DIR = Path(__file__).resolve().parent.parent / "engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

import eda  # noqa: E402
import kv_engine  # noqa: E402
import mockup3d  # noqa: E402


def _make_png_bytes(color: tuple[int, int, int], size: tuple[int, int] = (240, 135)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def _write_png(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (240, 135)) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _make_png_bytes(color, size=size)
    path.write_bytes(data)
    return data


def _setup_approved_project(proj: Path, mode: str = "both") -> tuple[dict, str]:
    (proj / "assets").mkdir(parents=True, exist_ok=True)
    bg_path = proj / "assets" / "kv-bg.png"
    logo_path = proj / "assets" / "brand-logo.png"
    _write_png(bg_path, (20, 40, 90), size=(320, 180))
    _write_png(logo_path, (220, 180, 40), size=(120, 60))

    event = {
        "brand": {
            "name": "Untra Test",
            "logo": "assets/brand-logo.png",
            "colors": {"bg": "#0b1224", "primary": "#f59e0b", "accent": "#38bdf8"},
        },
        "event": {
            "name": "Annual Gala 2026",
            "short_code": "REG26",
            "kicker": "ANNUAL CONVENTION",
            "tagline": "VƯƠN TẦM ĐỈNH CAO",
            "date": "20/12/2026",
            "venue": "Gem Center",
            "time": "18:00 - 22:00",
        },
        "master_kv": {
            "background_image": "assets/kv-bg.png",
            "lockup_image": "",
            "slogan_lockup_image": "",
            "gala_lockup_image": "",
            "gala_title": "GALA DINNER" if mode in ("both", "gala_only") else "",
            "kv_variant_mode": mode,
            "gala_presets": ["led_main_8x4", "holding_slide_16x9"] if mode in ("both", "gala_only") else [],
            "overlay": {},
            "approval": {"status": "draft"},
        },
        "untra_proposal": {
            "milestone_badge": "10 YEARS",
            "milestone_sub": "2016 - 2026",
            "concept_left_title": "Chương 1",
            "concept_left_body": "Nội dung 1",
            "concept_right_title": "Chương 2",
            "concept_right_body": "Nội dung 2",
            "venue_photo": "",
            "milestone_logo_image": "",
        },
        "content_lock": {"locked": True, "hash": ""},
    }
    import qa

    event["content_lock"]["hash"] = qa.content_lock_hash(event)
    (proj / "event.json").write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build a verified v2 Gate 1 snapshot directly using write_gate1_snapshot
    bg_bytes = bg_path.read_bytes()
    logo_bytes = logo_path.read_bytes()
    asset_bytes = {
        "background_image": bg_bytes,
        "brand_logo": logo_bytes,
        "milestone_logo_image": None,
        "lockup_image": None,
        "slogan_lockup_image": None,
        "gala_lockup_image": None,
        "venue_photo": None,
    }
    asset_exts = {"background_image": ".png", "brand_logo": ".png"}
    ident = kv_engine.build_gate1_identity_payload(event)
    fp = kv_engine.compute_kv_fingerprint_from_identity(ident, asset_bytes, formula="v2")
    snap_dir = proj / "output" / "gate1-kv" / f"v1-{fp[:12]}" / "snapshot"
    kv_engine.write_gate1_snapshot(
        snap_dir,
        event,
        version=1,
        cycle_version=1,
        fingerprint=fp,
        asset_bytes=asset_bytes,
        asset_exts=asset_exts,
    )

    event["kv_approval"] = {
        "approved": True,
        "approved_fingerprint": fp,
        "approved_snapshot_dir": str(snap_dir.relative_to(proj)),
        "approved_version": 1,
    }
    (proj / "event.json").write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
    return event, fp


def _write_adapt_dir(
    out_dir: Path,
    ev_code: str,
    fp: str,
    files_colors: dict[str, tuple[int, int, int]],
    manifest_only: set[str] | None = None,
) -> dict[str, bytes]:
    png_dir = out_dir / "png"
    png_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, bytes] = {}
    hashes: dict[str, str] = {}
    for preset_key, color in files_colors.items():
        fname = f"{ev_code}-{preset_key}.png"
        raw = _write_png(png_dir / fname, color)
        written[fname] = raw
        if manifest_only is None or preset_key in manifest_only:
            hashes[fname] = hashlib.sha256(raw).hexdigest()
    kv_engine.write_intermediate_manifest(out_dir, fp, file_hashes=hashes, merge_same_kv=False, png_dir=png_dir)
    return written


def _fake_posm_showcase(event, project_dir, items, out_path: Path):
    _write_png(out_path, (30, 30, 30), size=(320, 180))
    return out_path


def _fake_pitch_deck_factory(captured: dict):
    def _fake_build_pitch_deck(event, project_dir, stage_3d, lobby_3d, posm_board, kv_hero, out_pdf: Path):
        captured["stage_3d"] = stage_3d
        captured["lobby_3d"] = lobby_3d
        captured["kv_hero"] = kv_hero
        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        out_pdf.write_bytes(b"%PDF-1.4\n%mock\n")
        return out_pdf

    return _fake_build_pitch_deck


class TestPitchAndManifestRegression(unittest.TestCase):
    def test_partial_reexport_holding_fresh_led_and_backdrop_stale_in_auto(self):
        """Re-exporting only holding_slide_16x9 after approving new KV must succeed in pitch auto without using stale LED/backdrop."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            _, new_fp = _setup_approved_project(proj, mode="both")
            old_fp = "0" * 64

            # Step 1: Previous KV exported holding + led + backdrop into output/adapt
            _write_adapt_dir(
                proj / "output" / "adapt",
                "REG26",
                old_fp,
                {
                    "holding_slide_16x9": (180, 20, 20),
                    "led_main_8x4": (200, 10, 10),
                    "backdrop_4x2_5": (190, 30, 30),
                },
            )
            # Step 2: After approving new_fp, user re-exports ONLY holding_slide_16x9 (green) into output/adapt
            # LED & backdrop remain on disk from old KV and are NOT in the new kv-manifest.json
            new_holding_bytes = _write_png(
                proj / "output" / "adapt" / "png" / "REG26-holding_slide_16x9.png",
                (20, 220, 40),
            )
            kv_engine.write_intermediate_manifest(
                proj / "output" / "adapt",
                new_fp,
                file_hashes={"REG26-holding_slide_16x9.png": hashlib.sha256(new_holding_bytes).hexdigest()},
                merge_same_kv=True,
                png_dir=proj / "output" / "adapt" / "png",
            )
            # Also create a valid fallback adapt-gala to confirm auto succeeds either way without rc=2
            _write_adapt_dir(
                proj / "output" / "adapt-gala",
                "REG26",
                new_fp,
                {"holding_slide_16x9": (20, 60, 220), "led_main_8x4": (20, 60, 220)},
            )

            captured: dict = {}
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_fake_posm_showcase),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory(captured)),
            ):
                rc = eda.cmd_pitch([str(proj)])

            self.assertEqual(rc, 0)
            self.assertIsNotNone(captured["stage_3d"])
            # Stale backdrop from old KV MUST NOT be rendered
            self.assertIsNone(captured["lobby_3d"])
            # Verified holding bytes used directly as kv_hero (stale LED ignored)
            self.assertEqual(captured["kv_hero"][1], new_holding_bytes)

    def test_partial_reexport_led_fresh_holding_stale_in_auto(self):
        """Re-exporting only led_main_8x4 while holding_slide_16x9 is stale must succeed using verified LED directly."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            _, new_fp = _setup_approved_project(proj, mode="master_only")
            old_fp = "1" * 64

            _write_adapt_dir(
                proj / "output" / "adapt",
                "REG26",
                old_fp,
                {"holding_slide_16x9": (220, 10, 10), "led_main_8x4": (220, 10, 10)},
            )
            new_led_bytes = _write_png(proj / "output" / "adapt" / "png" / "REG26-led_main_8x4.png", (15, 190, 240))
            kv_engine.write_intermediate_manifest(
                proj / "output" / "adapt",
                new_fp,
                file_hashes={"REG26-led_main_8x4.png": hashlib.sha256(new_led_bytes).hexdigest()},
                merge_same_kv=True,
                png_dir=proj / "output" / "adapt" / "png",
            )

            captured: dict = {}
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_fake_posm_showcase),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory(captured)),
            ):
                rc = eda.cmd_pitch([str(proj)])

            self.assertEqual(rc, 0)
            self.assertIsNotNone(captured["stage_3d"])
            self.assertEqual(captured["kv_hero"][1], new_led_bytes)

    def test_partial_reexport_explicit_variant_gala(self):
        """Explicit `--kv-variant gala` also succeeds when only one stage preset was re-exported for the new KV."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            _, new_fp = _setup_approved_project(proj, mode="both")
            old_fp = "2" * 64

            _write_adapt_dir(
                proj / "output" / "adapt-gala",
                "REG26",
                old_fp,
                {"holding_slide_16x9": (200, 10, 10), "led_main_8x4": (200, 10, 10)},
            )
            new_holding_bytes = _write_png(
                proj / "output" / "adapt-gala" / "png" / "REG26-holding_slide_16x9.png",
                (40, 210, 90),
            )
            kv_engine.write_intermediate_manifest(
                proj / "output" / "adapt-gala",
                new_fp,
                file_hashes={"REG26-holding_slide_16x9.png": hashlib.sha256(new_holding_bytes).hexdigest()},
                merge_same_kv=True,
                png_dir=proj / "output" / "adapt-gala" / "png",
            )

            captured: dict = {}
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_fake_posm_showcase),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory(captured)),
            ):
                rc = eda.cmd_pitch([str(proj), "--kv-variant", "gala"])

            self.assertEqual(rc, 0)
            self.assertEqual(captured["kv_hero"][1], new_holding_bytes)

    def test_malformed_manifest_json_structures_fall_back_in_auto(self):
        """Valid JSON with invalid manifest structure must raise PermissionError (not AttributeError/TypeError) and let auto try next candidate."""
        malformed_payloads = [
            "[]",
            json.dumps({"kv_fingerprint": 12345, "files": {}}),
            json.dumps({"kv_fingerprint": "__FP__", "files": ["not-a-dict"]}),
            json.dumps({"kv_fingerprint": "__FP__", "files": {"REG26-holding_slide_16x9.png": {"sha": "abc"}}}),
        ]
        for payload in malformed_payloads:
            with self.subTest(payload=payload):
                with tempfile.TemporaryDirectory() as tmp:
                    proj = Path(tmp) / "proj"
                    _, fp = _setup_approved_project(proj, mode="both")

                    # Broken manifest in output/adapt
                    bad_adapt = proj / "output" / "adapt"
                    bad_png = bad_adapt / "png" / "REG26-holding_slide_16x9.png"
                    _write_png(bad_png, (200, 10, 10))
                    (bad_adapt / "kv-manifest.json").write_text(
                        payload.replace("__FP__", fp), encoding="utf-8"
                    )

                    # Direct helper check: strict raises PermissionError, non-strict returns None
                    with self.assertRaises(PermissionError):
                        kv_engine.load_verified_intermediate_png(bad_adapt, bad_png, fp, strict_on_stale=True)
                    self.assertIsNone(
                        kv_engine.load_verified_intermediate_png(bad_adapt, bad_png, fp, strict_on_stale=False)
                    )
                    # merge_same_kv must also survive malformed existing manifests
                    merged = kv_engine.build_intermediate_manifest_dict(
                        bad_adapt, fp, file_hashes={}, merge_same_kv=True, png_dir=bad_adapt / "png"
                    )
                    self.assertEqual(merged["kv_fingerprint"], fp)

                    # Without fallback, pitch auto must fail cleanly with rc=2 (PermissionError)
                    with (
                        mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_fake_posm_showcase),
                        mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory({})),
                    ):
                        self.assertEqual(eda.cmd_pitch([str(proj)]), 2)

                    # With valid fallback in output/adapt-gala, pitch auto skips broken adapt and succeeds!
                    gala_written = _write_adapt_dir(
                        proj / "output" / "adapt-gala",
                        "REG26",
                        fp,
                        {"holding_slide_16x9": (20, 210, 70), "led_main_8x4": (20, 210, 70)},
                    )
                    captured: dict = {}
                    with (
                        mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_fake_posm_showcase),
                        mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory(captured)),
                    ):
                        rc = eda.cmd_pitch([str(proj)])

                    self.assertEqual(rc, 0)
                    self.assertEqual(captured["kv_hero"][1], gala_written["REG26-led_main_8x4.png"])

    def test_stage_art_verified_once_and_reused_directly(self):
        """Verified stage bytes from candidate selection must be reused directly without re-reading from disk."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            _, fp = _setup_approved_project(proj, mode="both")
            written = _write_adapt_dir(
                proj / "output" / "adapt",
                "REG26",
                fp,
                {"holding_slide_16x9": (25, 200, 80)},
            )
            holding_path = proj / "output" / "adapt" / "png" / "REG26-holding_slide_16x9.png"
            orig_loader = kv_engine.load_verified_intermediate_png
            holding_calls = 0

            def _spy_loader(out_dir, png_path, expected_fp, strict_on_stale=False):
                nonlocal holding_calls
                res = orig_loader(out_dir, png_path, expected_fp, strict_on_stale=strict_on_stale)
                if png_path and png_path.name == "REG26-holding_slide_16x9.png":
                    holding_calls += 1
                    # Simulate disk overwrite right after verification to prove no second read happens
                    _write_png(holding_path, (250, 0, 0))
                return res

            captured: dict = {}
            with (
                mock.patch.object(kv_engine, "load_verified_intermediate_png", side_effect=_spy_loader),
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_fake_posm_showcase),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory(captured)),
            ):
                rc = eda.cmd_pitch([str(proj)])

            self.assertEqual(rc, 0)
            self.assertEqual(holding_calls, 1)
            self.assertEqual(captured["kv_hero"][1], written["REG26-holding_slide_16x9.png"])

    def test_stale_and_malformed_vdp_optional_assets_skipped_with_notice(self):
        """Stale or structurally invalid VDP badge/voucher folders must be skipped (not fail pitch with rc=2) and reported clearly."""
        import contextlib

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            _, new_fp = _setup_approved_project(proj, mode="both")
            old_fp = "9" * 64

            _write_adapt_dir(
                proj / "output" / "adapt",
                "REG26",
                new_fp,
                {"holding_slide_16x9": (20, 210, 80)},
            )

            # Case 1: badge_vip_9x13 has stale KV, voucher_dl has malformed manifest JSON structure
            badge_dir = proj / "output" / "vdp-badge_vip_9x13"
            old_badge = _write_png(badge_dir / "png" / "001-vip.png", (210, 20, 20))
            kv_engine.write_intermediate_manifest(
                badge_dir,
                old_fp,
                file_hashes={"001-vip.png": hashlib.sha256(old_badge).hexdigest()},
                merge_same_kv=False,
                png_dir=badge_dir / "png",
            )
            vouch_dir = proj / "output" / "vdp-voucher_dl"
            _write_png(vouch_dir / "png" / "001-voucher.png", (210, 20, 20))
            (vouch_dir / "kv-manifest.json").write_text("[]", encoding="utf-8")

            captured_posm: dict = {}

            def _capture_posm(event, project_dir, items, out_path: Path):
                captured_posm.update(items)
                return _fake_posm_showcase(event, project_dir, items, out_path)

            stdout_buf = io.StringIO()
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_capture_posm),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory({})),
                contextlib.redirect_stdout(stdout_buf),
            ):
                rc = eda.cmd_pitch([str(proj)])

            out_txt = stdout_buf.getvalue()
            self.assertEqual(rc, 0)
            self.assertIsNone(captured_posm["badge_vip_9x13"])
            self.assertIsNone(captured_posm["voucher_dl"])
            self.assertIn("[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] badge_vip_9x13:", out_txt)
            self.assertIn("[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] voucher_dl:", out_txt)

            # Case 2: badge_vip_9x13 updated with a fresh PNG alongside an older stale filename -> fresh verified badge is used!
            fresh_badge = _write_png(badge_dir / "png" / "002-vip-fresh.png", (30, 190, 240))
            kv_engine.write_intermediate_manifest(
                badge_dir,
                new_fp,
                file_hashes={"002-vip-fresh.png": hashlib.sha256(fresh_badge).hexdigest()},
                merge_same_kv=False,
                png_dir=badge_dir / "png",
            )
            captured_posm.clear()
            stdout_buf2 = io.StringIO()
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_capture_posm),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory({})),
                contextlib.redirect_stdout(stdout_buf2),
            ):
                rc2 = eda.cmd_pitch([str(proj)])

            out_txt2 = stdout_buf2.getvalue()
            self.assertEqual(rc2, 0)
            self.assertIsNotNone(captured_posm["badge_vip_9x13"])
            self.assertEqual(captured_posm["badge_vip_9x13"][1], fresh_badge)
            self.assertIsNone(captured_posm["voucher_dl"])
            self.assertNotIn("badge_vip_9x13:", out_txt2)
            self.assertIn("[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] voucher_dl:", out_txt2)

    def test_stale_and_malformed_vdp_optional_assets_reversed_roles(self):
        """Mirrored VDP coverage: malformed badge_vip_9x13 manifest paired with stale then fresh voucher_dl."""
        import contextlib

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            _, new_fp = _setup_approved_project(proj, mode="both")
            old_fp = "8" * 64

            _write_adapt_dir(
                proj / "output" / "adapt",
                "REG26",
                new_fp,
                {"holding_slide_16x9": (20, 210, 80)},
            )

            # Case 1: badge_vip_9x13 has malformed manifest JSON structure, voucher_dl has stale KV
            badge_dir = proj / "output" / "vdp-badge_vip_9x13"
            _write_png(badge_dir / "png" / "001-vip.png", (210, 20, 20))
            (badge_dir / "kv-manifest.json").write_text(
                json.dumps({"kv_fingerprint": new_fp, "files": ["not-a-dict"]}),
                encoding="utf-8",
            )
            vouch_dir = proj / "output" / "vdp-voucher_dl"
            old_vouch = _write_png(vouch_dir / "png" / "001-voucher.png", (210, 20, 20))
            kv_engine.write_intermediate_manifest(
                vouch_dir,
                old_fp,
                file_hashes={"001-voucher.png": hashlib.sha256(old_vouch).hexdigest()},
                merge_same_kv=False,
                png_dir=vouch_dir / "png",
            )

            captured_posm: dict = {}

            def _capture_posm(event, project_dir, items, out_path: Path):
                captured_posm.update(items)
                return _fake_posm_showcase(event, project_dir, items, out_path)

            stdout_buf = io.StringIO()
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_capture_posm),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory({})),
                contextlib.redirect_stdout(stdout_buf),
            ):
                rc = eda.cmd_pitch([str(proj)])

            out_txt = stdout_buf.getvalue()
            self.assertEqual(rc, 0)
            self.assertIsNone(captured_posm["badge_vip_9x13"])
            self.assertIsNone(captured_posm["voucher_dl"])
            self.assertIn("[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] badge_vip_9x13:", out_txt)
            self.assertIn("[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] voucher_dl:", out_txt)

            # Case 2: voucher_dl updated with a fresh PNG alongside an earlier stale filename -> fresh verified voucher is used!
            fresh_vouch = _write_png(vouch_dir / "png" / "002-voucher-fresh.png", (40, 220, 170))
            kv_engine.write_intermediate_manifest(
                vouch_dir,
                new_fp,
                file_hashes={"002-voucher-fresh.png": hashlib.sha256(fresh_vouch).hexdigest()},
                merge_same_kv=False,
                png_dir=vouch_dir / "png",
            )
            captured_posm.clear()
            stdout_buf2 = io.StringIO()
            with (
                mock.patch.object(mockup3d, "build_posm_showcase", side_effect=_capture_posm),
                mock.patch.object(mockup3d, "build_pitch_deck", side_effect=_fake_pitch_deck_factory({})),
                contextlib.redirect_stdout(stdout_buf2),
            ):
                rc2 = eda.cmd_pitch([str(proj)])

            out_txt2 = stdout_buf2.getvalue()
            self.assertEqual(rc2, 0)
            self.assertIsNone(captured_posm["badge_vip_9x13"])
            self.assertIsNotNone(captured_posm["voucher_dl"])
            self.assertEqual(captured_posm["voucher_dl"][1], fresh_vouch)
            self.assertIn("[BỎ QUA PHỤ TRỢ CHƯA KHỚP KV] badge_vip_9x13:", out_txt2)
            self.assertNotIn("voucher_dl:", out_txt2)

    def test_snapshot_rejects_injected_file_for_empty_slot(self):
        """Regression guard for v2.3.3: snapshot asset assigned to an empty identity slot must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            event, fp = _setup_approved_project(proj, mode="both")
            snap_dir = proj / event["kv_approval"]["approved_snapshot_dir"]
            manifest_path = snap_dir / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            # Inject an extra file for empty slogan_lockup_image slot without changing identity
            _write_png(snap_dir / "slogan_lockup_image.png", (255, 255, 0))
            manifest["snapshot_files"]["slogan_lockup_image"] = "slogan_lockup_image.png"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

            with self.assertRaises(PermissionError):
                kv_engine.load_verified_approved_snapshot(proj, event)


if __name__ == "__main__":
    unittest.main()
