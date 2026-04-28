#!/usr/bin/env python3
"""
抽签功能测试数据生成脚本
创建多种测试场景验证超额报名+随机抽取功能
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import AsyncSessionLocal
from app.models import User, Competition, Registration
from app.utils.security import get_password_hash

async def create_draw_test_data():
    """创建抽签功能专用测试数据"""
    async with AsyncSessionLocal() as db:
        print("🎯 抽签功能测试数据生成\n")
        
        now = datetime.now(timezone.utc)
        
        # ========== 1. 获取或创建举办方 ==========
        result = await db.execute(select(User).where(User.username == "test_organizer"))
        organizer = result.scalar_one_or_none()
        
        if not organizer:
            organizer = User(
                username="test_organizer",
                nickname="测试举办方",
                email="test_org@example.com",
                hashed_ZINFOID_05Q=get_password_hash("test123"),
                role="organizer",
            )
            db.add(organizer)
            await db.flush()
            print("✅ 创建测试举办方: test_organizer / test123")
        
        # ========== 2. 获取或创建50个测试选手 ==========
        players = []
        for i in range(1, 51):
            result = await db.execute(select(User).where(User.username == f"draw_player{i}"))
            player = result.scalar_one_or_none()
            
            if not player:
                player = User(
                    username=f"draw_player{i}",
                    nickname=f"抽签选手{i:02d}",
                    email=f"draw{i}@test.com",
                    hashed_ZINFOID_05Q=get_password_hash("test123"),
                    role="player",
                )
                db.add(player)
                await db.flush()
            players.append(player)
        
        print(f"✅ 确保50个测试选手账号存在 (draw_player1 ~ draw_player50 / test123)")
        
        # ========== 3. 创建抽签测试比赛 ==========
        test_competitions = [
            {
                "name": "【测试】超额报名抽签赛",
                "desc": "限额10人，已报名30人，测试超额报名+抽签功能",
                "max": 10,
                "draw": True,
                "draw_status": "pending",
                "reg_count": 30,  # 超额报名
                "all_paid": True,
            },
            {
                "name": "【测试】已抽签完成赛",
                "desc": "限额15人，已报名40人，抽签已完成",
                "max": 15,
                "draw": True,
                "draw_status": "completed",
                "reg_count": 40,
                "all_paid": True,
            },
            {
                "name": "【测试】部分未支付抽签赛",
                "desc": "限额20人，报名35人但部分未支付，测试抽签前检查",
                "max": 20,
                "draw": True,
                "draw_status": "pending",
                "reg_count": 35,
                "all_paid": False,  # 部分待支付
            },
            {
                "name": "【对比】普通满员赛",
                "desc": "限额10人，普通模式，已满员，测试超额报名被拒绝",
                "max": 10,
                "draw": False,
                "draw_status": "pending",
                "reg_count": 10,
                "all_paid": True,
            },
        ]
        
        for tc in test_competitions:
            # 检查是否已存在同名比赛
            result = await db.execute(
                select(Competition).where(Competition.title == tc["name"])
            )
            existing = result.scalar_one_or_none()
            if existing:
                print(f"⏭️  跳过已存在: {tc['name']}")
                continue
            
            competition = Competition(
                title=tc["name"],
                description=tc["desc"],
                location="测试场馆",
                start_time=now + timedelta(days=7),
                end_time=now + timedelta(days=7, hours=4),
                registration_deadline=now + timedelta(days=3),
                registration_fee=10.0,
                max_participants=tc["max"],
                draw_enabled=tc["draw"],
                draw_status=tc["draw_status"],
                drawn_at=now if tc["draw_status"] == "completed" else None,
                organizer_id=organizer.id,
                status="open"
            )
            db.add(competition)
            await db.flush()
            
            # 创建报名记录
            for idx, player in enumerate(players[:tc["reg_count"]]):
                # 决定支付状态
                if tc["all_paid"]:
                    status = "paid"
                else:
                    # 每3人中有1人待支付
                    status = "pending" if idx % 3 == 0 else "paid"
                
                # 决定抽签结果
                draw_selected = None
                if tc["draw"] and tc["draw_status"] == "completed":
                    # 已完成的抽签：前max人抽中
                    draw_selected = idx < tc["max"]
                elif tc["draw"] and tc["draw_status"] == "pending":
                    draw_selected = None  # 待抽签
                elif not tc["draw"]:
                    draw_selected = True  # 普通模式直接通过
                
                reg = Registration(
                    user_id=player.id,
                    competition_id=competition.id,
                    status=status,
                    draw_selected=draw_selected,
                    paid_at=now - timedelta(hours=idx) if status == "paid" else None
                )
                db.add(reg)
            
            print(f"✅ {tc['name']}")
            print(f"   限额: {tc['max']}人 | 报名: {tc['reg_count']}人 | 抽签: {tc['draw_status']}")
        
        await db.commit()
        
        print("\n" + "="*60)
        print("📋 测试场景说明")
        print("="*60)
        print()
        print("【场景1】超额报名抽签赛 (ID需查询)")
        print("   - 限额10人，已报名30人")
        print("   - 所有人均已支付")
        print("   - 测试：执行 POST /admin/competitions/{id}/draw")
        print("   - 预期：10人被抽中，20人未抽中")
        print()
        print("【场景2】已抽签完成赛")
        print("   - 限额15人，已报名40人，抽签已完成")
        print("   - 测试：GET /admin/competitions/{id}/draw-results")
        print("   - 预期：查看15人抽中名单和25人未抽中名单")
        print()
        print("【场景3】部分未支付抽签赛")
        print("   - 限额20人，报名35人但部分待支付")
        print("   - 测试：执行抽签时应只有已支付者参与")
        print()
        print("【场景4】普通满员赛（对比）")
        print("   - 限额10人，已满员，普通模式")
        print("   - 测试：新用户报名应被拒绝")
        print()
        print("="*60)
        print("\n📌 登录信息：")
        print("   举办方: test_organizer / test123")
        print("   选手: draw_player1 ~ draw_player50 / test123")
        print("\n🌐 API地址: http://localhost:8000")

if __name__ == "__main__":
    asyncio.run(create_draw_test_data())
