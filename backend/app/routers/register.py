from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from datetime import datetime
from typing import List

from app.database import get_db
from app.models import User, Registration, Competition, Payment
from app.schemas.registration import (
    RegistrationCreate, RegistrationResponse, MyRegistrationResponse, 
    PaymentCreate, PaymentResponse
)
from app.routers.auth import get_current_active_user

router = APIRouter()

async def check_time_conflict(db: AsyncSession, user_id: int, new_competition_id: int) -> bool:
    """检查时间冲突
    如果存在冲突返回True，否则返回False
    规则：
    1. 时间段重叠算冲突
    2. 同一天的比赛算冲突（即使时间段不重叠）
    """
    # 获取新比赛的时间
    result = await db.execute(
        select(Competition).where(Competition.id == new_competition_id)
    )
    new_comp = result.scalar_one_or_none()
    if not new_comp:
        return False
    
    # 获取新比赛的日期
    new_comp_date = new_comp.start_time.date()
    
    # 获取用户已报名的所有未取消的比赛
    result = await db.execute(
        select(Registration, Competition).join(Competition).where(
            and_(
                Registration.user_id == user_id,
                Registration.status != "cancelled",
                Registration.competition_id != new_competition_id
            )
        )
    )
    existing_regs = result.all()
    
    # 检查时间冲突
    for reg, comp in existing_regs:
        # 获取已有比赛的日期
        existing_date = comp.start_time.date()
        
        # 检查1：同一天的比赛算冲突
        if new_comp_date == existing_date:
            return True
        
        # 检查2：时间段重叠检查
        if (
            (new_comp.start_time <= comp.start_time < new_comp.end_time) or
            (new_comp.start_time < comp.end_time <= new_comp.end_time) or
            (comp.start_time <= new_comp.start_time and comp.end_time >= new_comp.end_time)
        ):
            return True
    
    return False

@router.post("/create", response_model=RegistrationResponse)
async def create_registration(
    registration_data: RegistrationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """选手报名比赛（带时间冲突检测）"""
    # 检查权限
    if current_user.role != "player":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有选手可以报名比赛"
        )
    
    competition_id = registration_data.competition_id
    
    # 检查比赛是否存在且开放
    result = await db.execute(
        select(Competition).where(Competition.id == competition_id)
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="比赛不存在"
        )
    
    if competition.status != "open":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该比赛未开放报名"
        )
    
    if competition.registration_deadline < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="报名已截止"
        )
    
    # 检查是否已报名
    result = await db.execute(
        select(Registration).where(
            and_(
                Registration.user_id == current_user.id,
                Registration.competition_id == competition_id,
                Registration.status != "cancelled"
            )
        )
    )
    existing_regs = result.scalars().all()
    if len(existing_regs) > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="您已经报名过该比赛了"
        )
    
    # 检查人数是否已满
    result = await db.execute(
        select(func.count()).select_from(Registration).where(
            and_(Registration.competition_id == competition_id, Registration.status != "cancelled")
        )
    )
    current_count = result.scalar()
    if current_count >= competition.max_participants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该比赛报名人数已满"
        )
    
    # 检查时间冲突
    has_conflict = await check_time_conflict(db, current_user.id, competition_id)
    if has_conflict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该比赛时间段与您已报名的其他比赛冲突，请选择其他比赛"
        )
    
    # 创建报名记录
    registration = Registration(
        user_id=current_user.id,
        competition_id=competition_id,
        status="pending"
    )
    db.add(registration)
    await db.commit()
    await db.refresh(registration)
    
    # 重新查询以获取完整数据（避免序列化问题）
    result = await db.execute(
        select(Registration, Competition).join(Competition).where(Registration.id == registration.id)
    )
    reg, comp = result.one()
    
    return {
        "id": reg.id,
        "user_id": reg.user_id,
        "competition_id": reg.competition_id,
        "status": reg.status,
        "paid_at": reg.paid_at,
        "created_at": reg.created_at,
        "competition": comp
    }

@router.get("/my", response_model=List[MyRegistrationResponse])
async def get_my_registrations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取我的所有报名记录（选手）"""
    result = await db.execute(
        select(Registration, Competition).join(Competition).where(
            and_(
                Registration.user_id == current_user.id,
                Registration.status != "cancelled"
            )
        ).order_by(Registration.created_at.desc())
    )
    registrations = result.all()
    
    response_list = []
    for reg, comp in registrations:
        response_list.append({
            "id": reg.id,
            "competition": comp,
            "status": reg.status,
            "paid_at": reg.paid_at,
            "created_at": reg.created_at
        })
    
    return response_list

@router.delete("/{registration_id}")
async def cancel_registration(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """取消报名"""
    # 获取该报名记录对应的比赛ID
    result = await db.execute(
        select(Registration).where(
            and_(
                Registration.id == registration_id,
                Registration.user_id == current_user.id
            )
        )
    )
    registration = result.scalar_one_or_none()
    
    if not registration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="报名记录不存在"
        )
    
    competition_id = registration.competition_id
    
    # 检查比赛是否已开始
    result = await db.execute(
        select(Competition).where(Competition.id == competition_id)
    )
    competition = result.scalar_one()
    
    if competition.start_time < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="比赛已开始，无法取消报名"
        )
    
    # 取消该用户对该比赛的所有报名记录（处理重复报名的情况）
    result = await db.execute(
        select(Registration).where(
            and_(
                Registration.user_id == current_user.id,
                Registration.competition_id == competition_id,
                Registration.status != "cancelled"
            )
        )
    )
    registrations = result.scalars().all()
    
    for reg in registrations:
        reg.status = "cancelled"
    
    await db.commit()
    
    return {"message": "报名已取消"}

@router.post("/pay", response_model=PaymentResponse)
async def create_payment(
    payment_data: PaymentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """创建支付订单"""
    # 检查报名记录
    result = await db.execute(
        select(Registration, Competition).join(Competition).where(
            and_(
                Registration.id == payment_data.registration_id,
                Registration.user_id == current_user.id
            )
        )
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="报名记录不存在"
        )
    
    registration, competition = row
    
    if registration.status == "paid":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已经支付过了"
        )
    
    # 验证金额
    if payment_data.amount != competition.registration_fee:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"支付金额不正确，应为 {competition.registration_fee} 元"
        )
    
    # 创建支付记录
    payment = Payment(
        registration_id=registration.id,
        amount=payment_data.amount,
        status="pending"
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)
    
    return payment

@router.post("/pay/{payment_id}/callback")
async def payment_callback(
    payment_id: int,
    db: AsyncSession = Depends(get_db)
):
    """支付回调接口（模拟支付成功）"""
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="支付记录不存在"
        )
    
    # 更新支付状态
    payment.status = "success"
    payment.transaction_id = f"TRX{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    # 更新报名状态
    result = await db.execute(
        select(Registration).where(Registration.id == payment.registration_id)
    )
    registration = result.scalar_one()
    registration.status = "paid"
    registration.paid_at = datetime.utcnow()
    
    await db.commit()
    
    return {"message": "支付成功", "payment_id": payment_id}
