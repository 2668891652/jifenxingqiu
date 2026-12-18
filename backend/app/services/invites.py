"""邀请码与团队关系（只建立邀请关系，不发放邀请奖励）。"""

import secrets
from collections import deque

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.user_ids import public_uid
from app.db.session import utcnow
from app.models import InviteCode, User, WalletTransaction

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _generate_code() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(8))


def create_invite_code(
    db: Session, user: User, *, invited_by: int | None = None
) -> InviteCode:
    for _ in range(20):
        code = _generate_code()
        exists = db.scalar(select(InviteCode.id).where(InviteCode.code == code))
        if exists is None:
            row = InviteCode(
                user_id=user.id,
                code=code,
                invited_by=invited_by,
                created_at=utcnow(),
            )
            db.add(row)
            db.flush()
            return row
    raise RuntimeError("无法生成唯一邀请码")


def ensure_invite_code(db: Session, user: User) -> InviteCode:
    row = db.scalar(select(InviteCode).where(InviteCode.user_id == user.id))
    if row is not None:
        return row
    return create_invite_code(db, user)


def _mask_email(email: str) -> str:
    local, sep, domain = email.partition("@")
    if not sep:
        return email
    visible = local[:2] if len(local) > 2 else local[:1]
    return f"{visible}***@{domain}"


def _load_children(db: Session) -> dict[int, list[int]]:
    rows = db.execute(
        select(InviteCode.invited_by, InviteCode.user_id).where(
            InviteCode.invited_by.is_not(None)
        )
    ).all()
    children: dict[int, list[int]] = {}
    for inviter_id, invitee_id in rows:
        children.setdefault(inviter_id, []).append(invitee_id)
    return children


def get_team_members(
    db: Session,
    user: User,
    *,
    masked: bool = True,
    include_account: bool = False,
) -> list[dict]:
    """按层级返回团队成员；masked=False 时返回完整邮箱和积分状态。"""
    children = _load_children(db)
    entries: list[tuple[int, int, int]] = []
    visited: set[int] = set()
    queue: deque[tuple[int, int, int]] = deque()
    for child in children.get(user.id, []):
        if child != user.id:
            queue.append((child, 1, user.id))

    while queue:
        member_id, level, parent_id = queue.popleft()
        if member_id == user.id or member_id in visited:
            continue
        visited.add(member_id)
        entries.append((member_id, level, parent_id))
        for child in children.get(member_id, []):
            if child != user.id and child not in visited:
                queue.append((child, level + 1, member_id))

    if not entries:
        return []

    user_ids = {entry[0] for entry in entries} | {user.id}
    user_ids |= {entry[2] for entry in entries}
    users = {
        item.id: item
        for item in db.scalars(select(User).where(User.id.in_(user_ids))).all()
    }
    entries.sort(key=lambda item: (item[1], item[0]))

    result: list[dict] = []
    for member_id, level, parent_id in entries:
        member = users.get(member_id)
        if member is None:
            continue
        parent = users.get(parent_id)
        item = {
            "id": member.id,
            "uid": public_uid(member.id),
            "nickname": member.nickname,
            "avatar": member.avatar or None,
            "level": member.level,
            "email": member.email if not masked else _mask_email(member.email),
            "team_level": level,
            "parent_id": parent_id,
            "parent_nickname": parent.nickname if parent else None,
            "created_at": (
                member.created_at.isoformat() if member.created_at else None
            ),
        }
        if include_account:
            item.update(
                {
                    "points": round(float(member.points or 0), 2),
                    "total_reward": round(float(member.total_reward or 0), 2),
                    "status": member.status,
                    "is_admin": member.is_admin,
                }
            )
        result.append(item)
    return result


def get_team_counts(db: Session, user_ids: list[int]) -> dict[int, dict[str, int]]:
    """返回每个用户的直推人数和团队总人数（团队含所有层级，不含自己）。"""
    unique_ids = set(user_ids)
    if not unique_ids:
        return {}

    children = _load_children(db)

    result: dict[int, dict[str, int]] = {}
    for user_id in unique_ids:
        direct = set(children.get(user_id, []))
        direct.discard(user_id)
        team = set(direct)
        stack = list(direct)
        while stack:
            current = stack.pop()
            for child in children.get(current, []):
                if child == user_id or child in team:
                    continue
                team.add(child)
                stack.append(child)
        result[user_id] = {
            "direct_count": len(direct),
            "team_count": len(team),
        }
    return result


def get_invite_info(db: Session, user: User) -> dict:
    own = ensure_invite_code(db, user)
    team_records = get_team_members(db, user)
    direct_records = [item for item in team_records if item["team_level"] == 1]
    team_reward_total = round(
        float(
            db.scalar(
                select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
                    WalletTransaction.user_id == user.id,
                    WalletTransaction.kind.in_(
                        ("team_commission", "svip_privilege")
                    ),
                )
            )
            or 0
        ),
        2,
    )
    return {
        "code": own.code,
        "invited_count": len(direct_records),
        "direct_count": len(direct_records),
        "team_count": len(team_records),
        "team_reward_total": team_reward_total,
        "records": direct_records[:100],
        "team_records": team_records,
    }
