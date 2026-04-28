from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from .competition import CompetitionResponse

class RegistrationCreate(BaseModel):
    competition_id: int

class RegistrationResponse(BaseModel):
    id: int
    user_id: int
    competition_id: int
    status: str  # pending/paid/cancelled
    paid_at: Optional[datetime]
    created_at: datetime
    competition: Optional[CompetitionResponse] = None
    
    class Config:
        from_attributes = True

class MyRegistrationResponse(BaseModel):
    id: int
    competition: CompetitionResponse
    status: str
    paid_at: Optional[datetime]
    created_at: datetime
    draw_selected: Optional[bool] = None  # 抽取结果
    
    class Config:
        from_attributes = True
        
class RegistrationWithUserResponse(BaseModel):
    """报名详情（包含用户信息，用于举办方查看）"""
    id: int
    user_id: int
    username: str
    nickname: str
    email: str
    status: str
    draw_selected: Optional[bool] = None
    paid_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class PaymentCreate(BaseModel):
    registration_id: int
    amount: float
    payment_method: str  # alipay/wechat

class PaymentResponse(BaseModel):
    id: int
    registration_id: int
    amount: float
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True
