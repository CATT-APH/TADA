"""
Build every PDF in pdf/ from the Markdown sources.

Markdown -> standalone HTML (pandoc, images embedded) -> PDF (headless
Chrome). Chrome writes *tagged* PDFs: real headings, lists, reading
order, and image alt text, so screen readers can navigate them. The old
xelatex build could not produce tagged PDFs at all.

The combined "bundle" PDFs are built straight from the Markdown too
(not by gluing PDFs together with pdfunite), because gluing PDFs throws
away their tags.

Run from the repo root:  python3 dev/scripts/build_pdfs.py
Set CHROME=/path/to/chrome if Chrome isn't on PATH.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FILTER = os.path.join(HERE, "pdf", "pdf.lua")
PRINT_CSS = os.path.join(HERE, "pdf", "print.css")
BUNDLE_CSS = os.path.join(HERE, "pdf", "bundle.css")
ACTIVITIES = "adventure_map/adventure_map_activities"


def find_chrome():
    for name in [os.environ.get("CHROME"), "google-chrome", "google-chrome-stable",
                 "chromium", "chromium-browser"]:
        if name and shutil.which(name):
            return shutil.which(name)
    sys.exit("Chrome/Chromium not found. Install it or set CHROME=/path/to/chrome.")


CHROME = find_chrome()


def md_format(src):
    # OpenSCAD lessons have their own caption line under each drawing
    # (it names the .svg file), so don't add a second, pandoc-made caption.
    return "markdown-implicit_figures" if src.startswith("openscad/") else "markdown"


def build(sources, out, title=None, bundle=False):
    """Render one or more Markdown files (in order) into one tagged PDF."""
    src_dir = os.path.dirname(sources[0])
    with tempfile.TemporaryDirectory() as tmp:
        html = os.path.join(tmp, "page.html")
        cmd = ["pandoc", *sources, "-f", md_format(sources[0]), "-t", "html5",
               "-s", "--embed-resources",
               "--resource-path", os.pathsep.join([".", src_dir or "."]),
               "--lua-filter", FILTER, "-c", PRINT_CSS,
               "-M", "lang=en", "-M", f"source_dir={src_dir}", "-o", html]
        if bundle:
            cmd += ["-c", BUNDLE_CSS]
        if title:
            cmd += ["-M", f"pagetitle={title}"]
        subprocess.run(cmd, check=True)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu",
                        "--no-pdf-header-footer", "--export-tagged-pdf",
                        f"--user-data-dir={os.path.join(tmp, 'profile')}",
                        f"--print-to-pdf={os.path.abspath(out)}",
                        "file://" + html],
                       check=True, timeout=180,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("built", out)


def ordered(paths):
    """Files with an `order:` frontmatter field, sorted by it; others skipped."""
    items = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            order = fm.get_order(f.read())
        if order is not None:
            items.append((order, p))
    return [p for _, p in sorted(items)]


def main():
    sources = sorted(
        os.path.relpath(p) for p in glob.glob("**/*.md", recursive=True)
        if not p.startswith("pdf" + os.sep) and not p.startswith("pdf/")
    )
    for src in sources:
        build([src], os.path.join("pdf", os.path.splitext(src)[0] + ".pdf"))

    # One combined PDF per Adventure Map tier, in `order:` order.
    for tier in sorted(d for d in os.listdir(ACTIVITIES)
                       if os.path.isdir(os.path.join(ACTIVITIES, d))):
        files = ordered(glob.glob(f"{ACTIVITIES}/{tier}/*.md"))
        if files:
            build(files, f"pdf/{tier}-bundle.pdf",
                  title=f"TADA! {tier.capitalize()} Activities", bundle=True)
        else:
            print(f"No ordered activities found for {tier}, skipping bundle.")

    # OpenSCAD lives at the top level (openscad/), outside the Adventure Map.
    files = ordered(glob.glob("openscad/*.md"))  # README/LICENSE have no order
    if files:
        build(files, "pdf/openscad-bundle.pdf",
              title="Creating 2D and 3D Tactile Math with OpenSCAD", bundle=True)


if __name__ == "__main__":
    main()
