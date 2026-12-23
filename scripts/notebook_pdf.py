# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Print a marimo notebook as PDF: export to HTML without code, open it in headless Chromium, print to A4.

uv run scripts/notebook_pdf.py <notebook.py> <out.pdf> [header text]
Needs a Playwright Chromium once: uv run --with playwright playwright install chromium
"""
import os
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(nb, pdf, header=""):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("VIRTUAL_ENV", None)
    with tempfile.TemporaryDirectory() as tmp:
        html = os.path.join(tmp, "nb.html")
        r = subprocess.run(["uv", "run", "--project", ROOT, "marimo", "export", "html", nb, "--no-include-code", "-o", html],
                           env=env, capture_output=True, text=True, encoding="utf-8")
        if r.returncode or not os.path.exists(html):
            sys.exit(r.stdout + r.stderr)
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport=dict(width=1000, height=1400))
            pg.goto("file:///" + html.replace("\\", "/"))
            pg.wait_for_selector(".katex", timeout=60000)
            pg.wait_for_timeout(3000)
            bad = pg.locator(".katex-error")
            errors = bad.count()
            for i in range(errors):
                print(bad.nth(i).get_attribute("title"))
            pg.add_style_tag(content="@page{margin:20mm 16mm 18mm 18mm!important} html,body,#root{height:auto!important;min-height:0!important} *,*::before,*::after{background-image:none!important} table{break-inside:avoid;font-size:85%} th,td{text-align:left!important}"
                                     "h1,h2,h3{break-after:avoid}"
                                     ".katex-display{break-inside:avoid} [data-testid*=watermark],button{display:none!important}")
            small = "font-size:8px;width:100%;margin:0 16mm;display:flex;justify-content:space-between;font-family:Arial"
            pg.pdf(path=pdf, format="A4", scale=0.85, display_header_footer=True, prefer_css_page_size=True,
                   header_template=f'<div style="{small}"><span>{header}</span></div>',
                   footer_template=f'<div style="{small}"><span></span><span class="pageNumber"></span></div>')
            b.close()
    print(pdf, f"formula errors: {errors}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main(*[os.path.abspath(a) if i < 2 else a for i, a in enumerate(sys.argv[1:4])])
