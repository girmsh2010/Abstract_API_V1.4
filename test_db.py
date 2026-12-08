from database import MySQLSessionLocal, SQLiteSessionLocal
from sqlalchemy import text


def test_connections():
  print("==========================================")
  print("TESTING DATABASE CONNECTIONS")
  print("==========================================")

  # 1. Test Built-in SQLite Database
  try:
    sqlite_db = SQLiteSessionLocal()
    sqlite_db.execute(text("SELECT 1"))
    print("✅ SUCCESS: Built-in SQLite database is connected!")
    sqlite_db.close()
  except Exception as e:
    print(f"❌ ERROR: Built-in SQLite connection failed: {e}")

  # 2. Test MySQL Workbench Database
  try:
    mysql_db = MySQLSessionLocal()
    mysql_db.execute(text("SELECT 1"))
    print("✅ SUCCESS: MySQL Workbench database is connected!")

    # Test if organizations table exists and can be read
    result = mysql_db.execute(text("SELECT * FROM organizations")).fetchall()
    print(f"📦 Found organizations in MySQL: {result}")

    mysql_db.close()
  except Exception as e:
    print(f"❌ ERROR: MySQL Workbench connection failed: {e}")
    print(
        "💡 Tip: Check your username, password, port, and ensure MySQL Workbench"
        " service is running."
    )

  print("==========================================")


if __name__ == "__main__":
  test_connections()