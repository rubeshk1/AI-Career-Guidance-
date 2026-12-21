"""
database.py
-----------
Handles SQLite database connection, table creation, and initial seeding
for the AI Career Guidance & Skill Gap Analyzer application.

Tables:
  1. users             - Registered student accounts
  2. student_profiles  - Academic details, projects, interests, and goals
  3. career_roles      - IT career roles and their required skills (JSON)
  4. student_skills    - Individual normalized student skills & proficiency
  5. learning_progress - Personalized roadmap items and completion status
"""

import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_db_path():
    """Return the SQLite database path from env or default local file.

    On Render, mount a Persistent Disk (e.g. /var/data) and set:
        DATABASE_PATH=/var/data/career_guidance.db
    """
    return os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "career_guidance.db"))


def get_db_connection():
    """Open a SQLite connection with Row factory and foreign keys enabled."""
    db_path = get_db_path()
    parent_dir = os.path.dirname(os.path.abspath(db_path))
    if parent_dir and not os.path.exists(parent_dir):
        os.makedirs(parent_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Seed data for the 7 IT Career Roles
# ---------------------------------------------------------------------------
CAREER_ROLES_DATA = [
    {
        "role_name": "Python Developer",
        "description": (
            "Builds backend services, automation scripts, APIs, and web applications "
            "using Python and popular frameworks like Flask or Django."
        ),
        "salary_range": "3.5 - 8 LPA (Entry Level)",
        "avg_demand": "High",
        "required_skills": [
            {
                "name": "Python",
                "aliases": ["python3", "py"],
                "priority": "High",
                "importance": "Core language used daily for writing backend logic, scripts, and APIs.",
                "topics": "Data types, OOP, functions, file handling, decorators, virtual environments",
                "mini_project": "CLI Personal Expense Tracker with JSON/CSV export",
            },
            {
                "name": "Flask",
                "aliases": ["flask framework", "django", "fastapi"],
                "priority": "High",
                "importance": "Web frameworks let you turn Python code into real web apps and REST APIs.",
                "topics": "Routing, Jinja2 templates, forms, sessions, blueprints, error handling",
                "mini_project": "Student Notes & Task Manager Web App using Flask and SQLite",
            },
            {
                "name": "SQL",
                "aliases": ["mysql", "postgresql", "sqlite", "postgres", "sql server"],
                "priority": "High",
                "importance": "Almost every backend application stores and retrieves data from relational databases.",
                "topics": "SELECT, JOINs, GROUP BY, normalization, indexes, parameterized queries",
                "mini_project": "Library Book Lending Database with SQL reports",
            },
            {
                "name": "REST APIs",
                "aliases": ["rest", "api", "rest api", "restful api", "apis"],
                "priority": "High",
                "importance": "APIs connect web frontends, mobile apps, and third-party services together.",
                "topics": "HTTP methods, status codes, JSON, CRUD endpoints, Postman testing, auth tokens",
                "mini_project": "Build a JSON REST API for a To-Do List app and test it in Postman",
            },
            {
                "name": "Git",
                "aliases": ["github", "git & github", "version control", "gitlab"],
                "priority": "Medium",
                "importance": "Essential for tracking code changes, collaborating in teams, and showcasing projects.",
                "topics": "init, clone, add, commit, branching, merging, pull requests, .gitignore",
                "mini_project": "Publish 3 Python mini projects on GitHub with clean READMEs",
            },
            {
                "name": "HTML/CSS",
                "aliases": ["html", "css", "html5", "css3", "bootstrap"],
                "priority": "Medium",
                "importance": "Helps Python web developers build and debug frontend templates smoothly.",
                "topics": "Semantic HTML, forms, Flexbox, Grid, Bootstrap layout, responsive design",
                "mini_project": "Personal Portfolio Page served via Flask templates",
            },
            {
                "name": "Unit Testing",
                "aliases": ["pytest", "unittest", "testing", "automated testing"],
                "priority": "Medium",
                "importance": "Catches bugs early and proves your backend logic works as expected.",
                "topics": "pytest basics, assertions, fixtures, mocking API calls, edge-case testing",
                "mini_project": "Write pytest test cases for your Expense Tracker module",
            },
            {
                "name": "Deployment",
                "aliases": ["render", "heroku", "cloud", "linux", "gunicorn", "aws"],
                "priority": "Low",
                "importance": "Turning local code into a live URL shows real-world readiness to recruiters.",
                "topics": "Environment variables, requirements.txt, Gunicorn, Render deployment, basic Linux CLI",
                "mini_project": "Deploy your Flask app live on Render with environment variables",
            },
        ],
    },
    {
        "role_name": "Data Analyst",
        "description": (
            "Collects, cleans, analyzes, and visualizes data to help businesses make "
            "smarter decisions using SQL, Excel, Python, and BI dashboards."
        ),
        "salary_range": "3.5 - 7.5 LPA (Entry Level)",
        "avg_demand": "Very High",
        "required_skills": [
            {
                "name": "SQL",
                "aliases": ["mysql", "postgresql", "sqlite", "postgres", "sql server"],
                "priority": "High",
                "importance": "Primary skill to extract and aggregate data directly from company databases.",
                "topics": "Filtering, JOINs, GROUP BY, subqueries, CTEs, window functions",
                "mini_project": "Analyze a Retail Sales database with 10 business SQL queries",
            },
            {
                "name": "Excel",
                "aliases": ["microsoft excel", "ms excel", "spreadsheets", "google sheets"],
                "priority": "High",
                "importance": "Widely used for quick business analysis, pivot summaries, and reporting.",
                "topics": "VLOOKUP/XLOOKUP, Pivot Tables, IF formulas, data cleaning, conditional formatting",
                "mini_project": "Interactive Monthly Sales Dashboard in Excel using Pivot Tables",
            },
            {
                "name": "Python",
                "aliases": ["python3", "py"],
                "priority": "High",
                "importance": "Automates data cleaning, analysis, and repeatable reporting workflows.",
                "topics": "Loops, dictionaries, list comprehensions, file I/O, Jupyter notebooks",
                "mini_project": "Automated CSV Data Cleaner script that flags missing/duplicate rows",
            },
            {
                "name": "Pandas",
                "aliases": ["numpy", "pandas & numpy", "data manipulation"],
                "priority": "High",
                "importance": "The go-to Python library for cleaning, transforming, and exploring tabular data.",
                "topics": "DataFrames, filtering, groupby, merge, handling nulls, date parsing",
                "mini_project": "Clean and analyze a Kaggle Student Performance dataset with Pandas",
            },
            {
                "name": "Data Visualization",
                "aliases": ["power bi", "tableau", "matplotlib", "seaborn", "charts", "bi"],
                "priority": "High",
                "importance": "Turns raw numbers into clear charts and stories stakeholders can understand.",
                "topics": "Bar/line/scatter charts, KPI cards, dashboard layout, Matplotlib, Power BI basics",
                "mini_project": "Build an interactive Sales KPI Dashboard in Power BI or Matplotlib",
            },
            {
                "name": "Statistics",
                "aliases": ["probability", "stats", "statistical analysis"],
                "priority": "Medium",
                "importance": "Prevents misleading conclusions and supports accurate forecasting and A/B tests.",
                "topics": "Mean/median/mode, standard deviation, correlation, distributions, hypothesis testing",
                "mini_project": "Statistical summary report comparing two product sales campaigns",
            },
            {
                "name": "Data Cleaning",
                "aliases": ["etl", "data wrangling", "data preprocessing"],
                "priority": "Medium",
                "importance": "Real-world datasets are messy; analysts spend most of their time preparing data.",
                "topics": "Missing values, duplicates, outlier detection, data type fixing, standardization",
                "mini_project": "Take a messy public CSV and document a step-by-step cleaning notebook",
            },
            {
                "name": "Communication",
                "aliases": ["storytelling", "presentation", "reporting", "business analysis"],
                "priority": "Low",
                "importance": "Clear insights and recommendations matter more than complex formulas alone.",
                "topics": "Writing executive summaries, framing business questions, presenting charts clearly",
                "mini_project": "Write a 1-page insight report with 3 actionable findings from your dataset",
            },
        ],
    },
    {
        "role_name": "Java Developer",
        "description": (
            "Designs and develops enterprise-grade backend applications, APIs, and "
            "scalable software systems using Java, Spring Boot, and SQL databases."
        ),
        "salary_range": "3.5 - 8.5 LPA (Entry Level)",
        "avg_demand": "High",
        "required_skills": [
            {
                "name": "Java",
                "aliases": ["core java", "java 8", "java 17", "jdk"],
                "priority": "High",
                "importance": "Core programming language for enterprise backends, banking, and Android ecosystems.",
                "topics": "Syntax, Collections Framework, Exceptions, Streams API, File I/O, Multithreading basics",
                "mini_project": "Console-based Bank Account Management System using Java Collections",
            },
            {
                "name": "OOP",
                "aliases": ["object oriented programming", "oops", "object-oriented programming"],
                "priority": "High",
                "importance": "Java is built around OOP principles required for clean, maintainable codebases.",
                "topics": "Encapsulation, Inheritance, Polymorphism, Abstraction, Interfaces, SOLID basics",
                "mini_project": "Design an Employee Payroll System demonstrating inheritance & interfaces",
            },
            {
                "name": "Spring Boot",
                "aliases": ["spring", "spring mvc", "hibernate", "jpa"],
                "priority": "High",
                "importance": "The industry-standard Java framework for building production REST APIs and microservices.",
                "topics": "Dependency injection, annotations, Spring Web, Spring Data JPA, validation",
                "mini_project": "Student Management REST API using Spring Boot and MySQL/H2",
            },
            {
                "name": "SQL",
                "aliases": ["mysql", "postgresql", "oracle", "sqlite", "jdbc"],
                "priority": "High",
                "importance": "Enterprise Java apps rely heavily on relational databases for reliable storage.",
                "topics": "Tables, constraints, JOINs, transactions, JDBC/JPA queries, indexing",
                "mini_project": "Connect a Java console app to SQLite/MySQL via JDBC for CRUD",
            },
            {
                "name": "REST APIs",
                "aliases": ["rest", "api", "rest api", "restful api", "json"],
                "priority": "High",
                "importance": "Modern Java backends communicate with frontends and other services over REST APIs.",
                "topics": "GET/POST/PUT/DELETE, DTOs, HTTP status codes, JSON serialization, Postman",
                "mini_project": "Bookstore CRUD API tested with Postman collections",
            },
            {
                "name": "Data Structures",
                "aliases": ["dsa", "algorithms", "data structures and algorithms", "problem solving"],
                "priority": "Medium",
                "importance": "Frequently tested in Java fresher interviews and key to writing efficient code.",
                "topics": "Arrays, LinkedLists, Stacks, Queues, HashMaps, sorting, time complexity",
                "mini_project": "Solve 30 beginner DSA problems in Java and document solutions",
            },
            {
                "name": "Git",
                "aliases": ["github", "version control", "gitlab"],
                "priority": "Medium",
                "importance": "Standard tool used by software teams to manage source code and reviews.",
                "topics": "Commits, branches, merge conflicts, pull requests, Maven/Gradle .gitignore",
                "mini_project": "Upload your Spring Boot API to GitHub with clear API documentation",
            },
            {
                "name": "Unit Testing",
                "aliases": ["junit", "mockito", "testing"],
                "priority": "Low",
                "importance": "JUnit tests ensure business logic keeps working after future changes.",
                "topics": "JUnit 5 annotations, assertions, mocking basics, test coverage",
                "mini_project": "Add JUnit tests for service-layer logic in your Payroll project",
            },
        ],
    },
    {
        "role_name": "AI/ML Engineer",
        "description": (
            "Develops intelligent systems that learn from data, building machine learning "
            "models, NLP tools, and AI-powered applications using Python."
        ),
        "salary_range": "4.5 - 10 LPA (Entry Level)",
        "avg_demand": "Very High",
        "required_skills": [
            {
                "name": "Python",
                "aliases": ["python3", "py"],
                "priority": "High",
                "importance": "The primary language for machine learning libraries, research, and AI APIs.",
                "topics": "Functions, OOP, comprehensions, virtual environments, working with APIs",
                "mini_project": "Build a Python script that analyzes text sentiment via simple rules or API",
            },
            {
                "name": "Machine Learning",
                "aliases": ["ml", "ai", "artificial intelligence", "supervised learning"],
                "priority": "High",
                "importance": "Core foundation for building predictive models for classification and regression.",
                "topics": "Train/test split, regression, decision trees, KNN, overfitting, evaluation metrics",
                "mini_project": "House Price Prediction model with MAE and R² evaluation",
            },
            {
                "name": "Scikit-Learn",
                "aliases": ["sklearn", "scikit learn"],
                "priority": "High",
                "importance": "Most beginner-friendly library for implementing classical ML pipelines cleanly.",
                "topics": "Pipelines, scaling, encoding, cross-validation, GridSearchCV, model saving",
                "mini_project": "Student Placement Predictor web form using Scikit-Learn and Flask",
            },
            {
                "name": "Pandas",
                "aliases": ["numpy", "pandas & numpy", "data manipulation"],
                "priority": "High",
                "importance": "Essential for loading, cleaning, and preparing feature datasets before training.",
                "topics": "DataFrames, NumPy arrays, missing values, feature engineering, vectorization",
                "mini_project": "Exploratory Data Analysis notebook on a Titanic or Iris dataset",
            },
            {
                "name": "Statistics",
                "aliases": ["linear algebra", "mathematics", "math", "probability", "stats"],
                "priority": "High",
                "importance": "Helps you understand how algorithms work and interpret model performance accurately.",
                "topics": "Mean/variance, probability, correlation, matrices, gradients (intuition)",
                "mini_project": "Visualize normal distributions and feature correlations on a real dataset",
            },
            {
                "name": "Data Visualization",
                "aliases": ["matplotlib", "seaborn", "plotly", "charts"],
                "priority": "Medium",
                "importance": "Visualizing data patterns and confusion matrices reveals where models succeed or fail.",
                "topics": "Histograms, boxplots, heatmaps, ROC curves, confusion matrix plots",
                "mini_project": "Create an EDA visual report with 6 insightful charts",
            },
            {
                "name": "Deep Learning",
                "aliases": ["tensorflow", "pytorch", "neural networks", "nlp", "keras", "llm"],
                "priority": "Medium",
                "importance": "Powers modern image recognition, speech, and generative AI applications.",
                "topics": "Perceptrons, neural network basics, PyTorch/Keras intro, prompt engineering, LLM APIs",
                "mini_project": "Handwritten Digit Classifier or simple Gemini-powered Q&A app",
            },
            {
                "name": "Git",
                "aliases": ["github", "version control"],
                "priority": "Low",
                "importance": "Keeps notebooks, experiments, and deployed AI apps organized and shareable.",
                "topics": "Branching, .gitignore for large datasets/models, documenting model results",
                "mini_project": "Create a clean ML portfolio repo with metrics and demo screenshots",
            },
        ],
    },
    {
        "role_name": "Web Developer",
        "description": (
            "Builds responsive, interactive websites and full-stack web applications "
            "using HTML, CSS, JavaScript, Bootstrap, and backend APIs."
        ),
        "salary_range": "3.0 - 7.5 LPA (Entry Level)",
        "avg_demand": "High",
        "required_skills": [
            {
                "name": "HTML",
                "aliases": ["html5", "html/css"],
                "priority": "High",
                "importance": "Defines the structure, accessibility, and content of every web page.",
                "topics": "Semantic tags, forms, tables, media elements, accessibility basics, SEO tags",
                "mini_project": "Accessible Multi-Section College Event Landing Page",
            },
            {
                "name": "CSS",
                "aliases": ["css3", "html/css", "tailwind", "sass"],
                "priority": "High",
                "importance": "Controls layout, colors, spacing, typography, and mobile responsiveness.",
                "topics": "Box model, Flexbox, CSS Grid, media queries, animations, CSS variables",
                "mini_project": "Responsive Personal Resume & Portfolio Website",
            },
            {
                "name": "JavaScript",
                "aliases": ["js", "es6", "vanilla js", "node", "nodejs", "react"],
                "priority": "High",
                "importance": "Makes websites interactive—handling clicks, validation, dynamic updates, and APIs.",
                "topics": "DOM manipulation, events, ES6 functions, arrays, fetch API, async/await",
                "mini_project": "Interactive Quiz App with live score tracking and timer",
            },
            {
                "name": "Bootstrap",
                "aliases": ["bootstrap 5", "bootstrap5", "css framework"],
                "priority": "Medium",
                "importance": "Speeds up building clean, mobile-first layouts, navbars, cards, and modals.",
                "topics": "Grid system, navbar, cards, forms, modals, utilities, responsive breakpoints",
                "mini_project": "Responsive Admin Dashboard UI using Bootstrap 5",
            },
            {
                "name": "REST APIs",
                "aliases": ["api", "rest", "fetch", "json", "ajax"],
                "priority": "High",
                "importance": "Connects your frontend UI to live backend databases and external services.",
                "topics": "JSON parsing, GET/POST requests, loading states, error handling, CORS basics",
                "mini_project": "Live Weather App fetching data from a public REST API",
            },
            {
                "name": "Git",
                "aliases": ["github", "version control", "gitlab"],
                "priority": "Medium",
                "importance": "Used to collaborate on websites and deploy directly to hosting platforms.",
                "topics": "Commits, branches, pull requests, GitHub Pages hosting",
                "mini_project": "Host your portfolio website live using GitHub Pages",
            },
            {
                "name": "Backend Basics",
                "aliases": ["flask", "django", "node.js", "nodejs", "express", "php", "python"],
                "priority": "Medium",
                "importance": "Understanding servers, forms, and databases lets you build complete full-stack apps.",
                "topics": "Routes, templates, authentication basics, connecting forms to a database",
                "mini_project": "Contact Form web app saving messages in SQLite with Flask",
            },
            {
                "name": "SQL",
                "aliases": ["mysql", "sqlite", "postgresql", "database", "mongodb"],
                "priority": "Low",
                "importance": "Helps store users, posts, orders, and application data persistently.",
                "topics": "CREATE TABLE, INSERT, SELECT, UPDATE, DELETE, simple joins",
                "mini_project": "Simple Blog CRUD backend backed by SQLite",
            },
        ],
    },
    {
        "role_name": "SQL Developer",
        "description": (
            "Designs relational database schemas, writes optimized SQL queries, "
            "and manages data integrity, reporting, and ETL workflows."
        ),
        "salary_range": "3.5 - 7.5 LPA (Entry Level)",
        "avg_demand": "High",
        "required_skills": [
            {
                "name": "SQL",
                "aliases": ["t-sql", "pl/sql", "structured query language", "sql server", "sqlite"],
                "priority": "High",
                "importance": "The primary language used to query, transform, and manage relational data.",
                "topics": "SELECT, WHERE, JOINs, GROUP BY, HAVING, CASE statements, CTEs, window functions",
                "mini_project": "Write 15 analytical SQL queries for an E-Commerce Order database",
            },
            {
                "name": "Database Design",
                "aliases": ["er diagram", "normalization", "dbms", "schema design", "relational databases"],
                "priority": "High",
                "importance": "Good table design prevents duplicate data, anomalies, and slow queries.",
                "topics": "Primary/foreign keys, 1NF-3NF normalization, ER diagrams, constraints",
                "mini_project": "Design an ER diagram and SQL schema for a Hospital Management System",
            },
            {
                "name": "MySQL/PostgreSQL",
                "aliases": ["mysql", "postgresql", "postgres", "oracle", "mssql", "rdbms"],
                "priority": "High",
                "importance": "Real jobs require hands-on familiarity with at least one major RDBMS tool.",
                "topics": "Installing/connecting, data types, user privileges, backup & restore, CLI/GUI tools",
                "mini_project": "Build and query a College Attendance database in MySQL or PostgreSQL",
            },
            {
                "name": "Stored Procedures",
                "aliases": ["triggers", "views", "functions", "plsql", "pl/sql"],
                "priority": "Medium",
                "importance": "Encapsulates reusable business rules directly inside the database safely.",
                "topics": "Views, parameterized procedures, triggers, user-defined functions, transactions",
                "mini_project": "Create an inventory audit trigger and monthly summary view",
            },
            {
                "name": "Query Optimization",
                "aliases": ["indexing", "performance tuning", "explain", "indexes"],
                "priority": "Medium",
                "importance": "Speeds up slow queries as tables grow from thousands to millions of rows.",
                "topics": "B-tree indexes, EXPLAIN plans, avoiding SELECT *, composite indexes",
                "mini_project": "Benchmark a slow JOIN query before and after adding proper indexes",
            },
            {
                "name": "Data Warehousing",
                "aliases": ["etl", "data modeling", "star schema", "ssrs", "ssis"],
                "priority": "Medium",
                "importance": "Supports business intelligence reporting across historical company data.",
                "topics": "OLTP vs OLAP, star schema, fact/dimension tables, basic ETL concepts",
                "mini_project": "Convert a normalized sales schema into a reporting star schema",
            },
            {
                "name": "Excel",
                "aliases": ["reporting", "power bi", "tableau", "spreadsheets"],
                "priority": "Low",
                "importance": "Often used to validate query outputs and share quick reports with managers.",
                "topics": "CSV imports, pivot tables, reconciliation checks, basic charts",
                "mini_project": "Export SQL query results to Excel and build a summary table",
            },
            {
                "name": "Python",
                "aliases": ["python3", "scripting", "git"],
                "priority": "Low",
                "importance": "Helps automate recurring SQL scripts, CSV loads, and scheduled data checks.",
                "topics": "sqlite3/psycopg2 basics, parameterized queries, reading/writing CSVs",
                "mini_project": "Python script to bulk-load CSV data into SQLite with validation logs",
            },
        ],
    },
    {
        "role_name": "Software Tester",
        "description": (
            "Ensures software quality by designing test cases, finding bugs, running "
            "API and automation tests, and verifying reliable user experiences."
        ),
        "salary_range": "3.0 - 7.0 LPA (Entry Level)",
        "avg_demand": "High",
        "required_skills": [
            {
                "name": "Manual Testing",
                "aliases": ["qa", "software testing", "quality assurance", "functional testing", "sdlc", "stlc"],
                "priority": "High",
                "importance": "Foundation of QA—helps you think like a user and catch critical flaws early.",
                "topics": "SDLC vs STLC, black-box/white-box testing, regression, smoke, sanity testing",
                "mini_project": "Create a full Test Plan for a Login & Registration web module",
            },
            {
                "name": "Test Case Writing",
                "aliases": ["test cases", "test plan", "bug reporting", "jira", "defect tracking"],
                "priority": "High",
                "importance": "Clear test cases and reproducible bug reports save developers hours of guesswork.",
                "topics": "Test scenarios, positive/negative cases, boundary value analysis, Jira bug lifecycle",
                "mini_project": "Write 30 positive & negative test cases in Excel/Sheets with severity labels",
            },
            {
                "name": "SQL",
                "aliases": ["mysql", "sqlite", "postgresql", "database testing"],
                "priority": "High",
                "importance": "Used to verify that UI actions actually save accurate data in the backend database.",
                "topics": "SELECT, WHERE, JOINs, comparing UI outputs with database records, data integrity",
                "mini_project": "Verify CRUD operations on a web app by writing validation SQL queries",
            },
            {
                "name": "API Testing",
                "aliases": ["postman", "rest api", "rest apis", "api"],
                "priority": "High",
                "importance": "Most modern bugs occur between frontend and backend APIs; Postman tests them fast.",
                "topics": "HTTP status codes, JSON assertions, collections, environments, negative API tests",
                "mini_project": "Build a Postman test suite verifying CRUD responses for a sample API",
            },
            {
                "name": "Selenium",
                "aliases": ["automation testing", "playwright", "cypress", "webdriver", "test automation"],
                "priority": "Medium",
                "importance": "Automating repetitive regression tests is the fastest path to higher QA roles.",
                "topics": "Locators (CSS/XPath), waits, form automation, assertions, page object basics",
                "mini_project": "Automate login and form submission tests for a demo site with Selenium",
            },
            {
                "name": "Python",
                "aliases": ["java", "programming", "pytest", "javascript"],
                "priority": "Medium",
                "importance": "Basic coding skill enables writing automated test scripts and parsing test reports.",
                "topics": "Variables, loops, functions, assertions, pytest/unittest basics",
                "mini_project": "Write 5 automated pytest checks for a Python calculator or API helper",
            },
            {
                "name": "Git",
                "aliases": ["github", "version control", "ci/cd"],
                "priority": "Low",
                "importance": "Lets QA engineers version automation suites and work smoothly inside dev teams.",
                "topics": "Clone, commit, branch, pull requests, reviewing test script diffs",
                "mini_project": "Upload your Selenium & Postman test suite to GitHub with screenshots",
            },
            {
                "name": "Agile/Scrum",
                "aliases": ["agile", "scrum", "jira", "sprint"],
                "priority": "Low",
                "importance": "Understanding sprint workflows helps testers collaborate effectively with developers.",
                "topics": "User stories, acceptance criteria, sprint ceremonies, bug triage",
                "mini_project": "Draft acceptance criteria and test scenarios for 5 sample user stories",
            },
        ],
    },
]


def init_db():
    """Create all 5 required tables if they do not exist and seed career roles."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Users table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # 2. Student profiles table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS student_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            name TEXT NOT NULL,
            education TEXT NOT NULL,
            department TEXT NOT NULL,
            technical_skills TEXT DEFAULT '',
            programming_languages TEXT DEFAULT '',
            projects TEXT DEFAULT '',
            interests TEXT DEFAULT '',
            preferred_career_field TEXT DEFAULT '',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """
    )

    # 3. Career roles table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS career_roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            required_skills TEXT NOT NULL,
            salary_range TEXT DEFAULT '',
            avg_demand TEXT DEFAULT ''
        )
        """
    )

    # 4. Student skills table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS student_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            proficiency TEXT NOT NULL DEFAULT 'Intermediate',
            category TEXT NOT NULL DEFAULT 'Technical',
            UNIQUE (user_id, skill_name),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """
    )

    # 5. Learning progress table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS learning_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role_name TEXT NOT NULL,
            skill_name TEXT NOT NULL,
            topics TEXT NOT NULL,
            mini_project TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'Medium',
            is_completed INTEGER NOT NULL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (user_id, role_name, skill_name),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """
    )

    # Seed or update the 7 IT career roles (idempotent)
    for role in CAREER_ROLES_DATA:
        cursor.execute(
            """
            INSERT INTO career_roles (role_name, description, required_skills, salary_range, avg_demand)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(role_name) DO UPDATE SET
                description = excluded.description,
                required_skills = excluded.required_skills,
                salary_range = excluded.salary_range,
                avg_demand = excluded.avg_demand
            """,
            (
                role["role_name"],
                role["description"],
                json.dumps(role["required_skills"]),
                role["salary_range"],
                role["avg_demand"],
            ),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialized successfully at: {get_db_path()}")
