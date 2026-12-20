"""邀请码与团队关系业务层测试（不发放邀请奖励）。

运行：
    python tests/test_invites.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_invites.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import InviteCode, User, WalletTransaction  # noqa: E402
from app.services.invites import (  # noqa: E402
    create_invite_code,
    ensure_invite_code,
    get_invite_info,
    get_team_members,
)

class InviteServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.user1 = User(
            email="13900000001@example.com", password_hash="x", nickname="邀请人"
        )
        self.user2 = User(
            email="13900000002@example.com", password_hash="x", nickname="被邀请人"
        )
        self.db.add_all([self.user1, self.user2])
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _reload(self, obj):
        self.db.expire_all()
        return self.db.get(type(obj), obj.id)

    def test_ensure_code_is_stable_and_unique_per_user(self):
        first = ensure_invite_code(self.db, self.user1)
        self.db.commit()
        code = first.code
        second = ensure_invite_code(self.db, self.user1)
        self.db.commit()
        other = ensure_invite_code(self.db, self.user2)
        self.db.commit()

        self.assertEqual(first.id, second.id)
        self.assertEqual(second.code, code)
        self.assertEqual(len(code), 8)
        self.assertNotEqual(other.code, code)
        self.assertEqual(
            self.db.query(InviteCode)
            .filter(InviteCode.user_id == self.user1.id)
            .count(),
            1,
        )

    def test_invite_info_starts_empty(self):
        info = get_invite_info(self.db, self.user1)
        self.db.commit()

        self.assertTrue(info["code"])
        self.assertEqual(info["invited_count"], 0)
        self.assertEqual(info["direct_count"], 0)
        self.assertEqual(info["team_count"], 0)
        self.assertEqual(info["team_reward_total"], 0)
        self.assertEqual(info["records"], [])
        self.assertNotIn("total_reward", info)
        self.assertNotIn("reward_points", info)

    def test_invitee_creates_record_without_reward(self):
        ensure_invite_code(self.db, self.user1)
        self.db.commit()

        # 模拟注册流程：被邀请人有一行邀请码记录，invited_by 指向邀请人
        create_invite_code(self.db, self.user2, invited_by=self.user1.id)
        self.db.commit()

        info = get_invite_info(self.db, self.user1)
        self.db.commit()
        self.assertEqual(info["invited_count"], 1)
        self.assertEqual(info["direct_count"], 1)
        self.assertEqual(info["team_count"], 1)
        self.assertEqual(len(info["records"]), 1)
        record = info["records"][0]
        self.assertEqual(record["id"], self.user2.id)
        self.assertEqual(record["nickname"], "被邀请人")
        self.assertEqual(record["email"], "13***@example.com")
        self.assertIsNotNone(record["created_at"])
        self.assertEqual(self._reload(self.user1).points, 0)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter_by(kind="invite_reward")
            .count(),
            0,
        )

    def test_invitee_has_own_info_without_invited_people(self):
        ensure_invite_code(self.db, self.user1)
        create_invite_code(self.db, self.user2, invited_by=self.user1.id)
        self.db.commit()

        info = get_invite_info(self.db, self.user2)
        self.db.commit()
        self.assertEqual(info["invited_count"], 0)
        self.assertEqual(info["direct_count"], 0)
        self.assertEqual(info["team_count"], 0)
        self.assertEqual(info["records"], [])

    def test_team_count_includes_indirect_levels(self):
        third = User(
            email="13900000003@example.com", password_hash="x", nickname="三级"
        )
        fourth = User(
            email="13900000004@example.com", password_hash="x", nickname="四级"
        )
        self.db.add_all([third, fourth])
        self.db.commit()

        ensure_invite_code(self.db, self.user1)
        create_invite_code(self.db, self.user2, invited_by=self.user1.id)
        create_invite_code(self.db, third, invited_by=self.user2.id)
        create_invite_code(self.db, fourth, invited_by=third.id)
        self.db.commit()

        first_info = get_invite_info(self.db, self.user1)
        second_info = get_invite_info(self.db, self.user2)
        fourth_info = get_invite_info(self.db, fourth)
        self.db.commit()

        self.assertEqual(first_info["direct_count"], 1)
        self.assertEqual(first_info["team_count"], 3)
        self.assertEqual(second_info["direct_count"], 1)
        self.assertEqual(second_info["team_count"], 2)
        self.assertEqual(fourth_info["direct_count"], 0)
        self.assertEqual(fourth_info["team_count"], 0)

        members = get_team_members(self.db, self.user1)
        self.assertEqual(
            [(item["team_level"], item["nickname"]) for item in members],
            [(1, "被邀请人"), (2, "三级"), (3, "四级")],
        )
        self.assertEqual({item["level"] for item in members}, {"normal"})
        self.assertEqual(members[1]["parent_nickname"], "被邀请人")
        self.assertEqual(members[0]["email"], "13***@example.com")

        admin_view = get_team_members(
            self.db, self.user1, masked=False, include_account=True
        )
        self.assertEqual(admin_view[0]["email"], "13900000002@example.com")
        self.assertEqual(admin_view[0]["level"], "normal")
        self.assertIn("points", admin_view[0])

if __name__ == "__main__":
    unittest.main(verbosity=2)
