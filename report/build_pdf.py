"""REPORT.md -> REPORT.pdf  (pandoc 으로 HTML 을 만들고 Chromium 으로 인쇄)

실행: python3 report/build_pdf.py
필요: pandoc, playwright(Chromium)
"""

import os
import subprocess

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = """
@page { size: A4; }
body { font-family: 'Noto Sans CJK KR', 'Noto Sans KR', sans-serif; font-size: 10pt;
       line-height: 1.62; color: #1b1f24; word-break: keep-all; }
h1, h2, h3 { color: #1b2a4a; line-height: 1.3; }
h2 { font-size: 15pt; border-bottom: 2px solid #2f80ed; padding-bottom: 4px;
     margin-top: 28px; break-before: page; }
h3 { font-size: 11.5pt; margin-top: 20px; break-after: avoid; }
p, li { text-align: justify; }
table { border-collapse: collapse; width: 100%; margin: 10px 0 14px; font-size: 8.8pt;
        break-inside: avoid; }
th { background: #1b2a4a; color: white; font-weight: 600; }
th, td { padding: 4px 7px; border-bottom: 1px solid #dde3ec; vertical-align: top; }
tbody tr:nth-child(even) { background: #f4f7fb; }
td[style*="right"], th[style*="right"] { font-variant-numeric: tabular-nums; }
code { font-family: 'Noto Sans Mono CJK KR', 'DejaVu Sans Mono', monospace; font-size: 8.6pt;
       background: #f1f3f6; padding: 0 3px; border-radius: 3px; }
pre { background: #f5f7fa; border-left: 3px solid #2f80ed; padding: 8px 12px; font-size: 8.4pt;
      line-height: 1.45; break-inside: avoid; white-space: pre-wrap; }
pre code { background: none; padding: 0; }
figure { margin: 12px 0 16px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 105mm; }
figcaption { font-size: 8.6pt; color: #555b66; margin-top: 4px; }
.cover { min-height: 250mm; display: flex; flex-direction: column; justify-content: center; }
.cover h1 { font-size: 26pt; margin: 6px 0 4px; border: none; }
.cover .kicker { color: #2f80ed; font-weight: 700; font-size: 10.5pt; margin: 0; }
.cover .sub { font-size: 16pt; color: #333; margin: 0 0 26px; }
.cover table { font-size: 10.5pt; width: auto; min-width: 70%; }
.cover table thead { display: none; }
.cover table td:first-child { color: #555b66; padding-right: 22px; }
.cover tbody tr:nth-child(even) { background: none; }
.abstract { margin-top: 26px; background: #eef3fb; padding: 12px 16px; border-radius: 4px;
            font-size: 9.6pt; }
header#title-block-header { display: none; }
a { color: #1b5fc1; text-decoration: none; }
a.url { white-space: nowrap; word-break: normal; letter-spacing: 0; font-weight: 600;
        font-family: 'DejaVu Sans Mono', monospace; font-size: 9.6pt; }
.cover td { text-align: left; }
"""


def main():
    html_path = os.path.join(HERE, "REPORT.html")
    css_path = os.path.join(HERE, "_report.css")
    with open(css_path, "w") as f:
        f.write(CSS)
    subprocess.run(["pandoc", "REPORT.md", "-s", "-o", html_path, "--css", "_report.css",
                    "--metadata", "lang=ko", "--from", "markdown+raw_html"],
                   cwd=HERE, check=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto("file://" + html_path)
        pg.wait_for_load_state("networkidle")
        pg.pdf(path=os.path.join(HERE, "REPORT.pdf"), format="A4", print_background=True,
               display_header_footer=True, header_template="<span></span>",
               footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#888">'
                               '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
               margin=dict(top="18mm", bottom="18mm", left="17mm", right="17mm"))
        b.close()
    os.remove(html_path)
    os.remove(css_path)
    print("report/REPORT.pdf")


if __name__ == "__main__":
    main()
