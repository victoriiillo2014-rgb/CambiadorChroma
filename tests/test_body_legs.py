import unittest
from types import SimpleNamespace

from cambiador.prompts import PromptMixin


class BareLegsPromptTests(unittest.TestCase):
    def make_app(self, upper_type="Body", has_upper_image=True, checked=True):
        return SimpleNamespace(
            upper_clothing_var=SimpleNamespace(get=lambda: upper_type),
            slots={"parte_arriba": SimpleNamespace(image=object() if has_upper_image else None)},
            bare_legs_var=SimpleNamespace(get=lambda: checked),
        )

    def test_body_and_explicit_checkbox_activates_rule(self):
        self.assertTrue(PromptMixin.bare_legs_requested(self.make_app()))

    def test_other_upper_garment_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(upper_type="Top")))

    def test_missing_upper_reference_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(has_upper_image=False)))

    def test_unchecked_option_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(checked=False)))


if __name__ == "__main__":
    unittest.main()
