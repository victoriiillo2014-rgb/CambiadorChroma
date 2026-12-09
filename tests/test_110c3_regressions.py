import unittest
from pathlib import Path

import app


class Cambiador110c3RegressionTests(unittest.TestCase):
    def test_additional_instructions_are_in_saved_design_summary(self):
        state = {
            "variables": {"checks": {}, "image_style_var": "Fotorealista"},
            "images": [],
            "accessories": [],
            "makeup_references": [],
            "tattoos": [],
            "extra_text": "Conservar el diseño de referencia y los detalles indicados.",
        }
        sections = app.App._design_change_summary(None, state)
        self.assertEqual(
            sections[3],
            ("Instrucciones adicionales", "Conservar el diseño de referencia y los detalles indicados."),
        )

    def test_additional_instruction_section_is_present_when_empty(self):
        state = {
            "variables": {"checks": {}, "image_style_var": "Fotorealista"},
            "images": [],
            "accessories": [],
            "makeup_references": [],
            "tattoos": [],
        }
        sections = app.App._design_change_summary(None, state)
        self.assertEqual(sections[3], ("Instrucciones adicionales", "No añadiste instrucciones adicionales."))

    def test_text1_has_required_opening_and_phone_reference_rule(self):
        text1 = Path("cambiador/texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertTrue(text1.startswith("Para generar la imagen, ten en cuenta todos estos detalles:"))
        self.assertIn("aparezca en cualquiera de las fotografías de referencia", text1)

    def test_settings_window_warns_before_discarding_changes(self):
        source = Path("app.py").read_text(encoding="utf-8")
        self.assertIn("Hay cambios sin guardar. ¿Quieres guardar los cambios antes de cerrar?", source)
        self.assertIn("messagebox.askyesnocancel", source)
        self.assertIn('win.protocol("WM_DELETE_WINDOW", close_settings)', source)

    def test_crop_hides_when_upper_reference_is_removed(self):
        source = Path("app.py").read_text(encoding="utf-8")
        slot_source = Path("cambiador/vistas_imagen.py").read_text(encoding="utf-8")
        self.assertIn('and upper_slot.image is not None', source)
        self.assertIn('if self is app.slots.get("parte_arriba"):', slot_source)
        self.assertIn('app.update_crop_mode_ui()', slot_source)

    def test_accessories_uses_tattoo_style_preview_and_controls(self):
        source = Path("app.py").read_text(encoding="utf-8")
        self.assertIn('self.accessory_preview.grid(row=0, column=0, columnspan=4', source)
        self.assertIn('text="Ver", command=self.preview_accessory', source)
        self.assertIn('text="Elegir foto", command=self.add_accessory', source)
        self.assertIn('text="Pegar", command=self.paste_accessory', source)
        self.assertIn('def paste_accessory(self):', source)
        self.assertIn('def _store_accessory_image(self, kind, location, img):', source)

    def test_successful_manual_save_uses_exact_confirmation(self):
        source = Path("app.py").read_text(encoding="utf-8")
        self.assertIn('"Diseño guardado correctamente"', source)

    def test_configuration_filename_uses_app_version_in_configuracion_folder(self):
        entry = Path("app_independiente.py").read_text(encoding="utf-8")
        self.assertIn("from cambiador.version import APP_VERSION, VERSION_TAG", entry)
        self.assertIn('"Configuración" / f"Cambiador_{VERSION_TAG}_configuracion.json"', entry)

    def test_version_is_110c3(self):
        self.assertEqual(app.APP_VERSION, "1.10c3 independiente")
        version_source = Path("cambiador/version.py").read_text(encoding="utf-8")
        self.assertIn('APP_VERSION = "1.10c3 independiente"', version_source)
        self.assertIn("VERSION_TAG = APP_VERSION.split()[0].replace", version_source)


if __name__ == "__main__":
    unittest.main()
