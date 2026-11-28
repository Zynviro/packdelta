# Validation

## Revision 0.2.0 — 2026-11-22

- All 67 automated tests passed on Windows with Python 3.13.7 against the installed package, including 123 recorded Fabric Loader results within one test method.
- Standard `python -m pip install .` succeeded in a fresh virtual environment with pip's default build isolation. No manual setuptools installation or build-isolation override was needed.
- 6,836 supported version/predicate comparisons matched Fabric Loader 0.16.10's actual Java implementation, with zero mismatches. Current upstream source was also inspected; this finite comparison does not prove parity for every Loader version or input.
- Rechecking the two Fabric API archives below with Minecraft 1.21.1, Loader 0.16.10, and Java 21 supplied for each instance returned strict exit code 0: zero errors, warnings, or unknown findings, and one informational note. No mod code was executed.
- The rebuilt synthetic demo returns exit code 1 intentionally, with one error, one warning, zero unknowns, and one note. Text, JSON, and HTML were generated.
- Chrome screenshots were inspected at 1280 px and 390 px viewport widths. The page width matched each viewport; the mod table scrolls inside its container on narrow screens. This is browser emulation, not a new physical-phone test.
- The source ZIP and wheel were inspected for private notes, personal paths, and unwanted build/cache files. The wheel was installed separately and the same 67 tests passed.

The revised suite has not been run on Linux or macOS here. The author's Linux and physical-phone checks below apply to the earlier baseline, not automatically to this revision.

## Baseline 0.1.0

- 43 automated tests passed on Windows with Python 3.13.7.
- The author independently ran all 43 tests on Linux and reviewed the HTML report on desktop and phone.
- Package installation, console and module entry points, generated examples, and text/JSON/HTML output were exercised.
- Fabric API 0.116.17+1.21.1 and 0.116.18+1.21.1 were inspected without execution. Each archive contained one root mod and 49 declared nested candidates. Registry checksums were verified before inspection.

## Remaining limits

No complete pack update has been validated against an actual Minecraft launch. Full bundled dependency resolution, dependency overrides, and runtime conflicts remain outside the implementation. macOS and the full Python-version CI matrix have not been verified. No large-pack performance benchmark or exhaustive hostile-archive audit has been completed.

Run the tests after installation with `python -m unittest discover -s tests -t . -v`. The configured CI workflow uses `python -m pip install .` with the default isolated build before running tests. Contributors use the same install command, or `python -m pip install -e .` for editable development. Build tools do not need to be preinstalled. The test suite creates metadata-only archives and needs no Minecraft installation.

Sample releases: [Fabric API 0.116.17+1.21.1](https://modrinth.com/mod/fabric-api/version/Mys3P7lK), [Fabric API 0.116.18+1.21.1](https://modrinth.com/mod/fabric-api/version/5SwzqWUu).
