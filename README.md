# Google Forms · Auto Filler 2.0

```text
                \       /
                 \ .--./
    ;;          - <o  o>  -            ;;;
                  | -- |              ;;;
    ``            |    |
                  `----'    ````''
oO  oO  oO=====   //  \\    ====Oo  Oo  Oo
                 //    \\
                //      \\
               ||©Adam-ZS||
               ||  ~~~~  ||
             --`'--l---l---'`--
```

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Selenium](https://img.shields.io/badge/selenium-4.20%2B-43B02A?logo=selenium&logoColor=white)
![Platforms](https://img.shields.io/badge/platform-Linux%20%7C%20Windows-4B5563)
![License](https://img.shields.io/badge/license-MIT-2F6F4E)

A small, readable toolkit for filling forms **you own or have permission to test**. It handles every question type Google Forms can render, walks multi-page forms, and leaves the written answers to you: export a prompt, get a reply from any assistant, paste it back, and let the filler do the clicking.

No cloud service. No account. No hidden requests. One Python package, a browser, and a YAML file you can read.

---

## Why 2.0

| | 1.x | 2.0 |
|---|---|---|
| Question types | radios, checkboxes, short text | short, paragraph, radio, checkbox, dropdown, scale, date, time, radio grid, checkbox grid, free-text **Other** (file upload is detected and left for you) |
| Pages | one page, fragile | walks every page, stops before submit |
| Written answers | random from a list | prompt → assistant → YAML → exact answers |
| Answer state | none | `answers.yaml` you can edit |
| Config | constants in the script | `config.yaml` with defaults |
| Runs | one | `-n 20`, retries, per-run reports |
| Drivers | `webdriver_manager` | Selenium Manager, or explicit `--binary` / `--driver` |
| Browsers | Firefox only | Chrome, Chromium, Firefox, Edge |
| Start | prepare, edit, run again | one command, or a short menu |
| Speed | ~20 s per run | ~11 s per run, images skipped |
| Evidence | none | optional screenshots per run |

---

## Screenshots

**Menu** — paste the link, choose how many responses, press Enter.

![menu](docs/terminal-menu.png)

**One line** — the same run without the prompts.

![one line](docs/terminal-run.png)

> Screenshots use sample data and a local mock form.

---

## Install

```bash
git clone https://github.com/Adam-ZS/GoogleForms.git
cd GoogleForms

python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

Requirements: Python 3.10+, Selenium 4.20+, PyYAML. A Chrome/Chromium or Firefox install. Selenium Manager fetches the matching driver automatically when you are online.

---

## Quick start

### Menu

```bash
python form_filler.py
```

It asks for the link, how many responses, an optional theory file, and whether to show the browser. Press Enter to accept a default.

```text
  Paste form link: https://docs.google.com/forms/d/e/1FAIpQLS…/viewform
  How many responses? [1]: 3
  Theory answer file (optional):
  Show the browser? [y/N]:
```

### One line

```bash
python form_filler.py "https://docs.google.com/forms/d/e/1FAIpQLS…/viewform" -n 3
```

No prepare step. It opens the form, answers every question, submits, and writes a report under `runs/`. Blank written answers are filled from the pools in `config.yaml`, so required questions do not block the run.

## Written answers (optional)

For exact prose instead of generated text:

### 1. Prepare

```bash
python form_filler.py prepare "https://docs.google.com/forms/d/e/1FAIpQLS…/viewform"
```

This writes:

- `answers.yaml` — one entry per question. Choice answers are prefilled; written answers and identity fields are left blank for you.
- `prompts.md` — a copy-paste block for an assistant, asking for YAML with one key per written question.
- `theory-answers.yaml` — a blank entry for every written question, ready to fill by hand or replace with the assistant reply.

### 2. Think

