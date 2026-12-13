from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Cambiador110d5IndependienteTests(unittest.TestCase):
    def test_vestidor_preparation_is_specific(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("vestido_tipo_mono", app)
        self.assertIn("vestido_color_chroma", app)
        for asset in ("Vestidor_VickIA.jpg", "Peluqueria_VickIA.jpg", "Unas_VickIA.jpg"):
            self.assertIn(asset, app)
        self.assertIn("Estoy a punto de conocer a VickIA", app)
        self.assertIn("Mirad cómo VickIA me hizo posar", app)

    def test_dress_authority_map_is_mode_specific(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("MODO VESTIDO — MAPA EXCLUSIVO DE AUTORIDAD", prompts)
        self.assertIn('if str(self.clothing_var.get()).strip().lower() == "vestido":', prompts)

    def test_design_preview_uses_adaptive_review_window(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _confirm_design_preview(")
        end = app.index("\n    def ", start + 6)
        method = app[start:end]
        self.assertIn("self._center_window(win, self)", method)
        self.assertIn("ttk.Scrollbar", method)
        self.assertIn('text="Aceptar"', method)

    def test_center_window_respects_monitor_work_area(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _center_window(")
        end = app.index("\n    def ", start + 6)
        method = app[start:end]
        self.assertIn("MonitorFromWindow.restype = ctypes.c_void_p", method)
        self.assertIn("MonitorFromWindow", method)
        self.assertIn("GetMonitorInfoW", method)
        self.assertIn("factor = min(1.0", method)

    def test_splash_message_and_minimum_display_time(self):
        splash = (ROOT / "cambiador" / "pantalla_carga.py").read_text(encoding="utf-8")
        self.assertIn("VickIA está organizando todo.", splash)
        self.assertIn("elapsed < 5.0", splash)
        self.assertIn('font=("Segoe UI", 11, "bold")', splash)

    def test_application_version_is_112a(self):
        version = (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8")
        self.assertRegex(version, r'APP_VERSION\s*=\s*"\d+\.\d+[a-z]?\\d? independiente"')

    def test_splash_is_connected_to_independent_startup(self):
        launcher = (ROOT / "app_independiente.py").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("--cambiador-splash", launcher)
        self.assertIn('CAMBIADOR_START_HIDDEN"] = "1"', launcher)
        self.assertIn('self._start_hidden = os.environ.get("CAMBIADOR_START_HIDDEN") == "1"', app)
        self.assertIn("self.deiconify()", app)


if __name__ == "__main__":
    unittest.main()
