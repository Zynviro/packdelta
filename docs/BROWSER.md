# Browser build — tested here

From `web/` with npm and Python installed:

```sh
npm ci --ignore-scripts
python build.py
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://localhost:8000 and wait for Ready. Choose two offline copies. The worker loads the pinned WebAssembly runtime and PackDelta modules from the site's own static files before processing. Each selected mod/config file is copied into memory; the CLI scanner builds both snapshots and the HTML renderer produces the report. The worker clears its temporary files after each run. Save the HTML locally if needed. Reloading requires access to the site's assets again.

Pyodide adds an initial runtime download, but it reuses version ordering, nested traversal, resource limits and HTML escaping. A JavaScript rewrite would need independent compatibility tests for all of these. Config contents are hashed locally. Directory pickers omit empty directories and do not expose the CLI's filesystem link diagnostics. Pick a nonempty mods folder or its immediate game directory. Both sides use client mode without runtime flags. Mods-only input suspends dependency checks as config overrides cannot be inspected. Browser memory is device dependent; the 192 MiB combined cap is an input policy, not a tested RAM guarantee.

Tested here: local Chrome generated reports for synthetic folders and the two real Fabric API archives after the browser was switched offline. The deployed Pages engine reached Ready. Untested: complete folder comparison on the hosted origin, mobile browsers, Safari, Firefox, near-capacity inputs, large real packs.

Interview exercises: Why can two small JARs require more memory than their on-disk sizes? Nested members expand and the runtime holds report data. Why wait for Ready before disconnecting? The static runtime and Python modules must finish loading.
