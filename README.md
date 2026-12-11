# AI Code Mentor

An AI-powered Python programming assistant designed for engineering students and beginner programmers.

> **Current Phase (Day 1 — Frontend & Navigation):**  
> This version implements the complete Streamlit UI, navigation, input validation, and clearly labelled sample/demo outputs.  
> **Gemini API** integration (Day 2) and **SQLite** persistent history will be added in upcoming milestones. User-submitted Python code is **never** executed.

## Features

- **Dashboard**: Overview metrics, quick-launch cards, and recent session activity.
- **Explain Code**: High-level summary, key concepts, and line-by-line Python explanation tailored by difficulty.
- **Find Errors**: Safe static syntax inspection + traceback guidance with plain-English explanations and fix previews.
- **Improve Code**: Readability, PEP 8, performance, and Pythonic improvement suggestions.
- **Generate Questions**: Topic- and difficulty-based Python practice problems with hints and sample approaches.
- **Generate Test Cases**: Normal, edge-case, and boundary test case suites (`pytest`, `unittest`, or `assert`).
- **History**: In-session activity log with filtering and search (SQLite persistence planned later).

## Folder Structure

```text
AI-Code-Mentor/
├── .streamlit/
│   └── config.toml
├── app.py
├── requirements.txt
└── README.md
```

## Setup & Run

```bash
cd AI-Code-Mentor
pip install -r requirements.txt
streamlit run app.py
```
