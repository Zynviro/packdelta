# Validation

## 0.3.0a1 candidate

| Status | Evidence |
| --- | --- |
| Tested here | Windows/Python 3.13.7: 79 tests passed from source and against the wheel installed by pipx. Both wheel and sdist passed twine check. |
| Tested here | npm-pinned Pyodide static build, local Chrome: two consecutive comparisons (synthetic demo then real Fabric API archives) rendered offline after initialization. Screenshot and scrolling GIF recorded from the CLI HTML for the real API pair. |
| Tested only on synthetic data | Four launcher layout tests and an ambiguity test. No live launcher profile was inspected. Markdown grouping and privacy regressions use metadata-only fixtures. |
| Untested | Minecraft launch, near-capacity browser memory, non-Chrome browsers, hosted folder-to-report flow and package-index uploads. |

## Fabulously Optimized client trial

Compared two consecutive releases for Minecraft 26.3, [beta 3](https://modrinth.com/modpack/fabulously-optimized/version/15.0.0-beta.3) and [beta 4](https://modrinth.com/modpack/fabulously-optimized/version/15.0.0-beta.4). The public client manifests and downloaded files were SHA-512 verified. Common and client overrides were applied in that order. No game world or mod code was run.

The first scan skipped three released JARs whose descriptions contained literal line breaks. After accepting that case, the before/after inventories were complete: 47 to 48 top-level mods and 117 nested candidates on both sides. Both scans together took about one second locally. The updated pack had one unknown (dependency overrides), one bundled-candidate note, and zero reported errors or warnings.

| Difference from the release notes | Observed result |
| --- | --- |
| Added | Paginated Advancements was back, matching the notes. |
| Updated | All six named updates matched: Cape Provider, Entity Texture Features, Entity Culling (display name EntityCulling), Fabric API, Mod Menu, and OptiGUI. |
| Extra update | More Culling also changed from 1.9.0 to 1.9.1 on disk. |
| Removed | No Chat Reports was absent in both client versions; the notes repeat its temporary removal. No removal event occurred between these snapshots. |
| Configs | The report identifies six changed paths: a crash-analysis script, dependency overrides, and menu credits, each in active and defaults copies. The notes describe the crash-list decision. |
| Editorial | The reason for holding back updates requires maintainer input. No bundled updates leaked into the top-level changelog. |

## Revision 0.2.0 — 2026-11-22

- All 67 automated tests passed on Windows with Python 3.13.7 against the installed package, including 123 recorded Fabric Loader results within one test method.
- Standard `python -m pip install .` succeeded in a fresh virtual environment with pip's default build isolation. No manual setuptools installation or build-isolation override was needed.
- 6,836 supported version/predicate comparisons matched Fabric Loader 0.16.10's actual Java implementation, with zero mismatches. Current upstream source was also inspected; this finite comparison does not prove parity for every Loader version or input.
- Rechecking the two Fabric API archives below with Minecraft 1.21.1, Loader 0.16.10, and Java 21 supplied for each instance returned strict exit code 0: zero errors, warnings, or unknown findings, and one informational note. No mod code was executed.
- The rebuilt synthetic demo returns exit code 1 intentionally, with one error, one warning, zero unknowns, and one note. Text, JSON, and HTML were generated.
- Chrome screenshots were inspected at 1280 px and 390 px viewport widths. The page width matched each viewport; the mod table scrolls inside its container on narrow screens. This is browser emulation, not a new physical-phone test.
- The source ZIP and wheel were inspected for private notes, personal paths, and unwanted build/cache files. The wheel was installed separately and the same 67 tests passed.

The published 0.2.0 CI run subsequently passed Linux, Windows, and macOS on Python 3.11 and 3.13 (GitHub Actions run 46187990072). The outside reviewer's Linux and desktop/phone checks below apply to the earlier baseline, not automatically to this revision.

## Baseline 0.1.0

- 43 automated tests passed on Windows with Python 3.13.7.
- An outside AI reviewer reported 43 passing Linux tests and a desktop/phone HTML review. This was reviewer-supplied evidence.
- Package installation, console and module entry points, generated examples, and text/JSON/HTML output were exercised.
- Fabric API 0.116.17+1.21.1 and 0.116.18+1.21.1 were inspected without execution. Each archive contained one root mod and 49 declared nested candidates. Registry checksums were verified before inspection.

## Remaining limits

No complete pack update has been validated against an actual Minecraft launch. Full bundled dependency resolution, dependency overrides, and runtime conflicts remain outside the implementation. [GitHub Actions passed for the alpha commit](https://github.com/Zynviro/packdelta/actions/runs/46191132922). The hosted Pages engine reached Ready and the GitHub prerelease includes the verified wheel and source distribution. No large-pack performance benchmark or exhaustive hostile-archive audit has been completed.

Run the tests after installation with `python -m unittest discover -s tests -t . -v`. The configured CI workflow uses `python -m pip install .` with the default isolated build before running tests. Contributors use the same install command, or `python -m pip install -e .` for editable development. Build tools do not need to be preinstalled. The test suite creates metadata-only archives and needs no Minecraft installation.

Sample releases: [Fabric API 0.116.17+1.21.1](https://modrinth.com/mod/fabric-api/version/Mys3P7lK), [Fabric API 0.116.18+1.21.1](https://modrinth.com/mod/fabric-api/version/5SwzqWUu).
