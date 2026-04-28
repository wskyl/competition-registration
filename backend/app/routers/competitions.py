from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from datetime import datetime
from typing import List
import random

from app.database import get_db
from app.models import User, Competition, Registration
from app.schemas.competition import (
    CompetitionCreate, CompetitionResponse, CompetitionUpdate, CompetitionDetailResponse
)
from app.routers.auth import get_current_active_user

router = APIRouter()


@router.post("/create", response_model=CompetitionResponse)
async def create_competition(
    competition_data: CompetitionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """举办方创建比赛"""
    # 检查权限
    if current_user.role != "organizer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有举办方可以创建比赛"
        )
    
    # 检查时间逻辑
    if competition_data.start_time >= competition_data.end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="比赛结束时间必须晚于开始时间"
        )
    
    if competition_data.registration_deadline >= competition_data.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="报名截止时间必须早于比赛开始时间"
        )
    
    # 创建比赛
    competition = Competition(
        **competition_data.model_dump(),
        organizer_id=current_user.id
    )
    db.add(competition)
    await db.commit()
    await db.refresh(competition)
    
    return competition


@router.get("/my", response_model=List[CompetitionResponse])
async def get_my_competitions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """举办方查看自己发布的比赛"""
    if current_user.role != "organizer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有举办方可以查看"
        )
    
    result = await db.execute(
        select(Competition).where(Competition.organizer_id == current_user.id)
    )
    competitions = result.scalars().all()
    
    # 计算当前报名人数
    response_list = []
    for comp in competitions:
        count_result = await db.execute(
            select(func.count()).select_from(Registration).where(
                and_(Registration.competition_id == comp.id, Registration.status != "cancelled")
            )
        )
        current_count = count_result.scalar()
        
        comp_dict = {
            "id": comp.id,
            "title": comp.title,
            "description": comp.description,
            "location": comp.location,
            "start_time": comp.start_time,
            "end_time": comp.end_time,
            "registration_deadline": comp.registration_deadline,
            "registration_fee": comp.registration_fee,
            "max_participants": comp.max_participants,
            "organizer_id": comp.organizer_id,
            "status": comp.status,
            "created_at": comp.created_at,
            "current_participants": current_count,
            "draw_enabled": comp.draw_enabled,
            "draw_status": comp.draw_status,
            "drawn_at": comp.drawn_at
        }
        response_list.append(comp_dict)
    
    return response_list


