from pathlib import Path
import unittest

from cambiador.portapapeles import build_clipboard_payload

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class Clipboard112c2Tests(unittest.TestCase):
    # Regression suite for the clipboard payload and the visible 60-second flow.
    def test_windows_file_drop_and_unicode_text_have_real_nul_terminators(self):
        files = [r"C:\Modelos\uno.jpg", r"C:\Modelos\dos.jpg"]
        prompt = "Instrucciones con ñ y acentos"
        file_data, text_data = build_clipboard_payload(files, prompt)
        self.assertEqual(file_data.decode("utf-16le"), files[0] + "\0" + files[1] + "\0\0")
        self.assertEqual(text_data.decode("utf-16le"), prompt + "\0")
        self.assertTrue(file_data.endswith(b"\x00\x00\x00\x00"))
        self.assertTrue(text_data.endswith(b"\x00\x00"))

    def test_app_uses_tested_clipboard_payload_builder(self):
        self.assertIn("build_clipboard_payload(files, prompt)", APP)
        self.assertNotIn(r'("\\\\0".join(files)', APP)

    def test_countdown_is_large_visible_and_explicit(self):
        start = APP.index("    def _start_final_photo_wait(")
        end = APP.index("\n    def ", start + 10)
        method = APP[start:end]
        self.assertIn('font=("Segoe UI", 14, "bold")', method)
        self.assertIn("segundos restantes", method)
        self.assertIn('state = {"seconds": 60}', method)
        self.assertIn("win.after(1000, tick)", method)

    def test_112c_unblocking_and_startup_precarga_remain_present(self):
        busy_start = APP.index("def _busy_indicator(")
        busy_end = APP.index("\n\nclass AnimatedLoadingWindow", busy_start)
        busy = APP[busy_start:busy_end]
        self.assertLess(busy.index("        try:"), busy.index("            self._show_busy()"))
        self.assertIn("self._hide_busy()", busy)
        self.assertIn("class StartupLoadingWindow:", APP)
        self.assertIn("VickIA está organizando todo.", APP)

    def test_vestidor_failure_keeps_partial_package_and_writes_traceback(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("\n    @_busy_indicator", start)
        method = APP[start:end]
        self.assertIn("traceback.format_exc()", method)
        self.assertIn("Cambiador_error_generacion_1_12c2.txt", method)
        self.assertIn("Se conserva el paquete parcial", method)
