"""Build a self-contained static site from the pinned npm runtime."""
import shutil
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
site = root / "dist"
site.mkdir(exist_ok=True)
for name in ("index.html", "app.js", "worker.js"):
    shutil.copyfile(root / name, site / name)
runtime = root / "node_modules/pyodide"
for name in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
    shutil.copyfile(runtime / name, site / name)
with zipfile.ZipFile(site / "core.zip", "w") as archive:
    for module in sorted((root.parent / "src/packdelta").glob("*.py")):
        archive.write(module, "packdelta/" + module.name)
print("Built", site.name)
