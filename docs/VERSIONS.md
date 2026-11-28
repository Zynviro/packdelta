# Version matching

The reference is Fabric Loader's [`SemanticVersionImpl`](https://github.com/FabricMC/fabric-loader/blob/cb9523bc29ef775c50b6aef5e43bc56927cd8e67/src/main/java/net/fabricmc/loader/impl/util/version/SemanticVersionImpl.java), together with its [`VersionComparisonOperator`](https://github.com/FabricMC/fabric-loader/blob/cb9523bc29ef775c50b6aef5e43bc56927cd8e67/src/main/java/net/fabricmc/loader/api/metadata/version/VersionComparisonOperator.java) and [`VersionPredicateParser`](https://github.com/FabricMC/fabric-loader/blob/cb9523bc29ef775c50b6aef5e43bc56927cd8e67/src/main/java/net/fabricmc/loader/impl/util/version/VersionPredicateParser.java). The implementation is original Python code; no Java source is bundled.

## Ordering

Compare numeric core components first, padding missing components with zero. With equal cores, compare prerelease identifiers from left to right. Canonical unsigned integers compare numerically and sort below text. Text compares case-sensitively in ASCII order. If one identifier sequence is a prefix of the other, the shorter sequence sorts first. A release sorts after all prereleases of the same core. Everything after the first `+` is ignored for ordering.

Fabric extends strict SemVer: it supports any positive number of core components, an empty prerelease boundary (`1.2-`), arbitrary build contents, and leading zeros in core numbers. Its numeric prerelease test is `0` or a nonzero digit followed by digits. Consequently `01` is text: `1.0-1 < 1.0-01`. Empty prerelease sorts before every nonempty prerelease.

Numeric prerelease comparison uses digit count and then text, which gives numeric ordering without converting an arbitrarily long identifier into a machine integer.

## Predicates

Supported operators are `=`, `>`, `>=`, `<`, `<=`, `~`, and `^`. Spaces combine constraints with AND; JSON arrays combine them with OR. An empty constraint and `*` accept any observed version.

Fabric's `~` keeps major and minor components and enforces the lower bound. Its `^` keeps the major component even when that component is zero. Neither applies npm's special prerelease exclusion rule. Wildcards such as `1.2.x` include prereleases with that numeric prefix; trailing repeated wildcards are accepted. Wildcards with inequality operators or prerelease suffixes remain unsupported.

Examples drawn from [Fabric's documentation](https://docs.fabricmc.net/develop/loader/fabric-mod-json#semantic-versioning):

| Version | Requirement | Result |
| --- | --- | --- |
| `26.1` | `26.1.0` | true |
| `26.2-alpha.1` | `>26.2- <26.2` | true |
| `26.2` | `>26.2- <26.2` | false |
| `0.154+26.3` | `0.154+26.2` | true |
| `26.1-rc.1` | `~26.1-rc.2` | false |
| `26.1.2` | `~26.1-rc.2` | true |

The regression suite includes the published [Sodium 0.6.0 beta 2](https://www.curseforge.com/minecraft/mc-mods/sodium/files/5726291) version `0.6.0-beta.2+mc1.21.1`, plus supplied examples `1.2.3-beta.1` and `4.0.0-alpha.1`. The latter two are test inputs, not attributed to an unverified mod release. SemVer's standard alpha/beta/rc precedence chain and Fabric-specific boundaries are tested separately.

An additional 6,836 deterministic version/predicate comparisons were executed against Fabric Loader 0.16.10's Java implementation with zero mismatches. A 123-case sample of those actual results is stored in `tests/fixtures/loader-0.16.10.json` and runs offline in the regular test suite. The Java comparison is finite coverage of supported inputs, not proof of full Loader parity or Minecraft normalization support.

## Intentionally unknown

- Ordering or unequal comparisons of opaque versions such as `v1.2.3` or `26w14a`. Identical literal requirements and `*` can still match.
- Minecraft-specific normalization of snapshot/release labels. Runtime flags must supply the desired comparable version; PackDelta does not reproduce Minecraft's normalization rules.
- Invalid prerelease identifiers, including empty internal segments, underscores, or non-ASCII characters.
- Core numbers beyond Java's signed 32-bit nonnegative range, or non-ASCII core digits.
- Unsupported requirement syntax: `||`, commas, `!=`, non-space whitespace, inequalities with wildcards, interleaved wildcards, and wildcard prerelease suffixes.

Fabric may reject these inputs or fall back to literal matching in some cases. PackDelta does not infer an ordering or silently certify them. Build metadata never implies Minecraft compatibility: ignoring `+mc1.21.1` for ordering is separate from evaluating a mod's declared Minecraft dependency.
