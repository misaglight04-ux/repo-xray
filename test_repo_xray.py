import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rich.console import Console

from repo_xray import CHECKS, FIXES, demo_report, markdown, render, scan, to_json
from repo_xray_history import HistoryError, history, render_history
from repo_xray_roast import ROASTS, roast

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

    def cli(self, *args):
        script = Path(__file__).with_name("repo_xray_cli.py")
        return subprocess.run([sys.executable, str(script), str(self.root), *args], capture_output=True)

    def git(self, *args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.root), *identity, *args], capture_output=True, check=True)

    def commit(self, subject):
        self.git("add", "-A")
        self.git("commit", "-m", subject)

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

    def test_debug_rules_per_language(self):
        cases = {
            "a.go": ('fmt.Println("x")', "fmt.Fprintln(w, x)"),
            "a.rs": ("dbg!(x);", 'writeln!(f, "x")'),
            "a.java": ('System.out.println("x");', 'log.info("x");'),
            "a.kt": ('println("x")', "fun println(x: Int) {}"),
            "a.scala": ("println(x)", "logger.info(x)"),
            "a.cs": ('Console.WriteLine("x");', "writer.WriteLine(x);"),
            "a.php": ("var_dump($x);", "echo $x;"),
            "a.rb": ("puts x", "p = 1"),
            "a.swift": ("print(x)", "logger.log(x)"),
            "a.dart": ("debugPrint(x);", "canvas.print(x);"),
            "a.c": ('printf("x");', 'snprintf(b, 2, "x");'),
            "a.cpp": ("std::cout << x;", "out << x;"),
            "a.lua": ("print(x)", "blueprint(x)"),
            "a.ex": ("IO.inspect(x)", "Logger.info(x)"),
            "a.sh": ("set -x", "set -e"),
            "a.ps1": ("Write-Host $x", "Write-Output $x"),
        }
        for name, (debug, normal) in cases.items():
            self.write(name, f"{normal}\n{debug}\n")
        self.assertEqual(self.found("debug"), sorted(f"{name}:2" for name in cases))

    def test_commented_code_uses_each_language_marker(self):
        self.write("a.lua", "-- local a = 1\n-- local b = 2\n-- run(a, b)\n")
        self.write("a.go", "// a := 1\n// b := 2\n// run(a, b)\n")
        self.write("a.sql", "-- Monthly totals.\n-- Grouped by shop.\n-- Used by the dashboard.\nselect 1;\n")
        self.assertEqual(self.found("commented"), ["a.go:1", "a.lua:1"])

    def test_secret_assignments_per_language(self):
        lines = {
            "a.go": 'password := "%s"',
            "a.php": "'password' => '%s',",
            "a.kt": 'val password: String = "%s"',
            "a.rs": "const PASSWORD: &'static str = \"%s\";",
        }
        for name, line in lines.items():
            self.write(name, line % FAKE_PASSWORD + "\n")
        self.write("compare.go", f'if password == "{FAKE_PASSWORD}" {{\n')
        self.assertEqual(self.found("secret"), sorted(f"{name}:1" for name in lines))

    def test_json(self):
        self.write("ñandú.py", f'print(1)\npassword = "{FAKE_PASSWORD}"\n')
        data = json.loads(to_json(scan(self.root)))
        self.assertEqual((data["score"], data["checks"]["secret"]), (64, {"found": 1, "penalty": 25}))
        self.assertIn({"check": "debug", "path": "ñandú.py", "line": 1, "detail": "print(...)"}, data["findings"])
        self.assertIn({"check": "missing", "path": "README.md", "line": None, "detail": "no README at the root"}, data["findings"])
        self.assertNotIn(FAKE_PASSWORD[:4], to_json(scan(self.root)))

    def test_json_flag_prints_only_json(self):
        result = self.cli("--json")
        self.assertEqual(json.loads(result.stdout)["score"], 90)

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

    def test_history_names_the_commit_between_samples(self):
        self.git("init")
        self.write("README.md", "# Hi\n")
        self.write(".gitignore", "*.log\n")
        for number in range(50):
            self.write("notes/ñ.txt", f"note {number}\n")
            if number == 31:
                self.write("a.js", f'const t = "{FAKE_TOKEN}"\n')
            self.commit(f"commit {number}")
        self.write("notes/ñ.txt", "uncommitted\n")
        points, total = history(self.root)
        self.assertEqual((total, points[0].report.score, points[-1].report.score), (50, 100, 75))
        self.assertEqual([(p.subject, p.drop) for p in points if p.drop], [("commit 31", 25)])
        self.assertEqual((self.root / "notes/ñ.txt").read_text("utf-8"), "uncommitted\n")
        screen = io.StringIO()
        render_history("x", points, total, Console(file=screen, width=120))
        self.assertIn("Biggest drop found", screen.getvalue())
        self.assertEqual(history(self.root / "notes")[1], 50)

    def test_history_single_commit_and_no_commits(self):
        self.git("init")
        with self.assertRaises(HistoryError):
            history(self.root)
        self.write("a.txt", "x\n")
        self.commit("only")
        points, total = history(self.root)
        self.assertEqual((len(points), total, points[0].drop), (1, 1, 0))

    def test_roast_covers_every_check_in_both_languages(self):
        for language, lines in ROASTS.items():
            self.assertLessEqual(CHECKS.keys(), lines.keys())
            self.assertEqual(len(roast(demo_report(), language, limit=99)), 7)
            self.assertEqual(len(roast(demo_report(), language)), 3)
        self.write("README.md", "# Hi\n")
        self.write(".gitignore", "*.log\n")
        self.assertEqual(roast(scan(self.root)), [ROASTS["en"]["clean"]])

    def test_roast_keeps_json_clean(self):
        self.assertEqual(json.loads(self.cli("--json", "--roast").stdout)["score"], 90)

    def test_every_finding_says_how_to_fix_it(self):
        self.assertEqual(FIXES.keys(), CHECKS.keys())
        screen = io.StringIO()
        render(demo_report(), Console(file=screen, width=300))
        for output in (screen.getvalue(), markdown(demo_report())):
            self.assertIn(FIXES["secret"], output)
            self.assertNotIn(FIXES["missing"], output)

    def test_home_folder_asks_for_a_project(self):
        script = Path(__file__).with_name("repo_xray_cli.py").resolve()
        home = str(self.root)
        env = {**os.environ, "HOME": home, "USERPROFILE": home}

        def run(*args, cwd=home):
            return subprocess.run([sys.executable, str(script), *args], cwd=cwd, env=env, capture_output=True)

        result = run()
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"drag your project folder", result.stderr)
        self.write("project/a.py", "x = 1\n")
        self.assertEqual(run(cwd=str(self.root / "project")).returncode, 0)
        self.assertEqual(run(".").returncode, 0)

    def test_fail_under(self):
        self.assertEqual(self.cli("--fail-under", "90").returncode, 0)
        self.assertEqual(self.cli("--fail-under", "91").returncode, 1)
        self.assertEqual(self.cli("--fail-under", "101").returncode, 2)

    def test_demo(self):
        self.assertEqual(demo_report().grade[0], "Needs some love")


if __name__ == "__main__":
    unittest.main()
