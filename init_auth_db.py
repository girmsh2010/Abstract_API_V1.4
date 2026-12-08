from database import sqlite_engine, Base
from models import UserModel
from sqlalchemy.orm import sessionmaker

def initialize_database():
    print("Initializing database tables in auth_users.db...")
    Base.metadata.create_all(bind=sqlite_engine)

    Session = sessionmaker(bind=sqlite_engine)
    db = Session()

    try:
        # Check if default admin account exists, create if not
        existing_admin = db.query(UserModel).filter(UserModel.username == "admin").first()
        if not existing_admin:
            test_user = UserModel(
                name="System Administrator",
                username="admin",
                password="1234",
                organization="Ministry of Justice",
                role="Admin",
                is_active=True
            )
            db.add(test_user)
            db.commit()
            print("\n[SUCCESS] Created default admin user (username: admin | password: 1234)")
        else:
            print("\n[INFO] Admin user 'admin' already exists.")
    except Exception as e:
        print(f"\n[ERROR] Initialization error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    initialize_database()