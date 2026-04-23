"""
比赛状态自动更新调度器

定时检查并更新比赛状态：
- pending -> open (报名开始)
- open -> ongoing (比赛开始)
- ongoing -> finished (比赛结束)
"""
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.database import AsyncSessionLocal
from app.models import Competition
import asyncio
import logging

logger = logging.getLogger(__name__)


async def update_competition_statuses():
    """更新所有比赛的状态"""
    async with AsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)
        
        # 1. 将已结束的比赛标记为 finished
        await db.execute(
            update(Competition)
            .where(
                Competition.end_time < now,
                Competition.status != "finished"
            )
            .values(status="finished")
        )
        
        # 2. 将已开始的比赛标记为 ongoing
        await db.execute(
            update(Competition)
            .where(
                Competition.start_time <= now,
                Competition.end_time > now,
                Competition.status.in_(["open", "closed"])
            )
            .values(status="ongoing")
        )
        
        # 3. 报名截止但比赛未开始的标记为 closed
        await db.execute(
            update(Competition)
            .where(
                Competition.registration_deadline < now,
                Competition.start_time > now,
                Competition.status == "open"
            )
            .values(status="closed")
        )
        
        await db.commit()
        logger.info("比赛状态自动更新完成")


async def run_scheduler():
    """运行调度器（每5分钟检查一次）"""
    while True:
        try:
            await update_competition_statuses()
        except Exception as e:
            logger.error(f"比赛状态更新失败: {e}")
        
        # 等待5分钟
        await asyncio.sleep(300)


def start_scheduler():
    """启动调度器（在应用启动时调用）"""
    asyncio.create_task(run_scheduler())
