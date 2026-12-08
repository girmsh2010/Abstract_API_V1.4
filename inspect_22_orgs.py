import sqlite3
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# MySQL Connection to fetch the 22 organization slugs
MYSQL_DATABASE_URL = "mysql+pymysql://root:1234@localhost:3306/fastapi_login_db"
mysql_engine = create_engine(MYSQL_DATABASE_URL)
MySQLSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=mysql_engine)

def get_registered_org_slugs():
    """Fetches all organization slugs directly from MySQL."""
    try:
        session = MySQLSessionLocal()
        query = text("SELECT * FROM organizations")
        result = session.execute(query)
        rows = result.fetchall()
        keys = result.keys()
        session.close()

        slugs = []
        for row in rows:
            row_dict = dict(zip(keys, row))
            name = (
                row_dict.get("name") or 
                row_dict.get("org_name") or 
                str(row[1] if len(row) > 1 else row[0])
            )
            slug = (
                row_dict.get("slug") or 
                row_dict.get("code") or 
                str(name).lower().replace("ministry of ", "").replace(" ", "_").strip()
            )
            slugs.append(str(slug).lower().strip())
        return slugs
    except Exception as e:
        print(f"❌ Error fetching organizations from MySQL: {e}")
        return []

def inspect_all_org_databases():
    org_slugs = get_registered_org_slugs()
    print(f"📋 Found {len(org_slugs)} registered organizations in MySQL.\n")

    for slug in org_slugs:
        db_file = f"external_{slug}.db"
        print(f"--------------------------------------------------")
        print(f"🏢 Org Slug: {slug}")
        print(f"📂 Database File: {db_file}")
        
        if os.path.exists(db_file):
            try:
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
                tables = [row[0] for row in cursor.fetchall()]
                
                print(f"   Status: ✅ File exists ({len(tables)} tables)")
                for t in tables:
                    cursor.execute(f"SELECT COUNT(*) FROM `{t}`")
                    row_count = cursor.fetchone()[0]
                    print(f"     ├── Table: {t} ({row_count} rows)")
                conn.close()
            except Exception as e:
                print(f"   Status: ❌ Error reading file: {e}")
        else:
            print(f"   Status: ⚠️ File not created/copied yet (No data saved)")
        print()

if __name__ == "__main__":
    inspect_all_org_databases()