# repo-xray

## Your code has something to say about you. It's not nice. 🔥

One command gives your project a score from 0 to 100, roasts you for what it finds and tells you how to fix it.

![health](https://img.shields.io/badge/repo--xray-100%2F100-brightgreen) ![python](https://img.shields.io/badge/python-3.9%2B-blue) ![license](https://img.shields.io/badge/license-MIT-green)

![repo-xray roasting a sample project](docs/roast.png)

**Try it without installing** (needs [uv](https://docs.astral.sh/uv/)). This sample uses invented data:

```bash
uvx --from https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip repo-xray --demo --roast
```

**Now roast your own project.** Go into its folder and run:

```bash
uvx --from https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip repo-xray . --roast
```

- 🔑 Finds passwords and keys written in your code (shown masked)
- 🐘 Giant, duplicate and empty files
- 🧟 Forgotten TODOs, debug prints and commented-out code
- 🔒 Runs on your computer: never changes your code or uploads it

Did it hurt? Leave a ⭐ and post your score in an [issue](https://github.com/misaglight04-ux/repo-xray/issues).

**[Guía en español](README.es.md)**

## Step-by-step install (without uv)

You only do this once.

**1. Install Python** (3.9 or newer) from [python.org/downloads](https://www.python.org/downloads/). On Windows, if the installer shows **Add python.exe to PATH**, tick it.

**2. Open a terminal.** It is the window where you type commands.

- **Windows:** press the Windows key, type `powershell` and press Enter.
- **Mac:** press Cmd + Space, type `terminal` and press Enter.

**3. Copy this line, paste it into the terminal and press Enter.**

Windows:

```bash
python -m pip install --upgrade https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip
```

Mac or Linux:

```bash
python3 -m pip install --upgrade https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip
```

Run the same line again whenever you want to update.

If you already have [Git](https://git-scm.com/downloads), this shorter command works too:

```bash
python -m pip install git+https://github.com/misaglight04-ux/repo-xray.git
```

## Use it

**See a sample first.** This uses invented data:

```bash
repo-xray --demo
```

**Check your own project.** Type `repo-xray` and a space, drag your project folder into the terminal window and press Enter. It will look like this:

```bash
repo-xray "C:\Users\you\Desktop\my-project"
```

**Get insulted by your own code.** Add `--roast` at the end:

```bash
repo-xray "C:\Users\you\Desktop\my-project" --roast
```

## Understand the result

```text
╭──────────────────── repo-xray · acme-shop (demo data) ─────────────────────╮
│                                                                            │
│   55/100  Needs some love                                                  │
│   ██████████████████████░░░░░░░░░░░░░░░░░░                                 │
│   214 files · 31,482 lines · 0.61s                                         │
│                                                                            │
╰────────────────────────────────────────────────────────────────────────────╯
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Check                                 ┃      Found ┃          Score impact ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━┩
│ Possible secrets                      │          1 │                   -25 │
│ Giant files                           │          2 │                    -8 │
│ Missing project files                 │          0 │                    ok │
│ TODO / FIXME                          │          8 │                    -4 │
│ Debug prints                          │          6 │                    -3 │
│ Commented-out code                    │          2 │                    -2 │
│ Duplicate files                       │          1 │                    -1 │
│ Empty files                           │          2 │                    -2 │
└───────────────────────────────────────┴────────────┴───────────────────────┘
Look here first
 Where                                  What
 src/config/payments.js:12              Stripe live key: sk********
 src/pages/Checkout.jsx                 1,284 lines
 api/orders/service.py                  873 lines
 src/cart/discounts.js:18               TODO
 src/cart/discounts.js:44               TODO
 src/pages/Checkout.jsx:61              console.log(...)
 src/pages/Checkout.jsx:240             console.log(...)
 src/cart/taxes.js:25                   14 lines of commented-out code
 api/users/login.py:71                  6 lines of commented-out code
 src/utils/format copy.js               same content as src/utils/format.js
 src/hooks/useCoupon.js                 empty file
 api/orders/helpers.py                  empty file

How to fix it
  Possible secrets: Replace that password or key with a new one where you
created it. Keep the new one in a .env file listed in .gitignore.
  Giant files: Split the file into smaller ones, each with a single job.
  TODO / FIXME: Finish these pending notes, or delete the ones that no longer
matter.
  Debug prints: Delete the messages you only used for testing. Keep the ones
your users need.
  Commented-out code: Delete code that is switched off. If you use Git, old
versions stay in its history.
  Duplicate files: Keep one copy and use it everywhere.
  Empty files: Delete the file, or write what was meant to go in it.
```

| Score | Meaning |
| --- | --- |
| 80 to 100 | **Healthy** |
| 50 to 79 | **Needs some love** |
| 0 to 49 | **Urgent** |

Start with **Possible secrets**, if there are any. They are passwords or keys written in your code, and anyone who sees the code can use them. **How to fix it** tells you what to do about each problem.

`payments.js:12` means line 12 of the file `payments.js`.

## Something went wrong?

| What you see | What to do |
| --- | --- |
| `python` is not recognized, or the Microsoft Store opens | Install Python again (step 1), then close the terminal and open a new one. |
| `repo-xray` is not recognized, or command not found | Use `python -m repo_xray_cli` instead of `repo-xray`. On Mac or Linux, `python3 -m repo_xray_cli`. |
| `externally-managed-environment` | Install [pipx](https://pipx.pypa.io), then run `pipx install https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip` |
| this is not a project folder | Type `repo-xray` and a space, drag your project folder into the window and press Enter. |
| Could not read the git history | `--history` needs [Git](https://git-scm.com/downloads) installed and a project with commits. Everything else works without Git. |

Still stuck? [Open an issue](https://github.com/misaglight04-ux/repo-xray/issues) and paste the message you see.

To uninstall: `python -m pip uninstall repo-xray`

---

The rest of this page is reference for people who want more detail.

## All the commands

| Command | What it does |
| --- | --- |
| `repo-xray path/to/repo` | Scan a folder (default: the current one) |
| `repo-xray . --max-lines 600` | Change the giant file threshold (default: 400) |
| `repo-xray . --markdown` | Also write `REPO_XRAY_REPORT.md` to the current folder, ready for a PR (`--report` works too) |
| `repo-xray . --json` | Print the full report as JSON, for scripts and CI |
| `repo-xray . --history` | Chart the score across git history |
| `repo-xray . --roast` | Add a roast of your worst findings (`--roast-es` for Spanish) |
| `repo-xray . --fail-under 80` | Exit with code 1 if the score is below 80 |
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

## History

`--history` scans up to 20 commits spread across the current branch, then narrows the biggest drop down to a single commit. Smaller drops between sampled commits can go unseen.

Your working tree is never touched: each version is read from git into a temporary folder that is deleted right after its scan. Uncommitted changes are not included.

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

- [x] **CI mode**: `--fail-under 80`
- [x] **Time travel**: chart how the score changed across git history
- [ ] **GitHub Action**: comment the score on every PR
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
