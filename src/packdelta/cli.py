import argparse
import os
import sys
import tempfile
from pathlib import Path

from . import __version__
from .compare import compare
from .markdown import render_markdown
from .launchers import locate
from .render import counts, render_html, render_json, render_text, visible
from .scan import scan


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Compare two Fabric instance folders without launching Minecraft.")
    result.add_argument("--version", action="version", version=f"PackDelta {__version__}")
    result.add_argument("old", type=Path, help="old folder containing mods/ and optionally config/")
    result.add_argument("new", type=Path, help="new folder containing mods/ and optionally config/")
    result.add_argument("--side", choices=("client", "server"), default="client")
    for prefix in ("old", "new"):
        for name in ("minecraft", "loader", "java"):
            result.add_argument(f"--{prefix}-{name}", help=f"{prefix} instance's {name} version; otherwise unknown")
    result.add_argument("--format", choices=("text", "json", "html", "markdown"), default="text")
    result.add_argument("--verbose", action="store_true", help="show changed bundled mods under their parent in Markdown")
    result.add_argument("--output", type=Path, help="write a report outside both input folders (default: stdout)")
    result.add_argument("--force", action="store_true", help="replace an existing report file")
    result.add_argument("--strict", action="store_true", help="exit 3 for unknown checks when no errors exist; notes do not fail")
    return result


def _write(path: Path, content: str, force: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not force:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
        return
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        roots = [args.old.resolve(strict=True), args.new.resolve(strict=True)]
        if args.output:
            destination = args.output.resolve()
            if any(destination.is_relative_to(root) for root in roots):
                raise ValueError("Report output must be outside both instance folders.")
            if destination.exists() and not args.force:
                raise ValueError("Report already exists; choose another path or use --force.")
        snapshots = []
        for prefix, root in zip(("old", "new"), roots):
            runtime = {identity: value for flag, identity in (("minecraft", "minecraft"), ("loader", "fabricloader"), ("java", "java"))
                       if (value := getattr(args, f"{prefix}_{flag}")) is not None}
            game, detected = locate(root)
            snapshots.append(scan(game, args.side, detected | runtime))
        report = compare(*snapshots)
        if args.format == "markdown":
            content = render_markdown(report, verbose=args.verbose)
        else:
            content = {"text": render_text, "json": render_json, "html": render_html}[args.format](report)
        if args.output:
            _write(destination, content, args.force)
            print(f"Wrote {visible(destination)}", file=sys.stderr)
        else:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(errors="backslashreplace")
            sys.stdout.write(content)
        summary = counts(report)
        if summary["error"]:
            return 1
        return 3 if args.strict and summary["unknown"] else 0
    except (OSError, ValueError) as exc:
        print(f"packdelta: {visible(exc)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
