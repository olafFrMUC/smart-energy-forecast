import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from tools import build_index

HEADER = "| ID | Item |\n|----|------|\n"
ROW = "| BKL-001 | Example |\n"


class RegisterTableFormatTest(unittest.TestCase):
    def setUp(self):
        self.original_root = build_index.ROOT
        self.tempdir = tempfile.TemporaryDirectory()
        build_index.ROOT = Path(self.tempdir.name)

    def tearDown(self):
        build_index.ROOT = self.original_root
        self.tempdir.cleanup()

    def check_register(self, content=None):
        if content is not None:
            (build_index.ROOT / "BACKLOG.md").write_text(
                content, encoding="utf-8")
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            build_index.check_register_table_format("BACKLOG.md")
        return stderr.getvalue()

    def test_valid_table_does_not_warn(self):
        self.assertEqual(self.check_register(HEADER + ROW + ROW), "")

    def test_blank_after_header_separator_warns(self):
        warning = self.check_register(HEADER + "\n" + ROW)
        self.assertIn("WARN BACKLOG.md: blank/gap line after the header separator",
                      warning)

    def test_blank_inside_table_warns(self):
        warning = self.check_register(HEADER + ROW + "\n" + ROW)
        self.assertIn("WARN BACKLOG.md: blank line INSIDE the register table",
                      warning)

    def test_missing_file_does_not_warn(self):
        self.assertEqual(self.check_register(), "")

    def test_missing_separator_does_not_warn(self):
        self.assertEqual(
            self.check_register("| ID | Item |\n" + ROW), "")


if __name__ == "__main__":
    unittest.main()
