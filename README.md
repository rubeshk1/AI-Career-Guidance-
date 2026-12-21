# AI Career Guidance & Skill Gap Analyzer

A beginner-friendly full-stack web application built for college students and fresh graduates to identify suitable IT career roles, analyze skill gaps, track a learning roadmap, and get personalized career guidance using the Google Gemini API.

---

## Technology Stack

- **Frontend:** HTML, CSS, JavaScript, Bootstrap 5, Chart.js
- **Backend:** Python Flask
- **Database:** SQLite (5 simple tables, auto-created on first run)
- **AI Integration:** Google Gemini API (REST via `requests`)
- **Deployment:** Render + Gunicorn

---

## Features

1. **Student Authentication** – Secure registration, login, and logout with hashed passwords (`werkzeug.security`) and Flask sessions.
2. **Student Profile & Skill Manager** – Save education, department, programming languages, technical skills, projects, interests, and preferred career field. Add, update proficiency (`Beginner` / `Intermediate` / `Advanced`), or delete individual skills.
3. **Career Recommendation Engine** – Python weighted matching algorithm ranks 7 IT roles and highlights your **Top 3 matches**:
   - Python Developer
   - Data Analyst
   - Java Developer
   - AI/ML Engineer
   - Web Developer
   - SQL Developer
   - Software Tester
4. **Skill Gap Analyzer** – Shows existing skills, skills needing improvement (Beginner → Intermediate), and missing skills with explanations of why each skill matters + doughnut chart.
5. **Learning Roadmap** – Auto-generated from missing and Beginner skills with topics to cover, suggested mini projects, priority badges, and persistent completion checkboxes.
6. **Dashboard** – Profile summary, KPI cards, Top 3 matches, career comparison bar chart, skill gap doughnut chart, and quick roadmap checklist.
7. **AI Career Mentor Chatbot** – Uses Google Gemini API with your profile, skills, and gaps as context. If `GEMINI_API_KEY` is missing or unavailable, the app displays a friendly notice while every other feature continues working normally.

---

## Database Schema (SQLite)

Tables are created automatically when Flask starts (`database.py` → `init_db()`):

- `users` – Account info and hashed passwords
- `student_profiles` – Education, department, projects, interests, preferred career field
- `career_roles` – 7 seeded IT roles and their required skill metadata (JSON)
- `student_skills` – Individual normalized student skills with proficiency & category
- `learning_progress` – Roadmap items and completion status per user and role

---

## Project Structure

```text
AI-Career-Guidance/
│
├── app.py
├── database.py
├── requirements.txt
├── .env
├── .env.example
├── README.md
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── profile.html
│   ├── dashboard.html
│   ├── careers.html
│   ├── skill_gap.html
│   ├── roadmap.html
│   └── chatbot.html
│
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── script.js
```

---

## How to Run Locally (Simple — No Virtual Environment Needed!)

### Option 1: Double-Click (Easiest)
1. Open the `AI-Career-Guidance` folder in File Explorer.
2. Double-click **`run.bat`**.
3. Your browser will open automatically at **http://127.0.0.1:5000**.

### Option 2: Direct Terminal Command (No `venv` activation)
```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\AI-Career-Guidance
python app.py
```
Then open **http://127.0.0.1:5000** in your browser.

> **Note:** `Flask`, `Werkzeug`, and `requests` are already installed in your system Python, and `app.py` includes a built-in `.env` loader — so you do **not** need to create or activate a virtual environment.

---

### Optional: Configure Gemini API Key
Open `.env` and replace `your_gemini_api_key_here` with your key from [Google AI Studio](https://aistudio.google.com/apikey) to enable live AI chatbot replies. All other features work without it.

### Optional: Using a Virtual Environment (if moving to another PC)
If you copy this project to a fresh computer where Flask isn't installed yet:
```powershell
cd AI-Career-Guidance
pip install -r requirements.txt
python app.py
```

---

## Deploying on Render

### Step 1: Push to GitHub
Before pushing, create a `.gitignore` file containing:
```text
.env
*.db
venv/
__pycache__/
```
*(Do **not** commit your real `.env` file or API key to GitHub.)*

### Step 2: Create a Web Service on Render
1. Log in to [Render](https://render.com) and click **New + → Web Service**.
2. Connect your GitHub repository.
3. Configure:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Health Check Path:** `/health`

### Step 3: Set Environment Variables in Render
In your service's **Environment** tab, add:
| Key | Value |
|-----|-------|
| `SECRET_KEY` | A strong random secret string |
| `GEMINI_API_KEY` | Your Google Gemini API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` |
| `FLASK_DEBUG` | `false` |
| `DATABASE_PATH` | `/var/data/career_guidance.db` *(when using a Persistent Disk)* |

### Step 4: SQLite Persistent Storage Consideration (Important!)
Render's default filesystem is **ephemeral**—any SQLite `.db` file saved inside the project folder gets wiped on every redeploy or container restart.

To preserve registered students, profiles, and roadmap progress:
1. On your Render Web Service, open **Disks** and add a **Persistent Disk** (paid plans) mounted at:
   ```text
   /var/data
   ```
2. Set the environment variable:
   ```text
   DATABASE_PATH=/var/data/career_guidance.db
   ```
3. `database.py` automatically creates the directory and initializes SQLite at that path on startup.

> **Free-tier note:** If you deploy on Render's free tier without a Persistent Disk, leave `DATABASE_PATH=career_guidance.db` for demo/college-project testing, keeping in mind that data will reset when the service restarts or redeploys.

---

## Troubleshooting

- **AI Chatbot says "AI assistance is temporarily unavailable":**
  Check that `GEMINI_API_KEY` in `.env` (or Render Environment) is valid and not the placeholder value `your_gemini_api_key_here`.
- **Database reset needed during local testing:**
  Stop the server, delete `career_guidance.db`, and run `python app.py` again—tables and career roles will regenerate automatically.
