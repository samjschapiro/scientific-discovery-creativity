"""Render a markdown report to one self-contained HTML file (figures embedded as base64).

Image links in the markdown are resolved relative to the report and inlined, so the HTML shows its figures
anywhere (the figures themselves stay in the track figures folder; data/ is gitignored). Writes
<report>.html next to the markdown file.

Interactive figures: a line `<!-- embed: path/to/fragment.html -->` (path relative to the report) is replaced by
that file's contents (a div + script, e.g. a plotly figure). Put it right after the figure's static image: the
fragment shows itself and hides the image when its script loads (it needs a network connection), so offline
readers still see the static figure.

Math: $...$ inline and $$...$$ display, LaTeX syntax. pymdownx.arithmatex shields it from markdown, and MathJax
(loaded from a CDN, so math needs a network connection to render) typesets it in the browser.

    uv run --with markdown --with pymdown-extensions python src/shaky_foundations/scripts/render_report.py docs/reports/<dir>/report.md
"""

import argparse
import base64
import mimetypes
import re
from pathlib import Path

import markdown

CSS = """
:root { --ink:#1a1a19; --muted:#5f5e5a; --rule:#e3e2de; --surface:#ffffff; --tint:#f6f5f2; --accent:#2a78d6; }
body { background: var(--surface); color: var(--ink); margin: 0;
       font: 16px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 860px; margin: 0 auto; padding: 48px 20px 96px; }
h1 { font-size: 30px; line-height: 1.25; margin: 0 0 12px; letter-spacing: -0.01em; }
h2 { font-size: 22px; margin: 48px 0 12px; padding-top: 12px; border-top: 1px solid var(--rule); }
h3 { font-size: 18px; margin: 32px 0 8px; }
p, li { max-width: 74ch; }
a { color: var(--accent); }
table { border-collapse: collapse; width: 100%; margin: 16px 0 24px; font-size: 14px; display: block; overflow-x: auto; }
th, td { text-align: left; vertical-align: top; padding: 7px 10px; border-bottom: 1px solid var(--rule); }
th { background: var(--tint); font-weight: 600; }
img { display: block; max-width: 100%; height: auto; margin: 24px auto 8px; }
p.caption { color: var(--muted); font-size: 14px; font-style: italic; }
p.caption em { font-style: normal; }
code { background: var(--tint); padding: 1px 5px; border-radius: 4px; font-size: 0.9em; }
pre { background: var(--tint); padding: 14px 16px; border-radius: 6px; overflow-x: auto; font-size: 13.5px; line-height: 1.5; }
pre code { background: none; padding: 0; }
blockquote { margin: 16px 0; padding: 4px 16px; border-left: 3px solid var(--rule); color: var(--muted); }
@media (max-width: 600px) { main { padding: 28px 16px 64px; } h1 { font-size: 24px; } }
"""

