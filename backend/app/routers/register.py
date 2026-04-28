from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from datetime import datetime, timezone
from typing import List
import hashlib
import hmac

from app.database import get_db
from app.models import User, Registration, Competition, Payment
from app.schemas.registration import (
    RegistrationCreate, RegistrationResponse, MyRegistrationResponse,
    PaymentCreate, PaymentResponse
)
from app.routers.auth import get_current_active_user
from app.config import settings
from app.services.email import send_payment_success_email, send_registration_email

router = APIRouter()

def verify_payment_signature(payment_id: int, signature: str, timestamp: str) -> bool:
    """验证支付回调签名
    
    Args:
        payment_id: 支付记录ID
        signature: 请求提供的签名
        timestamp: 请求时间戳
    
    Returns:
        bool: 签名是否有效
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # 检查时间戳是否在5分钟有效期内（防重放攻击）
    try:
        req_time = datetime.fromtimestamp(int(timestamp), tz=timezone.utc)
        now = datetime.now(timezone.utc)
        time_diff = abs((now - req_time).total_seconds())
        if time_diff > 300:
            logger.debug(f"时间戳过期: {time_diff}秒 > 300秒")
            return False
    except (ValueError, TypeError) as e:
        logger.debug(f"时间戳解析失败: {e}")
        return False
    
    # 计算预期签名
    payload = f"{payment_id}:{timestamp}"
    expected_signature = hmac.new(
        settings.PAYMENT_CALLBACK_KEY.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    logger.debug(f"验证签名 - payment_id: {payment_id}, timestamp: {timestamp}")
    logger.debug(f"Expected: {expected_signature}")
    logger.debug(f"Received: {signature}")
    
    # 使用 constant_time_compare 防止时序攻击
    result = hmac.compare_digest(signature, expected_signature)
    if not result:
        logger.warning(f"签名验证失败 - payment_id: {payment_id}")
    return result

async def check_time_conflict(db: AsyncSession, user_id: int, new_competition_id: int) -> bool:
    """检查时间冲突
    如果存在冲突返回True，否则返回False
    规则：
    1. 时间段重叠算冲突（精确到分钟）
    2. 不考虑跨天场景（比赛通常当天开始当天结束）
    
    改进：只检测真正的时间段重叠，同一上午和下午的比赛不冲突
    """
    # 获取新比赛的时间
    result = await db.execute(
        select(Competition).where(Competition.id == new_competition_id)
    )
    new_comp = result.scalar_one_or_none()
    if not new_comp:
        return False
    
    # 获取用户已报名的所有未取消的已支付/待支付比赛
    result = await db.execute(
        select(Registration, Competition).join(Competition).where(
            and_(
                Registration.user_id == user_id,
                Registration.status.in_(["pending", "paid"]),  # 只检查有效报名
                Registration.competition_id != new_competition_id
            )
        )
    )
    existing_regs = result.all()
    
    # 检查时间冲突 - 精确的时间段重叠检测
    for reg, comp in existing_regs:
        # 时间段重叠的四种情况：
        # 1. 新比赛在已有比赛期间开始
        # 2. 新比赛在已有比赛期间结束
        # 3. 新比赛完全包含已有比赛
        # 4. 已有比赛完全包含新比赛
        
        # 检查是否有重叠
        # 不重叠的条件：新比赛在旧比赛结束前开始，或在旧比赛开始后结束
        # 取反即为重叠
        if (
            new_comp.start_time < comp.end_time and  # 新比赛开始时间早于旧比赛结束
            new_comp.end_time > comp.start_time      # 新比赛结束时间晚于旧比赛开始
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
    
    # 将数据库的 naive datetime 转为 aware datetime 进行比较
    from datetime import timezone
    deadline = competition.registration_deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    if deadline < datetime.now(timezone.utc):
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
    
    # 检查人数限制
    result = await db.execute(
        select(func.count()).select_from(Registration).where(
            and_(Registration.competition_id == competition_id, Registration.status != "cancelled")
        )
    )
    current_count = result.scalar()
    
    # 判断是否允许报名
    if competition.draw_enabled:
        # 抽签模式：允许超额报名，只要在报名截止前都可以报名
        pass  # 不检查人数上限
    else:
        # 普通模式：人数满后不能再报名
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
        status="pending",
        draw_selected=None if competition.draw_enabled else True  # 抽签模式初始为null，普通模式直接为true
    )
    db.add(registration)
    await db.commit()
    await db.refresh(registration)
    
    # 异步发送报名成功邮件（不阻塞响应）
    try:
        await send_registration_email(current_user.email, current_user.nickname)
    except Exception:
        # 邮件发送失败不影响报名结果
        pass
    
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
            "created_at": reg.created_at,
            "draw_selected": reg.draw_selected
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
    
    # 将数据库的 naive datetime 转为 aware datetime 进行比较
    start_time = competition.start_time
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=timezone.utc)
    if start_time < datetime.now(timezone.utc):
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
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """支付回调接口
    
    需要验证签名以防止伪造支付回调
    请求头必须包含:
    - X-Payment-Signature: 签名
    - X-Payment-Timestamp: 时间戳
    """
    # 获取签名和时间戳
    signature = request.headers.get("X-Payment-Signature")
    timestamp = request.headers.get("X-Payment-Timestamp")
    
    if not signature or not timestamp:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少必要的认证信息"
        )
    
    # 验证签名
    if not verify_payment_signature(payment_id, signature, timestamp):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="签名验证失败"
        )
    
    # 获取支付记录
    result = await db.execute(
        select(Payment, Registration, User, Competition)
        .join(Registration, Payment.registration_id == Registration.id)
        .join(User, Registration.user_id == User.id)
        .join(Competition, Registration.competition_id == Competition.id)
        .where(Payment.id == payment_id)
    )
    row = result.one_or_none()
    
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="支付记录不存在"
        )
    
    payment, registration, user, competition = row
    
    # 检查是否已支付
    if payment.status == "success":
        return {"message": "支付已成功处理", "payment_id": payment_id}
    
    # 更新支付状态
    payment.status = "success"
    payment.transaction_id = f"TRX{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    
    # 更新报名状态
    registration.status = "paid"
    registration.paid_at = datetime.now(timezone.utc)
    
    await db.commit()
    
    # 异步发送支付成功邮件（不阻塞响应）
    try:
        await send_payment_success_email(user.email, user.nickname)
    except Exception:
        # 邮件发送失败不影响支付结果
        pass
    
    return {"message": "支付成功", "payment_id": payment_id}
