from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from repo_xray import CHECKS, Report

ROASTS = {
    "en": {
        "secret": "{where}: a possible secret in plain sight. Hackers love open source, and now they love you.",
        "giant": "{where}: {detail}. That is not a file, that is a novel.",
        "missing": "{where} is missing. Bold of you to assume anyone knows what this is.",
        "todo": "TODO / FIXME count: {n}. \"Later\" is not a date on the calendar.",
        "debug": "Debug prints: {n}. The debugger is free, you know.",
        "commented": "{where}: {detail}. Git remembers. Let it go.",
        "duplicate": "{where}: {detail}. Ctrl+C, Ctrl+V, career.",
        "empty": "{where} is empty. Just like the promise to finish it.",
        "clean": "Nothing to roast. Either you are brilliant or this repo is one day old.",
        "title": "the roast",
    },
    "es": {
        "secret": "{where}: un posible secreto a la vista de todos. Los hackers te mandan saludos.",
        "giant": "{where}: {n_lines} líneas. Eso no es un archivo, es una novela.",
        "missing": "Falta {where}. Qué valiente creer que alguien va a entender esto.",
        "todo": "TODO / FIXME pendientes: {n}. \"Luego\" no es un día del calendario.",
        "debug": "Prints de debug: {n}. El debugger es gratis, por si no sabías.",
        "commented": "{where}: código comentado \"por si acaso\". Git se acuerda. Suéltalo.",
        "duplicate": "{where}: archivo repetido. Ctrl+C, Ctrl+V, carrera profesional.",
        "empty": "{where} está vacío. Igual que tu promesa de terminarlo.",
        "clean": "No hay nada que criticar. O eres un genio o este repo nació ayer.",
        "title": "sin piedad",
    },
}


def roast(report: Report, language: str = "en", limit: int = 3) -> list[str]:
    lines = ROASTS[language]
    worst = sorted((c for c in CHECKS if report.of(c)), key=report.penalty, reverse=True)[:limit]
    if not worst:
        return [lines["clean"]]
    jokes = []
    for check in worst:
        found = report.of(check)
        first = found[0]
        jokes.append(lines[check].format(where=first.where, detail=first.detail, n=len(found), n_lines=first.detail.split()[0]))
    return jokes


def render_roast(report: Report, language: str, console: Console) -> None:
    body = Text("\n\n".join(roast(report, language)))
    title = f"{report.score}/100 · {ROASTS[language]['title']}"
    console.print(Panel(body, title=title, border_style="red", padding=(1, 3)))
    console.print()
