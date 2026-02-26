import sqlite3

DB_NAME = "university.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    # Students
    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL
    )
    """)

    # Grades (store each grade row, you can add subject too)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS grades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        subject TEXT NOT NULL,
        grade INTEGER NOT NULL,
        FOREIGN KEY(student_id) REFERENCES students(id)
    )
    """)

    # Enrollments (for Prolog facts)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        course_code TEXT NOT NULL,
        FOREIGN KEY(student_id) REFERENCES students(id)
    )
    """)

    # Prerequisites
    cur.execute("""
    CREATE TABLE IF NOT EXISTS prerequisites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_code TEXT NOT NULL,
        prereq_code TEXT NOT NULL
    )
    """)

    # Required courses for graduation
    cur.execute("""
    CREATE TABLE IF NOT EXISTS required_courses (
        course_code TEXT PRIMARY KEY
    )
    """)

    conn.commit()
    conn.close()
    print("✅ Database created/updated: university.db")

if __name__ == "__main__":
    init_db()