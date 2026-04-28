#!/usr/bin/env python3
"""
重新初始化数据库脚本
用于在模型更改后重新创建表结构
"""

import asyncio
import os
import sys

# 添加backend到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.ext.asyncio import create_async_engine
from app.database import Base, engine
from app.models import User, Registration, Competition, Payment, Match

async def reset_database():
    """删除并重新创建所有表"""
    print("正在重新初始化数据库...")
    
    # 删除所有表
    async with engine.begin() as conn:
        print("删除旧表...")
        await conn.run_sync(Base.metadata.drop_all)
    
    # 创建新表
    async with engine.begin() as conn:
        print("创建新表...")
        await conn.run_sync(Base.metadata.create_all)
    
    print("数据库重新初始化完成！")
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(reset_database())
