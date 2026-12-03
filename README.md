# StudyWise AI — Advanced Student Study Planner

A local-first, software-only Python project built with Streamlit and SQLite.

## Features
- Attractive responsive dark dashboard and student profile
- SQLite persistence: your data remains after restarting the app
- Subject and syllabus/topic management
- Topic completion and confidence tracking
- Explainable adaptive priority engine using confidence gaps, difficulty, importance, urgency and backlog
- Daily study block recommendations
- Task board with deadlines and completion tracking
- Study-session log with focus quality
- Assessment records, performance trend and subject-level averages
- Data-aware learning coach for priorities, weak topics, study plans and performance
- CSV data backup bundled as a ZIP

## Important AI transparency
The planner and coach are an explainable rule-based intelligent agent. They use the student's saved data to rank needs and recommend actions. This version does **not** claim to contain a trained machine-learning prediction model or a generative AI chatbot. Assessment analytics show recorded results, not guaranteed future marks.

## Requirements
- Python 3.10 or newer
- Windows, macOS or Linux
- Internet connection only for initial package installation and optional Google Fonts

## Windows PowerShell setup
Open PowerShell in the folder containing `app.py` and `requirements.txt`:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Project structure
```text
StudyWise_AI_Advanced/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── data/                 # SQLite database is created here on first run
├── screenshots/          # Add project screenshots here
└── report/               # Add your project report here
```

## Suggested demo sequence
1. Add 3–4 subjects with different difficulty and importance ratings.
2. Add several syllabus topics and vary their confidence levels.
3. Mark some topics completed and leave others pending.
4. Generate the adaptive plan and explain why the top-ranked subject is prioritized.
5. Add tasks and log study sessions.
6. Record assessments and inspect the performance trend.
7. Ask the coach which subject to study first and what topics are weak.

## Academic project note
Explain the priority formula in your viva and demonstrate how changing topic confidence, subject difficulty or backlog changes the recommendations. Do not describe the rule-based agent as a trained ML model.