CIRCUITS_CSS = """
:root { --ink: rgba(0,0,0,0.84); --muted: rgba(0,0,0,0.56); --rule: rgba(0,0,0,0.1); --tint: #f7f7f5;
        --accent: #b5532b; --toc-w: 230px; }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body { margin: 0; background: #fff; color: var(--ink);
       font: 18px/1.7 -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Helvetica, Arial, sans-serif;
       -webkit-font-smoothing: antialiased; }
header.title { border-bottom: 1px solid var(--rule); background: linear-gradient(#faf9f6, #fff); }
header.title .inner { max-width: 1150px; margin: 0 auto; padding: 72px 24px 36px; }
header.title h1 { font-size: 46px; line-height: 1.12; font-weight: 700; letter-spacing: -0.015em; margin: 0 0 28px;
                  max-width: 900px; color: rgba(0,0,0,0.9); }
.byline { display: flex; gap: 48px; font-size: 13px; color: var(--muted); border-top: 1px solid var(--rule);
          padding-top: 14px; }
.byline b { display: block; text-transform: uppercase; letter-spacing: 0.06em; font-size: 11px; font-weight: 600;
            color: rgba(0,0,0,0.45); margin-bottom: 2px; }
main { max-width: 700px; margin: 0 auto; padding: 40px 24px 120px; }
h2 { font-size: 27px; font-weight: 600; line-height: 1.25; margin: 64px 0 16px; padding-bottom: 10px;
     border-bottom: 1px solid var(--rule); color: rgba(0,0,0,0.9); }
h3 { font-size: 20px; font-weight: 600; margin: 40px 0 10px; color: rgba(0,0,0,0.88); }
h2, h3 { scroll-margin-top: 24px; }
a { color: var(--accent); text-decoration: none; border-bottom: 1px solid rgba(181,83,43,0.3); }
strong { color: rgba(0,0,0,0.9); }
li { margin: 6px 0; }
table { border-collapse: collapse; width: 100%; margin: 20px 0 28px; font-size: 14.5px; line-height: 1.45;
        display: block; overflow-x: auto; }
th, td { text-align: left; vertical-align: top; padding: 8px 12px 8px 0; border-bottom: 1px solid var(--rule); }
th { font-weight: 600; font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted);
     border-bottom: 1px solid rgba(0,0,0,0.25); }
:root { --wide: min(1150px, calc(100vw - 48px)); }
figure, .wide { width: var(--wide); margin: 40px 0 8px calc(50% - var(--wide) / 2); }
figure img { display: block; width: 100%; height: auto; cursor: zoom-in; }
p.caption { font-size: 14.5px; line-height: 1.55; color: var(--muted); margin: 10px 0 36px; }
p.caption strong { color: rgba(0,0,0,0.75); }
:root { --xwide: calc(100vw - 48px); }
div[id$="_interactive"] { width: var(--xwide) !important; margin-left: calc(50% - var(--xwide) / 2) !important;
                          height: max(760px, 88vh) !important; }
code { background: var(--tint); padding: 1px 5px; border-radius: 4px; font-size: 0.88em; }
nav.toc { display: none; }
@media (min-width: 1280px) {
  body { padding-left: var(--toc-w); }
  header.title { margin-left: calc(-1 * var(--toc-w)); padding-left: var(--toc-w); }
  :root { --wide: min(1150px, calc(100vw - var(--toc-w) - 64px)); --xwide: calc(100vw - var(--toc-w) - 48px); }
  nav.toc { display: block; position: fixed; top: 0; left: 0; width: var(--toc-w); height: 100vh; overflow-y: auto;
            padding: 40px 18px 40px 28px; font-size: 13px; line-height: 1.4; border-right: 1px solid var(--rule);
            background: #fff; z-index: 5; }
  nav.toc .toc-title { text-transform: uppercase; letter-spacing: 0.06em; font-size: 11px; font-weight: 600;
                       color: rgba(0,0,0,0.45); margin-bottom: 12px; }
  nav.toc a { display: block; color: var(--muted); border: none; padding: 4px 0 4px 10px;
              border-left: 2px solid transparent; }
  nav.toc a.h3 { padding-left: 22px; font-size: 12.5px; }
  nav.toc a:hover { color: var(--ink); }
  nav.toc a.active { color: var(--accent); border-left-color: var(--accent); }
}
#zoom { position: fixed; inset: 0; background: rgba(255,255,255,0.97); display: none; align-items: center;
        justify-content: center; z-index: 50; cursor: zoom-out; padding: 24px; }
#zoom img { max-width: 100%; max-height: 100%; }
@media (max-width: 700px) { header.title h1 { font-size: 32px; } body { font-size: 17px; } .byline { gap: 24px; } }
"""

CIRCUITS_JS = """<script>
document.querySelectorAll("figure img").forEach(function (im) {
  im.addEventListener("click", function () { var z = document.getElementById("zoom");
    z.querySelector("img").src = im.src; z.style.display = "flex"; });
});
document.getElementById("zoom").addEventListener("click", function () { this.style.display = "none"; });
document.addEventListener("keydown", function (e) { if (e.key === "Escape") document.getElementById("zoom").style.display = "none"; });
(function () {
  var links = Array.prototype.slice.call(document.querySelectorAll("nav.toc a"));
  var heads = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
  function update() { var i = 0;
    heads.forEach(function (h, j) { if (h && h.getBoundingClientRect().top < 120) i = j; });
    links.forEach(function (a, j) { a.classList.toggle("active", j === i); }); }
  document.addEventListener("scroll", update, {passive: true}); update();
})();
</script>"""


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-")


