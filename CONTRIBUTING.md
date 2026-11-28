# Contributing

Small, reproducible correctness fixes are the best first contributions. Please open an issue before implementing another loader, a resolver, or a large interface change.

## Local setup

Python 3.11 or newer is required. From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

On Linux/macOS, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

## Pull requests

- Describe the input that was wrong and what the tool now reports.
- Add a focused regression test for behavior changes. Use `tests/helpers.py` to make metadata-only archives.
- Keep runtime dependencies at zero unless a dependency solves a problem worth that cost.
- Unsupported data must remain unknown. Do not turn an unhandled case into a successful check.
- Keep reports deterministic and escape untrusted text.
- Never commit real configuration secrets, user paths, downloaded mod JARs, or game files.
- Run the test suite and state any checks you could not run.

Do not open an issue claiming that every report warning is a runtime crash. Include the distinction between a declared metadata requirement and what actually happens in Fabric Loader.

## Starter issues

Pick a scoped idea from [the contributor backlog](docs/ISSUES.md) and check for an existing issue before starting.

By contributing, you agree your contribution is distributed under the repository's MIT license.
