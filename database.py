from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 1. SQLite Connection (For Users & Built-in data)
SQLITE_DATABASE_URL = "sqlite:///./auth_users.db"
sqlite_engine = create_engine(
    SQLITE_DATABASE_URL, connect_args={"check_same_thread": False}
)
SQLiteSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=sqlite_engine
)

# Alias required by main.py for startup seeding
SessionLocal = SQLiteSessionLocal

# 2. MySQL Workbench Connection (Specifically for the Organization table)
MYSQL_DATABASE_URL = (
    "mysql+pymysql://root:1234@localhost:3306/fastapi_login_db"
)
mysql_engine = create_engine(MYSQL_DATABASE_URL)
MySQLSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=mysql_engine
)

Base = declarative_base()


# Dependency for SQLite (Users / Built-in)
def get_db():
    db = SQLiteSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Dependency specifically for MySQL Workbench (Organizations)
def get_mysql_db():
    db = MySQLSessionLocal()
    try:
        yield db
    finally:
        db.close()