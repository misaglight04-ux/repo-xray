from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from pathspec import GitIgnoreSpec
from rich.console import Console
from rich.panel import Panel
from rich.progress import track
from rich.table import Table
from rich.text import Text

REPORT_NAME = "REPO_XRAY_REPORT.md"
PROJECT_URL = "https://github.com/misaglight04-ux/repo-xray"

CHECKS = {
    "secret": ("Possible secrets", 25, 50),
    "giant": ("Giant files", 4, 20),
    "missing": ("Missing project files", 5, 10),
    "todo": ("TODO / FIXME", 0.5, 10),
    "debug": ("Debug prints", 0.5, 10),
    "commented": ("Commented-out code", 1, 5),
    "duplicate": ("Duplicate files", 1, 5),
    "empty": ("Empty files", 1, 5),
}

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", "venv", ".venv", "env",
    "dist", "build", ".next", ".nuxt", ".tox", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", ".idea", ".vscode", "coverage",
}
SKIP_FILES = {REPORT_NAME, "package-lock.json", "pnpm-lock.yaml", "go.sum"}
SKIP_SUFFIXES = (".lock", ".min.js", ".min.css", ".map", ".svg")
EMPTY_ON_PURPOSE = {"__init__.py", ".gitkeep", ".keep", "py.typed", ".nojekyll"}
LINE_COMMENTS = {**dict.fromkeys((".py", ".rb", ".sh", ".ex", ".exs", ".ps1"), "#"), ".lua": "--", ".sql": "--"}

MAX_BYTES = 2_000_000
NOTE = re.compile(r"\b(?:TODO|FIXME)\b(?!\s*=)")
COMMENT_MARKERS = ("#", "//", "/*", "--", "<!--")
DEBUG_RULES = {
    ".py .lua": r"^[ \t]*print\(",
    ".js .jsx .ts .tsx .mjs .cjs .vue .svelte": r"\bconsole\.log\(",
    ".go": r"\bfmt\.Print(?:ln|f)?\(|^[ \t]*println\(",
    ".rs": r"\b(?:dbg|e?println?)!\(",
    ".java": r"\bSystem\.(?:out|err)\.print(?:ln|f)?\(|\.printStackTrace\(",
    ".kt .kts .scala": r"^[ \t]*print(?:ln)?\(|\.printStackTrace\(",
    ".cs": r"\b(?:Console|Debug)\.Write(?:Line)?\(",
    ".php": r"\b(?:var_dump|print_r|dd)\(",
    ".rb": r"^[ \t]*(?:puts|pp?)(?:\(|[ \t]+(?![-+*/|&]?=))|\bbinding\.(?:pry|irb)\b|^[ \t]*byebug\b",
    ".swift .dart": r"^[ \t]*(?:print|debugPrint|NSLog)\(",
    ".c .cc .cpp .cxx .h .hpp": r"^[ \t]*printf\(|\bstd::cout\b",
    ".ex .exs": r"\bIO\.(?:inspect|puts)\b\(?",
    ".sh": r"^[ \t]*set -x\b",
    ".ps1": r"^[ \t]*Write-Host\b",
}
DEBUG = {suffix: re.compile(rule, re.M) for group, rule in DEBUG_RULES.items() for suffix in group.split()}
CODE_FILES = DEBUG.keys() | LINE_COMMENTS.keys() | {".css", ".html", ".scss"}

CODE_LIKE = re.compile(
    r"[;{}]$"
    r"|^(?:import|from|def|return|if|elif|for|while|class|const|let|var|function)\b.*[:;({)]$"
    r"|^(?:(?:local|let|const|var|val)\s+)?[\w.\[\]]+\s*[:+-]?=\s*\S"
    r"|^[\w.]+\(.*\)$"
)
COMMENTED_BLOCK = 3

