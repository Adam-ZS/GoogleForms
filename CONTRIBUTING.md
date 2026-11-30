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

## Run the tests

```bash
python tests/smoke.py
SURVEYFILL_BROWSER=firefox python tests/smoke.py
```

The smoke test serves the two local mock forms on `127.0.0.1:8766`, checks all
ten question types, and submits once per provider. It never touches an external
form.

If you add a question type, add a matching block to **both** mock forms and
extend the type assertion in `tests/smoke.py`.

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
help text. Add a mock page and a smoke assertion. Never make the shared runner
aware of a provider-specific selector.

## Pull request checklist

- [ ] `python tests/smoke.py` passes in Chrome and Firefox.
- [ ] New or changed behavior is documented in `README.md`.
- [ ] No external form, real name, email, token, or private URL is committed.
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
