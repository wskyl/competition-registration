# Alembic 数据库迁移配置指南

本项目已预留数据库迁移支持，按照以下步骤启用 Alembic：

## 1. 安装 Alembic

```bash
cd backend
pip install alembic
```

## 2. 初始化 Alembic

```bash
cd backend
alembic init alembic
```

## 3. 配置 alembic.ini

修改 `alembic.ini` 中的数据库连接：

```ini
sqlalchemy.url = sqlite+aiosqlite:///./competition.db
```

## 4. 配置 alembic/env.py

修改 `alembic/env.py` 以支持异步数据库：

```python
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from app.database import DATABASE_URL
from app.models import Base

config.set_main_option("sqlalchemy.url", DATABASE_URL)
target_metadata = Base.metadata

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online():
    connectable = create_async_engine(DATABASE_URL)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

if context.is_offline_mode():
    context.configure(url=DATABASE_URL, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(run_migrations_online())
```

## 5. 创建初始迁移

```bash
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

## 6. 后续模型变更

每次修改模型后执行：

```bash
# 创建新迁移
alembic revision --autogenerate -m "描述变更内容"

# 应用迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1
```

## 7. 当前模型版本

当前数据库模型版本包含以下表：
- `users` - 用户表
- `competitions` - 比赛表
- `registrations` - 报名表（包含 match_id 外键）
- `payments` - 支付表
- `matches` - 对战表

## 8. 生产环境注意事项

1. 备份数据库后再执行迁移
2. 测试环境先验证迁移脚本
3. 避免在高峰时段执行数据迁移
