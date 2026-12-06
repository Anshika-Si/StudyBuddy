# PROMPTS.md

Each member lists their most important prompts and one place where the AI got it wrong.

## Anshika (@Anshika-Si) - app.py, Storage (db.py), Notes Library, Progress Dashboard

AI tool used: Claude (claude.ai).

### Key prompts
1. Shared contract prompt - set the exact db.py function names, the question and attempt
   formats, the navigation keys and the rules for secrets for all 3 members, so B and C
   could build against my storage layer without waiting for it.
2. "Analyse the problem statement, the preparation guide and the data pack, then build my
   module. I am member A. Keep the code simple: I must explain every line." - produced
   app.py, db.py, the Notes Library and Dashboard pages, .gitignore, .env.example,
   requirements.txt and the sample notes.
3. Repository check: "[screenshot of the repository] It shows like this. Tell me what to do."
   - found that the pages/ and data/ folders were missing after the upload, because the
   GitHub file picker skips folders. Fixed by dragging the folders into the upload page.
4. Self-review: "Check the zip against the instructions and tell me how to defend it." -
   a rule-by-rule checklist (all rules passed) and six known limits I can explain, for
   example that deleting all notes reloads the samples, as our contract requires.

### Where the AI got it wrong
- What it suggested: the sidebar switch "Test: simulate bad LLM output" was created with
  `st.sidebar.checkbox(..., key="simulate_bad")`.
- How I noticed: testing in the browser - after ticking the switch on Notes Library, it was
  off again on the Quiz and Study View pages, so the bad-output demo would not have worked.
- Why it happened: Streamlit removes a widget's key when the user changes page.
- How I fixed it: the value is copied into our own `st.session_state["simulate_bad"]` key,
  with `st.session_state.get("simulate_bad", False)` as the starting value, so it survives
  page changes.
- How I checked: ticked the switch, moved to the Quiz and Study View pages and saw the
  warning still shown; unticked it and the warning disappeared.

## Devansh (@theycallme-witty) - llm.py, Study View, Results

_(Devansh: add your key prompts and one AI mistake you fixed, in the same format.)_

## Rupak Ganvir (@RupakGanvir) - Quiz Setup & Quiz (AI generation + validation)

### Key prompts
1. Shared contract prompt - fixed function names and data shapes for all 3 members;
   I added "type" and "source" to the question format and made save_attempt the only
   place that decides "correct".
2. "Write quiz_validator.py ... A question is kept only if: (8 numbered rules) ...
   add tests ... keep it simple, I must explain every line." - turned the business rules
   into checks the code enforces.
3. Follow-up fix: "match answer and topic ignoring case but keep the official spelling,
   accept number options, drop sources under 4 words, add tests." - fixes from my review.
4. Quiz prompt sent to the LLM: "Using ONLY the notes below ... topic must be one of the
   ## headings ... source must be one exact sentence copied from the notes ... return ONLY JSON."
5. Quiz flow: one question at a time, timer with st.fragment, go_next(expected_index) so the
   timer and the Next button can't both move forward, answers saved by position, no double submit.

### Where the AI got it wrong
- What it suggested: exact-match checks for answer and topic, number options treated as empty,
  and a 1-2 word "source" accepted as proof.
- How I noticed: testing against the real notes - "udp" vs "UDP" and "tcp vs udp" vs
  "TCP vs UDP" would wrongly drop good questions and split topic scores; "80 HTTP" proved nothing.
- How I fixed it: follow-up prompt for case-insensitive matching (keeping the note's spelling),
  numbers as text, and a 4-word minimum for sources.
- How I checked: 4 new tests (10/10 passing) and a manual run on the Networks and OS notes.
