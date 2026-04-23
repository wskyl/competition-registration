from pydantic_settings import BaseSettings
from pydantic import field_validator
import os

class Settings(BaseSettings):
    APP_NAME: str = "竞技宝 - 比赛报名系统"
    DEBUG: bool = True
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    DATABASE_URL: str = "sqlite+aiosqlite:///./competition.db"
    
    # 支付回调密钥 - 用于验证支付平台回调的签名
    # 生产环境必须从环境变量读取，不可硬编码
    PAYMENT_CALLBACK_KEY: str = ""
    
    @field_validator('SECRET_KEY')
    @classmethod
    def validate_SECRET_key(cls, v: str) -> str:
        """验证 JWT 密钥不为默认值或空"""
        if not v:
            # 开发环境使用默认值，生产环境必须设置
            if os.getenv("ENVIRONMENT") == "production":
                raise ValueError("生产环境必须设置 SECRET_KEY 环境变量")
            # 开发环境返回临时密钥（仅用于测试）
            return "dev-temp-key-change-in-production"
        # 检查是否使用了明显的默认/弱密钥
        weak_keys = ["your-secret-key-change-in-production", "123456", "admin", "secret"]
        if v.lower() in weak_keys:
            if os.getenv("ENVIRONMENT") == "production":
                raise ValueError(f"生产环境不能使用弱密钥: {v}")
        return v
    
    @field_validator('PAYMENT_CALLBACK_KEY')
    @classmethod
    def validate_payment_key(cls, v: str) -> str:
        """验证支付密钥不为空"""
        if not v:
            if os.getenv("ENVIRONMENT") == "production":
                raise ValueError("生产环境必须设置 PAYMENT_CALLBACK_KEY 环境变量")
            return "dev-payment-key-change-in-production"
        return v
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # 允许 .env 中有未定义的字段

settings = Settings()
