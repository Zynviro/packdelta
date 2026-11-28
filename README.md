# PackDelta

Compare two Fabric instances and see which mods, dependency requirements, and config files changed — without launching Minecraft.

**Status: 0.2.0 alpha.** Python 3.11+. No runtime dependencies, account, network access, or Java installation required. PackDelta reads files; it does not execute mods or change your instances.

Built with AI assistance; reviewed and tested by the author.

## Demo

![PackDelta report showing a changed dependency, one error, one warning, and one informational note](docs/demo-desktop.png)

See the [phone-width screenshot](docs/demo-mobile.png) or [recording instructions](docs/DEMO.md) to make a short GIF.

The included example uses fictional, metadata-only JARs. They are not playable mods.

```text
PackDelta 0.2.0 | client review
2 mod changes | 1 config changes
New instance: 1 error, 1 warning, 0 unknown, 1 note

[updated] maptools
  depends.librarycore: ">=2.0" -> ">=3.0"

[ERROR / new] maptools: maptools requires a different librarycore version. Found librarycore: 2.8.0.
```

This excerpt omits unchanged context. Run the demo for the full report.

## Install from this checkout

The Windows path below was tested with Python 3.13.7. The package is not published to PyPI; `pip install packdelta` is not an installation instruction for this project yet.

From the repository folder, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\packdelta.exe --version
```

Pip creates an isolated build environment and downloads the required build tools automatically. PackDelta itself works offline after installation. No shell activation is required.

Linux/macOS equivalent (included in CI, not locally tested on those operating systems):

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/packdelta --version
```

## Try it

From the repository folder:

```powershell
.\.venv\Scripts\python.exe examples\make_demo.py demo-packs
.\.venv\Scripts\packdelta.exe demo-packs\before demo-packs\after
.\.venv\Scripts\packdelta.exe demo-packs\before demo-packs\after --format html --output report.html
Start-Process report.html
```

The demo intentionally reports an error and returns exit code **1**. The report is still generated. The generator refuses to overwrite an existing destination. Choose a fresh demo folder to run it again.

## Review your own update

Pass the actual instance folders containing `mods/` and optionally `config/`. For a launcher-managed instance, locate its Minecraft game directory first. PackDelta does not discover launcher profiles automatically.

```text
before/
  mods/
  config/
after/
  mods/
  config/
```

```powershell
.\.venv\Scripts\packdelta.exe "packs\before" "packs\after" --side client --old-minecraft 1.21.1 --new-minecraft 1.21.1 --old-loader 0.16.10 --new-loader 0.16.10 --old-java 21 --new-java 21
.\.venv\Scripts\packdelta.exe "packs\before" "packs\after" --format json --output comparison.json
.\.venv\Scripts\packdelta.exe "packs\before" "packs\after" --format html --output comparison.html
```

The versions above are examples; supply the versions your instances actually use. Versions are never copied from one instance to the other. Omitted runtime versions produce unknown findings only when a dependency needs them. Use `--side server` for dedicated-server checks; the default is `client`.

Existing report files require `--force`. Report paths must be outside both input folders. JSON goes only to stdout unless `--output` is supplied; file-write notices go to stderr.

## What it reports

- Mods added, removed, updated, moved, or changed without a version bump. Identity comes from `fabric.mod.json`, not filenames.
- Changes to all five dependency declaration types, environment, aliases, and display names.
- Required dependencies and declared `breaks` conflicts as errors when supported checks can establish them.
- `recommends` and `conflicts` problems as warnings. `suggests` changes are shown but not enforced.
- Duplicate active top-level mod IDs.
- Config paths added, removed, or changed, using SHA-256. Config contents are never embedded.
- Findings newly reported, still present, or no longer reported compared with the old instance.
- Unknown results for skipped files, unsupported checks, or missing context.

The JSON includes full observed mod inventories, relative archive paths, hashes, runtime inputs, and completeness flags. It has `schema_version: 2`: findings now support a separate `note` severity, and summaries include a `note` count. HTML is standalone, escaped, and contains no JavaScript or external assets.

