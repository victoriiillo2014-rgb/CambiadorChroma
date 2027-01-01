import unittest

from cambiador.referencias import (
    attachment_reference_capacities,
    image_index_manifest,
    multi_phase_flow_instruction,
    plan_reference_chunks,
)


class AttachmentPlannerTests(unittest.TestCase):
    def refs(self, count):
        return [
            {"filename": f"ref_{index:02d}.jpg", "label": f"Referencia {index}"}
            for index in range(count)
        ]

    def test_generic_send_capacities_count_base_one_manual_and_message(self):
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

    def test_continuation_capacity_reserves_three_identity_guides(self):
        chunks, first_capacity, continuation_capacity = plan_reference_chunks(
            self.refs(18),
            continuation_reserved_attachments=3,
        )
        self.assertEqual((first_capacity, continuation_capacity), (7, 5))
        self.assertEqual([len(chunk) for chunk in chunks], [7, 5, 5, 1])
        self.assertTrue(all(
            len(chunk) + (3 if index == 0 else 2) + (0 if index == 0 else 3) <= 10
            for index, chunk in enumerate(chunks)
        ))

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


class MultiPhaseFlowInstructionTests(unittest.TestCase):
    def test_two_part_flow_keeps_existing_finish_message(self):
        instruction = multi_phase_flow_instruction(1, 2)
        self.assertIn("Pégame ahora la parte 2 y terminamos la composición", instruction)

    def test_first_part_of_three_or_more_does_not_claim_to_finish(self):
        instruction = multi_phase_flow_instruction(1, 4)
        self.assertIn("Pégame ahora la parte 2", instruction)
        self.assertIn("NO es la composición definitiva", instruction)
        self.assertNotIn("terminamos la composición", instruction)

    def test_middle_part_requests_the_actual_next_part(self):
        instruction = multi_phase_flow_instruction(2, 4)
        self.assertIn("FASE INTERMEDIA 2 DE 4", instruction)
        self.assertIn("Pégame ahora la parte 3", instruction)
        self.assertIn("NO es la composición definitiva", instruction)

    def test_last_part_marks_the_definitive_composition(self):
        instruction = multi_phase_flow_instruction(4, 4)
        self.assertIn("PARTE FINAL 4 DE 4", instruction)
        self.assertIn("COMPOSICIÓN DEFINITIVA", instruction)
        self.assertIn("No solicites ni esperes otra parte", instruction)

    def test_english_language_flag_returns_english_instructions_for_funko(self):
        instruction = multi_phase_flow_instruction(1, 2, language="en")
        self.assertIn("MANDATORY TWO-PART WORKFLOW", instruction)
        self.assertNotIn("FLUJO OBLIGATORIO", instruction)

    def test_image_manifest_uses_english_when_requested_for_funko(self):
        manifest = image_index_manifest(
            "mono.jpg",
            [{"filename": "peinado.jpg", "label": "PEINADO"}],
            language="en",
        )
        self.assertIn("NUMBERED IMAGE MAP", manifest)
        self.assertIn("the hairstyle only", manifest)
        self.assertNotIn("MAPA DE IMÁGENES", manifest)
        self.assertNotIn("FUNCIÓN EXCLUSIVA", manifest)

    def test_invalid_phase_numbers_are_rejected(self):
        with self.assertRaises(ValueError):
            multi_phase_flow_instruction(1, 1)
        with self.assertRaises(ValueError):
            multi_phase_flow_instruction(3, 2)


if __name__ == "__main__":
    unittest.main()
