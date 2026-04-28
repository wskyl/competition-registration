#!/usr/bin/env python3
"""
测试数据生成脚本
创建多种测试场景：不同状态的比赛、报名情况、抽取结果等
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import AsyncSessionLocal, engine, Base
from app.models import User, Competition, Registration
from app.utils.security import get_password_hash

async def create_test_data():
    """创建测试数据"""
    async with AsyncSessionLocal() as db:
        print("🚀 开始生成测试数据...\n")
        
        # ========== 1. 创建用户账号 ==========
        print("👥 创建用户账号...")
        
        # 举办方账号
        organizers = [
            {"username": "organizer1", "nickname": "运动协会", "email": "org1@sports.com"},
            {"username": "organizer2", "nickname": "篮球俱乐部", "email": "org2@basketball.com"},
        ]
        
        organizer_users = []
        for org_data in organizers:
            user = User(
                username=org_data["username"],
                nickname=org_data["nickname"],
                email=org_data["email"],
                hashed_ZINFOID_05Q=get_password_hash("123456"),
                role="organizer",
            )
            db.add(user)
            await db.flush()
            organizer_users.append(user)
            print(f"   ✅ 举办方: {org_data['username']} / 密码: 123456")
        
        # 选手账号（20个）
        players = []
        for i in range(1, 21):
            user = User(
                username=f"player{i}",
                nickname=f"选手{i:02d}",
                email=f"player{i}@test.com",
                hashed_ZINFOID_05Q=get_password_hash("123456"),
                role="player",
            )
            db.add(user)
            await db.flush()
            players.append(user)
        print(f"   ✅ 选手账号: player1 ~ player20 / 密码: 123456")
        
        await db.commit()
        print()
        
        # ========== 2. 创建比赛 ==========
        print("🏆 创建测试比赛...")
        
        now = datetime.now(timezone.utc)
        
        competitions_data = [
            # 场景1: 普通比赛，无需抽取，名额未满
            {
                "title": "周末羽毛球友谊赛",
                "description": "周末休闲娱乐羽毛球比赛，欢迎各水平选手参加。规则：21分制，三局两胜。",
                "location": "市体育馆羽毛球场",
                "start_time": now + timedelta(days=7),
                "end_time": now + timedelta(days=7, hours=4),
                "deadline": now + timedelta(days=5),
                "fee": 30.0,
                "max": 16,
                "draw": False,
                "organizer": organizer_users[0],
                "registrations": 8  # 8人报名
            },
            
            # 场景2: 热门比赛，需抽取，报名人数远超限制
            {
                "title": "春季马拉松大赛",
                "description": "年度春季马拉松盛事！全程42.195公里，沿途风景优美。设置丰厚奖金和完赛奖牌。",
                "location": "市中心公园起跑点",
                "start_time": now + timedelta(days=14),
                "end_time": now + timedelta(days=14, hours=6),
                "deadline": now + timedelta(days=10),
                "fee": 100.0,
                "max": 50,
                "draw": True,
                "draw_status": "completed",
                "organizer": organizer_users[0],
                "registrations": 80,  # 80人报名，需抽取
                "draw_result": True
            },
            
            # 场景3: 需抽取但尚未抽取
            {
                "title": "电竞英雄联盟争霸赛",
                "description": "5v5团队竞技，冠军将代表本市参加省级比赛。要求：钻石段位以上。",
                "location": "电竞馆A厅",
                "start_time": now + timedelta(days=10),
                "end_time": now + timedelta(days=10, hours=8),
                "deadline": now + timedelta(days=3),  # 即将截止
                "fee": 50.0,
                "max": 20,
                "draw": True,
                "draw_status": "pending",
                "organizer": organizer_users[1],
                "registrations": 35,  # 35人报名，等待抽取
                "draw_result": False
            },
            
            # 场景4: 免费比赛，无需抽取
            {
                "title": "社区乒乓球交流赛",
                "description": "免费参与的社区活动，以球会友，增进邻里感情。提供球拍租借。",
                "location": "社区活动中心",
                "start_time": now + timedelta(days=5),
                "end_time": now + timedelta(days=5, hours=3),
                "deadline": now + timedelta(days=2),
                "fee": 0.0,
                "max": 24,
                "draw": False,
                "organizer": organizer_users[0],
                "registrations": 15
            },
            
            # 场景5: 名额已满的比赛
            {
                "title": "精英网球邀请赛",
                "description": "仅限高水平选手参加，专业裁判执法，现场直播。",
                "location": "网球中心",
                "start_time": now + timedelta(days=20),
                "end_time": now + timedelta(days=20, hours=6),
                "deadline": now + timedelta(days=15),
                "fee": 200.0,
                "max": 8,
                "draw": False,
                "organizer": organizer_users[1],
                "registrations": 8  # 满员
            },
            
            # 场景6: 已结束的比赛
            {
                "title": "元旦跨年跑",
                "description": "2026年元旦特别活动，一起跑步迎接新年！",
                "location": "滨江跑道",
                "start_time": now - timedelta(days=30),
                "end_time": now - timedelta(days=30, hours=2),
                "deadline": now - timedelta(days=35),
                "fee": 20.0,
                "max": 100,
                "draw": False,
                "organizer": organizer_users[0],
                "status": "finished",
                "registrations": 65
            },
        ]
        
        for comp_data in competitions_data:
            competition = Competition(
                title=comp_data["title"],
                description=comp_data["description"],
                location=comp_data["location"],
                start_time=comp_data["start_time"],
                end_time=comp_data["end_time"],
                registration_deadline=comp_data["deadline"],
                registration_fee=comp_data["fee"],
                max_participants=comp_data["max"],
                draw_enabled=comp_data["draw"],
                draw_status=comp_data.get("draw_status", "pending"),
                drawn_at=now if comp_data.get("draw_status") == "completed" else None,
                organizer_id=comp_data["organizer"].id,
                status=comp_data.get("status", "open")
            )
            db.add(competition)
            await db.flush()
            
            # 创建报名记录
            reg_count = comp_data["registrations"]
            registered_players = players[:reg_count]
            
            for idx, player in enumerate(registered_players):
                # 设置抽取结果
                draw_selected = None
                if comp_data.get("draw"):
                    if comp_data.get("draw_status") == "completed":
                        # 已抽取：前max_participants人抽中
                        draw_selected = idx < comp_data["max"]
                    elif comp_data.get("draw_status") == "pending":
                        # 待抽取
                        draw_selected = None
                
                reg = Registration(
                    user_id=player.id,
                    competition_id=competition.id,
                    status="paid" if idx % 3 != 0 else "pending",  # 部分待支付
                    draw_selected=draw_selected,
                    paid_at=now - timedelta(days=idx) if idx % 3 != 0 else None
                )
                db.add(reg)
            
            draw_info = ""
            if comp_data.get("draw"):
                draw_info = f" [需抽取-{comp_data.get('draw_status', 'pending')}]"
            
            print(f"   ✅ {comp_data['title']}{draw_info}")
            print(f"      报名: {reg_count}/{comp_data['max']}人 | 费用: ¥{comp_data['fee']}")
        
        await db.commit()
        print()
        
        # ========== 3. 打印测试场景说明 ==========
        print("\n📋 测试场景说明")
        print("=" * 60)
        print()
        print("【场景1】周末羽毛球友谊赛")
        print("   - 普通比赛，无需抽取")
        print("   - 8/16人报名，名额未满")
        print("   - 测试：正常报名流程")
        print()
        print("【场景2】春季马拉松大赛")
        print("   - 需抽取，已抽取完成")
        print("   - 80/50人报名，50人抽中")
        print("   - 测试：查看抽取结果")
        print()
        print("【场景3】电竞英雄联盟争霸赛")
        print("   - 需抽取，等待抽取")
        print("   - 35/20人报名")
        print("   - 测试：举办方进行抽取操作")
        print()
        print("【场景4】社区乒乓球交流赛")
        print("   - 免费比赛")
        print("   - 15/24人报名")
        print("   - 测试：免费报名")
        print()
        print("【场景5】精英网球邀请赛")
        print("   - 名额已满")
        print("   - 8/8人报名")
        print("   - 测试：满员后无法报名")
        print()
        print("【场景6】元旦跨年跑")
        print("   - 已结束的比赛")
        print("   - 测试：历史数据查看")
        print()
        print("=" * 60)
        print()
        print("✨ 测试数据生成完成！")
        print()
        print("📌 登录信息：")
        print("   举办方1: organizer1 / 123456")
        print("   举办方2: organizer2 / 123456")
        print("   选手1-20: player1~player20 / 123456")
        print()
        print("🌐 访问地址：")
        print("   前端: http://localhost:8888")
        print("   API: http://localhost:8000")

if __name__ == "__main__":
    asyncio.run(create_test_data())
