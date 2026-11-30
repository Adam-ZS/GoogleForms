# Security policy

## Supported versions

| Version | Supported |
|---|---|
| 2.x | yes |
| 1.x | no |

## What this project touches

The filler runs locally. It opens a browser, reads the visible form, writes
answers, and submits. It does not run a server, does not send analytics, and
does not call a remote API of its own.

Files it writes:

- `answers.yaml`, `theory-answers.yaml`, `prompts.md` in the working directory
- `runs/*.json` reports
- optional screenshots in `runs/`
- a temporary browser profile managed by Selenium

Treat those files as private. They can contain your name, email, free-text
answers, and the form URL. They are ignored by `.gitignore`; keep them out of
commits and issues.

## Reporting a vulnerability

Please do **not** open a public issue for a security problem.

Use GitHub's private reporting flow:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability**.
3. Describe the issue, the version, and a minimal reproduction.

If private reporting is unavailable, contact **@Adam-ZS** through GitHub and ask
for a private channel. Do not include live credentials or real form responses in
the first message.

You can expect an acknowledgement within a few days and a status update within
two weeks. Credit is given in the release notes unless you ask otherwise.

## Scope

In scope:

- Code execution or file writes outside the working directory
- Leakage of answer files, reports, or screenshots to a remote party
- Crashes caused by malformed form content that can be used for denial of service
- Dependency vulnerabilities that affect the runtime path

Out of scope:

- The form owner changing their form and breaking a selector
- Rate limits or account restrictions imposed by a form platform
- Anything that requires the user to run a modified copy of the script
- Social engineering, bulk unsolicited submissions, or misuse of the automation itself

## Design limits

- The tool has no authentication layer because it has no server.
- The tool does not solve challenges, work around access controls, or hide its traffic.
- The tool does not verify that you have permission to fill a form. That is your
  responsibility, as described in the README's responsible-use section.

## Dependencies

`selenium` and `PyYAML` are the only runtime dependencies. Keep them current with
`pip install -U -r requirements.txt`. Selenium Manager may download a browser
driver on first use; pin `--driver` if you need a fully offline run.
