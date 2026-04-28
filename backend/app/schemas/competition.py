from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Literal

class CompetitionBase(BaseModel):
    title: str
    description: Optional[str] = None
    location: str
    start_time: datetime
    end_time: datetime
    registration_deadline: datetime
    registration_fee: float = Field(default=0.0, ge=0)
    max_participants: int = Field(default=100, ge=1)

class CompetitionCreate(CompetitionBase):
    draw_enabled: bool = False  # 是否开启名额抽取

class CompetitionResponse(CompetitionBase):
    id: int
    organizer_id: int
    status: Literal["open", "closed", "ongoing", "finished"]
    created_at: datetime
    current_participants: int = 0  # 当前报名人数
    # 名额抽取相关字段
    draw_enabled: bool = False
    draw_status: Literal["pending", "drawing", "completed"] = "pending"
    drawn_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class CompetitionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    status: Optional[Literal["open", "closed", "ongoing", "finished"]] = None
    registration_deadline: Optional[datetime] = None
    draw_enabled: Optional[bool] = None

class CompetitionDetailResponse(CompetitionResponse):
    """比赛详情响应（包含额外信息）"""
    is_organizer: bool = False  # 当前用户是否是举办方
    is_registered: bool = False  # 当前用户是否已报名
    my_registration_id: Optional[int] = None  # 当前用户的报名ID
    my_draw_result: Optional[bool] = None  # 当前用户的抽取结果
