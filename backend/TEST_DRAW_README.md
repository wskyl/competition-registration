# 🎯 抽签功能测试指南

## 测试数据概览

为你准备了 **3种测试数据方式**，覆盖不同测试场景：

| 文件 | 用途 | 运行方式 |
|------|------|---------|
| `seed_draw_test.py` | 完整的测试数据集（50选手+4场比赛） | `python seed_draw_test.py` |
| `test_draw_api.py` | API 自动化测试脚本 | `python test_draw_api.py` |
| `test_draw_data.sql` | SQL 直接插入数据 | 在数据库客户端执行 |

---

## 📊 测试场景设计

### 场景1：超额报名抽签赛（主要测试场景）
```
比赛：【测试】超额报名抽签赛
配置：限额10人，开启抽签
状态：已报名30人，全部已支付，待抽签

测试操作：
1. 举办方登录 → POST /admin/competitions/{id}/draw
2. 查看结果 → GET /admin/competitions/{id}/draw-results

预期结果：
- 30人中随机抽取10人（draw_selected=true）
- 剩余20人未抽中（draw_selected=false）
```

### 场景2：已抽签完成赛（查看结果）
```
比赛：【测试】已抽签完成赛
配置：限额15人，开启抽签
状态：已报名40人，抽签已完成

测试操作：
GET /admin/competitions/{id}/draw-results

预期结果：
- selected 列表：15人
- unselected 列表：25人
```

### 场景3：部分未支付抽签赛（边界测试）
```
比赛：【测试】部分未支付抽签赛
配置：限额20人，开启抽签
状态：报名35人，但部分待支付

测试操作：
执行抽签时只应选取已支付（status=paid）的用户
```

### 场景4：普通满员赛（对比测试）
```
比赛：【对比】普通满员赛
配置：限额10人，普通模式（draw_enabled=false）
状态：已满员（10/10）

测试操作：
新用户尝试报名

预期结果：
- 返回 400 错误："该比赛报名人数已满"
```

---

## 🚀 快速开始

### 方式1：使用 Python 脚本（推荐）

```bash
# 1. 进入后端目录
cd competition-registration/backend

# 2. 确保依赖已安装
pip install -r requirements.txt

# 3. 启动后端服务
python run.py

# 4. 另开终端，生成测试数据
python seed_draw_test.py

# 5. 运行 API 测试（可选）
python test_draw_api.py
```

**seed_draw_test.py 生成的数据：**
- 举办方：`test_organizer` / `test123`
- 选手：`draw_player1` ~ `draw_player50` / `test123`
- 4场不同状态的测试比赛

### 方式2：使用 SQL 直接插入

```bash
# 使用 SQLite 命令行
sqlite3 competitions.db < test_draw_data.sql

# 或使用 Python
python -c "
import sqlite3
with open('test_draw_data.sql', 'r') as f:
    sql = f.read()
conn = sqlite3.connect('competitions.db')
conn.executescript(sql)
conn.commit()
"
```

---

## 🔧 API 测试示例

### 1. 登录获取 Token
```bash
curl -X POST http://localhost:8000/auth/login \
  -d "username=test_organizer" \
  -d "ZINFOID_05Q=test123"
```

### 2. 创建抽签比赛
```bash
curl -X POST http://localhost:8000/competitions/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "抽签测试赛",
    "location": "测试馆",
    "start_time": "2026-05-10T09:00:00",
    "end_time": "2026-05-10T13:00:00",
    "registration_deadline": "2026-05-05T23:59:59",
    "registration_fee": 50,
    "max_participants": 10,
    "draw_enabled": true
  }'
```

### 3. 选手超额报名
```bash
# 多个选手依次报名（限额10人，报名15人）
for i in {1..15}; do
  curl -X POST http://localhost:8000/register/create \
    -H "Authorization: Bearer <player_token>" \
    -H "Content-Type: application/json" \
    -d "{\"competition_id\": <比赛ID>}"
done
```

### 4. 执行抽签
```bash
curl -X POST http://localhost:8000/admin/competitions/<比赛ID>/draw \
  -H "Authorization: Bearer <organizer_token>"
```

**返回示例：**
```json
{
  "message": "抽签完成",
  "total_paid": 15,
  "max_participants": 10,
  "selected": 10,
  "unselected": 5
}
```

### 5. 查看抽签结果
```bash
curl http://localhost:8000/admin/competitions/<比赛ID>/draw-results \
  -H "Authorization: Bearer <organizer_token>"
```

**返回示例：**
```json
{
  "competition_id": 1,
  "draw_status": "completed",
  "max_participants": 10,
  "total_paid": 15,
  "selected_count": 10,
  "unselected_count": 5,
  "selected": [...],
  "unselected": [...]
}
```

---

## ✅ 测试检查清单

- [ ] 抽签模式比赛允许超额报名
- [ ] 普通模式比赛满员后拒绝报名
- [ ] 抽签只从已支付用户中选取
- [ ] 抽签结果是随机的（多次测试验证）
- [ ] 抽签后 `draw_selected` 字段正确更新
- [ ] 选手可以查看自己的抽签结果
- [ ] 已完成抽签的比赛不能重复抽签
- [ ] 未开启抽签的比赛不能执行抽签操作

---

## 🐛 常见问题

**Q: 执行抽签时提示"没有已支付的报名者"**
A: 检查 `registration.status` 是否为 `paid`，只有已支付的报名才能参与抽签。

**Q: 如何手动模拟支付？**
A: 开发环境可以直接修改数据库：
```sql
UPDATE registrations SET status='paid', paid_at=datetime('now') WHERE id=<报名ID>;
```

**Q: 抽签结果在哪里查看？**
A: 三个地方：
1. 管理端：`GET /admin/competitions/{id}/draw-results`
2. 选手端：在"我的报名"列表中查看 `draw_selected` 字段
3. 数据库：`SELECT * FROM registrations WHERE competition_id=<ID>`

---

## 📁 文件说明

```
backend/
├── seed_draw_test.py      # 生成50选手+4场比赛的完整测试数据
├── test_draw_api.py       # 自动化API测试脚本
├── test_draw_data.sql     # SQL格式测试数据
└── TEST_DRAW_README.md    # 本说明文档
```
