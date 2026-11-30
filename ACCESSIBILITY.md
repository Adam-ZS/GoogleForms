# Accessibility

## Commitment

The filler is a command-line tool. That is a deliberate choice: plain text,
predictable output, no animation, no pointer-only controls. It should work with a
screen reader, a keyboard, a low-contrast terminal, or a remote shell.

## Supported environments

- Linux and Windows terminals, including Windows Terminal and PowerShell
- Screen readers that read standard terminal output (NVDA, Orca, Narrator)
- 80-column and wider terminals; the long tables wrap at 100 columns
- High-contrast and dark terminal themes
- Keyboard-only operation end to end

## What works

- Every action has a text command; nothing requires a mouse.
- Output is line-oriented and labelled. Progress lines start with `✓` or `✗` and
  always include the run number.
- `--quiet` reduces output to the final summary.
- `--headed` is optional. Headless mode is the default, so the browser does not
  steal focus.
- `--delay` and `--timeout` are adjustable for slower readers or slower machines.
- Reports are plain JSON, readable with any text tool.
- Error messages name the question and the reason instead of printing a stack
  trace.

## Known limits

- The target form is rendered by a browser. If the form itself is inaccessible,
  the filler cannot make it accessible.
- Screenshots are images. They are optional and never required to complete a run.
- The ASCII banners are decorative. They are printed once at startup and can be
  skipped with `--quiet`.
- File-upload and ranking questions are detected but not automated; they need a
  manual pass.
- The tool does not announce progress through the operating system's
  notification system.

## Reporting an accessibility problem

Open an issue with the **Accessibility** label, or use the bug template and
mention the assistive technology and terminal you use. Describe the command, the
output you expected, and the output you received. If the output contains personal
data, redact it before posting.
