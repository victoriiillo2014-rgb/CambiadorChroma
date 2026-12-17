import unittest

from cambiador.referencias import catalogador_clothing_subfolder


class CatalogadorClothingFolderTests(unittest.TestCase):
    def test_general_clothing_subfolders(self):
        expected = {
            "Vestido": "vestido",
            "Conjunto de dos prendas": "conjunto_dos_prendas",
            "Traje de baño": "traje_de_bano",
            "Conjunto deportivo": "conjunto_deportivo",
            "Mono": "mono",
            "Body": "body",
            "Otros": "otros",
        }
        for label, folder in expected.items():
            with self.subTest(label=label):
                self.assertEqual(catalogador_clothing_subfolder("ropa", label), folder)

    def test_upper_clothing_subfolders(self):
        expected = {
            "Camiseta": "camiseta", "Top": "top", "Polo": "polo",
            "Blusa": "blusa", "Camisa": "camisa", "Body": "body",
            "Chaleco": "chaleco", "Jersey": "jersey", "Sudadera": "sudadera",
            "Chaqueta": "chaqueta", "Abrigo": "abrigo", "Otra": "otra",
        }
        for label, folder in expected.items():
            with self.subTest(label=label):
                self.assertEqual(catalogador_clothing_subfolder("parte_arriba", label), folder)

    def test_lower_clothing_subfolders(self):
        expected = {
            "Shorts": "shorts", "Pantalón corto": "pantalon_corto",
            "Falda": "falda", "Pantalón": "pantalon",
            "Leggings": "leggings", "Mallas": "mallas", "Otra": "otra",
        }
        for label, folder in expected.items():
            with self.subTest(label=label):
                self.assertEqual(catalogador_clothing_subfolder("parte_abajo", label), folder)

    def test_unknown_category_or_label_has_no_fallback(self):
        self.assertIsNone(catalogador_clothing_subfolder("parte_arriba", "Vestido"))
        self.assertIsNone(catalogador_clothing_subfolder("unknown", "Camiseta"))


if __name__ == "__main__":
    unittest.main()
