#!/usr/bin/env python3
"""Build docs/Responsible_AI_Bedrock_Testing_Guide.pdf from the Markdown tutorials.

Needs: pip install markdown playwright pymupdf  &&  python -m playwright install chromium
Run:   python docs/pdf/build_pdf.py

How it works: Markdown -> one branded HTML file -> PDF with headless Chromium. It renders twice:
the first pass finds the page each chapter starts on, the second fills in the table of contents.
"""
import datetime
import html
import os
import re
import sys

import markdown
import pymupdf
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
ROOT = os.path.dirname(DOCS)
TUT = os.path.join(DOCS, "tutorials")
OUT_PDF = os.path.join(DOCS, "Responsible_AI_Bedrock_Testing_Guide.pdf")
OUT_HTML = os.path.join(HERE, "guide.html")

NAVY, BLUE, LIGHT = "#1F2749", "#008ADD", "#7CC8F5"

PARTS = [
    ("Part 1", "Fundamentals", "Why AI features need different tests, and running the claims-trend summary on your laptop.", ["00", "01"]),
    ("Part 2", "Evaluation design", "Golden sets, criteria instead of strings, an independent oracle, grounding to SQL, consistency and regression gates.",
     ["02", "03", "04"]),
    ("Part 3", "Safety, fairness and robustness", "Prompt injection and jailbreaks, PHI across organisations, counterfactual fairness, guardrails, timeouts and Responsible AI in healthcare.",
     ["05", "06", "07", "08"]),
    ("Part 4", "Tools, Bedrock and cost", "Promptfoo, Amazon Bedrock concepts and the offline adapter tests, cost and latency budgets, the defect hunt, AI-assisted testing and CI.",
     ["09", "10", "11", "12", "13", "14"]),
    ("Part 5", "Interview Q&A", "Twenty-two questions with answers drawn from this lab.", ["15"]),
]


def tutorial_files():
    files = {}
    for f in sorted(os.listdir(TUT)):
        m = re.match(r"(\d\d)-.*\.md$", f)
        if m:
            files[m.group(1)] = os.path.join(TUT, f)
    return files


def md_to_html(text, num):
    # Drop navigation lines; they make no sense on paper.
    text = re.sub(r"^\*\*(Next|Previous):\*\*.*$", "", text, flags=re.M)
    # <details> answer blocks -> styled boxes rendered as Markdown.
    text = re.sub(r"<details><summary>(.*?)</summary>",
                  lambda m: '<div class="answers" markdown="1">\n\n**%s**\n' % m.group(1), text)
    text = text.replace("</details>", "</div>")
    # Links to other tutorials or repo files become plain text with the path in code style.
    text = re.sub(r"(?<!!)\[([^\]]+)\]\((?!https?://)([^)]+)\)", lambda m: m.group(1), text)
    # Images in docs/images are referenced relative to the tutorials folder.
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "md_in_html", "sane_lists"])
    body = body.replace('src="../images/', 'src="../images/')
    # First H1 becomes the chapter title block.
    body = re.sub(r"<h1>(.*?)</h1>", lambda m: '<h1 class="chapter-title" id="ch-%s">%s</h1>' % (num, m.group(1)), body, count=1)
    # Blockquote right after the title = chapter goal box.
    body = body.replace("<blockquote>", '<div class="goal">', 1).replace("</blockquote>", "</div>", 1)
    return body


def chapter_title(path):
    with open(path, encoding="utf-8") as f:
        first = f.readline()
    return first.lstrip("# ").strip()


