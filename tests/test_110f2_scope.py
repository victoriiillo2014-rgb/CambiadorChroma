from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[1]
class Cambiador110f2ScopeTests(unittest.TestCase):
    def test_vestidor(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        self.assertIn("mono corporal azul real",app)
        self.assertIn("Mirad lo que me hizo ponerme",app)
        self.assertIn("ambas manos",app)
    def test_authority_map_is_dress_only(self):
        p=(ROOT/"cambiador/prompts.py").read_text(encoding="utf-8")
        self.assertIn('if str(self.clothing_var.get()).strip().lower() == "vestido":',p)
        self.assertIn("MODO VESTIDO — MAPA EXCLUSIVO DE AUTORIDAD",p)
    def test_design_window(self):
        a=(ROOT/"app.py").read_text(encoding="utf-8")
        s=a.index("    def _confirm_design_preview("); e=a.index("    def _cleanup_pending_package(",s)
        m=a[s:e]
        self.assertIn("self._center_window(win, self)",m)
        self.assertIn("ttk.Scrollbar",m)
        self.assertIn('text="Aceptar"',m)
    def test_no_global_fondo_priority(self):
        p=(ROOT/"cambiador/prompts.py").read_text(encoding="utf-8")
        self.assertNotIn('priority_filenames.append(FILE_NAMES.get("fondo"))',p)
if __name__=="__main__": unittest.main()
