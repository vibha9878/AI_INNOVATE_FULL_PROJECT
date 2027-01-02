import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, g
)
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

try:
    from google import genai
except Exception:
    genai = None


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "ai_innovate.db")

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-secret-before-deployment"
)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024


# ---------------- DATABASE ----------------

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)

    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS problems(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        author TEXT NOT NULL,
        created_at TEXT NOT NULL,
        status TEXT DEFAULT 'Open'
    );

    CREATE TABLE IF NOT EXISTS feedback(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        problem_id INTEGER NOT NULL,
        author TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(problem_id) REFERENCES problems(id)
    );

    CREATE TABLE IF NOT EXISTS comments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        author TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    conn.commit()
    conn.close()


# ---------------- LANGUAGE ----------------

def get_language(value=None):
    """Allow English or Roman Hinglish."""
    return "hi" if value == "hi" else "en"


# ---------------- LOGIN REQUIRED ----------------

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            flash(
                "Please login first / Pehle login karein.",
                "info"
            )
            return redirect(
                url_for("login", next=request.path)
            )
        return fn(*args, **kwargs)

    return wrapper


# ---------------- GEMINI AI SOLUTION ----------------

def make_solution(problem, language="en", feedback_items=None):
    """
    Generate a problem-specific solution using Gemini.
    Community feedback is included in the AI prompt.
    Supports English and Roman Hinglish.
    """

    language = get_language(language)
    feedback_items = feedback_items or []

    if language == "hi":
        language_instruction = """
IMPORTANT LANGUAGE RULE:

Write the COMPLETE answer in easy Roman Hinglish.
Use Hindi words written in English/Roman letters.
Do NOT use Devanagari Hindi script.

Keep technical terms such as Python, SQL, AI, MVP,
dashboard, database and prototype in English.

Explain difficult technical words in easy Hinglish.
All headings and explanations must also be in Roman Hinglish.
"""
    else:
        language_instruction = """
IMPORTANT LANGUAGE RULE:

Write the COMPLETE answer in clear, simple English.
Explain technical terms in beginner-friendly language.
All headings and explanations must be in English.
"""

    # Prepare saved community feedback for Gemini.
    feedback_context = ""

    if feedback_items:
        feedback_context = """
COMMUNITY FEEDBACK AND IMPROVEMENT SUGGESTIONS:

The following feedback has been submitted by community members.
Read every suggestion and use it to improve the solution.

"""

        for number, item in enumerate(feedback_items, start=1):
            feedback_context += (
                f"{number}. From {item['author']}: "
                f"{item['message']}\n"
            )

    else:
        feedback_context = """
No community feedback has been submitted yet.
Create the initial solution based on the problem description.
"""

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if api_key and genai:
        try:
            client = genai.Client(api_key=api_key)

            prompt = f"""
You are the AI solution assistant inside AI INNOVATE,
a student-led real-world problem-solving platform.

Your purpose is to help students understand real-world problems
and develop practical, affordable and innovative solutions.

{language_instruction}

SUBMITTED PROBLEM:

Title: {problem['title']}
Category: {problem['category']}
Description: {problem['description']}

{feedback_context}

IMPORTANT COMMUNITY FEEDBACK RULES:

1. Carefully read all submitted feedback.
2. Address every useful suggestion in your revised analysis.
3. Pay special attention to repeated suggestions.
4. Explain how each important suggestion improves the solution.
5. Do not ignore feedback about budget, features, tracking,
   reliability, accessibility or implementation.
6. If a suggestion is impractical, explain why and suggest
   a realistic alternative.
7. Never claim that a feature is already implemented or tested
   unless the supplied information confirms it.
8. Distinguish between a proposed feature and an implemented feature.

REQUIRED RESPONSE STRUCTURE:

1. PROBLEM UNDERSTANDING

Explain the actual problem in simple words.
Explain why this problem needs attention.

2. WHO IS AFFECTED AND WHY IT MATTERS

Identify affected people, departments or communities.
Explain the impact of the problem.

3. THREE POSSIBLE SOLUTION IDEAS

Suggest three practical approaches.
For each approach, explain its purpose, benefits and limitations.

4. RECOMMENDED SOLUTION AND WHY

Select the most practical approach.
Explain why it is affordable, useful and suitable.
Consider student-level implementation.

5. APPROXIMATE BUDGET IN INDIAN RUPEES

Give an estimated budget in INR.
Provide an item-wise cost breakdown where possible.
Clearly mention that these are approximate estimates.
Mention assumptions and explain that actual prices may vary.

Include a low-budget prototype option wherever possible.

6. REQUIRED TOOLS AND TECHNOLOGIES

Explain required hardware, software and technologies.
Suggest affordable alternatives.
Explain why each major tool is needed.

7. STEP-BY-STEP MVP DEVELOPMENT PLAN

Start with a small working prototype.
Explain the development stages in a practical order.
Mention how the prototype can be expanded later.

8. FEATURES, PURPOSE AND BENEFITS

Explain the important features one by one.
For every feature, explain:
- What it does.
- Why it is needed.
- Its benefits.
- Its limitations.

9. DASHBOARD AND MONITORING

Where relevant, explain daily, weekly and monthly reports.
Explain how individual classrooms, labs or departments
can be monitored separately when appropriate.

Mention useful dashboard information and how users
can understand the results.

10. ENERGY SAVING SCORE AND LEADERBOARD

For electricity-related problems, explain a fair
Energy Saving Score with a simple example calculation.

Explain how departments or classrooms could be compared
using a leaderboard.

For unrelated problems, suggest an appropriate impact score
instead of adding irrelevant electricity features.

11. OFFLINE WORKING AND FAILURE HANDLING

Explain what happens if internet connectivity, sensors
or power supply becomes unavailable.

Where relevant, explain local data storage and later
synchronization when internet returns.

Mention the limitations of the proposed method.

12. SAFETY, PRIVACY AND ACCESSIBILITY

Explain possible risks and ways to reduce them.

For electrical projects, do not instruct students
to work directly with mains electricity.
Any mains electrical installation must be handled
by a qualified electrician.

Suggest safe low-voltage prototypes for student demonstrations.

13. TESTING AND MEASURING IMPACT

Explain how the prototype should be tested.
Suggest measurable indicators of success.
Do not invent test results.

14. FUTURE SCOPE

Explain realistic future improvements.
Mention how the solution could expand to more users,
departments or locations.

FINAL INSTRUCTIONS:

- Be specific to the submitted problem.
- Address community feedback point by point.
- Avoid generic or repetitive filler.
- Use realistic student-project-level suggestions.
- Give INR estimates only as approximate estimates.
- Do not invent local prices, test results or achievements.
- Clearly separate proposed features from completed features.
- Explain difficult concepts in beginner-friendly language.
- Use clear section headings.
- Return readable plain text.
- Avoid Markdown symbols such as **, ### and backticks.
"""

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )

            answer = getattr(response, "text", None)

            if answer and answer.strip():
                return answer.strip(), "Gemini AI analysis"

            raise ValueError("Gemini returned an empty response.")

        except Exception as exc:
            app.logger.warning(
                "Gemini request failed: %s",
                type(exc).__name__
            )

            if language == "hi":
                return (
                    "Gemini abhi response generate nahi kar pa raha hai.\n\n"
                    "Kripya apni API key, available usage quota aur "
                    "internet connection check karein.\n\n"
                    "Shuruaat ke liye: problem se affected logon se baat "
                    "karein, ek chhota MVP banayein, real users ke saath "
                    "test karein aur feedback ke according improve karein.",
                    "AI temporarily unavailable"
                )

            return (
                "Gemini could not generate a response right now.\n\n"
                "Please check your API key, available usage quota "
                "and internet connection.\n\n"
                "Starter guidance: Talk to people affected by the "
                "problem, define a small MVP, test it with real users "
                "and improve it using feedback.",
                "AI temporarily unavailable"
            )

    # Fallback when API key is missing

    if language == "hi":
        return (
            "Gemini API key configure nahi hai.\n\n"
            "Shuruaat ke liye:\n"
            "1. Problem se affected 5–10 logon se baat karein.\n"
            "2. Ek chhota aur useful MVP decide karein.\n"
            "3. Simple prototype banayein.\n"
            "4. Users se feedback lekar improve karein.\n\n"
            "Ye general starter guidance hai, problem-specific "
            "Gemini AI analysis nahi.",
            "Starter guidance — Gemini API key not configured"
        )

    return (
        "Gemini API key is not configured.\n\n"
        "Starter guidance:\n"
        "1. Talk to 5–10 people affected by the problem.\n"
        "2. Define the smallest useful MVP.\n"
        "3. Create a simple prototype.\n"
        "4. Collect user feedback and improve it.\n\n"
        "This is general starter guidance, not a "
        "problem-specific Gemini AI answer.",
        "Starter guidance — Gemini API key not configured"
    )


