from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class Competition(Base):
    __tablename__ = "competitions"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)  # 比赛标题
    description = Column(Text, nullable=True)  # 比赛描述
    location = Column(String, nullable=False)  # 比赛地点
    
    # 时间段
    start_time = Column(DateTime(timezone=True), nullable=False)  # 开始时间
    end_time = Column(DateTime(timezone=True), nullable=False)  # 结束时间
    registration_deadline = Column(DateTime(timezone=True), nullable=False)  # 报名截止时间
    
    registration_fee = Column(Float, default=0.0)  # 报名费
    max_participants = Column(Integer, default=100)  # 最大人数
    
    # 名额抽取相关字段
    draw_enabled = Column(Boolean, default=False)  # 是否开启名额抽取
    draw_status = Column(String, default="pending")  # pending/drawing/completed - 抽取状态
    drawn_at = Column(DateTime(timezone=True), nullable=True)  # 抽取完成时间
    
    organizer_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # 举办方
    status = Column(String, default="open")  # open/closed/ongoing/finished
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    organizer = relationship("User", back_populates="competitions")
    registrations = relationship("Registration", back_populates="competition")
