# PackDelta 0.1.0 alpha

PackDelta compares two local Fabric instance folders and reports mod changes, dependency declaration changes, config-file hashes, and supported compatibility findings.

- Offline Python CLI with zero runtime dependencies.
- Text, JSON, and standalone HTML reports.
- Metadata-based identity, byte hashes, duplicate top-level IDs, and client/server filtering.
- Explicit unknown findings for incomplete inventories, dependency overrides, and unresolved bundled candidates.

Install from the source checkout using the README. This release is not published to PyPI.

Prerelease ordering follows Fabric's numeric/text identifier rules and ignores build metadata. This is an alpha metadata reviewer, not a guarantee that a pack launches. Full Fabric dependency solving, overrides, and runtime conflict detection are not implemented. See `docs/VALIDATION.md` for tested behavior and remaining limits.
