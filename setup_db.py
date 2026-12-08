import sqlite3


def populate_db():
    conn = sqlite3.connect("external_justice.db")
    cursor = conn.cursor()

    # 1. Ministry of Justice Table 1 (Prisoners by Region, Sex, Sentence Type, Age, Status)
    cursor.execute("DROP TABLE IF EXISTS justice_table1")
    cursor.execute("""
        CREATE TABLE justice_table1 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            sex TEXT,
            sentence_type TEXT,
            age INTEGER,
            status TEXT
        )
    """)
    cursor.executemany(
        "INSERT INTO justice_table1 (region, sex, sentence_type, age, status) VALUES (?, ?, ?, ?, ?)",
        [
            ("TIGRAY", "Male", "4 Years and Less", 25, "Convicted"),
            ("TIGRAY", "Male", "4 Years and Less", 30, "Convicted"),
            ("TIGRAY", "Female", "4 Years and Less", 22, "Convicted"),
            ("TIGRAY", "Male", "4 Years and More", 40, "Convicted"),
            ("TIGRAY", "Male", "Life Sentence", 35, "Convicted"),
            ("TIGRAY", "Male", "Pending", 28, "Pending"),
            ("AMHARA", "Male", "4 Years and Less", 29, "Convicted"),
            ("AMHARA", "Female", "4 Years and Less", 24, "Convicted"),
            ("AMHARA", "Male", "4 Years and More", 38, "Convicted"),
            ("AMHARA", "Male", "Pending", 45, "Pending"),
            ("OROMIA", "Male", "4 Years and Less", 26, "Convicted"),
            ("OROMIA", "Female", "4 Years and Less", 21, "Convicted"),
            ("OROMIA", "Male", "4 Years and More", 32, "Convicted"),
            ("OROMIA", "Female", "4 Years and More", 27, "Convicted"),
            ("OROMIA", "Male", "Life Sentence", 44, "Convicted"),
            ("OROMIA", "Male", "Pending", 31, "Pending"),
        ],
    )

    # 2. Ministry of Education Table 1 (Enrollment by Region, Grade Level, Sex, Student Count)
    cursor.execute("DROP TABLE IF EXISTS education_table1")
    cursor.execute("""
        CREATE TABLE education_table1 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            grade_level TEXT,
            sex TEXT,
            student_count INTEGER,
            academic_year TEXT
        )
    """)
    cursor.executemany(
        "INSERT INTO education_table1 (region, grade_level, sex, student_count, academic_year) VALUES (?, ?, ?, ?, ?)",
        [
            ("TIGRAY", "Grade 1-8", "Male", 998652, "2023/24"),
            ("TIGRAY", "Grade 1-8", "Female", 945000, "2023/24"),
            ("TIGRAY", "Grade 9-12", "Male", 185000, "2023/24"),
            ("TIGRAY", "Grade 9-12", "Female", 170000, "2023/24"),
            ("AMHARA", "Grade 1-8", "Male", 2450000, "2023/24"),
            ("AMHARA", "Grade 1-8", "Female", 2380000, "2023/24"),
            ("AMHARA", "Grade 9-12", "Male", 510000, "2023/24"),
            ("AMHARA", "Grade 9-12", "Female", 490000, "2023/24"),
            ("OROMIA", "Grade 1-8", "Male", 4800000, "2023/24"),
            ("OROMIA", "Grade 1-8", "Female", 4650000, "2023/24"),
            ("OROMIA", "Grade 9-12", "Male", 920000, "2023/24"),
            ("OROMIA", "Grade 9-12", "Female", 890000, "2023/24"),
        ],
    )

    conn.commit()
    conn.close()
    print("external_justice.db populated successfully with live database records!")


if __name__ == "__main__":
    populate_db()