from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "build-1-81-google.yml").read_text(encoding="utf-8")


class GoogleMonoOnlyTests(unittest.TestCase):
    def test_google_build_enables_mono_only_guard(self):
        self.assertIn('os.environ["CAMBIADOR_GOOGLE_SOLO_MONO"] = "1"', APP)

    def test_google_rejects_normal_clothed_and_nails_base_modes_before_generation(self):
        start = APP.index("    def copy_instructions(self):")
        end = APP.index("    @_busy_indicator", start)
        method = APP[start:end]
        guard = method.index('if os.environ.get("CAMBIADOR_GOOGLE_SOLO_MONO") == "1" and self.base_is_normal:')
        key_lookup = method.index("get_google_api_key")
        self.assertLess(guard, key_lookup)
        self.assertIn("No incluye los modos Con ropa, Solo uñas ni los escenarios de VickIA.", method)

    def test_google_package_does_not_bundle_vickia_scene_photographs(self):
        self.assertIn('Copy-Item "assets/bitacora_camino.jpg" "assets_google/bitacora_camino.jpg" -Force', WORKFLOW)
        self.assertIn('--add-data "assets_google;assets"', WORKFLOW)
        self.assertNotIn('--add-data "assets;assets"', WORKFLOW)


if __name__ == "__main__":
    unittest.main()
