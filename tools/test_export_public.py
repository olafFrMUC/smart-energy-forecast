import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tools import export_public


TABLE_PATH = Path(__file__).resolve().parent / "public-scrub-table.json"


def _init_git_repo(root: Path, files: dict[str, str | bytes]) -> None:
    subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(root), "config", "user.name", "Test User"],
        check=True,
        capture_output=True,
    )
    for rel, content in files.items():
        target = root / Path(*rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "-m", "initial"],
        check=True,
        capture_output=True,
    )


class ExportPublicTest(unittest.TestCase):
    def test_excludes_forbidden_paths_and_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            _init_git_repo(
                src,
                {
                    "README.md": "ok\n",
                    "geminiPrework/notes.md": "secret draft\n",
                    ".env": "SEF_API_KEYS=secret\n",
                    "src/.env": "SEF_API_KEYS=secret\n",
                    "data/history.db": b"sqlite-binary",
                    "data/cache.sqlite": b"sqlite-binary",
                    "graph.html": "<html></html>\n",
                    "research/interactive_visual_im_report.html": "<html></html>\n",
                    "var/runtime.log": "log\n",
                },
            )
            rc = export_public.main(
                ["--source", str(src), "--dest", str(dst), "--table", str(TABLE_PATH)]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((dst / "README.md").is_file())
            for omitted in (
                "geminiPrework/notes.md",
                ".env",
                "src/.env",
                "data/history.db",
                "data/cache.sqlite",
                "graph.html",
                "research/interactive_visual_im_report.html",
                "var/runtime.log",
            ):
                self.assertFalse((dst / omitted).exists(), f"Should omit {omitted}")

    def test_replacements_apply_to_contents_and_filenames(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            _init_git_repo(
                src,
                {
                    "docs/note_your-user_your-city.md": (
                        "Host raspberrypi.local, cloud your-cloud-host, "
                        "user your-user, email your-email, gh your-github-user, "
                        "key your-ssh-key, zip your-city, "
                        "repo https://github.com/olafFrMUC/smart-energy-forecast\n"
                    ),
                },
            )
            rc = export_public.main(
                ["--source", str(src), "--dest", str(dst), "--table", str(TABLE_PATH)]
            )
            self.assertEqual(rc, 0)
            expected_path = dst / "docs" / "note_your-user_your-city.md"
            self.assertTrue(expected_path.is_file())
            self.assertFalse((dst / "docs" / "note_your-user_your-city.md").exists())
            text = expected_path.read_text(encoding="utf-8")
            self.assertIn("raspberrypi.local", text)
            self.assertIn("your-cloud-host", text)
            self.assertIn("your-user", text)
            self.assertIn("your-email", text)
            self.assertIn("your-github-user", text)
            self.assertIn("your-ssh-key", text)
            self.assertIn("your-city", text)
            # Case-sensitive rule must preserve olafFrMUC
            self.assertIn("olafFrMUC", text)

    def test_build_index_runs_after_scrub(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            fake_build_index = (
                "import json\n"
                "from pathlib import Path\n"
                "root = Path(__file__).resolve().parent.parent\n"
                "text = (root / 'doc.md').read_text(encoding='utf-8')\n"
                "(root / 'index_meta.json').write_text(\n"
                "    json.dumps({'length': len(text), 'text': text}),\n"
                "    encoding='utf-8',\n"
                ")\n"
            )
            _init_git_repo(
                src,
                {
                    "doc.md": "host=raspberrypi.local user=your-user\n",
                    "tools/build_index.py": fake_build_index,
                },
            )
            rc = export_public.main(
                ["--source", str(src), "--dest", str(dst), "--table", str(TABLE_PATH)]
            )
            self.assertEqual(rc, 0)
            scrubbed_text = (dst / "doc.md").read_text(encoding="utf-8")
            meta = json.loads((dst / "index_meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["length"], len(scrubbed_text))
            self.assertEqual(meta["text"], scrubbed_text)
            self.assertIn("raspberrypi.local", meta["text"])
            self.assertIn("your-user", meta["text"])

    def test_hard_fail_exit_1_on_forbidden_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            _init_git_repo(
                src,
                {
                    "leak.txt": (
                        "internal=10." + "20.30.40\n"
                        "token=ghp_" + "1234567890abcdefghij12345\n"
                    ),
                },
            )
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                rc = export_public.main(
                    ["--source", str(src), "--dest", str(dst), "--table", str(TABLE_PATH)]
                )
            self.assertEqual(rc, 1)
            err = stderr.getvalue()
            self.assertIn("FAIL:", err)
            self.assertIn("leak.txt", err)


if __name__ == "__main__":
    unittest.main()
