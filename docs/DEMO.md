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
7. To reproduce the README media from a reviewed report, install the optional recording tools and run:

   ```sh
   python -m pip install pillow playwright
   python tools/record_report.py report.html preview
   ```

   Google Chrome must be installed. Inspect the PNG and GIF before replacing the README assets in `docs/media/`. Update the caption if you use a different pack.

The README media uses two released Fabric API archives. The generated example above is synthetic and intentionally exits with code 1.
