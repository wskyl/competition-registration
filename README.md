# 竞技宝 - 比赛报名系统

一个支持用户角色区分和时间冲突检测的体育比赛报名系统。

## 功能特性

### 用户角色
- **参赛选手**：浏览比赛、报名参赛、管理报名记录
- **比赛举办方**：发布比赛、管理比赛信息

### 核心功能
- ✅ 用户注册/登录（JWT认证）
- ✅ 比赛发布与管理
- ✅ 在线报名与支付
- ✅ **时间冲突检测**（同一天的比赛视为冲突）
- ✅ 取消报名
- ✅ 实时统计与名额管理

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.12 + FastAPI |
| 数据库 | SQLite (aiosqlite) |
| ORM | SQLAlchemy 2.0 |
| 前端 | HTML + CSS + JavaScript (原生) |
| 认证 | JWT + OAuth2 |

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd competition-registration
```

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端服务将运行在 http://localhost:8000

### 3. 启动前端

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
│   │   ├── services/        # 业务服务
│   │   ├── utils/           # 工具函数
│   │   ├── database.py      # 数据库配置
│   │   ├── config.py        # 配置文件
│   │   └── main.py          # 应用入口
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   └── index.html           # 前端页面
└── TEST_TABLE.md            # 功能测试表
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

## 测试账号

```
举办方：org_test / 123456
选手：  player_test / 123456
```

## 时间冲突检测规则

系统会自动检测并阻止以下冲突报名：
1. **同一天的比赛** - 视为冲突
2. **时间段重叠** - 视为冲突

例如：
- 报名了 12月1日 上午的比赛 → 无法报名 12月1日 下午的比赛
- 报名了 12月1日 上午的比赛 → 可以报名 12月2日 上午的比赛

## 开发团队

- 产品经理：老王
- 架构师：Alex
- 开发工程师：小李
- 测试工程师：Cathy

## License

MIT