def circuits_layout(body: str, title: str, byline: list[tuple[str, str]]) -> str:
    """Wide figures with captions, a sticky table of contents and a title block (Transformer Circuits style)."""
    body = re.sub(r"<h1>.*?</h1>\s*", "", body, count=1, flags=re.DOTALL)
    toc = []
    def head(m):
        level, text = m.group(1), m.group(2)
        sid = slug(text)
        toc.append(f'<a class="h{level}" href="#{sid}">{re.sub(r"<[^>]+>", "", text)}</a>')
        return f'<h{level} id="{sid}">{text}</h{level}>'
    body = re.sub(r"<h([23])>(.*?)</h\1>", head, body)
    body = re.sub(r"<p>(<img[^>]*>)</p>", r"<figure>\1</figure>", body)
    body = re.sub(r"<p><em>(Figure \d+\.)</em>", r'<p class="caption"><strong>\1</strong>', body)
    by = "".join(f"<div><b>{k}</b>{v}</div>" for k, v in byline)
    return (f'<nav class="toc"><div class="toc-title">Contents</div>{"".join(toc)}</nav>\n'
            f'<header class="title"><div class="inner"><h1>{title}</h1><div class="byline">{by}</div></div></header>\n'
            f'<main>\n{body}\n</main><div id="zoom"><img alt=""></div>{CIRCUITS_JS}')


MATHJAX = ('<script>window.MathJax = {tex: {inlineMath: [["\\\\(", "\\\\)"]], displayMath: [["\\\\[", "\\\\]"]]}};</script>'
           '<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>')


def inline_images(html: str, base: Path) -> str:
    def repl(m):
        src = m.group(2)
        if src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        path = (base / src).resolve()
        if not path.exists():
            raise FileNotFoundError(f"FATAL: image not found: {path}")
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        data = base64.b64encode(path.read_bytes()).decode()
        return f'{m.group(1)}data:{mime};base64,{data}{m.group(3)}'
    return re.sub(r'(<img[^>]*?src=")([^"]+)(")', repl, html)


def embed_fragments(html: str, base: Path) -> str:
    def repl(m):
        path = (base / m.group(1).strip()).resolve()
        if not path.exists():
            raise FileNotFoundError(f"FATAL: embed fragment not found: {path}")
        return path.read_text()
    return re.sub(r"<!--\s*embed:\s*(.+?)\s*-->", repl, html)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("report_path")
    parser.add_argument("--style", choices=["plain", "circuits"], default="plain",
                        help="circuits: wide figures, sticky contents, title block (Transformer Circuits style)")
    parser.add_argument("--byline", action="append", default=[], metavar="LABEL=TEXT",
                        help="title-block entry for --style circuits, e.g. --byline 'Updated=22 December 2026'")
    args = parser.parse_args()

    md_path = Path(args.report_path)
    if not md_path.exists():
        raise FileNotFoundError(f"FATAL: {md_path} not found")
    text = md_path.read_text()
    title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), md_path.stem)
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "pymdownx.arithmatex"],
                             extension_configs={"pymdownx.arithmatex": {"generic": True}})
    body = embed_fragments(inline_images(body, md_path.parent), md_path.parent)
    # Paragraphs that are entirely italic (figure captions, the subtitle line) get the caption style;
    # inline emphasis inside ordinary text is left alone.
    body = re.sub(r"<p><em>(.*?)</em></p>", r'<p class="caption">\1</p>', body, flags=re.DOTALL)
    if args.style == "circuits":
        byline = [tuple(b.split("=", 1)) for b in args.byline]
        inner, css = circuits_layout(body, title, byline), CIRCUITS_CSS
    else:
        inner, css = f"<main>\n{body}\n</main>", CSS
    html = (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title}</title><style>{css}</style>{MATHJAX}</head>\n<body>\n{inner}\n</body></html>\n')
    out = md_path.with_suffix(".html")
    out.write_text(html)
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
