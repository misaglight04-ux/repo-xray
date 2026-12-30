import io
import tempfile
import unittest
from pathlib import Path

from rich.console import Console

from repo_xray import demo_report, markdown, render, scan

FAKE_TOKEN = "ghp_" + "a1B2" * 9
FAKE_PASSWORD = "hunter2" + "hunter2"
MARK = "TO" + "DO"


class ScanTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def found(self, check, **options):
        return [f.where for f in scan(self.root, **options).of(check)]

    def test_clean_repo_scores_100(self):
        self.write("README.md", "# Hi\n")
        self.write(".gitignore", "*.log\n")
        self.write("pkg/__init__.py")
        report = scan(self.root)
        self.assertEqual((report.score, report.findings), (100, []))

    def test_missing_files(self):
        self.assertEqual(self.found("missing"), ["README.md", ".gitignore"])

    def test_ignores_folders_binaries_and_nested_gitignore(self):
        self.write(".gitignore", "*.gen.py\nsecret/\n")
        self.write("sub/.gitignore", "/local.py\n!keep.gen.py\n")
        for name in ("node_modules/a.py", "a.gen.py", "secret/a.py", "sub/local.py", "local.py", "sub/keep.gen.py"):
            self.write(name, f"# {MARK}\n")
        self.write("image.py", b"\0# " + MARK.encode())
        self.assertEqual(self.found("todo"), ["local.py:1", "sub/keep.gen.py:1"])

    def test_giant_threshold(self):
        self.write("exact.py", "x\n" * 10)
        self.write("over.py", "x\n" * 11)
        self.write("over.md", "x\n" * 11)
        self.assertEqual(self.found("giant", max_lines=10), ["over.py"])

    def test_residue(self):
        self.write("a.py", f"x = 1\nprint(x)\nlabel = '{MARK}'\n# {MARK}: later\n")
        self.write("b.js", "// const a = 1;\n// const b = 2;\n// run(a, b);\nconsole.log(1)\n")
        self.write("c.py", "# This explains the idea.\n# It is prose, not code.\n# Nothing to see here.\n")
        self.assertEqual(self.found("todo"), ["a.py:4"])
        self.assertEqual(self.found("debug"), ["a.py:2", "b.js:4"])
        self.assertEqual(self.found("commented"), ["b.js:1"])

    def test_secrets_are_found_and_never_printed(self):
        self.write("a.js", f'const t = "{FAKE_TOKEN}"\nconst password = "{FAKE_PASSWORD}"\n')
        self.write(".env", f"DB_PASSWORD={FAKE_PASSWORD}\nAPI_KEY=your-key-1234\n")
        self.write("ok.js", 'const password = process.env.PASSWORD\nconst secret = "${SECRET_123}"\n')
        report = scan(self.root)
        self.assertEqual([f.where for f in report.of("secret")], [".env:1", "a.js:1", "a.js:2"])
        screen = io.StringIO()
        render(report, Console(file=screen, width=200))
        for output in (screen.getvalue(), markdown(report)):
            self.assertIn("gh********", output)
            self.assertNotIn(FAKE_TOKEN[:8], output)
            self.assertNotIn(FAKE_PASSWORD[:4], output)

    def test_empty_and_duplicates(self):
        self.write("empty.txt")
        self.write("a.txt", "same " * 20)
        self.write("b.txt", "same " * 20)
        self.assertEqual(self.found("empty"), ["empty.txt"])
        self.assertEqual(self.found("duplicate"), ["b.txt"])

    def test_brackets_in_file_names_survive_rendering(self):
        self.write("[id].py", "print(1)\n")
        screen = io.StringIO()
        render(scan(self.root), Console(file=screen, width=120))
        self.assertIn("[id].py:1", screen.getvalue())

    def test_demo(self):
        self.assertEqual(demo_report().grade[0], "Needs some love")


if __name__ == "__main__":
    unittest.main()
