from database import Base
from sqlalchemy import Column, Integer, String, Boolean


class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    username = Column(String(100), unique=True, index=True)
    password = Column(String(255))
    organization = Column(String(255))
    role = Column(String(100))
    is_active = Column(Boolean, default=True, nullable=False)  # Added to support account disable/enable feature


class DataRecordModel(Base):
    __tablename__ = "data_records"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255))
    category = Column(String(100))
    value = Column(Integer)
    organization = Column(String(255))