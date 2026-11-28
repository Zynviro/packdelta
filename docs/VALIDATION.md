# Validation

## Baseline 0.1.0

- 43 automated tests passed on Windows with Python 3.13.7.
- The author independently ran all 43 tests on Linux and reviewed the HTML report on desktop and phone.
- Package installation, console and module entry points, generated examples, and text/JSON/HTML output were exercised.
- Fabric API 0.116.17+1.21.1 and 0.116.18+1.21.1 were inspected without execution. Each archive contained one root mod and 49 declared nested candidates. Registry checksums were verified before inspection.

## Remaining limits

No complete pack update has been validated against an actual Minecraft launch. Full bundled dependency resolution, dependency overrides, and runtime conflicts remain outside the implementation. macOS and the full Python-version CI matrix have not been verified. No large-pack performance benchmark or exhaustive hostile-archive audit has been completed.

Run the tests after installation with `python -m unittest discover -s tests -t . -v`. The configured CI workflow uses `python -m pip install .` with the default isolated build before running tests. Contributors use the same install command, or `python -m pip install -e .` for editable development. Build tools do not need to be preinstalled. The test suite creates metadata-only archives and needs no Minecraft installation.

Sample releases: [Fabric API 0.116.17+1.21.1](https://modrinth.com/mod/fabric-api/version/Mys3P7lK), [Fabric API 0.116.18+1.21.1](https://modrinth.com/mod/fabric-api/version/5SwzqWUu).
