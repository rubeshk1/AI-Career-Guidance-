"""
app.py
------
Main Flask application for AI Career Guidance & Skill Gap Analyzer.

Features:
  - Student registration, login, and logout with hashed passwords
  - Student profile & skill proficiency CRUD stored in SQLite
  - Python-based career matching across 7 IT career roles
  - Detailed skill gap analysis (existing, needs improvement, missing)
  - Personalized learning roadmap with progress tracking
  - Dashboard with summary cards and Chart.js visualizations
  - Google Gemini API career chatbot with graceful fallback
"""

from functools import wraps
import json
import os
import re
from datetime import datetime

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
import requests
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection, init_db

# ---------------------------------------------------------------------------
# Environment Configuration
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_env_file(filepath):
    """Load key=value pairs from a .env file without requiring extra setup."""
    try:
        from dotenv import load_dotenv

        load_dotenv(filepath)
        return
    except ImportError:
        pass

    if not os.path.exists(filepath):
        return

    with open(filepath, "r", encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


load_env_file(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "dev-change-this-secret-key-in-production"
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Automatically create SQLite database, tables, and seed career roles on startup
init_db()

# ---------------------------------------------------------------------------
# Constants & Helper Utilities
# ---------------------------------------------------------------------------
PRIORITY_WEIGHTS = {"High": 3, "Medium": 2, "Low": 1}
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
PROFICIENCY_LEVELS = ["Beginner", "Intermediate", "Advanced"]
PROFICIENCY_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}
EDUCATION_OPTIONS = [
    "B.Sc. IT",
    "B.Sc. Computer Science",
    "BCA",
    "B.Tech / B.E. (CS/IT)",
    "M.Sc. IT / CS",
    "MCA",
    "Diploma in IT/CS",
    "Other",
]
CAREER_FIELD_OPTIONS = [
    "Python Developer",
    "Data Analyst",
    "Java Developer",
    "AI/ML Engineer",
    "Web Developer",
    "SQL Developer",
    "Software Tester",
    "Not Sure Yet",
]

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def login_required(view_func):
    """Redirect unauthenticated visitors to the login page."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped_view


def parse_skill_list(raw_text):
    """Split comma/newline/semicolon separated skills into a clean unique list."""
    if not raw_text:
        return []
    parts = re.split(r"[,;\n]+", raw_text)
    cleaned = []
    seen = set()
    for part in parts:
        skill = " ".join(part.strip().split())
        if skill and skill.lower() not in seen:
            seen.add(skill.lower())
            cleaned.append(skill[:60])
    return cleaned


def is_gemini_configured():
    """Return True if a non-placeholder GEMINI_API_KEY is available."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False
    placeholder_values = {
        "your_gemini_api_key_here",
        "your-api-key-here",
        "replace_me",
        "changeme",
    }
    return api_key.lower() not in placeholder_values


def get_current_user_and_profile(user_id):
    """Fetch user row, profile row, and student skills list from SQLite."""
    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, full_name, email, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    profile = conn.execute(
        "SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    skills = conn.execute(
        """
        SELECT id, skill_name, proficiency, category
        FROM student_skills
        WHERE user_id = ?
        ORDER BY category, skill_name COLLATE NOCASE
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    return user, profile, skills


def sync_skills_from_profile(conn, user_id, tech_skills_text, prog_langs_text):
    """Insert new skills from profile text inputs while keeping chosen proficiencies."""
    pairs = [
        (skill, "Programming") for skill in parse_skill_list(prog_langs_text)
    ] + [(skill, "Technical") for skill in parse_skill_list(tech_skills_text)]

    existing_rows = conn.execute(
        "SELECT id, skill_name FROM student_skills WHERE user_id = ?", (user_id,)
    ).fetchall()
    existing_map = {row["skill_name"].lower(): row["id"] for row in existing_rows}

    for skill_name, category in pairs:
        key = skill_name.lower()
        if key not in existing_map:
            conn.execute(
                """
                INSERT INTO student_skills (user_id, skill_name, proficiency, category)
                VALUES (?, ?, 'Intermediate', ?)
                """,
                (user_id, skill_name, category),
            )
            existing_map[key] = True


def _find_matching_student_skill(req_skill, student_skill_map):
    """Return the highest-proficiency student skill matching a required skill or alias."""
    candidates = [req_skill["name"].lower()] + [
        alias.lower() for alias in req_skill.get("aliases", [])
    ]
    best_match = None
    best_rank = 0

    for candidate in candidates:
        if candidate in student_skill_map:
            row = student_skill_map[candidate]
            rank = PROFICIENCY_RANK.get(row["proficiency"], 2)
            if rank > best_rank:
                best_rank = rank
                best_match = row

    # Lightweight partial match for multi-word tags like "Python 3" or "Core Java"
    if best_match is None:
        for student_key, row in student_skill_map.items():
            for candidate in candidates:
                if len(candidate) >= 3 and re.search(
                    rf"\b{re.escape(candidate)}\b", student_key
                ):
                    rank = PROFICIENCY_RANK.get(row["proficiency"], 2)
                    if rank > best_rank:
                        best_rank = rank
                        best_match = row

    return best_match


def analyze_career_matches(user_id):
    """Compare student skills against all 7 IT career roles using Python logic.

    Scoring:
      - Intermediate / Advanced skill match = 100% credit (Existing)
      - Beginner skill match                =  60% credit (Needs Improvement)
      - Skill not present                   =   0% credit (Missing)
      - Priority weights: High=3, Medium=2, Low=1
      - Small bonus (up to +5%) when preferred career field/interests align
    """
    conn = get_db_connection()
    profile = conn.execute(
        "SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    student_skill_rows = conn.execute(
        "SELECT id, skill_name, proficiency, category FROM student_skills WHERE user_id = ?",
        (user_id,),
    ).fetchall()
    roles = conn.execute(
        "SELECT id, role_name, description, required_skills, salary_range, avg_demand FROM career_roles ORDER BY id"
    ).fetchall()
    conn.close()

    student_skill_map = {
        row["skill_name"].strip().lower(): dict(row) for row in student_skill_rows
    }

    preferred_field = (
        profile["preferred_career_field"].strip().lower()
        if profile and profile["preferred_career_field"]
        else ""
    )
    interests_text = (
        profile["interests"].strip().lower() if profile and profile["interests"] else ""
    )

    results = []
    for role in roles:
        required_skills = json.loads(role["required_skills"])
        existing_skills = []
        needs_improvement = []
        missing_skills = []

        total_weight = 0.0
        earned_weight = 0.0

        for req in required_skills:
            priority = req.get("priority", "Medium")
            weight = PRIORITY_WEIGHTS.get(priority, 2)
            total_weight += weight

            matched = _find_matching_student_skill(req, student_skill_map)
            if matched:
                proficiency = matched["proficiency"]
                item = {
                    "name": req["name"],
                    "student_skill": matched["skill_name"],
                    "proficiency": proficiency,
                    "priority": priority,
                    "importance": req["importance"],
                    "topics": req["topics"],
                    "mini_project": req["mini_project"],
                }
                if proficiency == "Beginner":
                    earned_weight += weight * 0.6
                    item["improvement_tip"] = (
                        f"You know the basics via {matched['skill_name']}. "
                        f"Practice: {req['topics']} to reach Intermediate level."
                    )
                    needs_improvement.append(item)
                else:
                    earned_weight += weight * 1.0
                    existing_skills.append(item)
            else:
                missing_skills.append(
                    {
                        "name": req["name"],
                        "priority": priority,
                        "importance": req["importance"],
                        "topics": req["topics"],
                        "mini_project": req["mini_project"],
                    }
                )

        # Base weighted match percentage
        base_score = (earned_weight / total_weight * 100.0) if total_weight > 0 else 0.0

        # Small alignment bonus (max +5%) for student's goal & interests
        bonus = 0.0
        role_lower = role["role_name"].lower()
        if preferred_field and preferred_field != "not sure yet":
            if preferred_field == role_lower or preferred_field in role_lower:
                bonus += 4.0

        if interests_text:
            role_keywords = [
                w for w in re.split(r"[\s/]+", role_lower) if len(w) >= 3 and w != "developer"
            ]
            if any(kw in interests_text for kw in role_keywords):
                bonus += 2.0

        bonus = min(bonus, 5.0)
        final_score = round(min(100.0, base_score + bonus))

        # Sort missing & improving skills by priority (High -> Medium -> Low)
        missing_skills.sort(key=lambda s: PRIORITY_ORDER.get(s["priority"], 2))
        needs_improvement.sort(key=lambda s: PRIORITY_ORDER.get(s["priority"], 2))

        results.append(
            {
                "id": role["id"],
                "role_name": role["role_name"],
                "description": role["description"],
                "salary_range": role["salary_range"],
                "avg_demand": role["avg_demand"],
                "match_percent": final_score,
                "base_skill_percent": round(base_score),
                "interest_bonus": bonus > 0,
                "total_required": len(required_skills),
                "existing_skills": existing_skills,
                "needs_improvement": needs_improvement,
                "missing_skills": missing_skills,
            }
        )

    results.sort(
        key=lambda r: (
            r["match_percent"],
            len(r["existing_skills"]),
            r["base_skill_percent"],
        ),
        reverse=True,
    )
    return results


def sync_roadmap_items(user_id, role_analyses, target_role_name=None):
    """Ensure learning_progress contains roadmap items for top 3 (or chosen) roles.

    Preserves existing completion checkboxes so student progress is never lost.
    """
    conn = get_db_connection()
    roles_to_sync = (
        [r for r in role_analyses if r["role_name"] == target_role_name]
        if target_role_name
        else role_analyses[:3]
    )

    inserted_count = 0
    for role in roles_to_sync:
        actionable_skills = role["missing_skills"] + role["needs_improvement"]
        for skill in actionable_skills:
            cursor = conn.execute(
                """
                INSERT INTO learning_progress
                    (user_id, role_name, skill_name, topics, mini_project, priority, is_completed)
                VALUES (?, ?, ?, ?, ?, ?, 0)
                ON CONFLICT(user_id, role_name, skill_name) DO UPDATE SET
                    topics = excluded.topics,
                    mini_project = excluded.mini_project,
                    priority = excluded.priority
                """,
                (
                    user_id,
                    role["role_name"],
                    skill["name"],
                    skill["topics"],
                    skill["mini_project"],
                    skill["priority"],
                ),
            )
            if cursor.rowcount == 1:
                inserted_count += 1

    conn.commit()
    conn.close()
    return inserted_count


def get_roadmap_summary(user_id, role_name=None):
    """Fetch learning roadmap items and overall completion statistics."""
    conn = get_db_connection()
    if role_name:
        items = conn.execute(
            """
            SELECT * FROM learning_progress
            WHERE user_id = ? AND role_name = ?
            ORDER BY
                is_completed ASC,
                CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END,
                skill_name COLLATE NOCASE
            """,
            (user_id, role_name),
        ).fetchall()
    else:
        items = conn.execute(
            """
            SELECT * FROM learning_progress
            WHERE user_id = ?
            ORDER BY
                role_name,
                is_completed ASC,
                CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END,
                skill_name COLLATE NOCASE
            """,
            (user_id,),
        ).fetchall()
    conn.close()

    total = len(items)
    completed = sum(1 for item in items if item["is_completed"] == 1)
    percent = round((completed / total) * 100) if total > 0 else 0
    return {
        "items": [dict(i) for i in items],
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "percent": percent,
    }


def ask_gemini_career_coach(question, profile, skills, top_roles):
    """Send a personalized prompt to Google Gemini API using REST.

    Returns (reply_text, error_message).
    """
    if not is_gemini_configured():
        return (
            None,
            "AI assistance is temporarily unavailable because the Gemini API key is "
            "not configured. You can still use Career Recommendations, Skill Gap "
            "Analysis, and your Learning Roadmap normally.",
        )

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    # Build concise personalized context for Gemini
    if profile:
        profile_summary = (
            f"Name: {profile['name']}\n"
            f"Education: {profile['education']} ({profile['department']})\n"
            f"Projects: {profile['projects'] or 'Not specified yet'}\n"
            f"Interests: {profile['interests'] or 'Not specified yet'}\n"
            f"Preferred Career Field: {profile['preferred_career_field'] or 'Not sure yet'}"
        )
    else:
        profile_summary = "Profile not filled yet."

    skill_summary = (
        ", ".join(f"{s['skill_name']} ({s['proficiency']})" for s in skills)
        if skills
        else "No skills added yet."
    )

    roles_summary_lines = []
    for role in top_roles:
        missing = ", ".join(s["name"] for s in role["missing_skills"][:5]) or "None"
        improving = ", ".join(s["name"] for s in role["needs_improvement"][:4]) or "None"
        roles_summary_lines.append(
            f"- {role['role_name']}: {role['match_percent']}% match | "
            f"Missing: {missing} | Needs Improvement: {improving}"
        )
    roles_summary = "\n".join(roles_summary_lines) or "No role matches yet."

    prompt = (
        "You are a friendly, practical IT career mentor for college students and fresh graduates "
        "(especially B.Sc. IT / CS / BCA students). Keep your answer clear, encouraging, structured "
        "with short headings or bullet points, and easy to act on (under 280 words).\n\n"
        f"Student Profile:\n{profile_summary}\n\n"
        f"Current Skills:\n{skill_summary}\n\n"
        f"Top Career Recommendations & Skill Gaps:\n{roles_summary}\n\n"
        f"Student's Question: {question}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 700},
    }

    try:
        response = requests.post(
            endpoint,
            params={"key": api_key},
            json=payload,
            timeout=25,
        )
        if response.status_code != 200:
            app.logger.warning(
                "Gemini API error (%s): %s", response.status_code, response.text[:300]
            )
            return (
                None,
                "AI assistance is temporarily unavailable right now (service returned an error). "
                "Please verify your GEMINI_API_KEY and try again later.",
            )

        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return (
                None,
                "AI assistance could not generate a response for that question. Please try rephrasing it.",
            )

        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts).strip()
        if not text:
            return (
                None,
                "AI assistance returned an empty response. Please try again.",
            )
        return text, None

    except requests.exceptions.Timeout:
        return (
            None,
            "AI assistance timed out while waiting for a response. Please try again in a moment.",
        )
    except requests.exceptions.RequestException as exc:
        app.logger.warning("Gemini network exception: %s", exc)
        return (
            None,
            "AI assistance is temporarily unavailable because the Gemini service could not be reached. "
            "All other app features remain available.",
        )


@app.context_processor
def inject_globals():
    """Make current year and AI availability status accessible in every template."""
    return {
        "current_year": datetime.now().year,
        "logged_in": "user_id" in session,
        "current_user_name": session.get("user_name", ""),
        "ai_configured": is_gemini_configured(),
    }


# ---------------------------------------------------------------------------
# Public Routes (Home, Register, Login, Logout, Health)
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    """Simple health check endpoint for Render monitoring."""
    return jsonify({"status": "ok", "ai_configured": is_gemini_configured()})


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        full_name = " ".join(request.form.get("full_name", "").strip().split())
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if len(full_name) < 2:
            errors.append("Please enter your full name (at least 2 characters).")
        if not EMAIL_REGEX.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "register.html", form_data={"full_name": full_name, "email": email}
            )

        conn = get_db_connection()
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()
        if existing:
            conn.close()
            flash("An account with this email already exists. Please log in.", "warning")
            return redirect(url_for("login"))

        password_hash = generate_password_hash(password)
        cursor = conn.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
            (full_name, email, password_hash),
        )
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()

        session["user_id"] = user_id
        session["user_name"] = full_name
        flash(
            "Registration successful! Please complete your student profile to get personalized career recommendations.",
            "success",
        )
        return redirect(url_for("profile"))

    return render_template("register.html", form_data={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both your email and password.", "danger")
            return render_template("login.html", email=email)

        conn = get_db_connection()
        user = conn.execute(
            "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password. Please try again.", "danger")
        return render_template("login.html", email=email)

    return render_template("login.html", email="")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Student Profile & Skills CRUD
# ---------------------------------------------------------------------------
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = session["user_id"]

    if request.method == "POST":
        name = " ".join(request.form.get("name", "").strip().split())
        education = request.form.get("education", "").strip()
        department = request.form.get("department", "").strip()
        technical_skills = request.form.get("technical_skills", "").strip()
        programming_languages = request.form.get("programming_languages", "").strip()
        projects = request.form.get("projects", "").strip()
        interests = request.form.get("interests", "").strip()
        preferred_career_field = request.form.get("preferred_career_field", "").strip()

        if not name or not education or not department:
            flash("Name, Education, and Department are required fields.", "danger")
            return redirect(url_for("profile"))

        conn = get_db_connection()
        existing_profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()

        if existing_profile:
            conn.execute(
                """
                UPDATE student_profiles SET
                    name = ?,
                    education = ?,
                    department = ?,
                    technical_skills = ?,
                    programming_languages = ?,
                    projects = ?,
                    interests = ?,
                    preferred_career_field = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                (
                    name,
                    education,
                    department,
                    technical_skills,
                    programming_languages,
                    projects,
                    interests,
                    preferred_career_field,
                    user_id,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO student_profiles (
                    user_id, name, education, department,
                    technical_skills, programming_languages,
                    projects, interests, preferred_career_field
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    name,
                    education,
                    department,
                    technical_skills,
                    programming_languages,
                    projects,
                    interests,
                    preferred_career_field,
                ),
            )

        # Keep user display name aligned
        conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (name, user_id))
        session["user_name"] = name

        # Sync new skills into student_skills without erasing user proficiency edits
        sync_skills_from_profile(conn, user_id, technical_skills, programming_languages)
        conn.commit()
        conn.close()

        # Refresh learning roadmap for the newly calculated top 3 roles
        analyses = analyze_career_matches(user_id)
        sync_roadmap_items(user_id, analyses)

        flash(
            "Profile saved! Your career recommendations and learning roadmap have been updated.",
            "success",
        )
        return redirect(url_for("dashboard"))

    user, student_profile, student_skills = get_current_user_and_profile(user_id)
    return render_template(
        "profile.html",
        user=user,
        profile=student_profile,
        skills=student_skills,
        education_options=EDUCATION_OPTIONS,
        career_field_options=CAREER_FIELD_OPTIONS,
        proficiency_levels=PROFICIENCY_LEVELS,
    )


@app.route("/skills/add", methods=["POST"])
@login_required
def add_skill():
    user_id = session["user_id"]
    skill_name = " ".join(request.form.get("skill_name", "").strip().split())[:60]
    proficiency = request.form.get("proficiency", "Intermediate").strip()
    category = request.form.get("category", "Technical").strip()

    if not skill_name:
        flash("Please enter a skill name.", "danger")
        return redirect(url_for("profile"))
    if proficiency not in PROFICIENCY_LEVELS:
        proficiency = "Intermediate"
    if category not in {"Technical", "Programming", "Interest"}:
        category = "Technical"

    conn = get_db_connection()
    existing = conn.execute(
        "SELECT id FROM student_skills WHERE user_id = ? AND LOWER(skill_name) = LOWER(?)",
        (user_id, skill_name),
    ).fetchone()

    if existing:
        conn.execute(
            "UPDATE student_skills SET proficiency = ?, category = ? WHERE id = ? AND user_id = ?",
            (proficiency, category, existing["id"], user_id),
        )
        flash(f"Updated '{skill_name}' to {proficiency}.", "success")
    else:
        conn.execute(
            "INSERT INTO student_skills (user_id, skill_name, proficiency, category) VALUES (?, ?, ?, ?)",
            (user_id, skill_name, proficiency, category),
        )
        flash(f"Added skill '{skill_name}' ({proficiency}).", "success")
    conn.commit()
    conn.close()

    analyses = analyze_career_matches(user_id)
    sync_roadmap_items(user_id, analyses)
    return redirect(url_for("profile") + "#skills-manager")


@app.route("/skills/update/<int:skill_id>", methods=["POST"])
@login_required
def update_skill(skill_id):
    user_id = session["user_id"]
    proficiency = request.form.get("proficiency", "Intermediate").strip()
    if proficiency not in PROFICIENCY_LEVELS:
        flash("Invalid proficiency level selected.", "danger")
        return redirect(url_for("profile") + "#skills-manager")

    conn = get_db_connection()
    conn.execute(
        "UPDATE student_skills SET proficiency = ? WHERE id = ? AND user_id = ?",
        (proficiency, skill_id, user_id),
    )
    conn.commit()
    conn.close()

    analyses = analyze_career_matches(user_id)
    sync_roadmap_items(user_id, analyses)
    flash("Skill proficiency updated.", "success")
    return redirect(url_for("profile") + "#skills-manager")


@app.route("/skills/delete/<int:skill_id>", methods=["POST"])
@login_required
def delete_skill(skill_id):
    user_id = session["user_id"]
    conn = get_db_connection()
    row = conn.execute(
        "SELECT skill_name FROM student_skills WHERE id = ? AND user_id = ?",
        (skill_id, user_id),
    ).fetchone()
    if row:
        conn.execute(
            "DELETE FROM student_skills WHERE id = ? AND user_id = ?",
            (skill_id, user_id),
        )
        conn.commit()
        flash(f"Removed '{row['skill_name']}' from your skills.", "info")
    conn.close()
    return redirect(url_for("profile") + "#skills-manager")


# ---------------------------------------------------------------------------
# Core Application Pages (Dashboard, Careers, Skill Gap, Roadmap, Chatbot)
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    user, student_profile, student_skills = get_current_user_and_profile(user_id)
    all_matches = analyze_career_matches(user_id)
    top_roles = all_matches[:3]
    primary_role = top_roles[0] if top_roles else None

    # Auto-populate roadmap items on first visit after profile creation
    roadmap = get_roadmap_summary(user_id)
    if student_skills and roadmap["total"] == 0 and top_roles:
        sync_roadmap_items(user_id, all_matches)
        roadmap = get_roadmap_summary(user_id)

    primary_roadmap = (
        get_roadmap_summary(user_id, primary_role["role_name"])
        if primary_role
        else {"items": [], "total": 0, "completed": 0, "pending": 0, "percent": 0}
    )

    chart_data = {
        "roleLabels": [r["role_name"] for r in all_matches],
        "roleScores": [r["match_percent"] for r in all_matches],
        "existingCount": len(primary_role["existing_skills"]) if primary_role else 0,
        "improvingCount": len(primary_role["needs_improvement"]) if primary_role else 0,
        "missingCount": len(primary_role["missing_skills"]) if primary_role else 0,
    }

    return render_template(
        "dashboard.html",
        user=user,
        profile=student_profile,
        skills=student_skills,
        top_roles=top_roles,
        primary_role=primary_role,
        roadmap=roadmap,
        primary_roadmap=primary_roadmap,
        chart_data=chart_data,
    )


@app.route("/careers")
@login_required
def careers():
    user_id = session["user_id"]
    _, student_profile, student_skills = get_current_user_and_profile(user_id)
    all_matches = analyze_career_matches(user_id)
    top_roles = all_matches[:3]
    other_roles = all_matches[3:]

    return render_template(
        "careers.html",
        profile=student_profile,
        skills_count=len(student_skills),
        top_roles=top_roles,
        other_roles=other_roles,
        all_roles=all_matches,
    )


@app.route("/skill-gap")
@login_required
def skill_gap():
    user_id = session["user_id"]
    _, student_profile, student_skills = get_current_user_and_profile(user_id)
    all_matches = analyze_career_matches(user_id)
    top_roles = all_matches[:3]

    requested_role_name = request.args.get("role", "").strip()
    selected_role = next(
        (r for r in all_matches if r["role_name"].lower() == requested_role_name.lower()),
        top_roles[0] if top_roles else None,
    )

    chart_data = {
        "existing": len(selected_role["existing_skills"]) if selected_role else 0,
        "improving": len(selected_role["needs_improvement"]) if selected_role else 0,
        "missing": len(selected_role["missing_skills"]) if selected_role else 0,
        "roleName": selected_role["role_name"] if selected_role else "",
    }

    return render_template(
        "skill_gap.html",
        profile=student_profile,
        skills_count=len(student_skills),
        top_roles=top_roles,
        all_roles=all_matches,
        selected_role=selected_role,
        chart_data=chart_data,
    )


@app.route("/roadmap")
@login_required
def roadmap():
    user_id = session["user_id"]
    _, student_profile, student_skills = get_current_user_and_profile(user_id)
    all_matches = analyze_career_matches(user_id)
    top_roles = all_matches[:3]

    # Sync top 3 roadmap items if empty
    current_all = get_roadmap_summary(user_id)
    if current_all["total"] == 0 and top_roles:
        sync_roadmap_items(user_id, all_matches)

    selected_role_name = request.args.get("role", "").strip()
    valid_role_names = {r["role_name"] for r in all_matches}
    if selected_role_name not in valid_role_names:
        selected_role_name = top_roles[0]["role_name"] if top_roles else ""

    # Ensure items exist if the user picks a role outside top 3
    role_roadmap = get_roadmap_summary(user_id, selected_role_name)
    if selected_role_name and role_roadmap["total"] == 0:
        sync_roadmap_items(user_id, all_matches, target_role_name=selected_role_name)
        role_roadmap = get_roadmap_summary(user_id, selected_role_name)

    overall_roadmap = get_roadmap_summary(user_id)
    return render_template(
        "roadmap.html",
        profile=student_profile,
        skills_count=len(student_skills),
        top_roles=top_roles,
        all_roles=all_matches,
        selected_role_name=selected_role_name,
        roadmap=role_roadmap,
        overall=overall_roadmap,
    )


@app.route("/roadmap/sync", methods=["POST"])
@login_required
def sync_roadmap():
    user_id = session["user_id"]
    role_name = request.form.get("role_name", "").strip() or None
    all_matches = analyze_career_matches(user_id)
    sync_roadmap_items(user_id, all_matches, target_role_name=role_name)
    flash("Learning roadmap synced with your latest skill gaps!", "success")
    if role_name:
        return redirect(url_for("roadmap", role=role_name))
    return redirect(url_for("roadmap"))


@app.route("/roadmap/toggle/<int:item_id>", methods=["POST"])
@login_required
def toggle_roadmap_item(item_id):
    user_id = session["user_id"]
    wants_json = (
        request.is_json
        or "application/json" in request.headers.get("Accept", "")
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
    )

    conn = get_db_connection()
    item = conn.execute(
        "SELECT id, role_name, is_completed FROM learning_progress WHERE id = ? AND user_id = ?",
        (item_id, user_id),
    ).fetchone()

    if not item:
        conn.close()
        if wants_json:
            return jsonify({"error": "Roadmap item not found."}), 404
        flash("Roadmap item not found.", "danger")
        return redirect(url_for("roadmap"))

    json_body = request.get_json(silent=True) if request.is_json else None
    if isinstance(json_body, dict) and "is_completed" in json_body:
        new_status = 1 if json_body["is_completed"] else 0
    else:
        new_status = 0 if item["is_completed"] == 1 else 1

    conn.execute(
        """
        UPDATE learning_progress
        SET is_completed = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
        """,
        (new_status, item_id, user_id),
    )
    conn.commit()
    conn.close()

    if wants_json:
        role_summary = get_roadmap_summary(user_id, item["role_name"])
        overall_summary = get_roadmap_summary(user_id)
        return jsonify(
            {
                "id": item_id,
                "is_completed": bool(new_status),
                "role_completed": role_summary["completed"],
                "role_total": role_summary["total"],
                "role_percent": role_summary["percent"],
                "overall_completed": overall_summary["completed"],
                "overall_total": overall_summary["total"],
                "overall_percent": overall_summary["percent"],
            }
        )

    return redirect(url_for("roadmap", role=item["role_name"]))


# ---------------------------------------------------------------------------
# AI Career Guidance Chatbot (Google Gemini API)
# ---------------------------------------------------------------------------
@app.route("/chatbot", methods=["GET", "POST"])
@login_required
def chatbot():
    user_id = session["user_id"]
    _, student_profile, student_skills = get_current_user_and_profile(user_id)
    top_roles = analyze_career_matches(user_id)[:3]

    history = session.get("chat_history", [])

    if request.method == "POST":
        question = request.form.get("question", "").strip()
        if not question:
            flash("Please type a career question before sending.", "warning")
        else:
            reply, error = ask_gemini_career_coach(
                question, student_profile, student_skills, top_roles
            )
            if error:
                flash(error, "warning")
            else:
                history.append({"role": "user", "text": question})
                history.append({"role": "assistant", "text": reply})
                # Keep session cookie small and fast
                session["chat_history"] = history[-10:]
                session.modified = True
            return redirect(url_for("chatbot"))

    sample_questions = [
        "Which IT career is suitable for me?",
        "What skills should I learn next?",
        "How can I prepare for a Python developer job?",
        "What projects should I build?",
    ]

    return render_template(
        "chatbot.html",
        profile=student_profile,
        top_roles=top_roles,
        skills=student_skills,
        chat_history=history,
        sample_questions=sample_questions,
    )


@app.route("/chatbot/ask", methods=["POST"])
@login_required
def chatbot_ask():
    user_id = session["user_id"]
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()

    if not question:
        return jsonify({"ok": False, "error": "Please enter a question."}), 400
    if len(question) > 600:
        return (
            jsonify(
                {"ok": False, "error": "Please keep your question under 600 characters."}
            ),
            400,
        )

    _, student_profile, student_skills = get_current_user_and_profile(user_id)
    top_roles = analyze_career_matches(user_id)[:3]

    reply, error = ask_gemini_career_coach(
        question, student_profile, student_skills, top_roles
    )
    if error:
        return jsonify({"ok": False, "error": error}), 503

    history = session.get("chat_history", [])
    history.append({"role": "user", "text": question})
    history.append({"role": "assistant", "text": reply})
    session["chat_history"] = history[-10:]
    session.modified = True

    return jsonify({"ok": True, "reply": reply})


@app.route("/chatbot/clear", methods=["POST"])
@login_required
def chatbot_clear():
    session.pop("chat_history", None)
    flash("Chat history cleared.", "info")
    return redirect(url_for("chatbot"))


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def page_not_found(_error):
    return (
        render_template("index.html", error_banner="The page you requested was not found (404)."),
        404,
    )


@app.errorhandler(500)
def internal_error(_error):
    return (
        render_template(
            "index.html",
            error_banner="Something went wrong on the server (500). Please try again.",
        ),
        500,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
