# Record a 30-second demo

Use the generated sample folders so your recording contains no personal paths, server addresses, or real config values.

1. Follow the README install steps. Increase terminal text to roughly 20 px and use a window around 1200 by 800 px.
2. Run `python examples/make_demo.py demo-packs` using the installed environment. If that folder already exists, choose a new name.
3. Start a screen recording with a recorder you already have. Show this command:

   ```powershell
   .\.venv\Scripts\packdelta.exe demo-packs\before demo-packs\after
   ```

4. Pause on the `depends.librarycore` change and version mismatch for about five seconds.
5. Generate the report, then open it:

   ```powershell
   .\.venv\Scripts\packdelta.exe demo-packs\before demo-packs\after --format html --output report.html
   Start-Process report.html
   ```

6. Show the summary, requirement change, and finding. Keep the recording under 30 seconds. Add a caption: "Synthetic example; checks declared metadata, not all runtime conflicts."
7. Export a GIF to `docs/demo.gif` and replace the README placeholder with the Markdown image. Keep it small enough to load quickly; a clear PNG screenshot at `docs/demo.png` is an acceptable alternative.

The demo's exit code 1 is intentional. It is the useful result being demonstrated, not a broken installation.

No demo recording is supplied in this repository. The separately supplied `packdelta-demo.html` is a generated report, not a screenshot or evidence of browser layout validation.
