import unittest

from cambiador.referencias import (
    attachment_reference_capacities,
    plan_reference_chunks,
)


class AttachmentPlannerTests(unittest.TestCase):
    def refs(self, count):
        return [
            {"filename": f"ref_{index:02d}.jpg", "label": f"Referencia {index}"}
            for index in range(count)
        ]

    def test_generic_send_capacities_count_base_and_both_text_files(self):
        self.assertEqual(attachment_reference_capacities(), (7, 8))

    def test_vickia_capacities_count_repeated_anatomy_and_optional_background(self):
        self.assertEqual(
            attachment_reference_capacities(
                first_fixed_attachments=2,
                continuation_fixed_attachments=2,
                first_reserved_attachments=2,
                continuation_reserved_attachments=1,
            ),
            (6, 7),
        )
        self.assertEqual(
            attachment_reference_capacities(
                first_fixed_attachments=2,
                continuation_fixed_attachments=2,
                first_reserved_attachments=1,
                continuation_reserved_attachments=1,
            ),
            (7, 7),
        )

    def test_planner_creates_as_many_parts_as_needed_without_losing_photos(self):
        chunks, first_capacity, continuation_capacity = plan_reference_chunks(self.refs(25))
        self.assertEqual((first_capacity, continuation_capacity), (7, 8))
        self.assertEqual([len(chunk) for chunk in chunks], [7, 8, 8, 2])
        flattened = [item["filename"] for chunk in chunks for item in chunk]
        self.assertCountEqual(flattened, [item["filename"] for item in self.refs(25)])
        self.assertEqual(len(flattened), len(set(flattened)))

    def test_priority_reference_is_reserved_in_first_part(self):
        refs = self.refs(12)
        chunks, _, _ = plan_reference_chunks(
            refs,
            priority_filenames=("ref_11.jpg",),
        )
        self.assertIn("ref_11.jpg", [item["filename"] for item in chunks[0]])

    def test_duplicate_filenames_are_rejected_before_writing(self):
        refs = self.refs(3)
        refs.append(dict(refs[0]))
        with self.assertRaisesRegex(ValueError, "duplicados"):
            plan_reference_chunks(refs)

    def test_repeated_files_are_subtracted_from_each_phase_capacity(self):
        chunks, first_capacity, continuation_capacity = plan_reference_chunks(
            self.refs(20),
            first_fixed_attachments=2,
            continuation_fixed_attachments=2,
            first_reserved_attachments=2,
            continuation_reserved_attachments=1,
        )
        self.assertEqual((first_capacity, continuation_capacity), (6, 7))
        self.assertEqual([len(chunk) for chunk in chunks], [6, 7, 7])
        self.assertTrue(all(len(chunk) + 2 + (2 if index == 0 else 1) <= 10
                            for index, chunk in enumerate(chunks)))

    def test_rejects_fixed_files_that_leave_no_reference_slot(self):
        with self.assertRaisesRegex(ValueError, "superan"):
            attachment_reference_capacities(
                first_fixed_attachments=5,
                first_reserved_attachments=5,
            )


if __name__ == "__main__":
    unittest.main()
