from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
CLIPBOARD = (ROOT / "cambiador" / "portapapeles.py").read_text(encoding="utf-8")


class GenerationFlow185Tests(unittest.TestCase):
    @staticmethod
    def method(name, next_name):
        start = APP.index(f"    def {name}(")
        if next_name == "_next":
            end = APP.index("\n    def ", start + 10)
        elif next_name == "_report_startup_error":
            end = APP.index("\n\n\ndef _report_startup_error", start)
        else:
            end = APP.index(f"    def {next_name}(", start)
        return APP[start:end]

    def test_mono_mode_keeps_the_single_or_multi_part_generation_route(self):
        method = self.method("copy_instructions", "_copy_instructions_split")
        self.assertIn('if self.base_is_normal and self.base_description.lower() == "con ropa":', method)
        self.assertIn("return self._copy_clothed_base_two_step(references)", method)
        self.assertIn("if reference_count <= first_capacity:", method)
        self.assertIn("return self._copy_instructions_single()", method)
        self.assertIn("return self._copy_instructions_split(references, pose_expected=pose_expected)", method)

    def test_split_package_validates_all_references_and_keeps_pose_in_first_part(self):
        method = self.method("_copy_instructions_split", "_copy_phase_to_clipboard")
        self.assertIn("parts = self.build_prompts_multi_phase(full_order)", method)
        self.assertIn("if sorted(flattened) != sorted(expected):", method)
        self.assertIn("if pose_expected and (", method)
        self.assertIn('item.get("filename") == "pose.jpg"', method)
        self.assertIn("if attached_files > 10:", method)
        self.assertIn("self.write_general_visual_rules_files(phase_dir)", method)
        self.assertIn('phase_dir / "mensaje.txt"', method)
        writer_start = PROMPTS.index("    def write_general_visual_rules_files(")
        writer_end = PROMPTS.index("\n    def ", writer_start + 10)
        writer = PROMPTS[writer_start:writer_end]
        self.assertIn('"Texto_1_Reglas_generales.txt"', writer)
        self.assertIn('"Complemento_Integridad_Visual.txt"', writer)

    def test_phase_clipboard_attaches_rules_base_references_and_message_in_order(self):
        method = self.method("_copy_phase_to_clipboard", "_show_multi_phase_window")
        rules = method.index("files.extend((str(rules_path), str(complement_path)))")
        base = method.index("files.append(str(base_path))")
        references = method.index("for item in references:")
        message = method.index("files.append(str(message_path))")
        payload = method.index("build_clipboard_payload(files, prompt)")
        publish = method.index("publish_clipboard_payload(file_data, text_data)")
        self.assertLess(rules, base)
        self.assertLess(base, references)
        self.assertLess(references, message)
        self.assertLess(message, payload)
        self.assertLess(payload, publish)
        self.assertIn("if len(files) > 10:", method)
        self.assertIn("if len(files) != len(set(files)):", method)

    def test_final_wait_is_scheduled_only_after_successful_last_part(self):
        method = self.method("_copy_phase_to_clipboard", "_show_multi_phase_window")
        self.assertIn('if step_number == getattr(self, "_multi_phase_total_parts", 2):', method)
        self.assertIn("self.after(500, self._start_final_photo_wait)", method)
        error_path = method[method.index("except Exception as e:"):]
        self.assertNotIn("_start_final_photo_wait", error_path)
        self.assertIn("messagebox.showerror(", error_path)

    def test_clipboard_payload_builder_releases_untransferred_global_memory(self):
        self.assertIn("GlobalFree(hdrop)", CLIPBOARD)
        self.assertIn("GlobalFree(htext)", CLIPBOARD)
        self.assertIn("EmptyClipboard()", CLIPBOARD)
        self.assertIn("GlobalLock", CLIPBOARD)
        self.assertIn("GlobalUnlock", CLIPBOARD)

    def test_generation_window_is_scrollable_modal_and_centered(self):
        method = self.method("_show_multi_phase_window", "_ask_vestido_chroma_options")
        self.assertIn("tk.Canvas", method)
        self.assertIn("ttk.Scrollbar", method)
        self.assertIn("self._center_window(win, self)", method)
        self.assertIn("win.grab_set()", method)
        self.assertIn("win.focus_set()", method)
        self.assertIn("self._copy_phase_to_clipboard(", method)

    def test_single_phase_package_uses_same_checked_clipboard_payload(self):
        method = self.method("_copy_instructions_single", "_report_startup_error")
        rules = method.index("self.write_general_visual_rules_files(package_dir)")
        base = method.index("package_dir / base_filename")
        references = method.index("for item in order:")
        message = method.index('(package_dir / "mensaje.txt").write_text')
        payload = method.index("build_clipboard_payload(files, prompt)")
        publish = method.index("publish_clipboard_payload(file_data, text_data)")
        self.assertLess(rules, base)
        self.assertLess(base, references)
        self.assertLess(references, message)
        self.assertLess(message, payload)
        self.assertLess(payload, publish)
        self.assertIn("str(scene_path) not in files", method)
        self.assertIn("if str(reference_path) not in files:", method)
        self.assertIn("self.after(500, self._start_final_photo_wait)", method)

    def test_final_wait_uses_sixty_second_modal_and_defers_design_save_until_yes(self):
        method = self.method("_start_final_photo_wait", "_next")
        self.assertIn("win = tk.Toplevel(self)", method)
        self.assertIn('win.title("Cambiador · Espera de generación")', method)
        self.assertIn('win.geometry("390x155")', method)
        self.assertIn('win.resizable(False, False)', method)
        self.assertIn('state = {"seconds": 60}', method)
        self.assertIn("win.after(1000, tick)", method)
        self.assertIn("self._center_window(win, self)", method)
        self.assertIn("win.grab_set()", method)
        self.assertIn("Esperando a que termines de generar la imagen", method)
        self.assertLess(method.index('state = {"seconds": 60}'), method.index("def show_question():"))
        self.assertLess(method.index("def show_question():"), method.index("def show_personalization():"))
        self.assertLess(method.index("def show_personalization():"), method.index("design_path = self.save_current_design()"))
        self.assertNotIn("self.save_current_design()", method[:method.index("def show_personalization():")])

    def test_declining_design_save_cleans_only_the_pending_package(self):
        method = self.method("_start_final_photo_wait", "_report_startup_error")
        decline_start = method.index("def decline_save():")
        decline_end = method.index('ttk.Button(buttons, text="No"', decline_start)
        decline = method[decline_start:decline_end]
        self.assertIn("win.destroy()", decline)
        self.assertIn("self._cleanup_pending_package()", decline)
        self.assertNotIn(".unlink(", decline)

    def test_design_archive_is_validated_before_current_work_is_cleared(self):
        start = APP.index("    def precargar_diseno(")
        end = APP.index("    def ", start + 10)
        method = APP[start:end]
        self.assertIn("Las variables guardadas no tienen una estructura válida.", method)
        self.assertIn("Falta una imagen de", method)
        self.assertIn("png_bytes_to_image(data)", method)
        self.assertLess(method.index("variables = state.get"), method.index("for slot in self.slots.values()"))

    def test_busy_window_creation_is_inside_cleanup_guard(self):
        start = APP.index("def _busy_indicator(")
        end = APP.index("\n\nclass AnimatedLoadingWindow", start)
        wrapper = APP[start:end]
        self.assertLess(wrapper.index("        try:"), wrapper.index("            self._show_busy()"))
        self.assertIn("            self._hide_busy()", wrapper)


if __name__ == "__main__":
    unittest.main()
