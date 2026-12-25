import io
import re
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from tools import build_index

REPO_ROOT = Path(__file__).resolve().parents[1]
ARCH_DOC = REPO_ROOT / "04-architecture" / "architecture.md"
README_DOC = REPO_ROOT / "README.md"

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


class ArchitectureDiagramDriftTest(unittest.TestCase):
    def test_readme_mermaid_diagram_matches_architecture_ids(self):
        arch_text = ARCH_DOC.read_text(encoding="utf-8")
        expected_subs = set(re.findall(r"^### (SUB-\d+)\b", arch_text, re.M))
        expected_ifs = set(re.findall(r"^### (IF-\d+)\b", arch_text, re.M))

        self.assertTrue(expected_subs, "No SUB-### headings found in architecture.md")
        self.assertTrue(expected_ifs, "No IF-### headings found in architecture.md")

        readme_text = README_DOC.read_text(encoding="utf-8")
        marker_match = re.search(
            r"<!-- arch-diagram:start -->(.*?)<!-- arch-diagram:end -->",
            readme_text,
            re.S,
        )
        self.assertIsNotNone(
            marker_match,
            "README.md is missing <!-- arch-diagram:start --> ... <!-- arch-diagram:end --> block",
        )
        mermaid_match = re.search(
            r"```mermaid\s*(.*?)\s*```",
            marker_match.group(1),
            re.S,
        )
        self.assertIsNotNone(
            mermaid_match,
            "arch-diagram block in README.md is missing a fenced ```mermaid block",
        )
        diagram_text = mermaid_match.group(1)
        actual_subs = set(re.findall(r"\bSUB-\d+\b", diagram_text))
        actual_ifs = set(re.findall(r"\bIF-\d+\b", diagram_text))

        self.assertEqual(
            actual_subs,
            expected_subs,
            f"SUB ID drift between README.md diagram and architecture.md: "
            f"missing={sorted(expected_subs - actual_subs)}, "
            f"extra={sorted(actual_subs - expected_subs)}",
        )
        self.assertEqual(
            actual_ifs,
            expected_ifs,
            f"IF ID drift between README.md diagram and architecture.md: "
            f"missing={sorted(expected_ifs - actual_ifs)}, "
            f"extra={sorted(actual_ifs - expected_ifs)}",
        )


if __name__ == "__main__":
    unittest.main()
