# repo-xray

![health](https://img.shields.io/badge/repo--xray-100%2F100-brightgreen) ![python](https://img.shields.io/badge/python-3.9%2B-blue) ![license](https://img.shields.io/badge/license-MIT-green)

**X-ray any local repo: one command, one health score.**

Read-only, offline, no API keys.

## Quick Install (1 command)

With [pipx](https://pipx.pypa.io) (recommended, keeps your global Python clean):

```bash
pipx install git+https://github.com/misaglight04-ux/repo-xray.git
```

Or with pip:

```bash
python -m pip install git+https://github.com/misaglight04-ux/repo-xray.git
```

**Requirements:** Python 3.9+ and Git. All dependencies are installed for you.

Then, from any folder:

```bash
repo-xray .
repo-xray --demo
```

## Example output

```text
╭───────────────────── repo-xray · acme-shop (demo data) ─────────────────────╮
│                                                                             │
│   55/100  Needs some love                                                   │
│   ██████████████████████░░░░░░░░░░░░░░░░░░                                  │
│   214 files · 31,482 lines · 0.61s                                          │
│                                                                             │
╰─────────────────────────────────────────────────────────────────────────────╯
  Check                       Found     Score impact
  Possible secrets                1              -25
  Giant files                     2               -8
  Missing project files           0               ok
  TODO / FIXME                    8               -4
  Debug prints                    6               -3
  Commented-out code              2               -2
  Duplicate files                 1               -1
  Empty files                     2               -2

Look here first
  src/config/payments.js:12     Stripe live key: sk********
  src/pages/Checkout.jsx        1,284 lines
  src/utils/format copy.js      same content as src/utils/format.js
```

## Usage

| Command | What it does |
| --- | --- |
| `repo-xray path/to/repo` | Scan a folder (default: the current one) |
| `repo-xray . --max-lines 600` | Change the giant file threshold (default: 400) |
| `repo-xray . --markdown` | Also write `REPO_XRAY_REPORT.md` to the current folder, ready for a PR (`--report` works too) |
| `repo-xray . --json` | Print the full report as JSON, for scripts and CI |
| `repo-xray --demo` | Show a sample report with invented data |

## How the score works

Every repo starts at 100 and loses points per finding, up to a cap per check.

| Check | Points each | Cap |
| --- | ---: | ---: |
| Possible secrets (always masked) | 25 | 50 |
| Giant code files | 4 | 20 |
| Missing `README` or `.gitignore` | 5 | 10 |
| `TODO` / `FIXME` comments | 0.5 | 10 |
| Debug prints, such as `print(` or `console.log(` | 0.5 | 10 |
| Blocks of 3+ commented-out code lines | 1 | 5 |
| Files with identical content | 1 | 5 |
| Empty files | 1 | 5 |

80 or more is **Healthy**, 50 or more **Needs some love**, anything lower is **Urgent**.

It respects every `.gitignore` in the repo and skips binaries, lockfiles, files over 2 MB and folders such as `.git`, `node_modules`, `venv`, `dist` and `build`.

The checks are pattern-based, so expect some false positives: a CLI that uses `print(` on purpose will lose a few points. The secret check does not read git history and does not replace a dedicated secret scanner.

## Supported languages

Debug prints are detected in Python, JavaScript, TypeScript, Vue, Svelte, Go, Rust, Java, Kotlin, Scala, C#, PHP, Ruby, Swift, Dart, C, C++, Lua, Elixir, Bash and PowerShell.

Giant files, `TODO` comments and commented-out code also cover SQL, HTML, CSS and SCSS. The secret check reads every text file.

## JSON output

```bash
repo-xray . --json > report.json
```

Only JSON goes to standard output, so it is safe to pipe. Secret values stay masked.

```json
{
  "name": "acme-shop",
  "score": 55,
  "files": 214,
  "lines": 31482,
  "skipped": 0,
  "grade": "Needs some love",
  "seconds": 0.61,
  "checks": { "secret": { "found": 1, "penalty": 25 } },
  "findings": [
    { "check": "secret", "path": "src/config/payments.js", "line": 12, "detail": "Stripe live key: sk********" }
  ]
}
```

`checks` holds all eight checks; the example is shortened. `line` is `null` for findings about a whole file.

## Why I built this

Opening an unfamiliar repo, or one of my own from months ago, always starts with the same questions. Is anything leaking? Which files are out of control? What got left half done? Linters answer in hundreds of lines. I wanted one command, one number and a short list of where to look first.

## Roadmap

- [ ] **CI mode**: `--fail-under 80` and a GitHub Action that comments the score on every PR
- [ ] **Time travel**: chart how the score changed across git history
- [ ] **Live badge**: generate a README badge with your repo's real score

Want one of these sooner? Star the repo and open an issue.

## Development

```bash
git clone https://github.com/misaglight04-ux/repo-xray.git
cd repo-xray
python -m pip install -e .
python -m unittest
```

## License

[MIT](LICENSE)
