"""Generate slides.pdf (3-page A4 landscape hackathon presentation)."""
from fpdf import FPDF

DARK_GREEN = (20, 90, 50)
BLACK = (0, 0, 0)
PAGE_WIDTH = 297
MARGIN_X = 18
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X


def new_slide(pdf, title):
    """Start a new A4 landscape page with a dark-green title and divider."""
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(*DARK_GREEN)
    pdf.cell(CONTENT_WIDTH, 12, title, new_x="LMARGIN", new_y="NEXT")

    # Thin dark-green underline below the title
    y = pdf.get_y() + 2
    pdf.set_draw_color(*DARK_GREEN)
    pdf.set_line_width(0.8)
    pdf.line(MARGIN_X, y, PAGE_WIDTH - MARGIN_X, y)
    pdf.set_y(y + 7)


def add_bullet(pdf, text):
    """Write one readable black bullet point that wraps cleanly."""
    pdf.set_font("Helvetica", "", 13.5)
    pdf.set_text_color(*BLACK)
    pdf.set_x(MARGIN_X)
    pdf.multi_cell(CONTENT_WIDTH, 7.2, f"- {text}")
    pdf.ln(3)


def build_pdf(output_path="slides.pdf"):
    """Create the 3-page presentation PDF."""
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_margins(MARGIN_X, 15, MARGIN_X)
    pdf.set_auto_page_break(False)

    # Slide 1 - What we built
    new_slide(pdf, "Slide 1 - What we built")
    add_bullet(
        pdf,
        "Students study from scattered notes. They cannot easily test themselves or see weak topics.",
    )
    add_bullet(
        pdf,
        "StudyBuddy turns notes into a summary, flashcards, and quizzes. It also tracks scores by topic.",
    )
    add_bullet(
        pdf,
        "We built all 5 screens: Notes Library, Study View, Quiz, Results, Progress Dashboard. None skipped.",
    )
    add_bullet(
        pdf,
        "Team - Anshika (@Anshika-Si): app.py, db.py, Notes Library, and Progress Dashboard.",
    )
    add_bullet(
        pdf,
        "Team - Devansh (@theycallme-witty): llm.py, Study View, and Results.",
    )
    add_bullet(
        pdf,
        "Team - Rupak Ganvir (@RupakGanvir): quiz_validator.py, Quiz Setup, and Quiz.",
    )

    # Slide 2 - How it works
    new_slide(pdf, "Slide 2 - How it works")
    add_bullet(
        pdf,
        "Built with Python, Streamlit, SQLite (a simple file database), and the openai library. "
        "Uses Google Gemini (gemini-2.5-flash-lite).",
    )
    add_bullet(
        pdf,
        "Screens read and save data through db.py, and talk to the AI through one shared helper "
        "(ask_json in llm.py).",
    )
    add_bullet(
        pdf,
        'The AI writes summaries, key concepts, and flashcards (Study View), quizzes (Quiz), '
        'and "Explain my mistake" (Results).',
    )
    add_bullet(
        pdf,
        "Students only see checked AI replies in JSON (structured data). A validator (a checker that "
        "rejects bad AI answers) checks 8+ non-empty flashcards, all quiz rules, and mistake note quotes.",
    )
    add_bullet(
        pdf,
        "If the AI breaks or hits a limit, it times out in 30s and retries up to 3 times. "
        "It sends the error back, waits 2s after API errors, or shows a clear message - plus a demo switch.",
    )
    add_bullet(
        pdf,
        "Your notes, attempts, and flashcards survive a refresh. db.py runs SQLite, save_attempt "
        "scores answers so topic totals match, and a cache (saved copy, so we don't ask the AI again) saves flashcards.",
    )

    # Slide 3 - How we used AI
    new_slide(pdf, "Slide 3 - How we used AI")
    add_bullet(
        pdf,
        "AI tools we used: Rupak used Antigravity, Anshika used Claude (claude.ai), and Devansh used Gemini flash.",
    )
    add_bullet(
        pdf,
        'Best prompts: one shared contract for all 3 members. Rupak used numbered rules and '
        '"use ONLY the notes, exact source sentence"; Devansh used an ask_json prompt '
        "(validate, retry with error, raise clear error).",
    )
    add_bullet(
        pdf,
        "Mistake caught (Rupak): the first validator matched case exactly, skipped number options, "
        "and allowed 1-2 word sources. Fixed with a follow-up prompt and 4 new tests.",
    )
    add_bullet(
        pdf,
        'Mistake caught (Anshika): the "simulate bad LLM output" switch reset on page change because '
        "Streamlit drops widget keys. Found in browser testing and fixed with our own session_state key.",
    )
    add_bullet(
        pdf,
        "Mistake caught (Devansh): the default OpenAI client waited up to 10 minutes and retried "
        "silently, freezing the app. Fixed with timeout=30 and max_retries=0.",
    )

    pdf.output(output_path)
    return pdf.page_no(), pdf.get_y()


if __name__ == "__main__":
    pages, last_y = build_pdf("slides.pdf")
    print(f"Generated slides.pdf with {pages} pages (last Y: {last_y:.1f}mm / 210mm)")
