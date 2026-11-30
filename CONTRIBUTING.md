# Contributing

Thanks for taking the time to improve the filler. This project stays small on
purpose: a readable engine, two provider adapters, no service to run, no account
to create.

## Before you start

- Read the [Code of Conduct](CODE_OF_CONDUCT.md).
- For security issues, follow [SECURITY.md](SECURITY.md) instead of opening a
  public issue.
- Keep changes focused. One fix or one feature per pull request.

## Set up

```bash
git clone https://github.com/Adam-ZS/GoogleForms.git
cd GoogleForms

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

The project has two runtime dependencies, `selenium` and `PyYAML`. Please do not
add a third without a strong reason; the small dependency surface is a feature.

## Verify your change

The end-to-end harness lives outside the public repository. Before opening a pull
request, run a `--dry-run` against a form you own and confirm every question type
you touched, in Chrome and Firefox. The maintainer runs the full mock suite
before release.

## Style

- Python 3.10+, standard library where it fits.
- Four spaces, no tabs. Keep lines under 100 characters where practical.
- Type hints on public functions. Dataclasses for data.
- No prints in library code; the CLI owns output.
- No silent `except:` blocks. Catch the narrow exception and log the context.
- Comments explain *why*, not *what*. The code already says what.

## Adding a provider

A provider lives in `surveyfill/providers/` and implements the small surface in
`providers/base.py`:

| Member | Responsibility |
|---|---|
| `name` | Short provider id, lower case. |
| `matches(url)` | Return true for this provider's form URLs. |
| `ready(driver)` | Wait until the first question is visible. |
| `title` | Read the form title. |
| `extract(driver)` | Return a list of `Question` objects. |
| `answer(driver, question, value)` | Apply one answer. |
| `advance(driver, submit=True)` | Move to the next page, or submit. |
| `submitted(driver)` | Detect the confirmation page. |

Register the class in `providers/__init__.py`. Add the URL pattern to the CLI
help text. Never make the shared runner
aware of a provider-specific selector.

## Pull request checklist

- [ ] Manual check in Chrome and Firefox against a form you own.
- [ ] New or changed behavior is documented in `README.md`.
- [ ] No test fixtures, captured form data, real name, email, token, or private URL is committed.
- [ ] No new dependency unless the PR explains why.
- [ ] The change respects the educational-use scope in the README.

## Commit messages

Short imperative subject, then a body when the reason is not obvious.

```text
provider/google: read options from aria-label before text

The visible text includes the keyboard hint on newer forms, so the label
match picked the wrong option. Prefer the aria-label when it is present.
```

## License

By contributing, you agree that your contribution is licensed under the MIT
License in [LICENSE](LICENSE).
