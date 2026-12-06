# StudyBuddy: AI Revision & Quiz Coach

Team 3 · Microland Campus Build Challenge · IIT Kanpur · 6 December 2026

A student adds notes. The app makes an AI summary, key concepts and flashcards, generates quizzes
from the notes, and tracks scores by topic over time to show which topics need more work.

## How to install and run

Needs Python 3.10+.

```
git clone https://github.com/Anshika-Si/StudyBuddy.git
cd StudyBuddy
pip install -r requirements.txt
```

Copy `.env.example` to `.env` (Windows: `copy .env.example .env`, Mac/Linux: `cp .env.example .env`)
and fill in your own key and model:

```
LLM_API_KEY=your-key-here
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=your-model-here
```

Start the app:

```
streamlit run app.py
```

It opens at http://localhost:8501. On first run the database `studybuddy.db` is created and the
3 sample notes from `data/` are loaded.

## Team

| Member | Name | GitHub username | Module owned |
| --- | --- | --- | --- |
| A | Anshika | [Anshika-Si](https://github.com/Anshika-Si) | `app.py`, `db.py` (storage), Notes Library, Progress Dashboard |
| B | Devansh | [theycallme-witty](https://github.com/theycallme-witty) | `llm.py`, Study View, Results |
| C | Rupak Ganvir | [RupakGanvir](https://github.com/RupakGanvir) | `quiz_validator.py`, Quiz Setup & Quiz |

## LLM

- Provider: Google Gemini API (OpenAI-compatible endpoint)
- Model: Gemini 3.8 Flash (set in `LLM_MODEL` in `.env`)
- Optional backup provider through `LLM_BACKUP_API_KEY`, `LLM_BACKUP_BASE_URL`, `LLM_BACKUP_MODEL`.
- Keys live only in each member's local `.env`, which is in `.gitignore`.

## How it works

- `app.py` runs first on every page: creates the database, builds the page menu and the sidebar.
- `db.py` is the only file that talks to the SQLite database (`studybuddy.db`). Notes, study
  cache, quiz attempts and scores all persist after a page refresh.
- `llm.py` calls the LLM, expects JSON, validates it, retries up to 3 times, then shows a clear
  error instead of crashing.
- `quiz_validator.py` checks every generated question (fields, type, options, answer in options,
  source sentence found in the note) before it is shown.
- Sidebar switch **"Test: simulate bad LLM output"** makes the app receive broken LLM text, to
  show the error handling in the demo.

## Screens

| # | Screen | Owner |
| --- | --- | --- |
| 1 | Notes Library: upload a .md/.txt file or paste text; list with title, subject, date; delete | A |
| 2 | Study View: AI summary, key concepts, at least 8 flip flashcards | B |
| 3 | Quiz Setup & Quiz: 5–10 questions, difficulty, MCQ or true/false, one at a time with a timer | C |
| 4 | Results: score, correct answer and explanation per question, score by topic | B |
| 5 | Progress Dashboard: attempt history, score trend chart, weak topics across attempts | A |

## Done and not done

Done:
- All 5 screens, with data saved in SQLite.
- Structured (JSON) LLM output, validated before it is shown; bad output is retried, then reported.
- Topic tag on every question; topic scores add up to the total.

Not done / known limits:
- _(Team: update this list after the final test run.)_
- Deleting all notes reloads the 3 sample notes on the next page load (follows our rule "load samples when there are no notes").
- After saving an uploaded file, the file stays in the upload box; saving again adds it twice.
- Weak topic = below 60% correct (fixed value, `WEAK_LIMIT` in `pages/5_Dashboard.py`).
