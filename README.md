# AdaptQuiz — Local Study Quiz App

## Start on Windows (PowerShell)

Open this folder in VS Code, then run each command separately:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks activation, skip the activation command and use:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed in the terminal, usually http://localhost:8501.

## Features
- Import selectable-text PDF study notes.
- Generate a diagnostic multiple-choice quiz.
- Keep options neutral: no answer is marked or revealed before submission.
- Review selected and correct answers only after submission.
- Identify topics to revisit and create an adaptive follow-up round.
- Compare performance between rounds.

## Notes
This is an offline, rule-based prototype. It does not use an online LLM, OpenAI, or Anthropic. Questions are assembled from sentences and key terms in the uploaded PDF, so review them for quality. Image-only scanned PDFs are not supported.
