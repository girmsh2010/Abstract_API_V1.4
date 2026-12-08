from database import get_db, get_mysql_db
from fastapi import APIRouter, Depends, HTTPException
from models import UserModel
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

auth_router = APIRouter(prefix="/api", tags=["Auth"])


class UserRegister(BaseModel):
    name: str
    username: str
    password: str
    organization: str
    role: str


class UserLogin(BaseModel):
    username: str
    password: str


class PasswordResetRequest(BaseModel):
    username: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    username: str
    old_password: str
    new_password: str


class UserStatusRequest(BaseModel):
    username: str
    is_active: bool


@auth_router.post("/register")
def register_user(user: UserRegister, db: Session = Depends(get_db)):
    try:
        existing_user = (
            db.query(UserModel).filter(UserModel.username == user.username).first()
        )
        if existing_user:
            return {"success": False, "message": "Username already exists!"}

        new_user = UserModel(
            name=user.name,
            username=user.username,
            password=user.password,
            organization=user.organization,
            role=user.role,
            is_active=True,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return {"success": True, "message": "User registered successfully!"}
    except Exception as e:
        return {"success": False, "message": f"Registration error: {str(e)}"}


@auth_router.post("/login")
@auth_router.post("/login/")
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    try:
        db_user = (
            db.query(UserModel)
            .filter(
                UserModel.username == user.username,
                UserModel.password == user.password,
            )
            .first()
        )
        if not db_user:
            return {"success": False, "message": "Invalid username or password!"}

        # Check if the account has been disabled by an admin
        if not getattr(db_user, "is_active", True):
            return {"success": False, "message": "Your account has been disabled by an administrator."}

        return {
            "success": True,
            "message": "Login successful!",
            "username": db_user.username,
            "organization": db_user.organization,
            "role": db_user.role,
        }
    except Exception as e:
        return {"success": False, "message": f"Login error: {str(e)}"}


@auth_router.get("/users")
def get_all_users_array(db: Session = Depends(get_db)):
    """Direct array endpoint for frontend grid tables expecting [...]"""
    try:
        users = db.query(UserModel).all()
        return [{
            "id": u.id,
            "name": u.name,
            "username": u.username,
            "organization": u.organization,
            "role": u.role,
            "is_active": getattr(u, "is_active", True)
        } for u in users]
    except Exception as e:
        return []


@auth_router.get("/users/list")
def list_users(db: Session = Depends(get_db)):
    """Admin endpoint to list all registered users (wrapper format)"""
    try:
        users = db.query(UserModel).all()
        user_list = [{
            "id": u.id,
            "name": u.name,
            "username": u.username,
            "organization": u.organization,
            "role": u.role,
            "is_active": getattr(u, "is_active", True)
        } for u in users]
        return {"success": True, "users": user_list}
    except Exception as e:
        return {"success": False, "message": f"Error fetching users: {str(e)}"}


@auth_router.post("/users/reset-password")
def reset_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    """Admin endpoint to reset a user's password to default '1234'"""
    try:
        user = db.query(UserModel).filter(UserModel.username == payload.username).first()
        if not user:
            return {"success": False, "message": "User not found!"}
        
        # Force default password to 1234
        user.password = "1234"
        db.commit()
        return {"success": True, "message": f"Password for {payload.username} has been reset to default: 1234"}
    except Exception as e:
        return {"success": False, "message": f"Error resetting password: {str(e)}"}

@auth_router.post("/users/change-password")
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db)):
    """Allows any logged-in user to change their own password"""
    try:
        user = db.query(UserModel).filter(UserModel.username == payload.username).first()
        if not user:
            return {"success": False, "message": "User not found!"}
        
        if user.password != payload.old_password:
            return {"success": False, "message": "Incorrect current password!"}
        
        user.password = payload.new_password
        db.commit()
        return {"success": True, "message": "Password changed successfully!"}
    except Exception as e:
        return {"success": False, "message": f"Error changing password: {str(e)}"}


@auth_router.post("/users/toggle-status")
def toggle_user_status(payload: UserStatusRequest, db: Session = Depends(get_db)):
    """Admin endpoint to enable or disable a user account"""
    try:
        user = db.query(UserModel).filter(UserModel.username == payload.username).first()
        if not user:
            return {"success": False, "message": "User not found!"}
        
        user.is_active = payload.is_active
        db.commit()
        status_word = "enabled" if payload.is_active else "disabled"
        return {"success": True, "message": f"User {payload.username} has been {status_word} successfully!"}
    except Exception as e:
        return {"success": False, "message": f"Error updating user status: {str(e)}"}


@auth_router.get("/organizations")
def get_organizations(mysql_db: Session = Depends(get_mysql_db)):
    """Fetches distinct, trimmed organizations directly from MySQL Workbench"""
    try:
        query = text(
            "SELECT DISTINCT TRIM(name) FROM organizations WHERE name IS NOT NULL"
            " AND name != ''"
        )
        result = mysql_db.execute(query).fetchall()

        org_list = [row[0] for row in result if row[0]]

        if not org_list:
            org_list = ["Ministry of Justice", "Ministry of Education"]

        return {"success": True, "organizations": org_list}
    except Exception as e:
        print(f"Error fetching organizations from MySQL: {e}")
        return {
            "success": True,
            "organizations": [
                "Ministry of Justice",
                "Ministry of Education",
                "Ministry of Health",
                "Ministry of Agriculture",
            ],
        }