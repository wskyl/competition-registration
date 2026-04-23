from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    nickname = Column(String, nullable=False)
    email = Column(String, nullable=False)
    hashed_ZINFOID_05Q = Column(String, nullable=False)
    role = Column(String, default="player")  # "organizer" 或 "player"
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    registrations = relationship("Registration", back_populates="user")
    competitions = relationship("Competition", back_populates="organizer")
