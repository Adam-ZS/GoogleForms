# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.1.0] — 2026-11-30

### Added

- One-shot mode: `python form_filler.py "<url>"` fills and submits without a
  prepare step. Blanks, including written and identity questions, are filled
  automatically so required fields do not block the run.
- Interactive menu when launched with no arguments: paste the link, choose the
  number of responses, point at an optional theory file, and toggle the browser.
- `run` alias for `fill`.
- Lite browser defaults: images off, eager page load, a 1024 × 768 window, and
  background services disabled. `--images` restores images when a form needs
  them.
- Faster defaults: `delay 0.18`, `jitter 0.04`, submit polling instead of fixed
  sleeps, and a shorter next-page wait. Typical runs dropped from ~20 s to ~11 s.
- Cleaner Google Forms wordmark.

### Changed

- `fill` without `-a` now runs immediately instead of writing files and exiting.
- `--answers` is optional; generated answers are used when it is absent.
- README quick start now leads with the menu and the one-line form.
- Identity questions receive neutral sample values in one-shot mode.

## [2.0.0] — 2026-11-30

### Added

- Shared `surveyfill` engine with separate Google and Microsoft adapters.
- Question support for short answer, paragraph, multiple choice, checkboxes,
  dropdown, linear scale, rating, date, time, multiple-choice grid, and checkbox
  grid. File upload and ranking are detected and reported.
- Free-text **Other** options: the filler selects Other and types the written
  answer, so choice questions with a custom option stay fully automatic.
- Multi-page walking with a configurable page limit.
- `prepare` command that writes `answers.yaml` and a copy-paste prompt for
  written answers.
- `--theory` merge so assistant-written answers land on the exact questions.
- `inspect` command for a read-only question list.
- Config file with defaults for browser, delays, timeouts, retries, and pools.
- Per-run JSON reports, optional screenshots, and `--dry-run`.
- Selenium Manager fallback plus explicit `--binary` / `--driver` for offline
  setups.
- Local mock forms and a smoke test covering ten question types in two pages.
- Community files: code of conduct, contributing guide, security policy,
  accessibility notes, issue templates, and a pull request template.

### Changed

- Entry point renamed to `form_filler.py`; the legacy script is replaced.
- Identity questions are left blank with `source: manual` instead of receiving a
  random value.
- Answer resolution matches by question id first, then by normalised text.

### Fixed

- Page-two question ids no longer collide with page-one ids.
- Microsoft grid headers no longer absorb row-label cells.
- Dropdown placeholders are ignored when reading options.

## [1.0.0] — 2026-11-24

### Added

- Initial Selenium script for Google Forms.
- Random answers for radios, checkboxes, and short text.
- Basic multi-page handling and submit detection.
