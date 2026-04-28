-- ============================================
-- 抽签功能测试数据 SQL
-- 直接插入数据库用于测试超额报名+抽签
-- ============================================

-- 1. 创建测试举办方（如果不存在）
INSERT OR IGNORE INTO users (username, nickname, email, hashed_ZINFOID_05Q, role, created_at)
VALUES (
    'sql_test_org',
    'SQL测试举办方',
    'sql_org@test.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewKyNiAYMyzJ/I1K',  -- ZINFOID_05Q: test123
    'organizer',
    datetime('now')
);

-- 2. 创建10个测试选手
-- 注意：SQLite 语法，其他数据库可能需要调整
INSERT OR IGNORE INTO users (username, nickname, email, hashed_ZINFOID_05Q, role, created_at)
SELECT 
    'sql_player' || num,
    'SQL选手' || printf('%02d', num),
    'sql_p' || num || '@test.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewKyNiAYMyzJ/I1K',
    'player',
    datetime('now')
FROM (SELECT 1 AS num UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5
      UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9 UNION SELECT 10);

-- 3. 创建抽签测试比赛（限额5人，报名10人）
-- 获取举办方ID
INSERT INTO competitions (
    title, description, location,
    start_time, end_time, registration_deadline,
    registration_fee, max_participants,
    draw_enabled, draw_status,
    organizer_id, status, created_at
)
SELECT 
    '【SQL测试】抽签测试赛',
    '通过SQL插入的测试数据：限额5人，报名10人，测试抽签功能',
    '测试场馆',
    datetime('now', '+7 days'),
    datetime('now', '+7 days', '+4 hours'),
    datetime('now', '+3 days'),
    10.0,
    5,  -- 限额5人
    1,  -- 开启抽签
    'pending',
    id, -- 举办方ID
    'open',
    datetime('now')
FROM users WHERE username = 'sql_test_org';

-- 4. 为比赛创建10个报名记录（模拟超额报名）
-- 先获取比赛ID
-- 注意：这里假设刚插入的比赛ID是最大的那个
INSERT INTO registrations (user_id, competition_id, status, draw_selected, paid_at, created_at)
SELECT 
    u.id,
    c.id,
    'paid',
    NULL,  -- 待抽签
    datetime('now', '-' || (u.id % 10) || ' hours'),
    datetime('now', '-' || (u.id % 10) || ' hours')
FROM users u, competitions c
WHERE u.username LIKE 'sql_player%'
  AND c.title = '【SQL测试】抽签测试赛'
  AND u.id <= (SELECT id FROM users WHERE username = 'sql_player10')
LIMIT 10;

-- ============================================
-- 验证数据插入成功
-- ============================================

-- 查询测试比赛信息
SELECT 
    c.id AS competition_id,
    c.title,
    c.max_participants AS 限额,
    c.draw_enabled AS 开启抽签,
    c.draw_status AS 抽签状态,
    COUNT(r.id) AS 当前报名人数
FROM competitions c
LEFT JOIN registrations r ON c.id = r.competition_id AND r.status != 'cancelled'
WHERE c.title LIKE '%SQL测试%'
GROUP BY c.id;

-- 查询报名列表
SELECT 
    r.id AS 报名ID,
    u.nickname AS 选手,
    r.status AS 支付状态,
    r.draw_selected AS 抽签结果
FROM registrations r
JOIN users u ON r.user_id = u.id
JOIN competitions c ON r.competition_id = c.id
WHERE c.title = '【SQL测试】抽签测试赛'
ORDER BY r.id;

-- ============================================
-- 手动执行抽签（更新抽签结果）
-- 运行以下SQL模拟随机抽取5人
-- ============================================

/*
-- 随机选取5人标记为抽中
WITH candidates AS (
    SELECT r.id
    FROM registrations r
    JOIN competitions c ON r.competition_id = c.id
    WHERE c.title = '【SQL测试】抽签测试赛'
      AND r.status = 'paid'
    ORDER BY RANDOM()
    LIMIT 5
)
UPDATE registrations 
SET draw_selected = CASE 
    WHEN id IN (SELECT id FROM candidates) THEN 1 
    ELSE 0 
END
WHERE competition_id = (SELECT id FROM competitions WHERE title = '【SQL测试】抽签测试赛');

-- 更新比赛抽签状态
UPDATE competitions 
SET draw_status = 'completed', drawn_at = datetime('now')
WHERE title = '【SQL测试】抽签测试赛';
*/

-- ============================================
-- 清理测试数据（如需删除）
-- ============================================

/*
-- 删除测试报名
DELETE FROM registrations 
WHERE competition_id IN (SELECT id FROM competitions WHERE title LIKE '%SQL测试%');

-- 删除测试比赛
DELETE FROM competitions WHERE title LIKE '%SQL测试%';

-- 删除测试用户
DELETE FROM users WHERE username LIKE 'sql_%';
*/
