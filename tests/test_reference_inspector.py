import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ENGINE_DIR = Path(__file__).resolve().parent.parent / "engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

import content_lock  # noqa: E402
import eda  # noqa: E402
import kv_engine  # noqa: E402
import ref_inspector  # noqa: E402


def _write_png(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (320, 180)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path, format="PNG")


class TestReferenceInspector(unittest.TestCase):
    def test_init_scaffolds_reference_folders_and_readme_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "event-proj"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = eda.cmd_init([str(proj), "--name", "Gala 2026"])
            self.assertEqual(rc, 0)
            ref_root = proj / "references"
            self.assertTrue(ref_root.is_dir())
            for sub in ref_inspector.DEFAULT_REF_SUBDIRS:
                self.assertTrue((ref_root / sub).is_dir(), f"Missing subfolder {sub}")
            readme = ref_root / "README.md"
            self.assertTrue(readme.is_file())

            # Custom user notes in README must not be overwritten by `eda refs init`
            readme.write_text("Custom client moodboard notes", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                rc2 = eda.cmd_refs(["init", str(proj)])
            self.assertEqual(rc2, 0)
            self.assertEqual(readme.read_text(encoding="utf-8"), "Custom client moodboard notes")

    def test_scan_classifies_english_and_vietnamese_folders_and_handles_corrupt_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            proj.mkdir()
            _write_png(proj / "references" / "kv" / "kv-ref-01.png", (18, 45, 95), (320, 180))
            _write_png(proj / "references" / "slogan-gala" / "gala-gold.png", (230, 195, 70), (300, 100))
            _write_png(proj / "tham-khao" / "Sân khấu" / "mau-led.png", (15, 25, 45), (320, 180))
            _write_png(proj / "tham-khao" / "Cổng chào" / "gate.png", (210, 215, 225), (240, 240))
            _write_png(proj / "references" / "photobooth" / "check-in.png", (120, 130, 140), (320, 160))
            _write_png(proj / "references" / "posm" / "standee-01.png", (240, 240, 245), (120, 300))
            corrupt = proj / "references" / "kv" / "broken.png"
            corrupt.write_bytes(b"not-a-valid-png")

            rep = ref_inspector.scan_project_references(proj)
            self.assertEqual(rep["total"], 6)
            self.assertEqual(len(rep["errors"]), 1)
            self.assertEqual(rep["errors"][0]["rel_path"], "references/kv/broken.png")
            for cat in ("kv", "slogan-gala", "stage", "welcome-gate", "photobooth", "posm"):
                self.assertIn(cat, rep["by_category"])
                self.assertEqual(len(rep["by_category"][cat]), 1)

            stage_only = ref_inspector.scan_project_references(proj, category="stage")
            self.assertEqual(stage_only["total"], 1)
            self.assertEqual(stage_only["items"][0]["category"], "stage")
            self.assertEqual(stage_only["items"][0]["aspect"], "16:9")
            self.assertEqual(stage_only["items"][0]["tone"], "dark")
            self.assertTrue(stage_only["items"][0]["dominant_colors"])

            # JSON CLI output mode works cleanly
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = eda.cmd_refs([str(proj), "--category", "kv", "--json"])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["total"], 1)
            self.assertEqual(parsed["items"][0]["rel_path"], "references/kv/kv-ref-01.png")

    def test_scan_blocks_dir_traversal_outside_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside"
            outside.mkdir()
            _write_png(outside / "secret.png", (100, 100, 100))
            proj = Path(tmp) / "proj"
            proj.mkdir()

            with self.assertRaises(ValueError):
                ref_inspector.scan_project_references(proj, custom_dir=str(outside))

            with contextlib.redirect_stdout(io.StringIO()):
                rc = eda.cmd_refs([str(proj), "--dir", "../outside"])
            self.assertEqual(rc, 1)

    def test_save_reference_notes_preserves_content_lock_and_gate1_approval_and_enriches_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            with contextlib.redirect_stdout(io.StringIO()):
                eda.cmd_init([str(proj), "--name", "Annual Gala 2026", "--theme", "yep_gala_milestone"])

            _write_png(proj / "assets" / "kv-bg.png", (16, 40, 88), (320, 180))
            _write_png(proj / "assets" / "brand-logo.png", (240, 200, 60), (120, 60))

            cfg_path = proj / "event.json"
            event = json.loads(cfg_path.read_text(encoding="utf-8"))
            event["brand"]["logo"] = "assets/brand-logo.png"
            event["master_kv"]["background_image"] = "assets/kv-bg.png"
            event["master_kv"]["gala_title"] = "GALA DINNER"
            event["master_kv"]["kv_variant_mode"] = "both"
            cfg_path.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")

            # Lock content & approve Gate 1 snapshot BEFORE saving reference notes
            content_lock.lock_project(proj, note="Lock brief")
            event = json.loads(cfg_path.read_text(encoding="utf-8"))
            asset_bytes = {
                "background_image": (proj / "assets" / "kv-bg.png").read_bytes(),
                "brand_logo": (proj / "assets" / "brand-logo.png").read_bytes(),
                "milestone_logo_image": None,
                "lockup_image": None,
                "slogan_lockup_image": None,
                "gala_lockup_image": None,
                "venue_photo": None,
            }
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
                asset_exts={"background_image": ".png", "brand_logo": ".png"},
            )
            event["kv_approval"] = {
                "approved": True,
                "approved_fingerprint": fp,
                "approved_snapshot_dir": str(snap_dir.relative_to(proj)),
                "approved_version": 1,
            }
            cfg_path.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")

            # Prompt before saving notes should NOT contain reference cue
            before_kv = kv_engine.build_kv_prompt(event)["prompt"]
            self.assertNotIn("Client reference moodboard cues", before_kv)

            # Save reference notes for kv and stage via CLI
            with contextlib.redirect_stdout(io.StringIO()):
                rc1 = eda.cmd_refs(
                    [
                        "save",
                        str(proj),
                        "--category",
                        "kv",
                        "--notes",
                        "Clean fluted glass arches with airy champagne gold lighting",
                        "--files",
                        "references/kv/mau-01.png",
                    ]
                )
                rc2 = eda.cmd_refs(
                    [
                        "save",
                        str(proj),
                        "--category",
                        "stage",
                        "--notes",
                        "Symmetrical layered 3D wings with warm floor uplighting",
                    ]
                )
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)

            updated = json.loads(cfg_path.read_text(encoding="utf-8"))
            # Both Content Lock and Gate 1 Approval MUST stay valid!
            content_lock.enforce_lock(updated)
            bundle = kv_engine.load_verified_approved_snapshot(proj, updated)
            self.assertEqual(bundle["fingerprint"], fp)

            # Prompts now include category-matched reference cues while preserving ZERO text constraints
            kv_prompt = kv_engine.build_kv_prompt(updated)["prompt"]
            self.assertIn("Clean fluted glass arches with airy champagne gold lighting", kv_prompt)
            self.assertIn("CRITICAL: ZERO text", kv_prompt)

            gala_prompt = kv_engine.build_gala_lockup_prompt(updated)["prompt"]
            self.assertIn("Clean fluted glass arches with airy champagne gold lighting", gala_prompt)

            stage_prompt = kv_engine.build_untra_scene_prompt(updated, "gala_stage_spec")
            self.assertIn("Symmetrical layered 3D wings with warm floor uplighting", stage_prompt)
            self.assertTrue(stage_prompt.endswith("ZERO text on the LED screen."))


if __name__ == "__main__":
    unittest.main()
