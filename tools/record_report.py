"""Capture an existing local HTML report as a screenshot and a scrolling GIF."""
import argparse
import io
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright


def record(report, output):
    output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1100, "height": 690})
        page.goto(report.resolve().as_uri())
        page.screenshot(path=str(output / "report.png"))
        distance = page.evaluate("document.documentElement.scrollHeight - innerHeight")
        frames = []
        for i in range(21):
            page.evaluate("(y) => scrollTo(0,y)", max(0, distance) * i / 20)
            frames.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
        frames[0].save(output / "report.gif", save_all=True, append_images=frames[1:],
                       duration=[1200] + [110] * 19 + [1500], loop=0)
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record(args.report, args.output)
