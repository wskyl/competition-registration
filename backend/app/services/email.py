from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from app.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 邮件配置（可选）
fast_mail = None
mail_enabled = False

try:
    # 检查邮件配置是否完整
    if all([
        hasattr(settings, 'MAIL_USERNAME') and settings.MAIL_USERNAME,
        hasattr(settings, 'MAIL_SECRET') and settings.MAIL_SECRET,
        hasattr(settings, 'MAIL_FROM') and settings.MAIL_FROM,
        hasattr(settings, 'MAIL_SERVER') and settings.MAIL_SERVER,
    ]):
        mail_config = ConnectionConfig(
            MAIL_USERNAME=settings.MAIL_USERNAME,
            MAIL_SECRET=settings.MAIL_SECRET,
            MAIL_FROM=settings.MAIL_FROM,
            MAIL_PORT=getattr(settings, 'MAIL_PORT', 587),
            MAIL_SERVER=settings.MAIL_SERVER,
            MAIL_TLS=getattr(settings, 'MAIL_TLS', True),
            MAIL_SSL=getattr(settings, 'MAIL_SSL', False),
            USE_CREDENTIALS=True,
            VALIDATE_CERTS=True
        )
        fast_mail = FastMail(mail_config)
        mail_enabled = True
        logger.info("邮件服务已启用")
    else:
        logger.warning("邮件服务未配置，邮件功能将不可用")
except Exception as e:
    logger.warning(f"邮件服务初始化失败: {e}，邮件功能将不可用")

async def send_registration_email(to_email: str, nickname: str):
    """发送报名成功邮件"""
    if not mail_enabled or not fast_mail:
        logger.debug("邮件服务未启用，跳过发送报名邮件")
        return False
    
    try:
        message = MessageSchema(
            subject="【竞技宝】报名成功通知",
            recipients=[to_email],
            body=f"""
亲爱的 {nickname}：

恭喜您成功报名竞技宝线上体育竞技比赛！

报名详情：
- 比赛形式：1v1 对战
- 当前状态：报名成功，等待支付

请您尽快完成报名费支付（50元）以确认参赛资格。

如有疑问，请联系客服。

祝您比赛顺利！
竞技宝团队
            """,
            subtype="plain"
        )
        await fast_mail.send_message(message)
        logger.info(f"报名邮件已发送至 {to_email}")
        return True
    except Exception as e:
        logger.error(f"发送报名邮件失败: {e}")
        return False

async def send_payment_success_email(to_email: str, nickname: str):
    """发送支付成功邮件"""
    if not mail_enabled or not fast_mail:
        logger.debug("邮件服务未启用，跳过发送支付邮件")
        return False
    
    try:
        message = MessageSchema(
            subject="【竞技宝】支付成功通知",
            recipients=[to_email],
            body=f"""
亲爱的 {nickname}：

您的报名费支付已成功！

支付详情：
- 金额：50元
- 状态：支付成功

您的参赛资格已确认，系统将在比赛开始前为您随机匹配对手。

如有疑问，请联系客服。

祝您比赛顺利！
竞技宝团队
            """,
            subtype="plain"
        )
        await fast_mail.send_message(message)
        logger.info(f"支付成功邮件已发送至 {to_email}")
        return True
    except Exception as e:
        logger.error(f"发送支付邮件失败: {e}")
        return False

async def send_match_notification_email(to_email: str, nickname: str, opponent_nickname: str):
    """发送对战匹配通知邮件"""
    if not mail_enabled or not fast_mail:
        logger.debug("邮件服务未启用，跳过发送对战通知邮件")
        return False
    
    try:
        message = MessageSchema(
            subject="【竞技宝】对战匹配成功通知",
            recipients=[to_email],
            body=f"""
亲爱的 {nickname}：

您的对战对手已确定！

对战信息：
- 您的对手：{opponent_nickname}
- 比赛形式：1v1 对战

请做好准备，比赛即将开始！

如有疑问，请联系客服。

祝您比赛顺利！
竞技宝团队
            """,
            subtype="plain"
        )
        await fast_mail.send_message(message)
        logger.info(f"对战通知邮件已发送至 {to_email}")
        return True
    except Exception as e:
        logger.error(f"发送对战通知邮件失败: {e}")
        return False
