import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE_DIR, "university.db")

SQL = """
DELETE FROM grades;
DELETE FROM enrollments;
DELETE FROM prerequisites;
DELETE FROM required_courses;
DELETE FROM students;

INSERT INTO students (id, name) VALUES
('AM2512021567','NURBASYIERAH BALQIS BINTI HAZIZAN'),
('AM2512021868','NUR AIN BIN SYUKRI'),
('AM2512021569','NURUL FADILAH BINTI SHARIZAL'),
('AM2512021407','MUHAMAD ALI BIN ABU BAKAR');

INSERT INTO required_courses (course_code) VALUES
('TNW2241'),
('CS111'),
('CS123'),
('CS124');

INSERT INTO prerequisites (course_code, prereq_code) VALUES
('CS111','CS123'),
('CS124','CS123'),
('CS124','CS111');

INSERT INTO enrollments (student_id, course_code) VALUES
('AM2512021567','TNW2241'),
('AM2512021567','CS123'),
('AM2512021567','CS111'),
('AM2512021567','CS124'),

('AM2512021868','TNW2241'),
('AM2512021868','CS123'),
('AM2512021868','CS111'),

('AM2512021569','TNW2241'),
('AM2512021569','CS123'),
('AM2512021569','CS111'),
('AM2512021569','CS124'),

('AM2512021407','CS123'),
('AM2512021407','CS111'),
('AM2512021407','CS124');

INSERT INTO grades (student_id, subject, grade) VALUES
('AM2512021567','TNW2241',88),
('AM2512021567','CS123',84),
('AM2512021567','CS111',90),
('AM2512021567','CS124',86),

('AM2512021868','TNW2241',75),
('AM2512021868','CS123',70),
('AM2512021868','CS111',78),

('AM2512021569','TNW2241',82),
('AM2512021569','CS123',79),
('AM2512021569','CS111',85),
('AM2512021569','CS124',80),

('AM2512021407','CS123',62),
('AM2512021407','CS111',68),
('AM2512021407','CS124',72);
"""

def main():
    if not os.path.exists(DB):
        print("❌ university.db not found at:", DB)
        print("Make sure seed_db.py is in the same folder as app.py and university.db")
        return

    conn = sqlite3.connect(DB)
    try:
        conn.executescript(SQL)
        conn.commit()
        print("✅ Seed done! Inserted 4 students + courses + grades.")
        print("DB location:", DB)
    finally:
        conn.close()

if __name__ == "__main__":
    main()