from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class SplitPackagePoseScopeTests(unittest.TestCase):
    def test_pose_expectation_is_passed_into_split_builder(self):
        caller_start = APP.index("    def copy_instructions(")
        caller_end = APP.index("    def _copy_instructions_split(", caller_start)
        caller = APP[caller_start:caller_end]
        self.assertIn(
            "return self._copy_instructions_split(references, pose_expected=pose_expected)",
            caller,
        )

    def test_split_builder_receives_pose_expectation_explicitly(self):
        self.assertIn(
            "    def _copy_instructions_split(self, full_order, pose_expected):",
            APP,
        )

    def test_split_package_write_failure_cleans_its_partial_folder(self):
        start = APP.index("    def _copy_instructions_split(")
        end = APP.index("    def _copy_phase_to_clipboard(", start)
        method = APP[start:end]
        error_path = method[method.index("except Exception as e:"):]
        self.assertIn("self._cleanup_pending_package()", error_path)

    def test_single_package_write_failure_cleans_its_partial_folder(self):
        start = APP.index("    def _copy_instructions_single(")
        end = APP.index("\\n\\n\\ndef _report_startup_error", start)
        method = APP[start:end]
        error_path = method[method.index("except Exception as e:"):]
        self.assertIn("self._cleanup_pending_package()", error_path)


if __name__ == "__main__":
    unittest.main()
