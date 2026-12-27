"""Make the one-page pitch. Every result on it is read from the files in results/eval.

    python -m bench.pitch
    python -m bench.pitch --link https://somewhere-else.example
"""

import argparse
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from bench import publish

ROOT = Path(__file__).parent.parent
OUT = ROOT / "docs/likhit-pitch.pdf"
REPO = "https://github.com/Abhi-0703/likhit"
LIVE = "https://abhi-0703.github.io/likhit/"

INK, MUTED, AMBER, RULE, PAPER = (HexColor(c) for c in ("#1c140e", "#6b5f52", "#9a6318", "#d9d0c2", "#fbf8f2"))
WIDTH, HEIGHT = A4
MARGIN = 42
COLUMN = WIDTH - 2 * MARGIN

BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.6, leading=13.4, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8, leading=11, textColor=MUTED)
HEADING = ParagraphStyle("heading", parent=BODY, fontName="Times-Roman", fontSize=14, leading=17)


def text(canvas: Canvas, words: str, style: ParagraphStyle, x: float, top: float, width: float) -> float:
    """Draw a paragraph with its top at `top`, and return where it ends."""
    paragraph = Paragraph(words, style)
    _, height = paragraph.wrap(width, HEIGHT)
    paragraph.drawOn(canvas, x, top - height)
    return top - height


def section(canvas: Canvas, title: str, words: str, x: float, top: float, width: float) -> float:
    top = text(canvas, title, HEADING, x, top, width) - 4
    return text(canvas, words, BODY, x, top, width) - 14


def build(link: str | None = None, out: Path = OUT) -> Path:
    insurance, loans = publish.build()["unseen"]
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(out), pagesize=A4, pageCompression=1)
    canvas.setTitle("Likhit: they said it, is it in writing?")
    canvas.setFillColor(PAPER)
    canvas.rect(0, 0, WIDTH, HEIGHT, stroke=0, fill=1)

    canvas.setFillColor(INK)
    canvas.setFont("Times-Roman", 34)
    canvas.drawString(MARGIN, HEIGHT - 66, "Likhit")
    canvas.setFont("Times-Italic", 15)
    canvas.setFillColor(AMBER)
    canvas.drawString(MARGIN, HEIGHT - 88, "They said it. Is it in writing?")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8.5)
    canvas.drawRightString(WIDTH - MARGIN, HEIGHT - 62, "Sarvam Year-End Hackathon 2026")
    canvas.drawRightString(WIDTH - MARGIN, HEIGHT - 74, "Track: Save More Money")
    canvas.setStrokeColor(RULE)
    canvas.line(MARGIN, HEIGHT - 102, WIDTH - MARGIN, HEIGHT - 102)

    half = (COLUMN - 22) / 2
    top = HEIGHT - 118
    left = section(canvas, "The problem",
                   "People sign financial agreements because of what a salesperson <b>says</b>, but only what is "
                   "<b>written</b> counts. The talk is in Hindi and English, across a table. The terms are pages of "
                   "English nobody reads there.", MARGIN, top, half)
    right = section(canvas, "Savitri, 62 (a made-up case)",
                    "Her bank offers a plan “just like an FD” with “12% guaranteed every year”. "
                    "The policy it hands her guarantees Rs.&nbsp;5,25,000 back after 15 years on Rs.&nbsp;5,00,000 paid in: "
                    "about <b>0.38% a year</b>.", MARGIN + half + 22, top, half)
    top = min(left, right) - 2

    shot_height = COLUMN * 9 / 16 * 0.86
    canvas.drawImage(str(ROOT / "docs/screenshots/case-12-percent.jpg"), MARGIN + COLUMN * 0.07,
                     top - shot_height, COLUMN * 0.86, shot_height)
    top -= shot_height + 7
    top = text(canvas, "Each promise, with its exact words, beside the exact clause.", SMALL, MARGIN, top, COLUMN) - 14

    left = section(canvas, "What it does",
                   "It takes the recording and the document and marks each promise <b>written</b>, "
                   "<b>contradicted</b>, <b>not found</b> or <b>unclear</b>. Numbers are settled by plain code. "
                   "It gives the question to ask before signing, and a complaint draft after. "
                   "Recording, memory or live; English or Hindi.", MARGIN, top, half)
    right = section(canvas, "Who it is for",
                    "The buyer, before or after signing. Later, a bank that wants to catch mis-selling in its own "
                    "branches: one API call takes a recording and a document and returns the findings.",
                    MARGIN + half + 22, top, half)
    top = min(left, right)

    top = section(
        canvas, "Results on conversations it had not seen",
        f"<b>Insurance</b> ({insurance['cases']} conversations): right verdict on {insurance['claims_correct']} of "
        f"{insurance['claims']} promises; of {insurance['said_contradicted']} “contradicted” verdicts, "
        f"{insurance['false_contradicted']} were wrong.<br/>"
        f"<b>Loans</b> ({loans['cases']} conversations): {loans['claims_correct']} of {loans['claims']}; "
        f"{loans['false_contradicted']} of {loans['said_contradicted']} “contradicted” verdicts were wrong.<br/>"
        "<font color='#6b5f52'>We wrote the conversations and voiced them by computer, with nobody talking over anybody. "
        "Real conversations will be harder. It has not been tested on real sales calls.</font>",
        MARGIN, top, COLUMN)

    top = section(canvas, "Built with Sarvam",
                  "Saaras (batch and realtime), Document AI, Sarvam 105B, Sarvam Prism, Dictate, Bulbul and "
                  "Token Factory.", MARGIN, top, COLUMN)

    try_it = (f"<a href='{link}' color='#9a6318'><u>{link}</u></a>: open it, press “Hear the promise”, "
              "then take the short tour. No login." if link else
              "Clone the code and run <font face='Courier'>python3 -m http.server --directory web</font>: "
              "no key, no login.")
    top = section(canvas, "Try it in two minutes",
                  f"{try_it}<br/>Code: <a href='{REPO}' color='#9a6318'><u>{REPO}</u></a>", MARGIN, top, COLUMN)

    if top < 40:
        raise ValueError("The pitch no longer fits on one page.")
    text(canvas, "Not legal or financial advice. All people, companies and documents shown are fictional.",
         SMALL, MARGIN, 34, COLUMN)
    canvas.save()
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Make the one-page pitch PDF.")
    parser.add_argument("--link", default=LIVE, help="address of the live demo")
    print(f"Saved {build(parser.parse_args().link)}")


if __name__ == "__main__":
    main()
