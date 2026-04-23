from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "竞技宝 - 比赛报名系统"
    DEBUG: bool = True
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    DATABASE_URL: str = "sqlite+aiosqlite:///./competition.db"
    
    class Config:
        env_file = ".env"

settings = Settings()