SECRETS = [
    ("AWS access key", ("AKIA", "ASIA"), re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b")),
    ("GitHub token", ("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_"), re.compile(r"\b(gh[pousr]_\w{36,}|github_pat_\w{40,})")),
    ("Slack token", ("xox",), re.compile(r"\b(xox[abprs]-[\w-]{10,})")),
    ("Stripe live key", ("k_live_",), re.compile(r"\b([sr]k_live_\w{16,})")),
    ("Google API key", ("AIza",), re.compile(r"\b(AIza[\w-]{35})")),
    ("AI provider key", ("sk-",), re.compile(r"\b(sk-[\w-]{32,})")),
    ("Private key", ("PRIVATE KEY",), re.compile(r"(-----BEGIN [A-Z ]*PRIVATE KEY-----)")),
]
KEYWORD = r"(?i:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)"
ASSIGN = r"\s*(?::=|=>|:[\w \t&'<>?.]{1,40}=|[:=])\s*"
HARDCODED = re.compile(KEYWORD + r"""\w*["']?""" + ASSIGN + r"""["']([^\s"']{8,})["']""")
HARDCODED_ENV = re.compile(KEYWORD + r"""\w*\s*=\s*["']?([^\s"'#]{8,})""")
PLACEHOLDER = re.compile(r"your|example|change.?me|placeholder|xxx|dummy|\$\{|\{\{|<|environ|\.env", re.I)


@dataclass
class Finding:
    check: str
    where: str
    detail: str


@dataclass
class Report:
    name: str
    files: int = 0
    lines: int = 0
    seconds: float = 0.0
    skipped: int = 0
    findings: list[Finding] = field(default_factory=list)

    def of(self, check: str) -> list[Finding]:
        return [f for f in self.findings if f.check == check]

    def penalty(self, check: str) -> float:
        _, points, cap = CHECKS[check]
        return min(cap, points * len(self.of(check)))

    @property
    def score(self) -> int:
        return max(0, int(100 - sum(self.penalty(check) for check in CHECKS)))

    @property
    def grade(self) -> tuple[str, str]:
        if self.score >= 80:
            return "Healthy", "green"
        if self.score >= 50:
            return "Needs some love", "yellow"
        return "Urgent", "red"


def clean(name: str) -> str:
    return "".join(c if c.isprintable() else "?" for c in name)


def mask(value: str) -> str:
    return value[:2] + "********"


def is_ignored(path: Path, is_dir: bool, rules: list) -> bool:
    ignored = False
    for base, spec in rules:
        relative = path.relative_to(base).as_posix() + ("/" if is_dir else "")
        verdict = spec.check_file(relative).include
        if verdict is not None:
            ignored = verdict
    return ignored


def walk(folder: Path, report: Report, rules: list = []):
    try:
        gitignore = folder / ".gitignore"
        if gitignore.is_file():
            lines = gitignore.read_text("utf-8-sig", errors="replace").splitlines()
            rules = rules + [(folder, GitIgnoreSpec.from_lines(lines))]
        entries = sorted(os.scandir(folder), key=lambda e: e.name)
    except OSError:
        report.skipped += 1
        return
    for entry in entries:
        path = Path(entry.path)
        is_junction = getattr(entry, "is_junction", lambda: False)()
        if entry.is_dir(follow_symlinks=False) and not is_junction:
            if entry.name not in SKIP_DIRS and not is_ignored(path, True, rules):
                yield from walk(path, report, rules)
        elif entry.is_file(follow_symlinks=False):
            skip = entry.name in SKIP_FILES or entry.name.endswith(SKIP_SUFFIXES)
            if not skip and not is_ignored(path, False, rules):
                yield path


def find_secrets(text: str, is_env: bool) -> dict[int, str]:
    found: dict[int, str] = {}
    generic = ("Hardcoded credential", ("",), HARDCODED_ENV if is_env else HARDCODED)
    for kind, hints, pattern in [*SECRETS, generic]:
        if not any(hint in text for hint in hints):
            continue
        for match in pattern.finditer(text):
            value = match.group(1)
            if PLACEHOLDER.search(value) or (kind == generic[0] and not re.search(r"\d", value)):
                continue
            found.setdefault(line_of(text, match.start(1)), f"{kind}: {mask(value)}")
    return found


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def find_residue(text: str, suffix: str):
    for match in NOTE.finditer(text):
        before = text[text.rfind("\n", 0, match.start()) + 1 : match.start()]
        if before.strip() in ("", "*") or any(marker in before for marker in COMMENT_MARKERS):
            yield "todo", line_of(text, match.start()), match.group()

    for match in DEBUG[suffix].finditer(text) if suffix in DEBUG else ():
        call = match.group().strip()
        yield "debug", line_of(text, match.start()), call + "...)" if call.endswith("(") else call

    marker = LINE_COMMENTS.get(suffix, "//")
    run = 0
    for number, line in enumerate(text.split("\n") + [""], 1):
        line = line.strip()
        if line.startswith(marker) and CODE_LIKE.search(line.lstrip(marker).strip()):
            run += 1
            continue
        if run >= COMMENTED_BLOCK:
            yield "commented", number - run, f"{run} lines of commented-out code"
        run = 0


def scan(root: Path, max_lines: int = 400, progress=lambda paths: paths) -> Report:
    root = root.resolve()
    report = Report(clean(root.name or str(root)))
    started = time.perf_counter()
    giants: list[tuple[int, str]] = []
    seen: dict[str, str] = {}

    def add(check: str, where: str, detail: str) -> None:
        report.findings.append(Finding(check, where, detail))

    for path in progress(list(walk(root, report))):
        try:
            if path.stat().st_size > MAX_BYTES:
                report.skipped += 1
                continue
            data = path.read_bytes()
        except OSError:
            report.skipped += 1
            continue
        if b"\0" in data[:8192]:
            continue

        where = clean(path.relative_to(root).as_posix())
        suffix = path.suffix.lower()
        text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
        lines = len(text.splitlines())
        report.files += 1
        report.lines += lines

        if not text.strip():
            if path.name not in EMPTY_ON_PURPOSE:
                add("empty", where, "empty file")
            continue
        if len(data) >= 64:
            original = seen.setdefault(hashlib.sha256(data).hexdigest(), where)
            if original != where:
                add("duplicate", where, f"same content as {original}")
        for line, detail in sorted(find_secrets(text, path.name.startswith(".env")).items()):
            add("secret", f"{where}:{line}", detail)
        if suffix in CODE_FILES:
            if lines > max_lines:
                giants.append((lines, where))
            for check, line, detail in find_residue(text, suffix):
                add(check, f"{where}:{line}", detail)

    for lines, where in sorted(giants, reverse=True):
        add("giant", where, f"{lines:,} lines")
    names = {p.name.lower() for p in root.iterdir()}
    if not any(name.startswith("readme") for name in names):
        add("missing", "README.md", "no README at the root")
    if ".gitignore" not in names:
        add("missing", ".gitignore", "no .gitignore at the root")
    report.seconds = time.perf_counter() - started
    return report


def demo_report() -> Report:
    report = Report("acme-shop (demo data)", files=214, lines=31_482, seconds=0.61)
    samples = [
        ("secret", "src/config/payments.js:12", "Stripe live key: " + mask("sk")),
        ("giant", "src/pages/Checkout.jsx", "1,284 lines"),
        ("giant", "api/orders/service.py", "873 lines"),
        *[("todo", f"src/cart/discounts.js:{n}", "TODO") for n in (18, 44, 97, 130, 171)],
        *[("todo", f"api/orders/service.py:{n}", "FIXME") for n in (210, 388, 702)],
        *[("debug", f"src/pages/Checkout.jsx:{n}", "console.log(...)") for n in (61, 240, 415, 902)],
        *[("debug", f"api/users/login.py:{n}", "print(...)") for n in (33, 58)],
        ("commented", "src/cart/taxes.js:25", "14 lines of commented-out code"),
        ("commented", "api/users/login.py:71", "6 lines of commented-out code"),
        ("duplicate", "src/utils/format copy.js", "same content as src/utils/format.js"),
        ("empty", "src/hooks/useCoupon.js", "empty file"),
        ("empty", "api/orders/helpers.py", "empty file"),
    ]
    report.findings = [Finding(*sample) for sample in samples]
    return report


def summary(report: Report) -> str:
    skipped = f" · {report.skipped} skipped" if report.skipped else ""
    return f"{report.files:,} files · {report.lines:,} lines · {report.seconds:.2f}s{skipped}"


def highlights(report: Report, per_check: int = 2) -> list[Finding]:
    return [f for check in CHECKS for f in report.of(check)[:per_check]]


def render(report: Report, console: Console) -> None:
    label, color = report.grade
    filled = round(report.score / 100 * 40)
    body = Text.assemble(
        (f"{report.score}", f"bold {color}"), ("/100  ", "dim"), (label, f"bold {color}"), "\n",
        ("█" * filled, color), ("░" * (40 - filled), "dim"), "\n",
        (summary(report), "dim"),
    )
    console.print()
    console.print(Panel(body, title=Text(f"repo-xray · {report.name}"), border_style=color, padding=(1, 3)))

    table = Table(expand=True, border_style="dim", header_style="bold")
    table.add_column("Check")
    table.add_column("Found", justify="right")
    table.add_column("Score impact", justify="right")
    for check, (title, _, cap) in CHECKS.items():
        count, lost = len(report.of(check)), report.penalty(check)
        style = "green" if not count else "red" if lost >= cap / 2 else "yellow"
        table.add_row(title, Text(str(count), style), Text(f"-{lost:g}" if lost else "ok", style))
    console.print(table)

    if report.findings:
        top = Table(title="Look here first", title_justify="left", title_style="bold", box=None, expand=True)
        top.add_column("Where", style="cyan", ratio=1, no_wrap=True, overflow="ellipsis")
        top.add_column("What", ratio=1, no_wrap=True, overflow="ellipsis")
        for finding in highlights(report):
            top.add_row(Text(finding.where), Text(finding.detail))
        console.print(top)
    console.print()


def markdown(report: Report, limit: int = 25) -> str:
    def code(value: str) -> str:
        return "`" + value.replace("`", "'") + "`"

    out = [
        f"# repo-xray: {code(report.name)}",
        "",
        f"## Health Score: {report.score}/100 ({report.grade[0]})",
        "",
        summary(report),
        "",
        "| Check | Found | Score impact |",
        "| --- | ---: | ---: |",
    ]
    for check, (title, _, _) in CHECKS.items():
        lost = report.penalty(check)
        out.append(f"| {title} | {len(report.of(check))} | {f'-{lost:g}' if lost else 'ok'} |")
    for check, (title, _, _) in CHECKS.items():
        found = report.of(check)
        if not found:
            continue
        out += ["", f"<details><summary>{title} ({len(found)})</summary>", ""]
        out += [f"- {code(f.where)}: {code(f.detail)}" for f in found[:limit]]
        if len(found) > limit:
            out.append(f"- ...and {len(found) - limit} more")
        out += ["", "</details>"]
    out += ["", f"Generated by [repo-xray]({PROJECT_URL}). Secret values are masked.", ""]
    return "\n".join(out)


def to_json(report: Report) -> str:
    findings = []
    for f in report.findings:
        has_line = f.check in ("secret", "todo", "debug", "commented")
        path, _, line = f.where.rpartition(":") if has_line else (f.where, "", None)
        findings.append({"check": f.check, "path": path, "line": line and int(line), "detail": f.detail})
    checks = {check: {"found": len(report.of(check)), "penalty": report.penalty(check)} for check in CHECKS}
    totals = {key: getattr(report, key) for key in ("name", "score", "files", "lines", "skipped")}
    return json.dumps({**totals, "grade": report.grade[0], "seconds": round(report.seconds, 3), "checks": checks, "findings": findings}, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(prog="repo-xray", description="X-ray any local repo: one command, one health score.")
    parser.add_argument("path", nargs="?", default=".", type=Path, help="folder to scan (default: current)")
    parser.add_argument("--max-lines", type=int, default=400, metavar="N", help="giant file threshold (default: 400)")
    parser.add_argument("--markdown", "--report", action="store_true", help=f"also write {REPORT_NAME} to the current folder")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON instead of the visual one")
    parser.add_argument("--demo", action="store_true", help="show a sample report with invented data")
    args = parser.parse_args()
    if not args.demo and not args.path.is_dir():
        parser.error(f"not a folder: {args.path}")

    sys.stdout.reconfigure(encoding="utf-8")
    console = Console(stderr=args.json)

    def progress(items):
        return track(items, description="Scanning", console=console, transient=True)

    if args.demo:
        for _ in progress(range(100)):
            time.sleep(0.015)
        report = demo_report()
    else:
        report = scan(args.path, args.max_lines, progress)

    if args.json:
        sys.stdout.write(to_json(report) + "\n")
    else:
        render(report, console)
    if args.markdown:
        try:
            Path(REPORT_NAME).write_text(markdown(report), encoding="utf-8")
        except OSError as error:
            sys.exit(f"Could not write {REPORT_NAME}: {error}")
        console.print(f"Report written to [bold]{REPORT_NAME}[/bold]")


if __name__ == "__main__":
    main()
