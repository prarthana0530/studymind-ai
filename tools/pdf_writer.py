"""Turn Markdown study notes into a neatly laid-out A4 PDF (uses PyMuPDF + markdown)."""
import io
import re
from datetime import date

import markdown

try:
    import pymupdf as fitz  # newer PyMuPDF
except ImportError:  # older PyMuPDF
    import fitz

PAGE = fitz.paper_rect("a4")
MARGINS = (54, 64, -54, -64)      # left, top, right, bottom (points)
NAVY = (10 / 255, 26 / 255, 92 / 255)
GREY = (0.45, 0.5, 0.6)

CSS = """
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1B2440; }
h1 { font-size: 22pt; color: #0A1A5C; margin: 0 0 2pt 0; }
p.sub { font-size: 9.5pt; color: #5B6B93; margin: 0 0 14pt 0; padding-bottom: 8pt; border-bottom: 2pt solid #2B59FF; }
h2 { font-size: 14.5pt; color: #0A1A5C; margin: 16pt 0 5pt 0; padding-left: 7pt; border-left: 4pt solid #2B59FF; }
h3 { font-size: 12pt; color: #2B59FF; margin: 12pt 0 4pt 0; }
h4 { font-size: 10.5pt; color: #0A1A5C; margin: 10pt 0 3pt 0; }
p { margin: 0 0 6pt 0; }
ul, ol { margin: 0 0 8pt 0; padding-left: 16pt; }
li { margin: 0 0 3pt 0; }
b, strong { color: #0A1A5C; }
code { font-family: monospace; font-size: 9.5pt; background-color: #EAF0FF; color: #0A1A5C; }
pre { font-family: monospace; font-size: 9pt; background-color: #EAF0FF; padding: 6pt; margin: 0 0 8pt 0; }
blockquote { margin: 0 0 8pt 0; padding: 4pt 0 4pt 10pt; border-left: 3pt solid #00C2FF; color: #35406A; }
table { border-collapse: collapse; margin: 0 0 10pt 0; width: 100%; }
th { background-color: #0A1A5C; color: #FFFFFF; padding: 4pt 6pt; text-align: left; border: 0.5pt solid #0A1A5C; }
td { padding: 4pt 6pt; border: 0.5pt solid #C9D6FF; }
hr { border: 0.5pt solid #C9D6FF; }
"""

_LIST_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s+")
_CODE = re.compile(r"(```.*?```|`[^`\n]*`)", re.DOTALL)
_TAG_LIKE = re.compile(r"<(?=[A-Za-z/!])")


def _protect_angle_brackets(md_text: str) -> str:
    """Text like <angle> would be read as an HTML tag and vanish. Escape it, except inside code."""
    parts = _CODE.split(md_text)
    for i in range(0, len(parts), 2):  # even parts are outside code
        parts[i] = _TAG_LIKE.sub("&lt;", parts[i])
    return "".join(parts)


def _prepare(md_text: str) -> str:
    """AI output sometimes puts a list right after a paragraph with no blank line,
    which Markdown would not treat as a list. Insert the missing blank line."""
    lines, out = md_text.replace("\r\n", "\n").split("\n"), []
    for i, line in enumerate(lines):
        if _LIST_ITEM.match(line) and out and out[-1].strip() and not _LIST_ITEM.match(out[-1]) and not out[-1].startswith((" ", "\t")):
            out.append("")
        out.append(line)
    return "\n".join(out)


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def notes_to_pdf(md_text: str, title: str = "Study Notes", subtitle: str = "") -> bytes:
    """Return the PDF file as bytes."""
    body = markdown.markdown(_prepare(_protect_angle_brackets(md_text)), extensions=["extra", "sane_lists", "nl2br"])
    sub = _esc(subtitle) if subtitle else ""
    html = f'<h1>{_esc(title)}</h1><p class="sub">{sub}</p>{body}'

    story = fitz.Story(html=html, user_css=CSS)
    buffer = io.BytesIO()
    writer = fitz.DocumentWriter(buffer)
    where = PAGE + MARGINS
    more = True
    while more:
        device = writer.begin_page(PAGE)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()

    # Header and footer on every page
    doc = fitz.open("pdf", buffer.getvalue())
    total = doc.page_count
    stamp = date.today().strftime("%d %b %Y")
    for number, page in enumerate(doc, 1):
        page.insert_text((MARGINS[0], 34), "StudyMind AI", fontname="hebo", fontsize=9, color=NAVY)
        page.insert_text((PAGE.width - 54 - 70, 34), stamp, fontname="helv", fontsize=8.5, color=GREY)
        page.draw_line((MARGINS[0], 40), (PAGE.width - 54, 40), color=(0.79, 0.84, 1), width=0.7)
        label = f"Page {number} of {total}"
        width = fitz.get_text_length(label, fontname="helv", fontsize=8.5)
        page.insert_text(((PAGE.width - width) / 2, PAGE.height - 34), label, fontname="helv", fontsize=8.5, color=GREY)
    return doc.tobytes(garbage=3, deflate=True)