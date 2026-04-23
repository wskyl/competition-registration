"""
限流配置模块
使用 slowapi 实现请求限流保护
"""
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request

# 创建限流器实例
# 使用 Redis 作为存储后端（生产环境）
# 开发环境使用内存存储
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/minute"]  # 默认限制：每分钟100请求
)

def setup_rate_limiting(app):
    """配置应用的限流中间件"""
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
