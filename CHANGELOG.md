# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
