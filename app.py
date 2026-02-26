import os
import sqlite3
import subprocess
from flask import Flask, request, redirect, url_for, render_template, flash

app = Flask(__name__)
app.secret_key = "smartuni-secret"

# =========================
# ABSOLUTE PATHS
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB = os.path.join(BASE_DIR, "university.db")
COURSE_RULES = os.path.join(BASE_DIR, "course_rules.pl")
FACTS_FILE = os.path.join(BASE_DIR, "facts.pl")
GRADES_CSV = os.path.join(BASE_DIR, "grades.csv")
HASKELL_EXE = os.path.join(BASE_DIR, "gradeModule.exe")

# Update if your SWI-Prolog path is different
SWIPL_EXE = r"C:\Program Files\swipl\bin\bin\swipl.exe"


# =========================
# DB
# =========================
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            subject TEXT NOT NULL,
            grade INTEGER NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            course_code TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS prerequisites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT NOT NULL,
            prereq_code TEXT NOT NULL
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS required_courses (
            course_code TEXT PRIMARY KEY
        )
        """)


# =========================
# GENERATE FILES
# =========================
def generate_grades_csv():
    """
    CSV for Haskell:
    ID,Name,grade,grade,grade...
    sorted by subject for consistency
    """
    with get_db() as conn:
        rows = conn.execute("""
            SELECT s.id AS sid, s.name AS name, g.subject AS subject, g.grade AS grade
            FROM students s
            JOIN grades g ON g.student_id = s.id
            ORDER BY s.id, g.subject
        """).fetchall()

    by_student = {}
    for r in rows:
        sid = r["sid"]
        by_student.setdefault(sid, {"name": r["name"], "grades": []})
        by_student[sid]["grades"].append(str(r["grade"]))

    with open(GRADES_CSV, "w", encoding="utf-8") as f:
        for sid, data in by_student.items():
            f.write(",".join([sid, data["name"]] + data["grades"]) + "\n")


def generate_prolog_facts():
    """
    facts.pl generated from DB
    """
    with get_db() as conn:
        students = conn.execute("SELECT id, name FROM students").fetchall()
        enrollments = conn.execute("SELECT student_id, course_code FROM enrollments").fetchall()
        prereqs = conn.execute("SELECT course_code, prereq_code FROM prerequisites").fetchall()
        required_courses = conn.execute("SELECT course_code FROM required_courses").fetchall()

    def atom(x: str) -> str:
        return x.strip().lower().replace(" ", "_")

    with open(FACTS_FILE, "w", encoding="utf-8") as f:
        for s in students:
            f.write(f"student({atom(s['name'])}, {atom(s['id'])}).\n")
        for e in enrollments:
            f.write(f"enrolled({atom(e['student_id'])}, {atom(e['course_code'])}).\n")
        for p in prereqs:
            f.write(f"prerequisite({atom(p['course_code'])}, {atom(p['prereq_code'])}).\n")
        for rc in required_courses:
            f.write(f"required_course({atom(rc['course_code'])}).\n")


# =========================
# RUN HASKELL / PROLOG
# =========================
def run_haskell():
    generate_grades_csv()

    if not os.path.exists(GRADES_CSV) or os.path.getsize(GRADES_CSV) == 0:
        return "❌ No grades found in database. Please add grades first."

    if not os.path.exists(HASKELL_EXE):
        return f"❌ Cannot find: {HASKELL_EXE}\nCompile:\n   ghc grade.hs -o gradeModule"

    r = subprocess.run([HASKELL_EXE, GRADES_CSV], capture_output=True, text=True)
    out = (r.stdout.strip() + "\n" + r.stderr.strip()).strip()
    return out or "⚠️ Haskell ran but output is empty."


def run_prolog_graduation_status():
    """
    Runs Prolog without interactive console (auto exit using -t halt).
    Returns: (status_dict, raw_text)
    """
    generate_prolog_facts()

    if not os.path.exists(SWIPL_EXE):
        return {}, f"❌ Cannot find SWI-Prolog at: {SWIPL_EXE}"
    if not os.path.exists(COURSE_RULES):
        return {}, f"❌ Missing rules file: {COURSE_RULES}"

    goal = "forall(student(_,ID),(write(ID),write(': '),(eligible_graduation(ID)->write('YES');write('NO')),nl))"

    r = subprocess.run(
        [SWIPL_EXE, "-q", "-s", FACTS_FILE, "-s", COURSE_RULES, "-g", goal, "-t", "halt"],
        capture_output=True,
        text=True
    )

    status_dict = {}
    lines = r.stdout.strip().splitlines() if r.stdout else []
    for line in lines:
        parts = line.split(":")
        if len(parts) == 2:
            sid = parts[0].strip().upper()
            status = parts[1].strip()
            status_dict[sid] = status

    raw = (r.stdout if r.stdout else r.stderr) or ""
    return status_dict, raw


# =========================
# ROUTES
# =========================
@app.route("/")
def home():
    return render_template("app.html", page="home", title="Home")


@app.route("/logout")
def logout():
    flash("Logged out (demo).", "success")
    return redirect(url_for("home"))


@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        sid = request.form.get("id", "").strip()
        name = request.form.get("name", "").strip()

        if not sid or not name:
            flash("Please fill in Student ID and Name.", "danger")
            return redirect(url_for("add_student"))

        with get_db() as conn:
            conn.execute("INSERT OR REPLACE INTO students(id, name) VALUES (?, ?)", (sid, name))

        flash("Student saved successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("app.html", page="add_student", title="Register new student")


@app.route("/add_grade", methods=["GET", "POST"])
def add_grade():
    if request.method == "POST":
        sid = request.form.get("id", "").strip()
        subject = request.form.get("subject", "").strip()
        grade_raw = request.form.get("grade", "").strip()

        if not sid or not subject or not grade_raw:
            flash("Please fill Student ID, Course Code, and Grade.", "danger")
            return redirect(url_for("add_grade"))

        try:
            grade = int(grade_raw)
        except ValueError:
            flash("Grade must be a number.", "danger")
            return redirect(url_for("add_grade"))

        with get_db() as conn:
            conn.execute(
                "INSERT INTO grades(student_id, subject, grade) VALUES (?, ?, ?)",
                (sid, subject, grade)
            )

        flash("Grade added successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("app.html", page="add_grade", title="Assign grades")


@app.route("/add_enrollment", methods=["GET", "POST"])
def add_enrollment():
    if request.method == "POST":
        sid = request.form.get("id", "").strip()
        course = request.form.get("course_code", "").strip()

        if not sid or not course:
            flash("Please fill Student ID and Course Code.", "danger")
            return redirect(url_for("add_enrollment"))

        with get_db() as conn:
            conn.execute("INSERT INTO enrollments(student_id, course_code) VALUES (?, ?)", (sid, course))

        flash("Enrollment added successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("app.html", page="add_enrollment", title="Add enrollment")


@app.route("/setup_courses", methods=["GET", "POST"])
def setup_courses():
    if request.method == "POST":
        required = request.form.get("required_course", "").strip()
        course = request.form.get("course_code", "").strip()
        prereq = request.form.get("prereq_code", "").strip()

        if not required and not (course and prereq):
            flash("Fill Required Course OR (Course Code + Prereq Code).", "danger")
            return redirect(url_for("setup_courses"))

        with get_db() as conn:
            if required:
                conn.execute("INSERT OR IGNORE INTO required_courses(course_code) VALUES (?)", (required,))
                flash(f"Required course added: {required}", "success")

            if course and prereq:
                conn.execute(
                    "INSERT INTO prerequisites(course_code, prereq_code) VALUES (?, ?)",
                    (course, prereq)
                )
                flash(f"Prerequisite added: {course} requires {prereq}", "success")

        return redirect(url_for("view_courses"))

    return render_template("app.html", page="setup_courses", title="Course setup")


# =========================
# TABLE VIEWS (generic page="table")
# =========================
@app.route("/view")
def view_students():
    with get_db() as conn:
        rows = conn.execute("SELECT id, name FROM students ORDER BY id").fetchall()

    table_rows = [[i, r["id"], r["name"]] for i, r in enumerate(rows, start=1)]
    return render_template("app.html", page="table", title="Students",
                           headers=["No", "Student ID", "Name"], rows=table_rows)


@app.route("/view_grades")
def view_grades():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT g.student_id, s.name, g.subject, g.grade
            FROM grades g
            LEFT JOIN students s ON s.id = g.student_id
            ORDER BY g.student_id, g.subject
        """).fetchall()

    table_rows = [[i, r["student_id"], r["name"] or "(Unknown)", r["subject"], f"{r['grade']}%"]
                  for i, r in enumerate(rows, start=1)]
    return render_template("app.html", page="table", title="Grades",
                           headers=["No", "Student ID", "Name", "Course", "Grade"], rows=table_rows)