| Exit code | Meaning |
| --- | --- |
| `0` | No errors from supported checks in the new instance; warnings and unknowns may remain |
| `1` | At least one error in the new instance, including existing errors |
| `2` | Invalid arguments, unreadable instance directory, or report-write failure |
| `3` | `--strict` was requested and unknown findings remain, with no errors |

A zero exit code is **not** a guarantee that Minecraft will launch. `--strict` checks unknown findings, not every warning, and only the new instance determines exit status. Informational notes never fail strict mode; concrete unresolved dependencies, unreadable input, and unsupported checks still do.

## How it works

1. Read top-level `.jar` files and metadata-declared nested JARs without extracting them.
2. Validate metadata, hash files, record client/server eligibility, and inventory config hashes.
3. Match observed mods by ID and compare their versions, bytes, paths, and declarations.
4. Check the supported dependency predicates separately for each instance.
5. Compare findings and render the same report data as text, JSON, or HTML.

Read the [design notes](docs/DESIGN.md) for implementation details. [Validation notes](docs/VALIDATION.md) describe tested behavior and remaining limits.

## Limits you should know

- Fabric metadata schema 1 only. Forge, NeoForge, Quilt-only metadata, `.mrpack` manifests, modpack downloading, and launcher profile discovery are not implemented.
- Numeric core versions, including prereleases, support `=`, `>`, `>=`, `<`, `<=`, `~`, `^`, trailing numeric wildcards such as `1.21.x`, AND terms separated by spaces, and OR arrays. Build metadata is ignored for comparison. Fabric's `^0.2` accepts `0.8`; npm semantics would differ.
- Prerelease identifiers use Fabric ordering: numeric identifiers compare numerically, numeric sorts below text, and releases sort after their own prereleases. Build metadata is ignored. Empty prerelease boundaries such as `>=1.21- <1.21.2-` are supported. Opaque versions, invalid syntax, and Minecraft snapshot normalization remain limited; see [version matching](docs/VERSIONS.md) for examples and exact unknown cases.
- Nested JARs are candidates, not necessarily selected mods. A single informational note explains that their own dependencies and selection are not evaluated. Merely containing bundled mods does not fail `--strict`. A specific top-level dependency that needs bundled candidate selection still produces an unknown finding and fails strict mode.
- If dependency overrides exist or their absence cannot be established, all dependency checks are skipped. Changes and duplicate top-level IDs are still reported.
- An incomplete inventory cannot establish a missing mod or removal. Such changes are labeled `not-observed`/`newly-observed` where appropriate.
- Runtime crashes, Mixin interactions, Java bytecode compatibility, dependency solving, and world compatibility are outside scope. A changed finding disappearing does not prove a fix.
- Stop updates while scanning: the tool does not lock instance files. Symbolic links/junctions are skipped within scanned folders. Only top-level JARs in `mods/` are supported; subdirectories are reported as unknown.
- Per scan: 256 MiB per disk file, 1 GiB of hashed file reads, 1 MiB metadata, 32 MiB per nested JAR, 128 MiB aggregate expanded member reads, four nested levels, and 10,000 archive/config-file limits. Exceeding a limit produces an unknown result. These bounds do not make Python's ZIP reader a hardened malware sandbox.
- Reports contain mod metadata and relative filenames, which can still be private. Review them before sharing. Config values and absolute instance roots are not intentionally exported.

## Roadmap

The next release should follow real pack feedback, in this order:

1. Verify reports against several real pack updates and the matching Fabric Loader results.
2. Expand version support using upstream parity fixtures.
3. Handle dependency overrides and bundled candidates with explicit resolver semantics.
4. Add useful config summaries only if maintainers want them and sensitive values can stay out.

No scheduled promise of Forge support, automatic fixes, or a GUI.

## Contributing

Run tests from the repository folder after installing the package:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

For development, use `pip install -e .` with your virtual environment's Python. Please include a small metadata-only reproduction when reporting a bug, rather than uploading an entire modpack. See [CONTRIBUTING.md](CONTRIBUTING.md).

MIT licensed. Not affiliated with Mojang, Microsoft, or FabricMC.