Paste `prompts.md` into your assistant of choice, then write each reply into `theory-answers.yaml` (or replace the whole file with the assistant's YAML). The expected shape is deliberately boring:

```yaml
q05: |
  The pacing was good, but the last section felt rushed.
q06: |
  More examples and a short break in the middle.
```

### 3. Fill

```bash
python form_filler.py fill "https://docs.google.com/forms/d/e/1FAIpQLS…/viewform" \
  -a answers.yaml --theory theory-answers.yaml
```

The filler opens a fresh browser, answers each question, submits, and writes a JSON report under `runs/`. Add `-n 5` for five runs, `--dry-run` to stop before submit, `--headed` to watch, `--shots` to save a screenshot per run.

---

## Commands

| Command | What it does |
|---|---|
| `<url>` | One-shot: fill and submit with automatic answers. |
| `fill <url>` | Same, or use `-a` for an answer file. |
| `run <url>` | Alias for `fill`. |
| `prepare <url>` | Read the form; write `answers.yaml` and `prompts.md`. |
| `inspect <url>` | Print the question list and exit. |

| Flag | Default | Meaning |
|---|---|---|
| `-a, --answers` | — | Optional answer file. |
| `--theory` | — | YAML with written answers. |
| `-n, --count` | `1` | Number of runs. |
| `--random` | off | Ignore any answer file and pick randomly. |
| `--dry-run` | off | Fill, do not submit. |
| `--shots` | off | Screenshot each run. |
| `--headed` | off | Show the browser. |
| `--images` | off | Load images (slower). |
| `--browser` | `auto` | `chrome`, `chromium`, `firefox`, `edge`. |
| `--binary` | auto | Browser executable. |
| `--driver` | auto | Driver executable. |
| `--config` | `config.yaml` if present | Config file. |
| `--delay` | `0.18` | Base pause between actions, seconds. |
| `--seed` | random | Reproducible random answers. |
| `--out` | `runs` | Report directory. |
| `--provider` | auto | Force `google` for local mock pages. |

---

## Question types

| Type | Filled as |
|---|---|
| Short answer | text from `answers.yaml`, or the written-answer YAML |
| Paragraph | text from the written-answer YAML |
| Multiple choice | one option |
| Multiple choice + Other | picks **Other**, then types the written answer |
| Checkboxes | one to three options |
| Checkboxes + Other | picks options and **Other**, then types the written answer |
| Dropdown | one option |
| Linear scale | a value between the endpoints |
| Multiple-choice grid | one option per row |
| Checkbox grid | one to three options per row |
| Date | today, or a date within the next month |
| Time | a time between 09:00 and 17:00 |
| Ranking | detected; fill manually |
| File upload | detected; fill manually |

Identity questions (name, email, phone, address, age) start blank in `answers.yaml` with `source: manual`. One-shot mode fills neutral sample values unless you provide your own file.

---

## Answer file

```yaml
form_url: https://docs.google.com/forms/d/e/…/viewform
form_title: Course feedback · end of term
questions:
  - id: q01
    text: Full name
    type: short
    required: true
    answer: Your Name
    source: manual
  - id: q02
    text: Which session did you attend?
    type: radio
    required: true
    options: [Morning, Afternoon, Evening]
    answer: Morning
    source: generated
```

`source` is informational: `generated`, `manual`, or `theory`. Edit anything. The filler resolves by `id` first, then by normalised question text, so a renamed question still matches when the wording is close.

---

## Config

Copy the example and edit what you need:

```bash
cp config.example.yaml config.yaml
python form_filler.py fill "<url>" --config config.yaml
```

Every key has a default in `surveyfill/config.py`. The useful ones:

| Key | Default | Meaning |
|---|---|---|
| `browser` | `auto` | Browser family. |
| `headless` | `true` | Hide the window. |
| `delay` | `0.18` | Base pause between actions. |
| `jitter` | `0.04` | Random extra pause. |
| `width` / `height` | `1024 × 768` | Lite window size. |
| `images` | `false` | Load images (slower). |
| `autofill` | `true` | Fill blanks automatically instead of stopping. |
| `timeout` | `20` | Element wait. |
| `max_pages` | `30` | Safety limit for long forms. |
| `retries` | `1` | Retry a failed run once. |
| `text_pool` | built in | Short-answer fallbacks. |
| `paragraph_pool` | built in | Paragraph fallbacks. |
| `avoid` | built in | Option labels to avoid. Free-text **Other** is handled separately. |
| `screenshot_on_error` | `true` | Save a shot when a run fails. |

---

## Offline drivers

Selenium Manager needs network access the first time. If you are offline, point the tool at local binaries:

```bash
# Linux
python form_filler.py fill "<url>" \
  --browser chrome \
  --binary /usr/bin/chromium \
  --driver /usr/bin/chromedriver
```

```powershell
# Windows
python form_filler.py fill "<url>" `
  --browser chrome `
  --binary "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --driver "C:\tools\chromedriver.exe"
```

Firefox works the same way with `--browser firefox --binary … --driver …`.

---

## Verification

Every change is checked against local mock forms before release. The harness is
kept out of the public repository, so contributors verify manually: run a
`--dry-run` against a form you own, confirm each question type, then run once
for real.

---

## Project layout

```text
form_filler.py          entry point + banner
surveyfill/
  browser.py            driver and binary detection
  cli.py                prepare / fill / inspect
  config.py             defaults and YAML merge
  answers.py            answer book, random answers
  prompts.py            prompt export and reply parsing
  runner.py             page walking, runs, reports
  providers/
    google.py           Google Forms adapter
    microsoft.py        Microsoft Forms adapter
```

The same engine powers the companion Microsoft Forms repo. Provider adapters are intentionally separate; shared logic lives in `surveyfill/`.

---

## Troubleshooting

**`Unsupported form URL`** — use the full `https://docs.google.com/forms/d/e/…/viewform` URL, not a shortened link that redirects off-site. For a local mock page, add `--provider google`.

**`NoSuchDriverException`** — Selenium Manager could not download a driver. Pass `--binary` and `--driver`, or install the driver next to the browser.

**A required question was skipped** — open `answers.yaml`, find the question, set `answer` and `source: manual`. Identity fields are blank on purpose.

**The page moved before the click** — raise `--delay` to `1.0`, or run `--headed` to watch the sequence.

**The form has a file upload or ranking** — those are detected but not automated. Fill them by hand with `--dry-run`, or edit the form.

---

## Responsible use

This project is for **educational purposes and testing forms you own or have explicit permission to use**. It is not affiliated with Google. Respect the form owner's terms, the platform's terms, and local law. Do not use it to flood a form, impersonate people, or misrepresent responses. The authors provide no warranty and accept no liability for misuse.

Point the filler only at forms you own or have explicit permission to test.

---

## Community

- [Contributing](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)
- [Accessibility](ACCESSIBILITY.md)
- [Issues](https://github.com/Adam-ZS/GoogleForms/issues)

---

## License

MIT © 2026 Adam-ZS. See [LICENSE](LICENSE).

```text
             --`'--l---l---'`--
               ||  ~~~~  ||
               ||©Adam-ZS||
```
