from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class GenerationFlow112cTests(unittest.TestCase):
    def test_multi_part_copy_requires_the_next_part_in_order(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        self.assertIn('expected = getattr(self, "_multi_phase_next_part", 1)', method)
        self.assertIn("if step_number != expected:", method)
        self.assertIn("return False", method)

    def test_part_is_recorded_only_after_clipboard_operation_succeeds(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        self.assertLess(method.index("self.clipboard_append(prompt)"), method.index("copied.add(step_number)"))
        self.assertIn("except Exception as e:", method)
        self.assertIn("return False", method)

    def test_final_wait_starts_only_after_successful_last_part(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        self.assertIn("if step_number == total and len(copied) == total:", method)
        self.assertIn("self.after(500, self._start_final_photo_wait)", method)
        self.assertIn("self._final_wait_scheduled = True", method)

    def test_multi_part_state_is_reset_for_each_new_generation(self):
        start = APP.index("    def _show_multi_phase_window(")
        end = APP.index("    def _ask_vestido_chroma_options(", start)
        method = APP[start:end]
        self.assertIn("self._multi_phase_copied_parts = set()", method)
        self.assertIn("self._multi_phase_next_part = 1", method)
        self.assertIn("self._final_wait_scheduled = False", method)

    def test_generation_window_has_folder_and_close_actions(self):
        start = APP.index("    def _show_multi_phase_window(")
        end = APP.index("    def _ask_vestido_chroma_options(", start)
        method = APP[start:end]
        self.assertIn('text="Abrir carpeta"', method)
        self.assertIn('text="Cerrar"', method)


if __name__ == "__main__":
    unittest.main()
