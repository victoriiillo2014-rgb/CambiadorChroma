import unittest
from cambiador.accesorios import ACCESSORY_ORDER, available_accessory_kinds, available_piercing_areas, available_piercing_locations, available_piercing_sides, can_add_accessory
from cambiador.prompts import PromptMixin

def item(kind, location=""):
    return {"kind": kind, "location": location}

class AccessoryAvailabilityTests(unittest.TestCase):
    def test_order_and_removed_chokers(self):
        self.assertEqual(len(ACCESSORY_ORDER), 15)
        self.assertEqual(ACCESSORY_ORDER[:5], ["Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes", "Piercing"])
        self.assertNotIn("Gargantillas", ACCESSORY_ORDER)
    def test_head_and_hair_exclusion(self):
        self.assertFalse(can_add_accessory("Complementos de pelo", [item("Complementos de cabeza")]))
        self.assertTrue(can_add_accessory("Complementos de cabeza", [item("Complementos de cabeza")]))
        self.assertTrue(can_add_accessory("Gafas", [item("Complementos de cabeza")]))
    def test_single_categories(self):
        for kind in ("Collares", "Reloj", "Bolsos y riñoneras", "Guantes", "Medias", "Calcetines"):
            self.assertFalse(can_add_accessory(kind, [item(kind)]))
    def test_gloves_and_hand_nails_exclusion(self):
        self.assertFalse(can_add_accessory("Guantes", [], nails_hands_present=True))
        self.assertFalse(can_add_accessory("Guantes", [item("Guantes")]))
    def test_socks_tights_anklets_exclusion(self):
        for selected in ("Calcetines", "Medias", "Tobilleras"):
            for blocked in {"Calcetines", "Medias", "Tobilleras"} - {selected}:
                self.assertFalse(can_add_accessory(blocked, [item(selected)]))
        self.assertTrue(can_add_accessory("Tobilleras", [item("Tobilleras", "Izquierda")]))
    def test_watch_and_bracelet_can_coexist(self):
        self.assertTrue(can_add_accessory("Pulseras", [item("Reloj")]))
        self.assertTrue(can_add_accessory("Reloj", [item("Pulseras")]))
    def test_piercing_location_is_selected_before_side(self):
        self.assertEqual(available_piercing_areas([]), ["Nariz", "Ceja", "Labio", "Lengua", "Oreja", "Ombligo"])
        self.assertEqual(available_piercing_sides([], "Oreja"), ["Izquierda", "Derecha", "Ambas"])

    def test_piercing_left_blocks_left_and_both_but_keeps_right(self):
        items = [item("Piercing", "Oreja · Izquierda")]
        options = available_piercing_locations(items)
        self.assertNotIn("Oreja · Izquierda", options)
        self.assertNotIn("Oreja · Ambas", options)
        self.assertIn("Oreja · Derecha", options)
        self.assertEqual(available_piercing_sides(items, "Oreja"), ["Derecha"])
    def test_piercing_right_blocks_right_and_both_but_keeps_left(self):
        options = available_piercing_locations([item("Piercing", "Ceja · Derecha")])
        self.assertNotIn("Ceja · Derecha", options)
        self.assertNotIn("Ceja · Ambas", options)
        self.assertIn("Ceja · Izquierda", options)
    def test_piercing_both_blocks_area(self):
        options = available_piercing_locations([item("Piercing", "Ceja · Ambas")])
        self.assertFalse(any(x.startswith("Ceja ·") for x in options))
    def test_two_piercing_sides_block_both(self):
        options = available_piercing_locations([item("Piercing", "Ceja · Izquierda"), item("Piercing", "Ceja · Derecha")])
        self.assertFalse(any(x.startswith("Ceja ·") for x in options))
    def test_fixed_piercing_location_is_single(self):
        self.assertNotIn("Nariz", available_piercing_locations([item("Piercing", "Nariz")]))

class PromptTests(unittest.TestCase):
    def test_generic_accessory_prompt_is_not_mislabeled_as_jewelry(self):
        text = PromptMixin._accessory_prompt_es({"kind":"Calcetines","filename":"socks.jpg","location":""}, 2)
        self.assertIn("ACCESORIO (Calcetines)", text)
        self.assertNotIn("JOYERÍA", text)

    def test_bag_prompt_respects_pose(self):
        text = PromptMixin._accessory_prompt_es({"kind":"Bolsos y riñoneras","filename":"bag.jpg","location":""}, 2)
        self.assertIn("no gires el cuerpo", text)
        self.assertIn("pose final", text)
    def test_piercing_prompt_respects_side_and_visibility(self):
        text = PromptMixin._accessory_prompt_es({"kind":"Piercing","filename":"p.jpg","location":"Oreja · Izquierda"}, 2)
        self.assertIn("lado seleccionado", text)
        self.assertIn("no inventes perforaciones", text)

if __name__ == "__main__":
    unittest.main()
