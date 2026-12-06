import unittest

from accesorios import (
    ACCESSORY_ORDER,
    available_accessory_kinds,
    available_piercing_areas,
    available_piercing_locations,
    available_piercing_sides,
    can_add_accessory,
    accessory_prompt_en,
    accessory_prompt_es,
)


class AccessoryRulesTests(unittest.TestCase):
    def test_all_106a_categories_are_available_initially(self):
        self.assertEqual(available_accessory_kinds([]), ACCESSORY_ORDER)

    def test_head_and_hair_complements_are_mutually_exclusive(self):
        existing = [{"kind": "Complementos de cabeza", "location": ""}]
        choices = available_accessory_kinds(existing)
        self.assertNotIn("Complementos de pelo", choices)
        self.assertIn("Gafas", choices)

    def test_leg_accessories_are_mutually_exclusive(self):
        existing = [{"kind": "Medias", "location": ""}]
        choices = available_accessory_kinds(existing)
        self.assertNotIn("Tobilleras", choices)
        self.assertNotIn("Calcetines", choices)

    def test_single_reference_categories_cannot_be_added_twice(self):
        existing = [{"kind": "Reloj", "location": "Izquierda"}]
        self.assertFalse(can_add_accessory("Reloj", existing))
        self.assertTrue(can_add_accessory("Pulseras", existing))

    def test_gloves_conflict_with_nail_reference(self):
        self.assertFalse(can_add_accessory("Guantes", [], nails_hands_present=True))
        self.assertTrue(can_add_accessory("Guantes", [], nails_hands_present=False))

    def test_piercing_asks_area_then_available_side(self):
        existing = [{"kind": "Piercing", "location": "Ceja · Izquierda"}]
        self.assertIn("Ceja", available_piercing_areas(existing))
        self.assertEqual(available_piercing_sides(existing, "Ceja"), ["Derecha", "Ambas"])

    def test_both_sides_occupy_the_piercing_area(self):
        existing = [{"kind": "Piercing", "location": "Oreja · Ambas"}]
        self.assertNotIn("Oreja", available_piercing_areas(existing))
        self.assertNotIn("Oreja · Izquierda", available_piercing_locations(existing))

    def test_fixed_piercing_location_cannot_be_duplicated(self):
        existing = [{"kind": "Piercing", "location": "Nariz"}]
        self.assertNotIn("Nariz", available_piercing_locations(existing))

    def test_category_prompts_keep_filename_and_location(self):
        en = accessory_prompt_en("Piercing", "Ceja · Derecha", "piercing.jpg", 3)
        es = accessory_prompt_es("Piercing", "Ceja · Derecha", "piercing.jpg", 3)
        self.assertIn("piercing.jpg", en)
        self.assertIn("Ceja · Derecha", en)
        self.assertIn("piercing.jpg", es)
        self.assertIn("Ceja · Derecha", es)


if __name__ == "__main__":
    unittest.main()