@app.route("/view_enrollments")
def view_enrollments():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT e.student_id, s.name, e.course_code
            FROM enrollments e
            LEFT JOIN students s ON s.id = e.student_id
            ORDER BY e.student_id, e.course_code
        """).fetchall()

    table_rows = [[i, r["student_id"], r["name"] or "(Unknown)", r["course_code"]]
                  for i, r in enumerate(rows, start=1)]
    return render_template("app.html", page="table", title="Enrollments",
                           headers=["No", "Student ID", "Name", "Course Code"], rows=table_rows)


@app.route("/view_courses")
def view_courses():
    with get_db() as conn:
        required = conn.execute("SELECT course_code FROM required_courses ORDER BY course_code").fetchall()
        prereqs = conn.execute("""
            SELECT course_code, prereq_code
            FROM prerequisites
            ORDER BY course_code, prereq_code
        """).fetchall()

    rows = []
    no = 1
    for r in required:
        rows.append([no, "Required", r["course_code"], "-"])
        no += 1
    for p in prereqs:
        rows.append([no, "Prerequisite", p["course_code"], p["prereq_code"]])
        no += 1

    return render_template("app.html", page="table", title="Courses Setup",
                           headers=["No", "Type", "Course", "Prerequisite"], rows=rows)


# =========================
# EXTRA: Top student by subject
# =========================
@app.route("/top_subject")
def top_subject():
    """
    Shows top student for each subject based on max grade.
    """
    with get_db() as conn:
        rows = conn.execute("""
            SELECT g.subject AS subject, g.student_id AS student_id, s.name AS name, MAX(g.grade) AS best_grade
            FROM grades g
            LEFT JOIN students s ON s.id = g.student_id
            GROUP BY g.subject
            ORDER BY g.subject
        """).fetchall()

    table_rows = [[i, r["subject"], r["student_id"], r["name"] or "(Unknown)", f"{r['best_grade']}%"]
                  for i, r in enumerate(rows, start=1)]

    return render_template(
        "app.html",
        page="table",
        title="Top Student by Subject",
        headers=["No", "Subject", "Student ID", "Name", "Best Grade"],
        rows=table_rows
    )


# =========================
# DASHBOARD (matches your maroon UI variables)
# =========================
@app.route("/dashboard")
def dashboard():
    with get_db() as conn:
        students = conn.execute("SELECT id, name FROM students ORDER BY id").fetchall()
        grades = conn.execute("""
            SELECT student_id, subject, grade
            FROM grades
            ORDER BY student_id, subject
        """).fetchall()

    # group grades per student
    grades_by_student = {}
    for g in grades:
        grades_by_student.setdefault(g["student_id"], []).append((g["subject"], g["grade"]))

    def avg_of(lst):
        if not lst:
            return None
        return sum(x for _, x in lst) / len(lst)

    # prolog graduation status
    grad_status, _raw = run_prolog_graduation_status()

    dashboard_rows = []
    distinction_count = 0
    avg_list = []

    for s in students:
        sid = s["id"]
        name = s["name"]
        g_list = grades_by_student.get(sid, [])
        avg = avg_of(g_list)

        avg_text = f"{avg:.1f}%" if avg is not None else "N/A"
        distinction = "YES" if (avg is not None and avg > 80) else "NO"
        if distinction == "YES":
            distinction_count += 1

        courses = [{"code": sub, "grade": gr} for sub, gr in g_list]

        dashboard_rows.append({
            "sid": sid,
            "name": name,
            "courses": courses,
            "avg_text": avg_text,
            "distinction": distinction,
            # If you later add a “Can Graduate?” column in HTML:
            # "can_grad": grad_status.get(sid.upper(), "NO")
        })

        if avg is not None:
            avg_list.append((sid, name, avg))

    # Top student (Part A)
    top_student = None
    if avg_list:
        _sid, _name, _avg = max(avg_list, key=lambda x: x[2])
        top_student = {"sid": _sid, "name": _name, "avg": f"{_avg:.1f}%"}

    # Eligible list (Part B)
    eligible_list = []
    eligible_count = 0
    for s in students:
        sid = s["id"]
        if grad_status.get(sid.upper(), "NO") == "YES":
            eligible_count += 1
            eligible_list.append({"sid": sid, "name": s["name"]})

    kpi = {
        "students": len(students),
        "eligible": eligible_count,
        "distinction": distinction_count
    }

    return render_template(
        "app.html",
        page="dashboard",
        title="Dashboard",
        kpi=kpi,
        dashboard_rows=dashboard_rows,
        top_student=top_student,
        eligible_list=eligible_list
    )


# =========================
# RUN OUTPUT PAGE
# =========================
@app.route("/run")
def run_all():
    haskell_out = run_haskell()
    _grad_dict, prolog_text = run_prolog_graduation_status()
    return render_template("app.html", page="run", title="System Output",
                           haskell_out=haskell_out, prolog_text=prolog_text)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)