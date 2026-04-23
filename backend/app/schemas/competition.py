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
    pass

class CompetitionResponse(CompetitionBase):
    id: int
    organizer_id: int
    status: Literal["open", "closed", "ongoing", "finished"]
    created_at: datetime
    current_participants: int = 0  # 当前报名人数
    
    class Config:
        from_attributes = True

class CompetitionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    status: Optional[Literal["open", "closed", "ongoing", "finished"]] = None
    registration_deadline: Optional[datetime] = None
