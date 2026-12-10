# StudentMate – Student Productivity Website

Built with Python Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Student dashboard
- Task planner (add, complete, delete tasks)
- Notes library (save and delete notes)
- Weekly class timetable
- GPA calculator (4.0 grade-point scale)
- Study Buddy chat (built-in helper; optional Gemini API)

## Run in PyCharm on Windows
1. Extract the ZIP.
2. In PyCharm click **Open** and select the `StudentMate_Flask` folder (the one containing `app.py` and `requirements.txt`).
3. Open Terminal in PyCharm. Check that the terminal path ends with `StudentMate_Flask`.
4. Create a virtual environment if needed: `py -m venv .venv`
5. Activate: `.venv\\Scripts\\activate`
6. Install: `python -m pip install -r requirements.txt`
7. Run: `python app.py`
8. Open: `http://127.0.0.1:5000`

## Optional Gemini AI
The Study Buddy works in built-in helper mode without an API key. To use Gemini, copy `.env.example` to `.env`, add your own key after `GEMINI_API_KEY=`, save, and restart the app. Keep your API key private and never upload `.env` to GitHub.

The GPA calculator assumes a 4.0 scale; confirm your university's grading policy. This is an educational local project, not a production multi-user service.