# ---------------- HOME ----------------

@app.route("/")
def home():
    conn = db()

    total = conn.execute(
        "SELECT COUNT(*) n FROM problems"
    ).fetchone()["n"]

    recent = conn.execute(
        "SELECT * FROM problems ORDER BY id DESC LIMIT 3"
    ).fetchall()

    return render_template(
        "index.html",
        total=total,
        recent=recent
    )


# ---------------- EXPLORE PROBLEMS ----------------

@app.route("/problems")
def problems():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    sql = "SELECT * FROM problems WHERE 1=1"
    args = []

    if q:
        sql += " AND (title LIKE ? OR description LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]

    if category:
        sql += " AND category = ?"
        args.append(category)

    sql += " ORDER BY id DESC"

    rows = db().execute(sql, args).fetchall()

    categories = [
        "Education",
        "Environment",
        "Healthcare",
        "Agriculture",
        "Technology",
        "Accessibility",
        "Community",
        "Other"
    ]

    return render_template(
        "problems.html",
        problems=rows,
        categories=categories,
        q=q,
        selected=category
    )


# ---------------- SUBMIT PROBLEM ----------------

@app.route("/submit", methods=["GET", "POST"])
@login_required
def submit():
    categories = [
        "Education",
        "Environment",
        "Healthcare",
        "Agriculture",
        "Technology",
        "Accessibility",
        "Community",
        "Other"
    ]

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "Other")

        language = get_language(
            request.form.get("language", "en")
        )

        if len(title) < 5 or len(description) < 20:
            flash(
                "Title should be 5+ characters and description 20+ characters.",
                "error"
            )

        elif category not in categories:
            flash("Please select a valid category.", "error")

        else:
            cur = db().execute(
                """
                INSERT INTO problems
                (title, description, category, author, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    title,
                    description,
                    category,
                    session["user"],
                    datetime.now().strftime("%d %b %Y")
                )
            )

            db().commit()

            flash(
                "Your problem has been published!",
                "success"
            )

            return redirect(
                url_for(
                    "analyze",
                    problem_id=cur.lastrowid,
                    lang=language
                )
            )

    return render_template(
        "submit.html",
        categories=categories
    )


# ---------------- AI ANALYSIS ----------------

@app.route("/analyze/<int:problem_id>")
def analyze(problem_id):
    problem = db().execute(
        "SELECT * FROM problems WHERE id=?",
        (problem_id,)
    ).fetchone()

    if not problem:
        flash("Problem not found.", "error")
        return redirect(url_for("problems"))

    language = get_language(
        request.args.get("lang", "en")
    )

    # FIRST: Fetch all saved community feedback.
    feedback = db().execute(
        """
        SELECT * FROM feedback
        WHERE problem_id=?
        ORDER BY id DESC
        """,
        (problem_id,)
    ).fetchall()

    # THEN: Send both problem and feedback to Gemini.
    solution, source = make_solution(
        problem,
        language,
        feedback
    )

    return render_template(
        "analyze.html",
        problem=problem,
        solution=solution,
        source=source,
        feedback=feedback,
        language=language
    )


# ---------------- FEEDBACK ----------------

@app.route("/feedback/<int:problem_id>", methods=["POST"])
@login_required
def add_feedback(problem_id):
    message = request.form.get("message", "").strip()

    language = get_language(
        request.form.get(
            "language",
            request.args.get("lang", "en")
        )
    )

    exists = db().execute(
        "SELECT id FROM problems WHERE id=?",
        (problem_id,)
    ).fetchone()

    if exists and 3 <= len(message) <= 1000:
        db().execute(
            """
            INSERT INTO feedback
            (problem_id, author, message, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                problem_id,
                session["user"],
                message,
                datetime.now().strftime("%d %b %Y")
            )
        )

        db().commit()
        flash("Feedback added. AI analysis is being updated.", "success")

    else:
        flash(
            "Please enter feedback (3–1000 characters).",
            "error"
        )

    return redirect(
        url_for(
            "analyze",
            problem_id=problem_id,
            lang=language
        )
    )


