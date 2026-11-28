# PackDelta · Fabric modpack changelogs

Compare two Fabric instances and turn their mod updates, config changes, and dependency warnings into release notes you can paste.

[![Tests](https://github.com/Zynviro/packdelta/actions/workflows/tests.yml/badge.svg)](https://github.com/Zynviro/packdelta/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Status: alpha](https://img.shields.io/badge/status-alpha-orange)

One Fabric API update changed 50 observed mod IDs. Here's the player-facing Markdown line from that comparison:

```text
- Fabric API 0.116.17+1.21.1 → 0.116.18+1.21.1
```

[Try PackDelta in your browser](https://zynviro.github.io/packdelta/) · [Download the CLI](https://github.com/Zynviro/packdelta/releases/tag/v0.3.0a1)

![PackDelta HTML report comparing two Fabric API releases](docs/media/report.png)

[Watch the scrolling report](docs/media/report.gif) · [See exactly what was tested](docs/VALIDATION.md)

## Quick start

From this source checkout, with Python 3.11+ in an active virtual environment:

```sh
python -m pip install .
python examples/make_demo.py demo-packs
python -m packdelta demo-packs/before demo-packs/after --format markdown
```

The example changes a mod's library requirement. The command prints the changelog and exits with code 1 because the sample deliberately leaves the old library installed. Use a fresh folder name when regenerating the example.

For your own update, replace the two example directories with copies of your before and after instances. To save a standalone report:

```sh
python -m packdelta before after --format html --output report.html
```

## What you get

- **Release notes.** Markdown uses mod display names, groups bundled modules under the outer JAR, and flags config changes. Use `--verbose` for bundled details.
- **Compatibility evidence.** See changed dependency declarations, missing providers, incompatible versions, and checks that need more information. Use `--strict` to fail on unresolved checks.
- **Local comparison.** The CLI runs offline after installation. The browser build processes selected files locally after loading its engine. [Run the browser build](docs/BROWSER.md)
- **Launcher inputs.** Pass a game folder or a supported launcher instance. PackDelta reads unambiguous Minecraft and Fabric Loader versions when available. [Supported layouts and overrides](docs/INPUTS.md)

## How it works

The scanner reads declared metadata from JARs and hashes config files. It builds a snapshot for each instance, matches mods by ID, and checks requirements separately on each side. Text, JSON, HTML, and Markdown all consume that comparison. The browser runs the Python scanner through Pyodide in a worker. [Design](docs/DESIGN.md)

**Validation and limits.** The screenshot uses released Fabric API archives. A Fabulously Optimized beta 3 to beta 4 client comparison found the returning mod, all six updates named in the release notes, and one additional update present on disk. PackDelta reads Fabric schema 1 metadata; it cannot predict Mixin conflicts or guarantee a successful launch. Dependency overrides suspend checks, and nested candidates may need Fabric Loader to resolve. Public reports can contain mod names and relative config filenames. [Run a real-pack trial](docs/REAL_PACK_TRIAL.md)

Built with AI assistance; reviewed and tested by the author. Individual checks and their attribution are recorded in [validation notes](docs/VALIDATION.md).

[Contributing](CONTRIBUTING.md) · [Report an issue](https://github.com/Zynviro/packdelta/issues/new/choose) · [MIT license](LICENSE)
