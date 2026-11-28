# Design

PackDelta reads two local instances into snapshots, compares them, and renders one report as text, JSON, Markdown, or standalone HTML. It never executes mod code.

## Inventory

`scan.py` reads bounded ZIP members and validates Fabric metadata. Each mod records its ID, version, archive path, SHA-256, environment, aliases, and dependency declarations. Nested JARs are inventoried only when declared by their parent. Config files are hashed; their contents are not exported. Skipped or unreadable input marks the inventory incomplete.

## Checks and comparison

`versions.py` implements supported Fabric version predicates with three outcomes: match, mismatch, or unknown. `checks.py` indexes eligible providers and evaluates declarations only when their meaning is unambiguous. Overrides and bundled candidate selection are not resolved by this tool.

`compare.py` matches mods by metadata ID instead of filename. Versions identify updates; hashes reveal byte changes without a version bump. Repacked ZIPs can change hashes without changing behavior. Findings are compared independently of mod changes; a disappearing finding does not prove a fix.

## Output and command line

`model.py` contains the shared dataclasses. `render.py` formats them and escapes untrusted metadata for text and HTML. `cli.py` handles arguments, report writes, and exit codes. It rejects report destinations inside either input instance.

## Boundaries

This is a metadata reviewer, not Fabric Loader's resolver or a runtime crash detector. Unknown results preserve uncertainty rather than silently passing unsupported checks. Tests use small generated archives, so they do not require Minecraft or a network connection. See the README for supported predicates, resource limits, and exit codes.

The general bundled-mod limitation is an informational `note`, emitted once for the new instance. Historical context notes are not presented as resolved problems. Concrete unresolved dependencies remain `unknown`. Notes are counted separately and never change exit status. JSON schema version 2 makes the added severity and summary field explicit for consumers.