@router.get("/list", response_model=List[CompetitionResponse])
async def list_competitions(
    status: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """查看所有比赛列表（选手和举办方都可以）"""
    query = select(Competition)
    
    if status:
        query = query.where(Competition.status == status)
    else:
        # 默认只显示开放报名的比赛
        query = query.where(Competition.status == "open")
    
    # 只显示报名截止时间在未来的比赛
    query = query.where(Competition.registration_deadline > datetime.utcnow())
    query = query.order_by(Competition.start_time)
    
    result = await db.execute(query)
    competitions = result.scalars().all()
    
    # 计算当前报名人数
    response_list = []
    for comp in competitions:
        count_result = await db.execute(
            select(func.count()).select_from(Registration).where(
                and_(Registration.competition_id == comp.id, Registration.status != "cancelled")
            )
        )
        current_count = count_result.scalar()
        
        comp_dict = {
            "id": comp.id,
            "title": comp.title,
            "description": comp.description,
            "location": comp.location,
            "start_time": comp.start_time,
            "end_time": comp.end_time,
            "registration_deadline": comp.registration_deadline,
            "registration_fee": comp.registration_fee,
            "max_participants": comp.max_participants,
            "organizer_id": comp.organizer_id,
            "status": comp.status,
            "created_at": comp.created_at,
            "current_participants": current_count,
            "draw_enabled": comp.draw_enabled,
            "draw_status": comp.draw_status,
            "drawn_at": comp.drawn_at
        }
        response_list.append(comp_dict)
    
    return response_list


@router.get("/{competition_id}", response_model=CompetitionResponse)
async def get_competition(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取比赛详情"""
    result = await db.execute(
        select(Competition).where(Competition.id == competition_id)
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="比赛不存在"
        )
    
    # 计算当前报名人数
    count_result = await db.execute(
        select(func.count()).select_from(Registration).where(
            and_(Registration.competition_id == competition.id, Registration.status != "cancelled")
        )
    )
    current_count = count_result.scalar()
    
    return {
        "id": competition.id,
        "title": competition.title,
        "description": competition.description,
        "location": competition.location,
        "start_time": competition.start_time,
        "end_time": competition.end_time,
        "registration_deadline": competition.registration_deadline,
        "registration_fee": competition.registration_fee,
        "max_participants": competition.max_participants,
        "organizer_id": competition.organizer_id,
        "status": competition.status,
        "created_at": competition.created_at,
        "current_participants": current_count,
        "draw_enabled": competition.draw_enabled,
        "draw_status": competition.draw_status,
        "drawn_at": competition.drawn_at
    }


@router.get("/{competition_id}/detail", response_model=CompetitionDetailResponse)
async def get_competition_detail(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取比赛详情（包含用户相关状态）"""
    result = await db.execute(
        select(Competition).where(Competition.id == competition_id)
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="比赛不存在"
        )
    
    # 计算当前报名人数
    count_result = await db.execute(
        select(func.count()).select_from(Registration).where(
            and_(Registration.competition_id == competition.id, Registration.status != "cancelled")
        )
    )
    current_count = count_result.scalar()
    
    # 检查当前用户是否是举办方
    is_organizer = competition.organizer_id == current_user.id
    
    # 检查当前用户是否已报名
    reg_result = await db.execute(
        select(Registration).where(
            and_(
                Registration.competition_id == competition_id,
                Registration.user_id == current_user.id,
                Registration.status != "cancelled"
            )
        )
    )
    my_registration = reg_result.scalar_one_or_none()
    is_registered = my_registration is not None
    
    return {
        "id": competition.id,
        "title": competition.title,
        "description": competition.description,
        "location": competition.location,
        "start_time": competition.start_time,
        "end_time": competition.end_time,
        "registration_deadline": competition.registration_deadline,
        "registration_fee": competition.registration_fee,
        "max_participants": competition.max_participants,
        "organizer_id": competition.organizer_id,
        "status": competition.status,
        "created_at": competition.created_at,
        "current_participants": current_count,
        "draw_enabled": competition.draw_enabled,
        "draw_status": competition.draw_status,
        "drawn_at": competition.drawn_at,
        "is_organizer": is_organizer,
        "is_registered": is_registered,
        "my_registration_id": my_registration.id if my_registration else None,
        "my_draw_result": my_registration.draw_selected if my_registration else None
    }


@router.put("/{competition_id}", response_model=CompetitionResponse)
async def update_competition(
    competition_id: int,
    update_data: CompetitionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """举办方更新比赛信息"""
    if current_user.role != "organizer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有举办方可以更新比赛"
        )
    
    result = await db.execute(
        select(Competition).where(
            and_(
                Competition.id == competition_id,
                Competition.organizer_id == current_user.id
            )
        )
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="比赛不存在或无权限"
        )
    
    # 更新字段
    for field, value in update_data.model_dump(exclude_unset=True).items():
        setattr(competition, field, value)
    
    await db.commit()
    await db.refresh(competition)
    
    # 计算当前报名人数
    count_result = await db.execute(
        select(func.count()).select_from(Registration).where(
            and_(Registration.competition_id == competition.id, Registration.status != "cancelled")
        )
    )
    current_count = count_result.scalar()
    
    return {
        "id": competition.id,
        "title": competition.title,
        "description": competition.description,
        "location": competition.location,
        "start_time": competition.start_time,
        "end_time": competition.end_time,
        "registration_deadline": competition.registration_deadline,
        "registration_fee": competition.registration_fee,
        "max_participants": competition.max_participants,
        "organizer_id": competition.organizer_id,
        "status": competition.status,
        "created_at": competition.created_at,
        "current_participants": current_count,
        "draw_enabled": competition.draw_enabled,
        "draw_status": competition.draw_status,
        "drawn_at": competition.drawn_at
    }


@router.get("/{competition_id}/registrations")
async def get_competition_registrations(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """举办方查看比赛的报名列表"""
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
    
    if competition.organizer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有比赛举办方可以查看报名列表"
        )
    
    # 获取报名列表
    result = await db.execute(
        select(Registration, User).join(User).where(
            Registration.competition_id == competition_id
        )
    )
    registrations = result.all()
    
    return [
        {
            "registration_id": reg.id,
            "user_id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "email": user.email,
            "status": reg.status,
            "draw_selected": reg.draw_selected,
            "paid_at": reg.paid_at,
            "created_at": reg.created_at
        }
        for reg, user in registrations
    ]


@router.post("/{competition_id}/draw")
async def draw_competition_participants(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """进行名额抽取
    
    只有比赛举办方可以在报名截止后进行抽取
    如果报名人数 <= 最大人数，所有人都会被选中
    如果报名人数 > 最大人数，随机抽取最大人数个参与者
    """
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
    
    if competition.organizer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有比赛举办方可以进行名额抽取"
        )
    
    # 检查是否已经抽取过
    if competition.draw_status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="名额已经抽取完毕"
        )
    
    # 获取所有未取消的报名
    result = await db.execute(
        select(Registration).where(
            and_(
                Registration.competition_id == competition_id,
                Registration.status != "cancelled"
            )
        )
    )
    registrations = result.scalars().all()
    
    if len(registrations) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="暂无人报名，无法抽取"
        )
    
    # 更新比赛抽取状态为进行中
    competition.draw_status = "drawing"
    await db.commit()
    
    # 进行随机抽取
    total_registrations = len(registrations)
    max_participants = competition.max_participants
    
    if total_registrations <= max_participants:
        # 报名人数少于等于最大人数，所有人被选中
        for reg in registrations:
            reg.draw_selected = True
        selected_count = total_registrations
    else:
        # 报名人数超过最大人数，随机抽取
        # 先全部设为未选中
        for reg in registrations:
            reg.draw_selected = False
        
        # 随机选择指定数量的人
        selected_regs = random.sample(list(registrations), max_participants)
        for reg in selected_regs:
            reg.draw_selected = True
        selected_count = max_participants
    
    # 更新比赛抽取状态为完成
    competition.draw_status = "completed"
    competition.drawn_at = datetime.utcnow()
    
    await db.commit()
    
    return {
        "message": "名额抽取完成",
        "total_registrations": total_registrations,
        "max_participants": max_participants,
        "selected_count": selected_count,
        "drawn_at": competition.drawn_at
    }


@router.post("/{competition_id}/reset-draw")
async def reset_competition_draw(
    competition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """重置名额抽取（用于测试或需要重新抽取的情况）
    
    只有比赛举办方可以重置抽取结果
    """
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
    
    if competition.organizer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有比赛举办方可以重置抽取"
        )
    
    # 重置所有报名记录的抽取结果
    await db.execute(
        select(Registration).where(Registration.competition_id == competition_id)
    )
    
    result = await db.execute(
        select(Registration).where(Registration.competition_id == competition_id)
    )
    registrations = result.scalars().all()
    
    for reg in registrations:
        reg.draw_selected = None
    
    # 重置比赛抽取状态
    competition.draw_status = "pending"
    competition.drawn_at = None
    
    await db.commit()
    
    return {
        "message": "名额抽取已重置",
        "reset_count": len(registrations)
    }
