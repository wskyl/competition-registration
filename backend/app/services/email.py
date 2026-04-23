from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from app.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 邮件配置
mail_config = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_SECRET=settings.MAIL_SECRET,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_TLS=settings.MAIL_TLS,
    MAIL_SSL=settings.MAIL_SSL,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

fast_mail = FastMail(mail_config)

async def send_registration_email(to_email: str, nickname: str):
    """发送报名成功邮件"""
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
