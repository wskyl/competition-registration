# 竞技宝 - 比赛报名系统

一个支持用户角色区分和时间冲突检测的体育比赛报名系统。

> 🎉 **v1.1.0 已发布！** 包含安全加固、性能优化和自动化功能。详见 [改进总结](IMPROVEMENT_SUMMARY.md)

## 功能特性

### 用户角色
- **参赛选手**：浏览比赛、报名参赛、管理报名记录
- **比赛举办方**：发布比赛、管理比赛信息

### 核心功能
- ✅ 用户注册/登录（JWT认证）
- ✅ 比赛发布与管理
- ✅ 在线报名与支付
- ✅ **智能时间冲突检测**（精确时间段重叠检测）
- ✅ 取消报名
- ✅ 实时统计与名额管理
- ✅ 比赛状态自动更新
- ✅ 邮件通知（报名/支付成功）

### 安全特性
- 🔒 支付回调签名验证（防伪造）
- 🔒 请求限流保护（防暴力破解）
- 🔒 密钥环境变量管理
- 🔒 JWT 安全时区处理

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.12 + FastAPI |
| 数据库 | SQLite (aiosqlite) |
| ORM | SQLAlchemy 2.0 + Alembic |
| 前端 | HTML + CSS + JavaScript (原生) |
| 认证 | JWT + OAuth2 |
| 限流 | slowapi |
| 邮件 | fastapi-mail |

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd competition-registration
```

### 2. 配置环境变量

```bash
cd backend
cp .env.example .env
# 编辑 .env 文件，设置强密钥（生产环境必须）
```

### 3. 启动后端

```bash
cd backend
pip install -r requirements.txt
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端服务将运行在 http://localhost:8000

### 4. 启动前端

```bash
cd frontend
python3 -m http.server 3000
```

前端页面访问 http://localhost:3000

### 4. 访问 API 文档

http://localhost:8000/docs

## 项目结构

```
competition-registration/
├── backend/
│   ├── app/
│   │   ├── models/          # 数据模型
│   │   ├── routers/         # API路由
│   │   ├── schemas/         # Pydantic模型
│   │   ├── services/        # 业务服务（调度器、邮件）
│   │   ├── utils/           # 工具函数（安全、限流）
│   │   ├── database.py      # 数据库配置
│   │   ├── config.py        # 配置文件（环境变量验证）
│   │   └── main.py          # 应用入口
│   ├── alembic/             # 数据库迁移（待初始化）
│   ├── .env.example         # 环境变量示例
│   ├── ALEMBIC_SETUP.md     # 迁移配置指南
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── config.js            # API 地址配置
│   └── index.html           # 前端页面
├── TEST_TABLE.md            # 功能测试表
├── IMPROVEMENT_TRACKING.md  # 改进进度跟踪
└── IMPROVEMENT_SUMMARY.md   # 改进总结报告
```

## API 接口

### 认证
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/me` - 获取当前用户

### 比赛管理
- `POST /api/competitions/create` - 创建比赛（举办方）
- `GET /api/competitions/my` - 我的比赛（举办方）
- `GET /api/competitions/list` - 比赛列表（选手）
- `GET /api/competitions/{id}` - 比赛详情

### 报名
- `POST /api/register/create` - 报名比赛
- `GET /api/register/my` - 我的报名
- `DELETE /api/register/{id}` - 取消报名
- `POST /api/register/pay` - 创建支付
- `POST /api/register/pay/{id}/callback` - 支付回调（需签名验证）

### 管理
- `GET /api/admin/registrations` - 获取所有报名（管理员）
- `GET /api/admin/stats` - 获取统计数据
- `POST /api/admin/match/random` - 随机匹配选手

## 测试账号

```
举办方：org_test / 123456
选手：  player_test / 123456
```

## 时间冲突检测规则

系统会自动检测并阻止以下冲突报名：
- **时间段重叠** - 精确检测时间重叠（推荐）

例如：
- 报名了 12月1日 09:00-12:00 的比赛 → 无法报名 12月1日 11:00-14:00 的比赛（重叠）
- 报名了 12月1日 09:00-12:00 的比赛 → 可以报名 12月1日 14:00-17:00 的比赛（不重叠）
- 报名了 12月1日 上午的比赛 → 可以报名 12月2日 上午的比赛（不同天）

## 开发团队

- 产品经理：老王
- 架构师：Alex
- 开发工程师：小李
- 测试工程师：Cathy
- DevOps 工程师：小陈

## 版本历史

### v1.1.0 (2026-04-23) - 安全加固与性能优化
- 🔒 支付回调添加签名验证
- 🔒 密钥管理强化（环境变量强制）
- 🔒 请求限流保护
- ⚡ 时间冲突检测算法优化
- ✨ 比赛状态自动更新
- ✨ 邮件通知功能
- 📦 Alembic 数据库迁移支持

### v1.0.0 - 初始版本
- 基础用户认证
- 比赛发布与管理
- 报名与支付
- 时间冲突检测

## License

MIT
