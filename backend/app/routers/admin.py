from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
import json

from app.database import get_db
from app.models import User, Registration, Match, Competition
from app.schemas.registration import RegistrationResponse
from app.routers.auth import get_current_active_user
from datetime import datetime, timezone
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


# ========== 抽签管理接口 ==========

@router.post("/competitions/{competition_id}/draw")
async def execute_draw(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """执行报名抽签
    
    从所有已支付的报名者中随机选取 max_participants 人
    只有开启抽签模式的比赛才能执行
    """
    # 检查权限（只有举办方或管理员可以执行）
    result = await db.execute(
        select(Competition).where(Competition.id == competition_id)
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="比赛不存在"
        )
    
    if competition.organizer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有举办方或管理员可以执行抽签"
        )
    
    if not competition.draw_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该比赛未开启抽签模式"
        )
    
    if competition.draw_status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="抽签已完成，不能重复执行"
        )
    
    # 获取所有已支付的报名
    result = await db.execute(
        select(Registration).where(
            Registration.competition_id == competition_id,
            Registration.status == "paid"
        )
    )
    paid_registrations = result.scalars().all()
    
    if len(paid_registrations) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="没有已支付的报名者，无法执行抽签"
        )
    
    # 更新抽签状态为进行中
    competition.draw_status = "drawing"
    await db.flush()
    
    # 执行随机抽取
    reg_list = list(paid_registrations)
    random.shuffle(reg_list)
    
    # 选取前 max_participants 人
    selected_count = min(competition.max_participants, len(reg_list))
    selected_regs = reg_list[:selected_count]
    unselected_regs = reg_list[selected_count:]
    
    # 更新抽取结果
    for reg in selected_regs:
        reg.draw_selected = True
    for reg in unselected_regs:
        reg.draw_selected = False
    
    # 更新比赛抽签状态
    competition.draw_status = "completed"
    competition.drawn_at = datetime.now(timezone.utc)
    
    await db.commit()
    
    return {
        "message": "抽签完成",
        "total_paid": len(paid_registrations),
        "max_participants": competition.max_participants,
        "selected": selected_count,
        "unselected": len(unselected_regs)
    }


@router.get("/competitions/{competition_id}/draw-results")
async def get_draw_results(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取抽签结果"""
    # 检查权限
    result = await db.execute(
        select(Competition).where(Competition.id == competition_id)
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="比赛不存在"
        )
    
    # 只有举办方、管理员或报名者本人可以查看结果
    # 这里简化处理，只要登录就可以查看
    
    # 获取所有报名及抽签结果
    result = await db.execute(
        select(Registration, User).join(User).where(
            Registration.competition_id == competition_id,
            Registration.status == "paid"
        ).order_by(Registration.created_at)
    )
    registrations = result.all()
    
    selected_list = []
    unselected_list = []
    pending_list = []
    
    for reg, user in registrations:
        entry = {
            "registration_id": reg.id,
            "user_id": user.id,
            "nickname": user.nickname,
            "paid_at": reg.paid_at.isoformat() if reg.paid_at else None
        }
        
        if reg.draw_selected is True:
            selected_list.append(entry)
        elif reg.draw_selected is False:
            unselected_list.append(entry)
        else:
            pending_list.append(entry)
    
    return {
        "competition_id": competition_id,
        "draw_status": competition.draw_status,
        "drawn_at": competition.drawn_at.isoformat() if competition.drawn_at else None,
        "max_participants": competition.max_participants,
        "total_paid": len(registrations),
        "selected_count": len(selected_list),
        "unselected_count": len(unselected_list),
        "pending_count": len(pending_list),
        "selected": selected_list,
        "unselected": unselected_list,
        "pending": pending_list
    }