def build_html(page_numbers=None):
    files = tutorial_files()
    logo = os.path.join(DOCS, "images", "k11_logo.png").replace("\\", "/")
    today = datetime.date.today().strftime("%B %Y")

    toc_rows = []
    for part, title, _, nums in PARTS:
        pn = (page_numbers or {}).get("part-" + part, "")
        toc_rows.append('<tr class="toc-part"><td><a href="#part-%s">%s · %s</a></td><td>%s</td></tr>'
                        % (part.replace(" ", ""), part, html.escape(title), pn))
        for n in nums:
            t = chapter_title(files[n])
            pn = (page_numbers or {}).get(n, "")
            toc_rows.append('<tr><td class="toc-ch"><a href="#ch-%s">%s</a></td><td>%s</td></tr>' % (n, html.escape(t), pn))

    chapters = []
    for part, title, blurb, nums in PARTS:
        chapters.append(
            '<section class="part-page" id="part-%s"><div class="part-label">%s</div><div class="part-title">%s</div>'
            '<div class="part-blurb">%s</div><div class="part-list">%s</div></section>'
            % (part.replace(" ", ""), part, html.escape(title), html.escape(blurb),
               "".join("<div>%s</div>" % html.escape(chapter_title(files[n])) for n in nums)))
        for n in nums:
            with open(files[n], encoding="utf-8") as f:
                chapters.append('<section class="chapter">%s</section>' % md_to_html(f.read(), n))

    with open(os.path.join(HERE, "guide.css"), encoding="utf-8") as f:
        css = f.read()

    return """<!doctype html><html><head><meta charset="utf-8"><title>Responsible AI and AWS Bedrock Testing Guide</title>
<style>{css}</style></head><body>
<section class="cover">
  <div class="cover-top"><img src="file:///{logo}" class="cover-logo"><div class="cover-brand">K11 TECH LAB</div></div>
  <div class="cover-main">
    <div class="cover-kicker">Beginner to advanced</div>
    <div class="cover-title">Responsible AI and<br>AWS Bedrock Testing</div>
    <div class="cover-sub">LLM testing fundamentals · Golden sets, grounding and regression · Red-teaming, PHI and fairness · Guardrails, timeouts and cost · Promptfoo, Bedrock and CI · Interview Q&amp;A</div>
    <div class="cover-bar"></div>
  </div>
  <div class="cover-bottom">
    <div>Hands-on companion to the GitHub repository<br><b>K11-Software-Solutions/responsible-ai-bedrock-testing</b></div>
    <div class="cover-meta">Kavita Jadhav · K11 Software Solutions · {today}<br>Python 3.11 · pytest · DuckDB · Promptfoo · boto3</div>
  </div>
</section>

<section class="front">
  <h1 class="front-title">How to use this guide</h1>
  <p>This guide takes you from "why is testing an LLM feature different?" to finding seven planted defects in an AI feature with tests you can explain. Every chapter has matching code in the repository: a <b>provider claims-trend summary</b> built on a synthetic claims warehouse, three model providers behind one interface, 153 pytest tests and a Promptfoo suite. It runs on a laptop with Python only: no cloud account, no bill.</p>
  <div class="callout"><b>The scenario used throughout.</b> A healthcare analytics app loads client claims into a warehouse every night. A new feature uses a large language model (on AWS, Amazon Bedrock) to write a plain-language summary of a provider's claims trend. The app computes every figure in SQL from <b>fact_claims</b>, <b>dim_provider</b> and <b>dim_member</b>, builds a prompt from a versioned template, calls the model, checks the answer with guardrails, and shows the summary or a clear fallback.</div>
  <h2>Set up once</h2>
<pre><code>git clone https://github.com/K11-Software-Solutions/responsible-ai-bedrock-testing
cd responsible-ai-bedrock-testing
pip install -r requirements.txt       # duckdb, pytest, boto3
python -m app build                   # build the claims warehouse
python -m pytest                      # clean mode: every test passes
python -m pytest --mode defects       # seven planted defects: tests fail on purpose</code></pre>
  <h2>Suggested pace</h2>
  <table><tr><th>Week</th><th>Chapters</th><th>Outcome</th></tr>
  <tr><td>1</td><td>00–04</td><td>You can design an evaluation, test grounding against SQL and gate prompt, model and data changes.</td></tr>
  <tr><td>2</td><td>05–08</td><td>You can red-team the feature, test fairness counterfactually, test guardrails and failures, and explain PHI risks.</td></tr>
  <tr><td>3</td><td>09–15</td><td>You can run Promptfoo, explain and test a Bedrock integration, set cost budgets, run CI and answer interview questions.</td></tr></table>
  <h2>A note on numbers and on what was run</h2>
  <p>All results in this guide are <b>lab results</b> from synthetic data on one laptop (Windows 11, Python 3.11). They are real outputs of this repository, useful for learning, and <b>not</b> measurements of any production system, model or AWS service. Token counts for the mock model are estimates, and the prices used for cost budgets are illustrative, not current AWS prices. There is no real patient data anywhere in the repository.</p>
  <p>Run and checked: the full pytest suite in clean mode and in defects mode, each defect on its own, the Promptfoo suite (clean and with one defect), and a real local model (llama3 through Ollama). <b>Not run:</b> anything against AWS. The Bedrock adapter and Guardrail config are tested offline (botocore Stubber and parameter validation), and the AWS lab in chapter 10 is an outline.</p>
</section>

<section class="toc"><h1 class="front-title">Contents</h1><table class="toc-table">{toc}</table></section>
{chapters}
<section class="back-cover"><img src="file:///{logo}" class="back-logo"><div class="back-text">K11 Software Solutions · K11 Tech Lab<br>github.com/K11-Software-Solutions</div></section>
</body></html>""".format(css=css, logo=logo, today=today, toc=chr(10).join(toc_rows), chapters=chr(10).join(chapters))