# ---------------- COMMUNITY ----------------

@app.route("/community", methods=["GET", "POST"])
def community():
    if request.method == "POST":
        if not session.get("user"):
            flash(
                "Login to join the community.",
                "info"
            )
            return redirect(url_for("login"))

        message = request.form.get("message", "").strip()

        if 3 <= len(message) <= 500:
            db().execute(
                """
                INSERT INTO comments(author, message, created_at)
                VALUES (?, ?, ?)
                """,
                (
                    session["user"],
                    message,
                    datetime.now().strftime("%d %b %Y")
                )
            )

            db().commit()
            flash("Your message is live.", "success")

        else:
            flash(
                "Message should be 3–500 characters.",
                "error"
            )

        return redirect(url_for("community"))

    posts = db().execute(
        "SELECT * FROM comments ORDER BY id DESC"
    ).fetchall()

    return render_template(
        "community.html",
        posts=posts
    )


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 8:
            flash(
                "Username must be 3+ characters and password 8+ characters.",
                "error"
            )

        else:
            try:
                db().execute(
                    """
                    INSERT INTO users
                    (username, password_hash, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (
                        username,
                        generate_password_hash(password),
                        datetime.now().isoformat()
                    )
                )

                db().commit()

                session["user"] = username

                flash(
                    "Account created. Welcome!",
                    "success"
                )

                return redirect(url_for("home"))

            except sqlite3.IntegrityError:
                flash(
                    "That username is already taken.",
                    "error"
                )

    return render_template(
        "auth.html",
        mode="register"
    )


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()

        user = db().execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()

        if user and check_password_hash(
            user["password_hash"],
            request.form.get("password", "")
        ):
            session["user"] = username

            return redirect(
                request.args.get("next") or url_for("home")
            )

        flash(
            "Incorrect username or password.",
            "error"
        )

    return render_template(
        "auth.html",
        mode="login"
    )


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()

    flash(
        "You have been logged out.",
        "info"
    )

    return redirect(url_for("home"))


# ---------------- ABOUT ----------------

@app.route("/about")
def about():
    return render_template("about.html")


# ---------------- CONTACT ----------------

@app.route("/contact")
def contact():
    return render_template("contact.html")


# ---------------- HEALTH CHECK ----------------

@app.route("/health")
def health():
    return {
        "status": "ok",
        "app": "AI INNOVATE"
    }


# ---------------- START APPLICATION ----------------

init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
