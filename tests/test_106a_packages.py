import unittest

from paquetes import split_reference_order


class ReferencePackageTests(unittest.TestCase):
    def test_chunks_preserve_instruction_reference_pairs_and_order(self):
        full_order = [
            {"filename": f"ref_{i:02d}.jpg", "image": f"image-{i}", "instruction": f"block-{i}"}
            for i in range(17)
        ]
        chunks = split_reference_order(full_order, max_refs=8)
        self.assertEqual([len(chunk) for chunk in chunks], [8, 8, 1])
        self.assertEqual([item for chunk in chunks for item in chunk], full_order)
        for chunk in chunks:
            for item in chunk:
                index = int(item["filename"].split("_")[1].split(".")[0])
                self.assertEqual(item["instruction"], f"block-{index}")

    def test_base_plus_eight_references_is_nine_photos(self):
        chunks = split_reference_order([{"filename": f"r{i}.jpg"} for i in range(9)], max_refs=8)
        self.assertEqual(1 + len(chunks[0]), 9)
        self.assertLessEqual(len(chunks[1]), 8)

    def test_invalid_chunk_size_is_rejected(self):
        with self.assertRaises(ValueError):
            split_reference_order([1, 2], max_refs=0)


if __name__ == "__main__":
    unittest.main()
