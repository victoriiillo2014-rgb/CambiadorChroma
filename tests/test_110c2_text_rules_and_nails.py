"""Regresiones de Cambiador 1.10c2: textos de Gemini, partes y Modo Solo uñas."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
RULES = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")


class TestTextosYPartes(unittest.TestCase):
    def test_texto_1_comienza_con_la_frase_acordada(self):
        self.assertTrue(RULES.startswith("Para generar la imagen, ten en cuenta todos estos detalles:"))

    def test_texto_1_explicita_el_conjunto_de_documentos(self):
        self.assertIn("En el Texto 2 recibirás las instrucciones principales", RULES)
        self.assertIn("En el Texto 3 y en los siguientes", RULES)
        self.assertIn("Estas reglas permanecen vigentes", RULES)

    def test_texto_1_contiene_las_17_reglas_y_la_comprobacion(self):
        for number in range(1, 18):
            self.assertIn(f"## {number}.", RULES)
        self.assertIn("COMPROBACIÓN OBLIGATORIA DEL TEXTO 1", RULES)
        self.assertIn("Después de generar cada parte, revisa el resultado", RULES)

    def test_texto_1_se_incluye_en_paquetes_unicos_y_en_cada_parte(self):
        self.assertIn('package_dir / "Texto_1_Reglas_generales.txt"', APP)
        self.assertIn('phase_dir / "Texto_1_Reglas_generales.txt"', APP)
        self.assertIn('rules_path = phase_dir / "Texto_1_Reglas_generales.txt"', APP)

    def test_las_partes_respetan_el_limite_de_diez_archivos(self):
        self.assertIn("full_order[:7]", PROMPTS)
        self.assertIn("if total_photo_count <= 8 or hand_mode", APP)
        self.assertIn("if total <= 7", PROMPTS)
        self.assertIn("RESULTADO INTERMEDIO PARA LA SIGUIENTE PARTE", PROMPTS)
        self.assertIn("INTERMEDIATE RESULT FOR THE NEXT PART", PROMPTS)
        self.assertIn("_multi_phase_total_parts = len(parts)", APP)
        self.assertIn('if schedule_final_wait and step_number == total and not getattr(self, "_final_wait_scheduled", False):', APP)
        self.assertIn("range(7, total, 8)", PROMPTS)
        self.assertIn("attached_files > 10", APP)
        self.assertIn("reference_limit = 7 if index == 0 else 8", APP)

    def test_revision_previa_solo_en_continuaciones(self):
        self.assertIn("MANDATORY PREVIOUS-IMAGE REVIEW", PROMPTS)
        self.assertIn("REVISIÓN PREVIA OBLIGATORIA DE LA IMAGEN ANTERIOR", PROMPTS)
        self.assertIn("TEXTO {part_number + 1} — CONTINUACIÓN DEL MISMO ENCARGO", PROMPTS)
        self.assertIn("TEXT {part_number + 1} — CONTINUATION OF THE SAME TASK", PROMPTS)
        self.assertIn("part_number > 1", PROMPTS)

    def test_revision_final_en_generacion_unica_y_en_cada_parte(self):
        self.assertIn("def final_generation_review_line", PROMPTS)
        self.assertIn("self.final_generation_review_line(english)", PROMPTS)
        self.assertIn("self.final_generation_review_line(brief)", PROMPTS)


class TestModoSoloUnas(unittest.TestCase):
    def test_selector_de_tono_reutiliza_el_panel_de_pelo(self):
        self.assertIn('text="Importar tono de piel"', APP)
        self.assertIn('text="Foto base"', APP)
        self.assertIn('text="Fotos modelo"', APP)
        self.assertIn('self.hair_frame.configure(text="Importar tono de piel")', PROMPTS)

    def test_el_prompt_respeta_la_fuente_del_tono(self):
        self.assertIn("ORIGEN DEL TONO DE PIEL — FOTO BASE", PROMPTS)
        self.assertIn("ORIGEN DEL TONO DE PIEL — FOTOS MODELO", PROMPTS)
        self.assertIn("SKIN TONE SOURCE — MODEL PHOTOS", PROMPTS)

    def test_instrucciones_adicionales_visibles_y_crop_oculto(self):
        self.assertIn('self.extra_frame.grid()', PROMPTS)
        self.assertIn('mode != "solo uñas"', APP)
        self.assertIn('self.update_crop_mode_ui()', PROMPTS)


if __name__ == "__main__":
    unittest.main()
