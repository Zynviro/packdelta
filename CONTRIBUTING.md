# Contributing

Small, reproducible correctness fixes are the best first contributions. Please open an issue before implementing another loader, a resolver, or a large interface change.

## Local setup

Python 3.11 or newer is required. From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "setuptools>=68" wheel
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -e .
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

## Starter issue ideas

These are suggestions, not already-created GitHub issues. Label an issue `good first issue` only after its scope and reproduction are clear.

1. **Show file sizes alongside changed JAR hashes.** Store observed sizes, render a before/after size change, and cover renamed and nested archives. Do not infer performance from file size.
2. **Add a `--fail-on-warning` option.** Preserve existing defaults, define precedence with errors and unknowns, and test all combinations.
3. **Add JSON schema documentation.** Describe every field in schema version 1 and validate an example in a test without changing runtime dependencies.
4. **Add an empty-instance demo.** Show how disabled `.jar.disabled` files differ from enabled `.jar` files; add a regression test for ignored disabled files.
5. **Improve long-path HTML readability.** Add a real narrow-screen reproduction and CSS fix without hiding dependency evidence.

By contributing, you agree your contribution is distributed under the repository's MIT license.
