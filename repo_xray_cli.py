from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.progress import track

from repo_xray import REPORT_NAME, clean, demo_report, markdown, render, scan, to_json
from repo_xray_history import HistoryError, history, render_history
from repo_xray_roast import render_roast


EXAMPLES = """examples:
  repo-xray --demo              see a sample report first
  repo-xray path/to/project     check a project
  repo-xray . --roast           check this folder and get insulted
"""


def is_project_folder(folder: Path) -> bool:
    """False for the places a terminal opens by default, where a scan would be slow and pointless."""
    system = os.environ.get("SystemRoot")
    in_system = bool(system) and folder.is_relative_to(Path(system).resolve())
    return folder not in (Path.home().resolve(), Path(folder.anchor)) and not in_system


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="repo-xray", usage="repo-xray [folder] [options]",
        description="Checks a code project and gives it a health score from 0 to 100. It never changes your code.",
        epilog=EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("path", nargs="?", type=Path, help="folder to scan (default: current)")
    parser.add_argument("--max-lines", type=int, default=400, metavar="N", help="giant file threshold (default: 400)")
    parser.add_argument("--markdown", "--report", action="store_true", help=f"also write {REPORT_NAME} to the current folder")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON instead of the visual one")
    parser.add_argument("--demo", action="store_true", help="show a sample report with invented data")
    parser.add_argument("--history", action="store_true", help="chart the score across git history and name the worst commit")
    roasts = parser.add_mutually_exclusive_group()
    roasts.add_argument("--roast", action="store_const", const="en", help="let your repo insult you")
    roasts.add_argument("--roast-es", action="store_const", const="es", dest="roast", help="the same insults, in Spanish")
    parser.add_argument("--fail-under", type=int, choices=range(101), metavar="N", help="exit with code 1 if the score is below N (0-100)")
    args = parser.parse_args()
    if args.path is None:
        args.path = Path(".")
        if not args.demo and not is_project_folder(Path.cwd().resolve()):
            parser.error("this is not a project folder. Type repo-xray, a space, drag your project folder into this window and press Enter.")
    if not args.demo and not args.path.is_dir():
        parser.error(f"folder not found: {args.path}. If its name has spaces, put the path in quotes.")
    if args.history and (args.demo or args.json or args.markdown or args.roast or args.fail_under is not None):
        parser.error("--history only works with a path and --max-lines")

    sys.stdout.reconfigure(encoding="utf-8")
    console = Console(stderr=args.json)

    def progress(items):
        return track(items, description="Scanning", console=console, transient=True)

    if args.history:
        try:
            points, total = history(args.path, args.max_lines, progress)
        except HistoryError as error:
            sys.exit(f"Could not read the git history: {error}")
        root = args.path.resolve()
        render_history(clean(root.name or str(root)), points, total, console)
        return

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
    if args.roast:
        render_roast(report, args.roast, console)
    if args.markdown:
        try:
            Path(REPORT_NAME).write_text(markdown(report), encoding="utf-8")
        except OSError as error:
            sys.exit(f"Could not write {REPORT_NAME}: {error}")
        console.print(f"Report written to [bold]{REPORT_NAME}[/bold]")
    if args.fail_under is not None and report.score < args.fail_under:
        sys.exit(f"Score {report.score} is below {args.fail_under}")


if __name__ == "__main__":
    main()
