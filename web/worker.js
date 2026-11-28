importScripts("pyodide.js");
let engine;
(async () => {
  engine = await loadPyodide({indexURL:new URL(".", location.href).href});
  const response = await fetch("core.zip");
  if (!response.ok) throw Error("missing core");
  engine.unpackArchive(await response.arrayBuffer(), "zip");
  engine.runPython("from packdelta.scan import scan; from packdelta.compare import compare; from packdelta.render import render_html; from pathlib import Path; import shutil");
  postMessage({message:"Ready. Select both folders."});
})().catch(error => { console.error(error); postMessage({fatal:true, message:"Could not load the engine. Reload the page while online."}); });

function select(files) {
  const modsOnly = files[0]?.relative.split("/")[0] === "mods";
  const selected = [];
  for (const {file, relative} of files) {
    const parts = relative.split("/").slice(1);
    if (parts.some(p => !p || p === "." || p === ".." || p.includes("\\"))) throw Error("Invalid folder entry.");
    if (modsOnly) parts.unshift("mods");
    if (parts[0] === "config" || parts[0] === "mods") selected.push({path:parts.join("/"), file});
  }
  if (!selected.some(e => e.path.startsWith("mods/"))) throw Error("Pick a nonempty mods folder or its game directory.");
  return {selected, modsOnly};
}
onmessage = async ({data}) => {
  try {
    const sides = data.map(select);
    const all = sides.flatMap(side => side.selected);
    if (all.length > 10000 || all.reduce((sum,e) => sum + e.file.size,0) > 192*1024**2)
      throw Error("Selection exceeds the browser limit. Use the CLI.");
    for (const [i,side] of sides.entries()) {
      const base = "/trial/" + i + "/";
      for (const {path,file} of side.selected) {
        const full = base + path;
        engine.FS.mkdirTree(full.slice(0,full.lastIndexOf("/")));
        engine.FS.writeFile(full,new Uint8Array(await file.arrayBuffer()));
      }
    }
    engine.globals.set("old_partial", sides[0].modsOnly);
    engine.globals.set("new_partial", sides[1].modsOnly);
    const html = engine.runPython(`old, new = [scan(Path("/trial") / str(i)) for i in range(2)]
old.overrides |= bool(old_partial)
new.overrides |= bool(new_partial)
render_html(compare(old, new))`);
    postMessage({html,message:"Comparison complete. Review the findings below."});
  } catch (error) {
    console.error(error);
    postMessage({message: error instanceof Error && !error.type ? error.message : "Could not read this pack. Try the CLI."});
  } finally {
    engine.runPython('shutil.rmtree("/trial", ignore_errors=True)');
  }
};
