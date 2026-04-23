from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class Registration(Base):
    __tablename__ = "registrations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    competition_id = Column(Integer, ForeignKey("competitions.id"), nullable=False)  # 关联比赛
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=True)  # 关联对战（可选）
    status = Column(String, default="pending")  # pending/paid/cancelled/matched
    paid_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="registrations")
    competition = relationship("Competition", back_populates="registrations")
    payments = relationship("Payment", back_populates="registration")
    match = relationship("Match", back_populates="registrations")