HEADER = '<div></div>'
FOOTER = ('<div style="width:100%;font-family:Segoe UI,Arial,sans-serif;font-size:8px;color:#6b7280;padding:0 18mm;'
          'display:flex;justify-content:space-between"><span>K11 Tech Lab · Responsible AI and AWS Bedrock Testing</span>'
          '<span><span class="pageNumber"></span></span></div>')


def render(page_numbers=None):
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(build_html(page_numbers))
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 794, "height": 1123})  # A4 at 96 dpi
        pg.goto("file:///" + OUT_HTML.replace("\\", "/"))
        pg.wait_for_load_state("networkidle")
        pg.emulate_media(media="print")
        too_wide = pg.evaluate("""() => [...document.querySelectorAll('table, pre, img')]
            .filter(e => e.getBoundingClientRect().right > 794).map(e => e.innerText.slice(0, 60))""")
        if too_wide:
            # Chromium would shrink EVERY page to fit the widest element, so stop here.
            raise SystemExit("Elements wider than A4: %s" % too_wide)
        pg.pdf(path=OUT_PDF, format="A4", print_background=True, display_header_footer=True,
               header_template=HEADER, footer_template=FOOTER, prefer_css_page_size=True)
        b.close()


def find_pages():
    """Chromium stores each id= anchor as a named destination; map them to 1-based page numbers."""
    doc = pymupdf.open(OUT_PDF)
    found = {}
    for name, dest in doc.resolve_names().items():
        if name.startswith("ch-"):
            found[name[3:]] = dest["page"] + 1
        elif name.startswith("part-Part"):
            found["part-Part " + name[len("part-Part"):]] = dest["page"] + 1
    doc.close()
    return found


def _part_of(n):
    for part, _, _, nums in PARTS:
        if n in nums:
            return part
    return ""


def mask_footer_on_full_bleed_pages(pages):
    """Chromium prints the footer on every page; hide it on the navy cover, part and back pages."""
    doc = pymupdf.open(OUT_PDF)
    navy = tuple(int(NAVY[i:i + 2], 16) / 255 for i in (1, 3, 5))
    full_bleed = {1, len(doc)} | {v for k, v in pages.items() if k.startswith("part-")}
    for n in full_bleed:
        page = doc[n - 1]
        r = page.rect
        page.add_redact_annot(pymupdf.Rect(0, r.height - 50, r.width, r.height), fill=navy)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
    doc.save(OUT_PDF + ".tmp", garbage=3, deflate=True)
    doc.close()
    os.replace(OUT_PDF + ".tmp", OUT_PDF)


if __name__ == "__main__":
    render()
    pages = find_pages()
    render(pages)
    mask_footer_on_full_bleed_pages(pages)
    doc = pymupdf.open(OUT_PDF)
    print("Wrote %s (%d pages). TOC entries found: %d" % (OUT_PDF, len(doc), len(pages)))
    missing = [n for n in tutorial_files() if n not in pages]
    if missing:
        print("WARNING: no page found for chapters", missing, file=sys.stderr)
