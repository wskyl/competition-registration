from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import engine, Base
from app.config import settings
from app.utils.rate_limit import setup_rate_limiting, limiter
from app.services.scheduler import start_scheduler

# 导入路由
from app.routers import auth, register, competitions, admin

# 确保模型被导入以创建表
from app.models import User, Registration, Competition, Payment, Match

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # 启动比赛状态自动更新调度器
    start_scheduler()
    
    yield
    # 关闭时清理
    await engine.dispose()

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan
)

# 设置限流
setup_rate_limiting(app)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8888",
        "http://127.0.0.1:8888",
        "http://0.0.0.0:8888"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(register.router, prefix="/api/register", tags=["报名"])
app.include_router(competitions.router, prefix="/api/competitions", tags=["比赛"])
app.include_router(admin.router, prefix="/api/admin", tags=["管理"])

@app.get("/")
async def root():
    return {
        "message": "竞技宝 - 比赛报名系统 API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
