from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, Literal

class UserBase(BaseModel):
    username: str
    nickname: str
    email: EmailStr
    role: Literal["organizer", "player"] = "player"

class UserCreate(UserBase):
    ZINFOID_06Q: str

class UserResponse(UserBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    username: str
    ZINFOID_07Q: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
