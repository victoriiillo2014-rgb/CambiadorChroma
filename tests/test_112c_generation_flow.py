from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class GenerationFlow112cTests(unittest.TestCase):
    def test_final_wait_starts_only_after_successful_last_part(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        self.assertIn("self.status.configure(text=f\"Parte {step_number} copiada correctamente al portapapeles.\")", method)
        self.assertLess(method.index("self.status.configure("), method.index("self.after(500, self._start_final_photo_wait)"))
        self.assertLess(method.index("self.after(500, self._start_final_photo_wait)"), method.index("self._final_wait_scheduled = True"))
        self.assertIn("if schedule_final_wait and step_number == total and not getattr(self, \"_final_wait_scheduled\", False):", method)
        self.assertIn("except Exception as e:", method)
        self.assertIn("return False", method)

    def test_copy_failure_does_not_schedule_final_wait(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        error_path = method[method.index("except Exception as e:"):]
        self.assertNotIn("self._start_final_photo_wait", error_path)
        self.assertIn("return False", error_path)

    def test_clipboard_global_memory_is_released_if_not_transferred(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        self.assertIn("kernel32.GlobalFree(hdrop)", method)
        self.assertIn("clipboard_open = True", method)
        self.assertIn("user32.EmptyClipboard()", method)
        self.assertIn("kernel32.GlobalFree(htext)", method)
        self.assertNotIn("self.update()", method)
        self.assertLess(method.index("self.after(500, self._start_final_photo_wait)"), method.index("self._final_wait_scheduled = True"))
        self.assertIn("hdrop = None", method)
        self.assertIn("htext = None", method)

    def test_generation_window_is_scrollable_modal_and_centered(self):
        start = APP.index("    def _show_multi_phase_window(")
        end = APP.index("    def _ask_vestido_chroma_options(", start)
        method = APP[start:end]
        self.assertIn("tk.Canvas", method)
        self.assertIn("ttk.Scrollbar", method)
        self.assertIn("self._center_window(win, self)", method)
        self.assertIn("win.grab_set()", method)
        self.assertIn("win.focus_set()", method)

    def test_multi_part_window_exposes_package_folder(self):
        start = APP.index("    def _show_multi_phase_window(")
        end = APP.index("    def _ask_vestido_chroma_options(", start)
        method = APP[start:end]
        self.assertIn('text="Abrir carpeta"', method)
        self.assertIn('text="Volver al selector"', method)


    def test_single_phase_uses_the_same_safe_clipboard_path(self):
        start = APP.index("    def _copy_instructions_single(")
        end = APP.index("\n\n\ndef _report_startup_error", start)
        method = APP[start:end]
        self.assertIn("self._copy_phase_to_clipboard(", method)
        self.assertIn("schedule_final_wait=False", method)
        self.assertIn("if not self._copy_phase_to_clipboard(", method)
        self.assertNotIn("self.clipboard_clear()", method)
        self.assertNotIn("self.update()", method)
    def test_startup_failure_closes_splash_and_unhides_main_window(self):
        self.assertIn("self.after(150, self._initialize_app_safely)", APP)
        start = APP.index("    def _initialize_app_safely(")
        end = APP.index("    def _initialize_app(", start)
        method = APP[start:end]
        self.assertIn("window.close()", method)
        self.assertIn("self.deiconify()", method)
        self.assertIn("raise", method)
    def test_design_archive_is_validated_before_current_work_is_cleared(self):
        start = APP.index("    def precargar_diseno(")
        end = APP.index("    def ", start + 10)
        method = APP[start:end]
        self.assertIn("Las variables guardadas no tienen una estructura válida.", method)
        self.assertIn("Falta una imagen de", method)
        self.assertIn("png_bytes_to_image(data)", method)
        self.assertLess(method.index("variables = state.get"), method.index("for slot in self.slots.values()"))
    def test_clipboard_deduplicates_shared_scenario_reference(self):
        start = APP.index("    def _copy_phase_to_clipboard(")
        end = APP.index("    def _show_multi_phase_window(", start)
        method = APP[start:end]
        self.assertIn("str(scene_path) not in files", method)
        self.assertIn("if str(reference_path) not in files:", method)
    def test_busy_window_creation_is_inside_cleanup_guard(self):
        start = APP.index("def _busy_indicator(")
        end = APP.index("\n\nclass AnimatedLoadingWindow", start)
        wrapper = APP[start:end]
        self.assertLess(wrapper.index("        try:"), wrapper.index("            self._show_busy()"))
        self.assertIn("            self._hide_busy()", wrapper)

    def test_final_wait_uses_60_second_modal_and_defers_design_save_until_yes(self):
        start = APP.index("    def _start_final_photo_wait(")
        end = APP.index("\\n    def ", start + 10)
        method = APP[start:end]
        self.assertIn('win = tk.Toplevel(self)', method)
        self.assertIn('win.title("Guardar diseño generado")', method)
        self.assertIn('win.geometry("390x155")', method)
        self.assertIn('win.resizable(False, False)', method)
        self.assertIn('win.transient(self)', method)
        self.assertIn('state = {"seconds": 60}', method)
        self.assertIn('win.after(1000, tick)', method)
        self.assertIn('self._center_window(win, self)', method)
        self.assertIn('win.grab_set()', method)
        self.assertIn('text=f"Esperando a que termines de generar la imagen…\\\\n\\\\n{seconds} segundos"', method)
        self.assertLess(method.index('state = {"seconds": 60}'), method.index('def show_question():'))
        self.assertLess(method.index('def show_question():'), method.index('def show_personalization():'))
        self.assertLess(method.index('def show_personalization():'), method.index('design_path = self.save_current_design()'))
        self.assertNotIn('current_path.unlink', method)
        self.assertNotIn('self.save_current_design()', method[:method.index('def show_personalization():')])

    def test_declining_design_save_keeps_existing_designs_and_cleans_only_pending_package(self):
        start = APP.index("    def _start_final_photo_wait(")
        end = APP.index("\\n    def ", start + 10)
        method = APP[start:end]
        decline_start = method.index("def decline_save():")
        decline_end = method.index("ttk.Button(buttons, text=\"No\"", decline_start)
        decline = method[decline_start:decline_end]
        self.assertIn("win.destroy()", decline)
        self.assertNotIn(".unlink(", decline)
        self.assertIn("self._cleanup_pending_package()", method)

if __name__ == "__main__":
    unittest.main()
