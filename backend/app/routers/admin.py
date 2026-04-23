from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
import json

from app.database import get_db
from app.models import User, Registration, Match
from app.schemas.registration import RegistrationResponse
from app.routers.auth import get_current_active_user
import random

router = APIRouter()

@router.get("/registrations", response_model=List[RegistrationResponse])
async def list_registrations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取所有报名列表"""
    result = await db.execute(
        select(Registration).order_by(Registration.created_at.desc())
    )
    return result.scalars().all()

@router.get("/registrations/paid", response_model=List[RegistrationResponse])
async def list_paid_registrations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取已支付的报名列表"""
    result = await db.execute(
        select(Registration).where(Registration.status == "paid")
    )
    return result.scalars().all()

@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取统计数据"""
    # 总报名数
    result = await db.execute(select(func.count()).select_from(Registration))
    total = result.scalar()
    
    # 已支付数
    result = await db.execute(
        select(func.count()).select_from(Registration).where(Registration.status == "paid")
    )
    paid = result.scalar()
    
    # 待匹配数（已支付但未匹配）
    result = await db.execute(
        select(func.count()).select_from(Registration).where(
            Registration.status == "paid"
        )
    )
    waiting = result.scalar()
    
    return {
        "total_registrations": total,
        "paid_registrations": paid,
        "waiting_for_match": waiting
    }

@router.post("/match/random")
async def random_match(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """随机匹配对战选手"""
    # 获取所有已支付但未匹配的报名
    result = await db.execute(
        select(Registration).where(Registration.status == "paid")
    )
    registrations = result.scalars().all()
    
    if len(registrations) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="报名选手不足2人，无法匹配"
        )
    
    # 随机打乱
    reg_list = list(registrations)
    random.shuffle(reg_list)
    
    matches = []
    for i in range(0, len(reg_list) - 1, 2):
        reg1 = reg_list[i]
        reg2 = reg_list[i + 1]
        
        # 创建比赛
        match = Match(
            player1_id=reg1.user_id,
            player2_id=reg2.user_id,
            status="ongoing"
        )
        db.add(match)
        await db.flush()
        
        # 更新报名状态
        reg1.status = "matched"
        reg1.match_id = match.id
        reg2.status = "matched"
        reg2.match_id = match.id
        
        matches.append({
            "match_id": match.id,
            "player1": reg1.user_id,
            "player2": reg2.user_id
        })
    
    await db.commit()
    
    return {
        "message": "随机匹配完成",
        "matches_created": len(matches),
        "matches": matches
    }

@router.get("/matches")
async def list_matches(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取所有比赛列表"""
    result = await db.execute(select(Match).order_by(Match.created_at.desc()))
    matches = result.scalars().all()
    
    match_list = []
    for match in matches:
        match_list.append({
            "id": match.id,
            "player1_id": match.player1_id,
            "player2_id": match.player2_id,
            "status": match.status,
            "created_at": match.created_at.isoformat() if match.created_at else None
        })
    
    return match_list
