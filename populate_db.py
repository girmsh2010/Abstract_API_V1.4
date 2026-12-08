import sqlite3
import os

def create_dedicated_databases():
    current_dir = os.path.dirname(os.path.abspath(__file__))

    # -------------------------------------------------------------
    # 1. Justice Database (`external_justice.db`)
    # -------------------------------------------------------------
    justice_db_path = os.path.join(current_dir, "external_justice.db")
    conn_j = sqlite3.connect(justice_db_path)
    cur_j = conn_j.cursor()

    cur_j.execute("DROP TABLE IF EXISTS justice_table1")
    cur_j.execute("""
        CREATE TABLE justice_table1 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            sex TEXT,
            sentence_type TEXT,
            age INTEGER,
            status TEXT,
            fiscal_year DATE
        )
    """)
    cur_j.executemany(
        "INSERT INTO justice_table1 (region, sex, sentence_type, age, status, fiscal_year) VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("TIGRAY", "Male", "Life Sentence", 28, "Convicted", "2025-07-08"),
            ("TIGRAY", "Female", "4 Years and Less", 22, "Convicted", "2025-07-08"),
            ("AMHARA", "Male", "4 Years and More", 35, "Convicted", "2024-07-08"),
            ("OROMIA", "Male", "Life Sentence", 42, "Convicted", "2025-07-08"),
        ],
    )

    cur_j.execute("DROP TABLE IF EXISTS justice_table2")
    cur_j.execute("""
        CREATE TABLE justice_table2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            court_type TEXT,
            cases_opened INTEGER,
            cases_closed INTEGER,
            fiscal_year DATE
        )
    """)
    cur_j.executemany(
        "INSERT INTO justice_table2 (region, court_type, cases_opened, cases_closed, fiscal_year) VALUES (?, ?, ?, ?, ?)",
        [
            ("TIGRAY", "High Court", 120, 95, "2025-07-08"),
            ("AMHARA", "Supreme Court", 85, 80, "2024-07-08"),
            ("OROMIA", "Federal First Instance", 340, 310, "2025-07-08"),
        ],
    )

    cur_j.execute("DROP TABLE IF EXISTS justice_traffic_accidents")
    cur_j.execute("""
        CREATE TABLE justice_traffic_accidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_amharic TEXT NOT NULL,
            region_english TEXT NOT NULL,
            year INTEGER NOT NULL,
            metric_category TEXT NOT NULL,
            metric_type TEXT NOT NULL,
            gender TEXT,
            value INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    traffic_records = [
        ("አፋር", "AFAR", 2016, "ACCIDENT", "DEATH", None, 75),
        ("አፋር", "AFAR", 2016, "ACCIDENT", "SERIOUS_INJURY", None, 76),
        ("አፋር", "AFAR", 2016, "ACCIDENT", "SLIGHT_INJURY", None, 94),
        ("አፋር", "AFAR", 2016, "ACCIDENT", "PROPERTY_DAMAGE", None, 110),
        ("አፋር", "AFAR", 2016, "VICTIM", "DEATH", "MALE", 75),
        ("አፋር", "AFAR", 2016, "VICTIM", "DEATH", "FEMALE", 5),
        ("አፋር", "AFAR", 2016, "VICTIM", "SERIOUS_INJURY", "MALE", 76),
        ("አፋር", "AFAR", 2016, "VICTIM", "SERIOUS_INJURY", "FEMALE", 7),
        ("አፋር", "AFAR", 2016, "VICTIM", "SLIGHT_INJURY", "MALE", 94),
        ("አፋር", "AFAR", 2016, "VICTIM", "SLIGHT_INJURY", "FEMALE", 7),
        
        ("አማራ", "AMHARA", 2016, "ACCIDENT", "DEATH", None, 319),
        ("አማራ", "AMHARA", 2016, "ACCIDENT", "SERIOUS_INJURY", None, 203),
        ("አማራ", "AMHARA", 2016, "ACCIDENT", "SLIGHT_INJURY", None, 136),
        ("አማራ", "AMHARA", 2016, "ACCIDENT", "PROPERTY_DAMAGE", None, 395),
        ("አማራ", "AMHARA", 2016, "VICTIM", "DEATH", "MALE", 326),
        ("አማራ", "AMHARA", 2016, "VICTIM", "DEATH", "FEMALE", 102),
        ("አማራ", "AMHARA", 2016, "VICTIM", "SERIOUS_INJURY", "MALE", 351),
        ("አማራ", "AMHARA", 2016, "VICTIM", "SERIOUS_INJURY", "FEMALE", 120),
        ("አማራ", "AMHARA", 2016, "VICTIM", "SLIGHT_INJURY", "MALE", 288),
        ("አማራ", "AMHARA", 2016, "VICTIM", "SLIGHT_INJURY", "FEMALE", 15),

        ("ኦሮሚያ", "OROMIA", 2016, "ACCIDENT", "DEATH", None, 1108),
        ("ኦሮሚያ", "OROMIA", 2016, "ACCIDENT", "SERIOUS_INJURY", None, 622),
        ("ኦሮሚያ", "OROMIA", 2016, "ACCIDENT", "SLIGHT_INJURY", None, 389),
        ("ኦሮሚያ", "OROMIA", 2016, "ACCIDENT", "PROPERTY_DAMAGE", None, 1657),
        ("ኦሮሚያ", "OROMIA", 2016, "VICTIM", "DEATH", "MALE", 1090),
        ("ኦሮሚያ", "OROMIA", 2016, "VICTIM", "DEATH", "FEMALE", 318),
        ("ኦሮሚያ", "OROMIA", 2016, "VICTIM", "SERIOUS_INJURY", "MALE", 887),
        ("ኦሮሚያ", "OROMIA", 2016, "VICTIM", "SERIOUS_INJURY", "FEMALE", 371),
        ("ኦሮሚያ", "OROMIA", 2016, "VICTIM", "SLIGHT_INJURY", "MALE", 792),
        ("ኦሮሚያ", "OROMIA", 2016, "VICTIM", "SLIGHT_INJURY", "FEMALE", 277)
    ]
    cur_j.executemany(
        "INSERT INTO justice_traffic_accidents (region_amharic, region_english, year, metric_category, metric_type, gender, value) VALUES (?, ?, ?, ?, ?, ?, ?)",
        traffic_records
    )
    conn_j.commit()
    conn_j.close()

    # -------------------------------------------------------------
    # 2. Education Database (`external_education.db`)
    # -------------------------------------------------------------
    edu_db_path = os.path.join(current_dir, "external_education.db")
    conn_e = sqlite3.connect(edu_db_path)
    cur_e = conn_e.cursor()

    cur_e.execute("DROP TABLE IF EXISTS education_table1")
    cur_e.execute("""
        CREATE TABLE education_table1 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            grade_level TEXT,
            sex TEXT,
            student_count INTEGER,
            academic_year TEXT,
            fiscal_year DATE
        )
    """)
    cur_e.executemany(
        "INSERT INTO education_table1 (region, grade_level, sex, student_count, academic_year, fiscal_year) VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("TIGRAY", "Grade 1-8", "Male", 998652, "2023/24", "2025-07-08"),
            ("TIGRAY", "Grade 1-8", "Female", 945000, "2023/24", "2025-07-08"),
            ("AMHARA", "Grade 9-12", "Male", 510000, "2023/24", "2024-07-08"),
            ("OROMIA", "Grade 1-8", "Female", 4650000, "2023/24", "2025-07-08"),
        ],
    )

    cur_e.execute("DROP TABLE IF EXISTS education_table2")
    cur_e.execute("""
        CREATE TABLE education_table2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            primary_schools INTEGER,
            secondary_schools INTEGER,
            universities INTEGER,
            fiscal_year DATE
        )
    """)
    cur_e.executemany(
        "INSERT INTO education_table2 (region, primary_schools, secondary_schools, universities, fiscal_year) VALUES (?, ?, ?, ?, ?)",
        [
            ("TIGRAY", 1200, 150, 4, "2025-07-08"),
            ("AMHARA", 3400, 420, 8, "2024-07-08"),
            ("OROMIA", 5800, 680, 11, "2025-07-08"),
        ],
    )
    conn_e.commit()
    conn_e.close()

    # -------------------------------------------------------------
    # 3. Health Database (`external_health.db`)
    # -------------------------------------------------------------
    health_db_path = os.path.join(current_dir, "external_health.db")
    conn_h = sqlite3.connect(health_db_path)
    cur_h = conn_h.cursor()

    cur_h.execute("DROP TABLE IF EXISTS health_table1")
    cur_h.execute("""
        CREATE TABLE health_table1 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            hospitals INTEGER,
            health_centers INTEGER,
            total_beds INTEGER,
            fiscal_year DATE
        )
    """)
    cur_h.executemany(
        "INSERT INTO health_table1 (region, hospitals, health_centers, total_beds, fiscal_year) VALUES (?, ?, ?, ?, ?)",
        [
            ("TIGRAY", 18, 220, 3500, "2025-07-08"),
            ("AMHARA", 82, 850, 12400, "2024-07-08"),
            ("OROMIA", 115, 1380, 18900, "2025-07-08"),
            ("ADDIS ABABA", 45, 110, 8200, "2025-07-08"),
        ],
    )
    conn_h.commit()
    conn_h.close()

    print("✅ Created dedicated databases: external_justice.db, external_education.db, and external_health.db!")

if __name__ == "__main__":
    create_dedicated_databases()