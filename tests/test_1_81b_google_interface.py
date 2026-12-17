from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
VIEWS = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
CONSTANTS = (ROOT / "cambiador" / "constantes.py").read_text(encoding="utf-8")


class Google181BInterfaceTests(unittest.TestCase):
    def test_base_slot_is_labeled_as_chroma_only(self):
        self.assertIn('("base", "1. Foto base (mono chroma)")', CONSTANTS)
        self.assertNotIn('("base", "1. Foto base (mono o normal)")', CONSTANTS)

    def test_base_upload_never_asks_for_normal_photo_mode(self):
        start = VIEWS.index("    def _ask_base_type(self):")
        end = VIEWS.index("    def choose(self):", start)
        method = VIEWS[start:end]
        self.assertIn("self._controller().base_is_normal = False", method)
        self.assertIn('self._controller().base_description = ""', method)
        self.assertNotIn("choose_normal_photo_mode", method)
        self.assertNotIn("askyesnocancel", method)

    def test_undo_cannot_restore_normal_photo_mode(self):
        self.assertIn('google_mono_only = os.environ.get("CAMBIADOR_GOOGLE_SOLO_MONO") == "1"', APP)
        self.assertIn('self.base_is_normal = bool(state["base_is_normal"]) and not google_mono_only', APP)
        self.assertIn('self.base_description = "" if google_mono_only else state["base_description"]', APP)

    def test_google_results_folder_is_in_the_directories_section(self):
        start = APP.index('folders_frame = ttk.LabelFrame(frame, text="Carpetas"')
        end = APP.index('google_frame = ttk.LabelFrame(frame, text="Generación directa con Google"', start)
        folders = APP[start:end]
        self.assertIn('text="Resultados Google:"', folders)
        self.assertIn('command=choose_google_output_folder', folders)
        self.assertIn('candidate["google_resultados_dir"] = google_output_var.get().strip()', APP)
        self.assertIn('self.cfg["google_resultados_dir"] = candidate["google_resultados_dir"]', APP)

    def test_google_interface_does_not_show_vickia_branding_or_loading_messages(self):
        self.assertIn('text="CAMBIADOR"', APP)
        self.assertNotIn('text="CAMBIADOR, by VickIA"', APP)
        self.assertNotIn("VickIA está organizando todo", APP)
        self.assertNotIn("VickIA está preparando la generación", APP)

    def test_settings_window_fits_better_on_standard_desktop(self):
        self.assertIn('win.geometry("1040x740")', APP)


if __name__ == "__main__":
    unittest.main()
