from __future__ import annotations

import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.text import Text

from repo_xray import MAX_BYTES, SKIP_DIRS, Report, clean, scan

SAMPLES = 20


class HistoryError(Exception):
    pass


@dataclass
class Point:
    commit: str
    date: str
    subject: str
    report: Report
    drop: int = 0


def git(root: Path, *args: str, stdin: bytes = b"") -> bytes:
    # Never let a partial clone download objects: the scan is offline.
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1"}
    try:
        result = subprocess.run(["git", "-C", str(root), *args], input=stdin, capture_output=True, env=env)
    except FileNotFoundError:
        raise HistoryError("git is not installed or not on PATH") from None
    if result.returncode:
        raise HistoryError(result.stderr.decode("utf-8", "replace").strip() or "git failed")
    return result.stdout


def scan_commit(root: Path, commit: str, max_lines: int) -> Report:
    # Raw blobs instead of checkout or archive: the repo is untouched and its git filters never run.
    files = []
    for entry in git(root, "ls-tree", "-r", "-z", "-l", commit).split(b"\0"):
        meta, _, name = entry.partition(b"\t")
        if not meta.startswith(b"100"):
            continue
        oid, size = meta.split()[2:4]
        path = os.fsdecode(name)
        if SKIP_DIRS.isdisjoint(path.split("/")[:-1]) and size.isdigit() and int(size) <= MAX_BYTES:
            files.append((path, oid))
    blobs = git(root, "cat-file", "--batch", stdin=b"".join(oid + b"\n" for _, oid in files))

    with tempfile.TemporaryDirectory(prefix="repo-xray-") as temp:
        folder = Path(temp).resolve()
        position = unwritable = 0
        for path, _ in files:
            header_end = blobs.index(b"\n", position)
            start = header_end + 1
            end = start + int(blobs[position:header_end].split()[2])
            position = end + 1
            try:
                target = (folder / path).resolve()
                if not target.is_relative_to(folder):
                    raise OSError("path escapes the temporary folder")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(blobs[start:end])
            except (OSError, ValueError):
                unwritable += 1
        report = scan(folder, max_lines)
    report.skipped += unwritable
    return report


def history(root: Path, max_lines: int = 400, progress=lambda items: items) -> tuple[list[Point], int]:
    """Return the sampled commits, oldest first, and how many commits exist."""
    log = git(root, "log", "--first-parent", "--no-show-signature", "--date=short", "--format=%H%x1f%ad%x1f%s", "HEAD", "--", ".")
    commits = [line.split("\x1f", 2) for line in reversed(log.decode("utf-8", "replace").split("\n")) if line]
    if not commits:
        raise HistoryError("no commits touch this folder")
    points: dict[int, Point] = {}

    def score(index: int) -> int:
        if index not in points:
            commit, date, subject = commits[index]
            points[index] = Point(commit[:7], date, clean(subject), scan_commit(root, commit, max_lines))
        return points[index].report.score

    last = len(commits) - 1
    steps = min(SAMPLES, len(commits)) - 1
    shown = sorted({round(i * last / steps) for i in range(steps + 1)}) if steps else [0]
    for index in progress(shown):
        score(index)

    if steps:
        before, after = max(zip(shown, shown[1:]), key=lambda pair: score(pair[0]) - score(pair[1]))
        if score(before) > score(after):
            # Narrow the gap between two samples down to one real commit.
            while after - before > 1:
                middle = (before + after) // 2
                if score(before) - score(middle) >= score(middle) - score(after):
                    after = middle
                else:
                    before = middle
            points[after].drop = score(before) - score(after)
            shown = sorted({*shown, after})
    return [points[index] for index in shown], len(commits)


def render_history(name: str, points: list[Point], total: int, console: Console) -> None:
    table = Table(title=Text(f"repo-xray history · {name}"), title_style="bold", box=None, expand=True)
    table.add_column("Date", style="dim", no_wrap=True)
    table.add_column("Commit", style="cyan", no_wrap=True)
    table.add_column("Score", justify="right", no_wrap=True)
    table.add_column("", no_wrap=True, width=25)
    table.add_column("What", ratio=1, no_wrap=True, overflow="ellipsis")
    for point in points:
        score, color = point.report.score, point.report.grade[1]
        what = Text(point.subject)
        if point.drop:
            what = Text.assemble((f"-{point.drop} ", "bold red"), (point.subject, "bold red"))
        table.add_row(point.date, point.commit, Text(str(score), f"bold {color}"), Text("█" * round(score / 4), color), what)
    console.print()
    console.print(table)
    console.print()
    change = points[-1].report.score - points[0].report.score
    console.print(Text(f"{len(points)} of {total:,} commits · {points[0].report.score} → {points[-1].report.score} ({change:+d})", "dim"))
    culprit = next((point for point in points if point.drop), None)
    if culprit:
        console.print(Text(f"Biggest drop found: {culprit.commit} \"{culprit.subject}\" (-{culprit.drop})", "bold red"))
    else:
        console.print(Text("No drops between these commits.", "bold green"))
    skipped = max(point.report.skipped for point in points)
    if skipped:
        console.print(Text(f"Up to {skipped} files per commit could not be read, so scores may be slightly off.", "yellow"))
    console.print()
