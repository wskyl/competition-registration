from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from datetime import datetime
from typing import List

from app.database import get_db
from app.models import User, Competition, Registration
from app.schemas.competition import CompetitionCreate, CompetitionResponse, CompetitionUpdate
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
            "current_participants": current_count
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
            "current_participants": current_count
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
        "current_participants": current_count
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
    
    return competition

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
            "paid_at": reg.paid_at,
            "created_at": reg.created_at
        }
        for reg, user in registrations
    ]
