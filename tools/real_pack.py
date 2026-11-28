"""Read two offline copies and print a shareable, aggregate-only field report."""
import argparse
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

from packdelta import __version__
from packdelta.compare import compare
from packdelta.render import counts, render_html
from packdelta.scan import scan


def run(args):
    roots = [p.resolve(strict=True) for p in (args.before, args.after)]
    roots = [p.parent if p.name == "mods" else p for p in roots]
    if any(a.is_relative_to(b) for a, b in (roots, roots[::-1])):
        raise ValueError("Choose separate instance copies.")
    if not all((p / "mods").is_dir() for p in roots):
        raise ValueError("Each copy needs a mods directory.")
    snapshots = []
    timings = {}
    for label, root in zip(("before", "after"), roots):
        context = {key: value for key, value in zip(
            ("minecraft", "fabricloader", "java"), getattr(args, label + "_runtime") or ()
        ) if value != "?"}
        started = perf_counter()
        snap = scan(root, args.side, context)
        timings[label + " scan"] = perf_counter() - started
        snapshots.append(snap)
        nested = sum(mod.nested for mod in snap.mods)
        print(f"{label}: top-level={len(snap.mods)-nested}, nested={nested}, "
              f"mod inventory complete={snap.inventory_complete}, config scan complete={snap.configs_complete}, "
              f"runtime fields supplied={len(context)}/3")
    started = perf_counter()
    report = compare(*snapshots)
    timings["comparison and checks"] = perf_counter() - started
    started = perf_counter()
    render_html(report)
    timings["HTML generation"] = perf_counter() - started
    print("current findings:", counts(report))
    print("mod changes by ID:", dict(Counter(m.kind for m in report.mods)),
          "| config changes:", len(report.configs))
    reasons = Counter(f["code"] for f in report.findings
                      if f["severity"] == "unknown" and f["status"] != "no-longer-reported")
    print("current unknown codes:", dict(reasons))
    print("seconds:", ", ".join(f"{k}={v:.3f}" for k, v in timings.items()),
          "| slowest:", max(timings, key=timings.get))
    print("PackDelta completed | Minecraft launch:", args.launch)
    print("Unexpected result or missed change (fill in with aliases):")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for side in ("before", "after"):
        parser.add_argument(side, type=Path)
        parser.add_argument("--" + side + "-runtime", nargs=3, metavar=("MC", "LOADER", "JAVA"))
    parser.add_argument("--side", choices=("client", "server"), default="client")
    parser.add_argument("--launch", choices=("untested", "passed", "crashed"), default="untested")
    args = parser.parse_args()
    print(f"PackDelta field run | {__version__} | Python {sys.version.split()[0]} | {args.side}", flush=True)
    try:
        run(args)
    except Exception as exc:
        print(f"Kit stopped: {type(exc).__name__} | Minecraft launch: {args.launch}")
        print("Check that both inputs exist, contain mods/, and are separate copies.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
