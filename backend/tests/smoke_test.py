"""HTTP 冒烟测试：对真实运行的后端跑主流程。

先启动后端：
    python -m uvicorn app.main:app --port 8000
再运行：
    python tests/smoke_test.py
"""

import json
import os
import random
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000/api/v1")
ROOT = BASE.removesuffix("/api/v1")

passed = 0
failed: list[str] = []


def call(method: str, path: str, token: str | None = None, body: dict | None = None):
    url = f"{BASE}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            return exc.code, json.loads(raw)
        except json.JSONDecodeError:
            return exc.code, {"code": exc.code, "message": raw, "data": None}


def check(name: str, condition: bool, detail: str = "") -> None:
    global passed
    if condition:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed.append(f"{name} {detail}")
        print(f"  [FAIL] {name} {detail}")


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def send_email_code(email: str, purpose: str):
    return call("POST", "/auth/email-code", body={"email": email, "purpose": purpose})


def login_with_password(email: str, password: str):
    return call("POST", "/auth/login", body={"email": email, "password": password})


def main() -> int:
    section("健康检查与公开内容")
    req = urllib.request.Request(f"{ROOT}/api/health", method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            health = json.loads(resp.read().decode("utf-8"))
        check("GET /api/health", health.get("code") == 0)
    except Exception as exc:  # noqa: BLE001
        check("GET /api/health", False, str(exc))

    status, res = call("GET", "/content/home")
    check("GET /content/home", status == 200 and res["code"] == 0, str(res)[:160])
    check("首页有公告", bool(res["data"]["notices"]))

    status, res = call("GET", "/content/announcements?page=1&size=5")
    check("GET /content/announcements", res["code"] == 0 and res["data"]["total"] >= 1)
    notice_id = res["data"]["list"][0]["id"]
    status, res = call("GET", f"/content/announcements/{notice_id}")
    check("GET /content/announcements/{id}", res["code"] == 0 and bool(res["data"]["content"]))
    status, res = call("GET", "/content/announcements/popup")
    check(
        "进入应用弹窗公告接口",
        res["code"] == 0
        and bool(res["data"]["list"])
        and bool(res["data"]["list"][0].get("content")),
        str(res)[:160],
    )

    section("注册与登录")
    status, res = login_with_password("13900000002@example.com", "123456")
    demo_b_token = res["data"]["token"] if res["code"] == 0 else ""
    status, res = call("GET", "/invite/info", demo_b_token)
    initial_invite_code = res["data"]["code"] if res["code"] == 0 else ""

    email = f"smoke{random.randint(100000, 999999)}@qq.com"
    status, res = send_email_code("blocked@example.com", "register")
    check(
        "非主流邮箱不能获取注册验证码",
        res["code"] == 4000 and "主流邮箱" in res.get("message", ""),
        str(res)[:160],
    )
    status, res = call(
        "POST",
        "/auth/register",
        body={
            "email": "blocked@example.com",
            "password": "123456",
            "invite_code": initial_invite_code,
            "email_code": "000000",
        },
    )
    check(
        "非主流邮箱不能注册",
        res["code"] == 4000 and "主流邮箱" in res.get("message", ""),
        str(res)[:160],
    )
    status, res = call(
        "POST",
        "/auth/register",
        body={"email": email, "password": "123456", "nickname": "冒烟用户"},
    )
    check("注册必须填写邀请码（422）", status == 422, f"status={status}")

    status, res = send_email_code(email, "register")
    register_code = res["data"].get("dev_code") if res["code"] == 0 else ""
    check(
        "发送注册邮箱验证码",
        res["code"] == 0 and bool(register_code),
        str(res)[:160],
    )
    wrong_code = "000000" if register_code != "000000" else "999999"
    status, res = call(
        "POST",
        "/auth/register",
        body={
            "email": email,
            "password": "123456",
            "nickname": "冒烟用户",
            "invite_code": initial_invite_code,
            "email_code": wrong_code,
        },
    )
    check("注册验证码错误被拒绝（4015）", res["code"] == 4015, str(res))

    status, res = call(
        "POST",
        "/auth/register",
        body={
            "email": email,
            "password": "123456",
            "nickname": "冒烟用户",
            "invite_code": initial_invite_code,
            "email_code": register_code,
        },
    )
    check(
        "注册成功并返回用户ID",
        status == 200
        and res["code"] == 0
        and bool(res["data"]["user"].get("uid")),
        str(res)[:160],
    )
    token = res["data"]["token"] if res["code"] == 0 else ""
    user_uid = res["data"]["user"]["uid"] if res["code"] == 0 else ""
    user_internal_id = res["data"]["user"]["id"] if res["code"] == 0 else 0
    check("注册不赠送积分", res["data"]["user"]["points"] == 0)
    check(
        "注册赠送2个星球碎片",
        res["data"]["user"]["fragments"] == 2,
        str(res)[:160],
    )

    status, res = call(
        "POST",
        "/auth/login",
        body={"email": email, "password": "bad"},
    )
    check("错误密码返回业务码 4011", res["code"] == 4011, str(res))

    status, res = call("GET", "/auth/me", token)
    check(
        "GET /auth/me 返回默认等级",
        res["code"] == 0
        and res["data"]["email"] == email
        and res["data"]["uid"] == user_uid
        and res["data"]["level"] == "normal"
        and res["data"]["has_pay_password"] is False
        and res["data"]["identity_verified"] is False
        and res["data"]["fragments"] == 2,
    )

    avatar = (
        "data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
    )
    status, res = call(
        "PUT",
        "/auth/me",
        token,
        {"nickname": "冒烟用户改名", "avatar": avatar},
    )
    check(
        "修改昵称与头像",
        res["code"] == 0
        and res["data"]["nickname"] == "冒烟用户改名"
        and res["data"]["avatar"] == avatar,
        str(res)[:200],
    )
    status, res = call("GET", "/auth/me", token)
    check(
        "头像保存成功",
        res["code"] == 0 and res["data"]["avatar"] == avatar,
        str(res)[:200],
    )

    status, res = call("GET", "/tasks?page=1&size=20", token)
    unverified_tasks = res["data"]["list"] if res["code"] == 0 else []
    unverified_task = next(
        (
            item
            for item in unverified_tasks
            if item["remaining_units"] >= item["min_units"]
            and item["unit_points"] * item["min_units"] <= 500
        ),
        None,
    )
    if unverified_task is not None:
        status, res = call(
            "POST",
            f"/tasks/{unverified_task['id']}/subscribe",
            token,
            {"units": unverified_task["min_units"]},
        )
    else:
        status, res = 0, {"code": -1, "message": "no task"}
    check(
        "未认证不能认购计划",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )

    status, res = call("GET", "/mall/products?page=1&size=20", token)
    unverified_products = res["data"]["list"] if res["code"] == 0 else []
    unverified_product = next(
        (
            item
            for item in unverified_products
            if item["stock"] > 0 and item["points_price"] <= 500
        ),
        None,
    )
    if unverified_product is not None:
        status, res = call(
            "POST",
            f"/mall/products/{unverified_product['id']}/exchange",
            token,
            {"qty": 1},
        )
    else:
        status, res = 0, {"code": -1, "message": "no product"}
    check(
        "未认证不能兑换商品",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )

    status, res = call("POST", "/wallet/recharge", token, {"amount": 10})
    check(
        "未认证不能充值",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )
    status, res = call("POST", "/wallet/withdraw", token, {"amount": 1})
    check(
        "未认证不能提现",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )
    status, res = call(
        "POST", "/wallet/transfer", token, {"uid": "100001", "amount": 1}
    )
    check(
        "未认证不能转赠",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )

    full_id_number = "110101199001011237"
    status, res = call(
        "POST",
        "/auth/identity",
        token,
        {"real_name": "冒烟用户", "id_number": "110101199001011234"},
    )
    check(
        "非法身份证号被拒绝（4000）",
        res["code"] == 4000 and "校验位" in (res.get("message") or ""),
        str(res),
    )
    status, res = call(
        "POST",
        "/auth/identity",
        token,
        {"real_name": "冒烟用户", "id_number": full_id_number},
    )
    check(
        "身份认证成功",
        res["code"] == 0
        and res["data"]["identity_verified"] is True
        and res["data"]["identity_name"] == "冒烟用户"
        and res["data"]["identity_number_masked"] == "110***********1237"
        and full_id_number not in json.dumps(res, ensure_ascii=False),
        str(res)[:200],
    )
    status, res = call(
        "POST",
        "/auth/identity",
        token,
        {"real_name": "冒烟用户", "id_number": full_id_number},
    )
    check("重复身份认证被拒绝（4000）", res["code"] == 4000, str(res))

    status, res = call(
        "POST",
        "/auth/login",
        body={"email": email, "password": "123456"},
    )
    check(
        "邮箱 + 密码可以登录",
        res["code"] == 0 and bool(res["data"]["token"]),
        str(res)[:160],
    )

    status, res = call("GET", "/auth/me")
    check("无 token 返回 401", status == 401, f"status={status}")

    status, admin_bootstrap = login_with_password(
        "13800000000@example.com", "admin123"
    )
    bootstrap_admin_token = (
        admin_bootstrap["data"]["token"] if admin_bootstrap["code"] == 0 else ""
    )
    status, res = call(
        "POST",
        f"/admin/users/{user_internal_id}/points",
        bootstrap_admin_token,
        {"amount": 500, "remark": "测试初始积分"},
    )
    check(
        "管理员补充测试积分",
        res["code"] == 0 and res["data"]["points"] == 500,
        str(res)[:160],
    )

    section("钱包与积分计划")
    status, res = call("GET", "/wallet", token)
    check(
        "GET /wallet",
        res["code"] == 0
        and res["data"]["points"] == 500
        and res["data"]["fragments"] == 2,
    )

    status, res = call("GET", "/wallet/transactions?page=1&size=5", token)
    check("GET /wallet/transactions", res["code"] == 0 and res["data"]["total"] >= 1)

    status, res = call("GET", "/tasks?page=1&size=50", token)
    check("GET /tasks", res["code"] == 0 and res["data"]["total"] >= 4)
    tasks = res["data"]["list"]
    sold_out = next(t for t in tasks if t["remaining_units"] <= 0)

    affordable = [
        t
        for t in tasks
        if t["remaining_units"] >= t["min_units"]
        and t["unit_points"] * t["min_units"] <= 500
    ]
    check("存在可认购的积分计划", bool(affordable))
    chosen = min(affordable, key=lambda t: t["unit_points"] * t["min_units"])

    status, res = call("GET", f"/tasks/{chosen['id']}", token)
    check(
        "GET /tasks/{id} 返回小数日收益",
        res["code"] == 0
        and "my_units" in res["data"]
        and res["data"]["plan_type"] == "trial"
        and res["data"]["fragment_reward"] == 1
        and res["data"]["total_rate"] == 0.084
        and res["data"]["daily_reward_per_unit"] == 1.2,
    )

    status, res = call("GET", "/tasks/tags", token)
    check("GET /tasks/tags", res["code"] == 0 and len(res["data"]) >= 3)

    before = call("GET", "/wallet", token)[1]["data"]["points"]
    status, res = call("POST", f"/tasks/{chosen['id']}/subscribe", token, {"units": 1})
    check("认购成功", res["code"] == 0, str(res)[:200])
    order_id = res["data"]["id"] if res["code"] == 0 else 0
    after = call("GET", "/wallet", token)[1]["data"]["points"]
    check(
        "认购扣分正确",
        after == before - chosen["unit_points"],
        f"{before} -> {after}",
    )

    status, res = call("POST", f"/tasks/{sold_out['id']}/subscribe", token, {"units": 1})
    check("售罄任务被拒（4004）", res["code"] == 4004, str(res))

    admin_me = call("GET", "/auth/me", bootstrap_admin_token)[1]["data"]
    admin_id = admin_me["id"]
    status, res = call(
        "POST",
        "/auth/identity",
        bootstrap_admin_token,
        {"real_name": "管理员", "id_number": "110101199001011245"},
    )
    check(
        "管理员完成身份认证",
        res["code"] == 0 and res["data"]["identity_verified"] is True,
        str(res)[:200],
    )
    admin_before = call("GET", "/wallet", bootstrap_admin_token)[1]["data"]["points"]
    status, res = call(
        "POST",
        f"/admin/users/{admin_id}/points",
        bootstrap_admin_token,
        {"amount": 2000, "remark": "管理员测试积分"},
    )
    check(
        "管理员补充测试积分",
        res["code"] == 0 and res["data"]["points"] == admin_before + 2000,
        str(res)[:200],
    )
    status, res = call(
        "POST",
        f"/tasks/{sold_out['id']}/subscribe",
        bootstrap_admin_token,
        {"units": 2},
    )
    check(
        "管理员认购已售罄计划不受限制",
        res["code"] == 0 and res["data"].get("units") == 2,
        str(res)[:200],
    )
    min_task = next(t for t in tasks if t["min_units"] >= 2)
    status, res = call(
        "POST",
        f"/tasks/{min_task['id']}/subscribe",
        bootstrap_admin_token,
        {"units": 1},
    )
    check(
        "管理员认购不受最少份数限制",
        res["code"] == 0 and res["data"].get("units") == 1,
        str(res)[:200],
    )

    status, res = call("GET", "/orders?page=1&size=10", token)
    check("GET /orders", res["code"] == 0 and res["data"]["total"] >= 1)
    status, res = call("GET", f"/orders/{order_id}", token)
    order_data = res["data"] if res["code"] == 0 else {}
    order_rewards = order_data.get("rewards", [])
    check(
        "订单详情包含每24小时收益计划（不含本金返还）",
        res["code"] == 0
        and len(order_rewards) == chosen["cycle_days"]
        and all(r["kind"] == "daily" for r in order_rewards)
        and abs(
            sum(r["amount"] for r in order_rewards)
            - order_data.get("expected_reward", 0)
        )
        < 1e-6
        and abs(order_data.get("expected_reward", 0) - 8.4) < 1e-6
        and order_data.get("next_reward_at") == order_rewards[0].get("due_at")
        and all(
            datetime.fromisoformat(order_rewards[index]["due_at"])
            - datetime.fromisoformat(order_rewards[index - 1]["due_at"])
            == timedelta(hours=24)
            for index in range(1, len(order_rewards))
        ),
        str(res)[:200],
    )

    status, res = call("GET", "/auth/me", token)
    check(
        "仅认购体验计划自动成为体验用户",
        res["code"] == 0 and res["data"]["level"] == "trial",
        str(res)[:200],
    )

    wallet_now = call("GET", "/wallet", token)[1]["data"]["points"]
    standard_candidates = [
        item
        for item in tasks
        if item.get("plan_type") != "trial"
        and item["remaining_units"] >= item["min_units"]
        and item["unit_points"] * item["min_units"] <= wallet_now
    ]
    standard_task = (
        min(
            standard_candidates,
            key=lambda item: item["unit_points"] * item["min_units"],
        )
        if standard_candidates
        else None
    )
    if standard_task is not None:
        status, res = call(
            "POST",
            f"/tasks/{standard_task['id']}/subscribe",
            token,
            {"units": standard_task["min_units"]},
        )
        status_me, me_res = call("GET", "/auth/me", token)
        vip_ok = (
            res["code"] == 0
            and status_me == 200
            and me_res["code"] == 0
            and me_res["data"]["level"] == "vip"
        )
    else:
        status, res = 0, {"code": -1, "message": "no standard task"}
        vip_ok = False
    check("认购其他计划自动成为VIP用户", vip_ok, str(res)[:200])
    fragments_now = call("GET", "/auth/me", token)[1]["data"].get("fragments")
    check(
        "认购计划赠送星球碎片",
        fragments_now == 5,
        f"fragments={fragments_now}",
    )

    section("积分商城")
    status, res = call("GET", "/mall/products?page=1&size=20", token)
    check("GET /mall/products", res["code"] == 0 and res["data"]["total"] >= 5)
    wallet_points = call("GET", "/wallet", token)[1]["data"]["points"]
    affordable_products = [
        p
        for p in res["data"]["list"]
        if p["stock"] > 0 and p["points_price"] <= wallet_points
    ]
    check("存在可兑换商品", bool(affordable_products))
    product = min(affordable_products, key=lambda p: p["points_price"])
    before = wallet_points
    status, res = call(
        "POST", f"/mall/products/{product['id']}/exchange", token, {"qty": 1}
    )
    check("兑换成功", res["code"] == 0, str(res)[:200])
    after = call("GET", "/wallet", token)[1]["data"]["points"]
    check("兑换扣分正确", after == before - product["points_price"])
    status, res = call("GET", "/mall/orders?page=1&size=10", token)
    check("GET /mall/orders", res["code"] == 0 and res["data"]["total"] >= 1)

    section("地址管理")
    status, res = call("GET", "/addresses", token)
    check("GET /addresses 初始为空", res["code"] == 0 and res["data"] == [], str(res))

    status, res = call(
        "POST",
        "/addresses",
        token,
        {
            "name": "张三",
            "phone": "13900000001",
            "region": "广东省 深圳市",
            "detail": "科技园 1 号",
            "is_default": False,
        },
    )
    check(
        "新增第一个地址自动设为默认",
        res["code"] == 0 and res["data"]["is_default"] is True,
        str(res)[:200],
    )
    first_id = res["data"]["id"] if res["code"] == 0 else 0

    status, res = call(
        "POST",
        "/addresses",
        token,
        {
            "name": "李四",
            "phone": "13900000002",
            "region": "广东省 广州市",
            "detail": "天河区 2 号",
            "is_default": False,
        },
    )
    check(
        "新增第二个地址不是默认",
        res["code"] == 0 and res["data"]["is_default"] is False,
        str(res)[:200],
    )
    second_id = res["data"]["id"] if res["code"] == 0 else 0

    status, res = call("POST", f"/addresses/{second_id}/default", token)
    check(
        "设为默认地址",
        res["code"] == 0 and res["data"]["is_default"] is True,
        str(res)[:200],
    )

    status, res = call("GET", f"/addresses/{first_id}", token)
    check(
        "原默认地址已取消",
        res["code"] == 0 and res["data"]["is_default"] is False,
        str(res)[:200],
    )

    status, res = call(
        "PUT",
        f"/addresses/{second_id}",
        token,
        {
            "name": "李四改",
            "phone": "13900000002",
            "region": "广东省 广州市",
            "detail": "天河区 3 号",
            "is_default": True,
        },
    )
    check(
        "修改地址",
        res["code"] == 0 and res["data"]["name"] == "李四改",
        str(res)[:200],
    )

    status, res = call(
        "POST",
        "/addresses",
        token,
        {"name": "", "phone": "13900000001", "region": "x", "detail": "y"},
    )
    check("空收货人被参数校验拒绝（422）", status == 422, f"status={status}")

    status, res = call("DELETE", f"/addresses/{second_id}", token)
    check("删除默认地址", res["code"] == 0, str(res)[:200])

    status, res = call("GET", "/addresses", token)
    check(
        "删除后剩余地址自动成为默认",
        res["code"] == 0
        and len(res["data"]) == 1
        and res["data"][0]["is_default"] is True,
        str(res)[:300],
    )

    section("邀请好友")
    status, res = call("GET", "/invite/info", token)
    check(
        "GET /invite/info 返回邀请码",
        res["code"] == 0 and bool(res["data"]["code"]),
        str(res)[:200],
    )
    invite_code = res["data"]["code"] if res["code"] == 0 else ""
    before_inviter = call("GET", "/wallet", token)[1]["data"]["points"]

    invitee_email = f"invitee{random.randint(100000, 999999)}@qq.com"
    status, code_res = send_email_code(invitee_email, "register")
    invitee_register_code = (
        code_res["data"].get("dev_code") if code_res["code"] == 0 else ""
    )
    status, res = call(
        "POST",
        "/auth/register",
        body={
            "email": invitee_email,
            "password": "123456",
            "nickname": "被邀请人",
            "invite_code": invite_code,
            "email_code": invitee_register_code,
        },
    )
    check(
        "被邀请人注册成功",
        res["code"] == 0
        and bool(res["data"]["token"])
        and bool(res["data"]["user"].get("uid")),
        str(res)[:200],
    )
    invitee_token = res["data"]["token"] if res["code"] == 0 else ""
    invitee_uid = res["data"]["user"]["uid"] if res["code"] == 0 else ""
    invitee_internal_id = res["data"]["user"]["id"] if res["code"] == 0 else 0

    after_inviter = call("GET", "/wallet", token)[1]["data"]["points"]
    check(
        "邀请注册不再发放积分奖励",
        after_inviter == before_inviter,
        f"{before_inviter} -> {after_inviter}",
    )

    status, res = call("GET", "/invite/info", token)
    records = res["data"].get("records", []) if res["code"] == 0 else []
    check(
        "邀请记录出现在邀请页",
        res["code"] == 0
        and res["data"]["invited_count"] == 1
        and res["data"]["direct_count"] == 1
        and res["data"]["team_count"] == 1
        and res["data"]["team_reward_total"] == 0
        and "total_reward" not in res["data"]
        and "reward_points" not in res["data"]
        and len(records) == 1
        and len(res["data"]["team_records"]) == 1
        and records[0]["email"].endswith("@qq.com")
        and records[0]["email"].count("*") == 3,
        str(res)[:300],
    )

    status, res = call("GET", "/invite/info", invitee_token)
    check(
        "被邀请人也有自己的邀请码",
        res["code"] == 0
        and bool(res["data"]["code"])
        and res["data"]["code"] != invite_code,
        str(res)[:200],
    )

    bad_email = f"bad{random.randint(100000, 999999)}@qq.com"
    status, code_res = send_email_code(bad_email, "register")
    bad_register_code = (
        code_res["data"].get("dev_code") if code_res["code"] == 0 else ""
    )
    status, res = call(
        "POST",
        "/auth/register",
        body={
            "email": bad_email,
            "password": "123456",
            "invite_code": "INVALID1",
            "email_code": bad_register_code or "000000",
        },
    )
    check("无效邀请码被拒绝（4013）", res["code"] == 4013, str(res))

    section("充值提现审核与转赠")
    status, res = call(
        "PUT", "/auth/payment-password", token, {"new_password": "123456"}
    )
    check(
        "设置支付密码",
        res["code"] == 0 and res["data"]["has_pay_password"] is True,
        str(res)[:160],
    )
    before = call("GET", "/wallet", token)[1]["data"]["points"]
    status, res = call("POST", "/wallet/withdraw", token, {"amount": 1})
    check("提现需要支付密码（4000）", res["code"] == 4000, str(res))
    status, res = call(
        "POST", "/wallet/withdraw", token, {"amount": 1, "pay_password": "000000"}
    )
    check("支付密码错误被拒绝（4000）", res["code"] == 4000, str(res))
    status, res = call(
        "POST",
        "/wallet/withdraw",
        token,
        {"amount": 0.5, "pay_password": "123456"},
    )
    check(
        "提现至少 1 个积分",
        res["code"] == 4000 and "至少 1" in res.get("message", ""),
        str(res)[:160],
    )
    status, res = call(
        "POST",
        "/wallet/transfer",
        token,
        {"email": email, "amount": 0.5, "pay_password": "123456"},
    )
    check(
        "转赠至少 1 个积分",
        res["code"] == 4000 and "至少 1" in res.get("message", ""),
        str(res)[:160],
    )

    status, res = call("POST", "/wallet/recharge", token, {"amount": 10})
    check("充值必须上传凭证图片（4000）", res["code"] == 4000, str(res))
    status, res = call(
        "POST",
        "/wallet/recharge",
        token,
        {"amount": 300.5, "proof_image": avatar},
    )
    recharge_req = res["data"].get("request", {}) if res["code"] == 0 else {}
    recharge_req_id = recharge_req.get("id")
    check(
        "充值申请进入待审核",
        res["code"] == 0
        and recharge_req.get("kind") == "recharge"
        and recharge_req.get("status") == "pending"
        and recharge_req.get("amount") == 300.5
        and recharge_req.get("proof_image") == avatar
        and res["data"]["points"] == before,
        str(res)[:200],
    )
    status, res = call(
        "POST",
        "/wallet/withdraw",
        token,
        {
            "amount": 50.25,
            "pay_password": "123456",
            "remark": "测试提现备注",
        },
    )
    withdraw_req = res["data"].get("request", {}) if res["code"] == 0 else {}
    withdraw_req_id = withdraw_req.get("id")
    check(
        "提现申请进入待审核",
        res["code"] == 0
        and withdraw_req.get("kind") == "withdraw"
        and withdraw_req.get("status") == "pending"
        and withdraw_req.get("amount") == 50.25
        and withdraw_req.get("remark") == "测试提现备注"
        and res["data"]["points"] == before,
        str(res)[:200],
    )

    status, res = call("GET", "/wallet/requests?page=1&size=10&status=pending", token)
    pending_reqs = res["data"]["list"] if res["code"] == 0 else []
    pending_ids = {item["id"] for item in pending_reqs}
    check(
        "用户可看到待审核申请",
        res["code"] == 0
        and recharge_req_id in pending_ids
        and withdraw_req_id in pending_ids
        and any(
            item["id"] == recharge_req_id
            and item.get("proof_image") == avatar
            for item in pending_reqs
        )
        and any(
            item["id"] == withdraw_req_id
            and item.get("remark") == "测试提现备注"
            for item in pending_reqs
        )
        and all(item["status"] == "pending" for item in pending_reqs),
        str(res)[:200],
    )

    status, res = login_with_password("13800000000@example.com", "admin123")
    review_admin_token = res["data"]["token"] if res["code"] == 0 else ""
    status, res = call(
        "PUT",
        "/admin/recharge-prompt",
        review_admin_token,
        {"text": "充值请转账到支付宝 test@example.com，并备注注册邮箱"},
    )
    check(
        "管理员设置充值提示",
        res["code"] == 0
        and res["data"]["text"] == "充值请转账到支付宝 test@example.com，并备注注册邮箱",
        str(res)[:160],
    )
    prompt_text = call("GET", "/wallet", token)[1]["data"].get("recharge_prompt")
    check(
        "用户钱包返回充值提示",
        prompt_text == "充值请转账到支付宝 test@example.com，并备注注册邮箱",
        str(prompt_text),
    )
    status, res = call(
        "GET",
        f"/admin/wallet/requests?page=1&size=10&status=pending&keyword={email}",
        review_admin_token,
    )
    admin_pending = res["data"]["list"] if res["code"] == 0 else []
    admin_pending_ids = {item["id"] for item in admin_pending}
    check(
        "管理员待审核列表能看到申请",
        res["code"] == 0
        and recharge_req_id in admin_pending_ids
        and withdraw_req_id in admin_pending_ids
        and any(
            item["id"] == recharge_req_id
            and item.get("proof_image") == avatar
            for item in admin_pending
        )
        and any(
            item["id"] == withdraw_req_id
            and item.get("remark") == "测试提现备注"
            for item in admin_pending
        )
        and all(item["user"]["email"] == email for item in admin_pending),
        str(res)[:200],
    )

    status, res = call(
        "POST", f"/admin/wallet/requests/{recharge_req_id}/approve", review_admin_token
    )
    check(
        "管理员通过充值申请",
        res["code"] == 0
        and res["data"]["status"] == "approved"
        and res["data"]["user"]["points"] == before + 300.5,
        str(res)[:200],
    )
    status, res = call(
        "POST", f"/admin/wallet/requests/{withdraw_req_id}/approve", review_admin_token
    )
    check(
        "管理员通过提现申请",
        res["code"] == 0
        and res["data"]["status"] == "approved"
        and res["data"]["user"]["points"] == before + 250.25,
        str(res)[:200],
    )
    status, res = call(
        "POST", f"/admin/wallet/requests/{recharge_req_id}/approve", review_admin_token
    )
    check("重复审核被拒绝（4000）", res["code"] == 4000, str(res))

    status, res = call(
        "POST",
        "/wallet/recharge",
        token,
        {"amount": 50, "proof_image": avatar},
    )
    rejected_recharge_id = (
        res["data"]["request"]["id"] if res["code"] == 0 else 0
    )
    status, res = call(
        "POST",
        f"/admin/wallet/requests/{rejected_recharge_id}/reject",
        review_admin_token,
        {"reason": "测试拒绝充值"},
    )
    user_points = call("GET", "/wallet", token)[1]["data"]["points"]
    check(
        "拒绝充值申请且不加积分",
        res["code"] == 0
        and res["data"]["status"] == "rejected"
        and res["data"]["reject_reason"] == "测试拒绝充值"
        and user_points == before + 250.25,
        str(res)[:200],
    )

    status, res = call(
        "POST", "/wallet/withdraw", token, {"amount": 20, "pay_password": "123456"}
    )
    rejected_withdraw_id = (
        res["data"]["request"]["id"] if res["code"] == 0 else 0
    )
    status, res = call(
        "POST",
        f"/admin/wallet/requests/{rejected_withdraw_id}/reject",
        review_admin_token,
        {"reason": "测试拒绝提现"},
    )
    user_points = call("GET", "/wallet", token)[1]["data"]["points"]
    check(
        "拒绝提现申请且不扣积分",
        res["code"] == 0
        and res["data"]["status"] == "rejected"
        and res["data"]["reject_reason"] == "测试拒绝提现"
        and user_points == before + 250.25,
        str(res)[:200],
    )

    recharge_txs = call(
        "GET", "/wallet/transactions?page=1&size=5&kind=recharge", token
    )[1]
    withdraw_txs = call(
        "GET", "/wallet/transactions?page=1&size=5&kind=withdraw", token
    )[1]
    check(
        "充值提现流水只包含审核通过的记录",
        recharge_txs["code"] == 0
        and recharge_txs["data"]["total"] == 1
        and recharge_txs["data"]["list"][0]["amount"] == 300.5
        and withdraw_txs["code"] == 0
        and withdraw_txs["data"]["total"] == 1
        and withdraw_txs["data"]["list"][0]["amount"] == -50.25,
        str(recharge_txs)[:200],
    )
    status, res = call(
        "POST",
        "/wallet/transfer",
        token,
        {"uid": invitee_uid, "amount": 1},
    )
    check("转赠需要支付密码（4000）", res["code"] == 4000, str(res))
    status, res = call(
        "POST",
        "/wallet/transfer",
        token,
        {
            "email": invitee_email,
            "amount": 50.5,
            "remark": "邀请测试转赠",
            "pay_password": "123456",
        },
    )
    check(
        "转赠成功",
        res["code"] == 0
        and res["data"]["points"] == before + 199.75
        and res["data"]["recipient"]["uid"] == invitee_uid
        and res["data"]["recipient"]["nickname"] == "被邀请人",
        str(res)[:200],
    )
    invitee_points = call("GET", "/wallet", invitee_token)[1]["data"]["points"]
    check("被转赠人余额增加", invitee_points == 50.5, f"points={invitee_points}")
    sender_transfer = call(
        "GET", "/wallet/transactions?kind=transfer&page=1&size=5", token
    )[1]
    recipient_transfer = call(
        "GET", "/wallet/transactions?kind=transfer&page=1&size=5", invitee_token
    )[1]
    check(
        "转赠双方都有流水",
        sender_transfer["code"] == 0
        and sender_transfer["data"]["total"] >= 1
        and sender_transfer["data"]["list"][0]["kind"] == "transfer_out"
        and sender_transfer["data"]["list"][0]["amount"] == -50.5
        and recipient_transfer["code"] == 0
        and recipient_transfer["data"]["total"] >= 1
        and recipient_transfer["data"]["list"][0]["kind"] == "transfer_in"
        and recipient_transfer["data"]["list"][0]["amount"] == 50.5,
        str(sender_transfer)[:200],
    )
    status, res = call(
        "POST",
        "/wallet/transfer",
        token,
        {"email": email, "amount": 10, "pay_password": "123456"},
    )
    check("不能转赠给自己", res["code"] == 4000, str(res))
    status, res = call(
        "POST",
        "/wallet/transfer",
        token,
        {"email": bad_email, "amount": 10, "pay_password": "123456"},
    )
    check("转赠给不存在用户被拒绝（4000）", res["code"] == 4000, str(res))
    status, res = call(
        "POST",
        "/wallet/withdraw",
        token,
        {"amount": before + 250, "pay_password": "123456"},
    )
    check("提现不能超过余额（4001）", res["code"] == 4001, str(res))

    section("星球碎片赠送")
    status, res = call("GET", "/fragments/gift-options", token)
    options = res["data"] if res["code"] == 0 else {}
    option_recipient_map = {
        item["uid"]: item for item in options.get("recipients", [])
    }
    option_recipients = set(option_recipient_map)
    option_plans = options.get("plans", [])
    check(
        "碎片赠送只能选择直推下级和体验计划",
        res["code"] == 0
        and options.get("cost") == 1
        and options.get("fragments") == 5
        and invitee_uid in option_recipients
        and option_recipient_map.get(invitee_uid, {}).get("identity_verified") is False
        and len(option_recipients) == 1
        and bool(option_plans)
        and all(item["plan_type"] == "trial" for item in option_plans),
        str(res)[:200],
    )
    trial_plan_id = option_plans[0]["id"] if option_plans else 0
    status, res = call(
        "POST",
        "/fragments/gift",
        token,
        {"recipient_uid": invitee_uid, "task_id": trial_plan_id},
    )
    check(
        "未认证下级不能接收体验计划",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )
    status, res = call(
        "POST",
        "/auth/identity",
        invitee_token,
        {"real_name": "受邀用户", "id_number": "110101199001011253"},
    )
    check(
        "受邀用户完成身份认证",
        res["code"] == 0 and res["data"]["identity_verified"] is True,
        str(res)[:200],
    )
    invitee_before = call("GET", "/wallet", invitee_token)[1]["data"]
    status, res = call(
        "POST",
        "/fragments/gift",
        token,
        {"recipient_uid": invitee_uid, "task_id": trial_plan_id},
    )
    gift_data = res["data"] if res["code"] == 0 else {}
    gift_order_id = gift_data.get("order", {}).get("id", 0)
    invitee_after = call("GET", "/wallet", invitee_token)[1]["data"]
    invitee_me = call("GET", "/auth/me", invitee_token)[1]["data"]
    check(
        "星球碎片赠送给直推下级体验计划",
        res["code"] == 0
        and gift_data.get("fragments") == 4
        and gift_data.get("order", {}).get("payment_mode") == "fragments"
        and gift_data.get("order", {}).get("fragments_cost") == 1
        and gift_data.get("order", {}).get("fragments_gained") == 0
        and gift_data.get("recipient", {}).get("uid") == invitee_uid
        and invitee_after["points"] == invitee_before["points"]
        and invitee_me["level"] == "trial"
        and invitee_after["fragments"] == 2,
        str(res)[:300],
    )
    status, res = call(
        "POST",
        "/fragments/gift",
        token,
        {"recipient_uid": "100001", "task_id": trial_plan_id},
    )
    check(
        "非直推下级不能使用碎片",
        res["code"] == 4000 and "直推下级" in (res.get("message") or ""),
        str(res),
    )
    status, res = call(
        "POST",
        "/fragments/gift",
        token,
        {"recipient_uid": user_uid, "task_id": trial_plan_id},
    )
    check(
        "不能给自己赠送体验计划",
        res["code"] == 4000 and "直推下级" in (res.get("message") or ""),
        str(res),
    )

    section("管理员演示")
    status, res = login_with_password("13800000000@example.com", "admin123")
    admin_token = res["data"]["token"] if res["code"] == 0 else ""
    check("管理员登录", res["code"] == 0, str(res)[:160])
    status, res = call("PUT", "/admin/contact", admin_token, {"image": avatar})
    check(
        "管理员设置联系我们图片",
        res["code"] == 0 and res["data"]["image"] == avatar,
        str(res)[:200],
    )
    status, res = call("GET", "/content/contact")
    check(
        "联系我们图片公开可读",
        res["code"] == 0 and res["data"]["image"] == avatar,
        str(res)[:200],
    )
    status, res = call(
        "PUT", "/admin/contact", admin_token, {"image": "not-an-image"}
    )
    check("非法联系我们图片被拒绝（4000）", res["code"] == 4000, str(res))
    status, res = call("GET", "/admin/email-settings", admin_token)
    check(
        "获取后台邮箱配置",
        res["code"] == 0
        and "smtp_password" not in res["data"]
        and "has_password" in res["data"]
        and "dev_mode" in res["data"],
        str(res)[:200],
    )
    status, res = call(
        "PUT",
        "/admin/email-settings",
        admin_token,
        {
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "smoke-admin@gmail.com",
            "smtp_password": "app-password-smoke",
            "smtp_from": "smoke-admin@gmail.com",
            "email_test_recipient": "owner@gmail.com",
            "dev_mode": True,
            "code_ttl_seconds": 300,
            "code_resend_seconds": 30,
        },
    )
    check(
        "保存后台邮箱配置",
        res["code"] == 0
        and res["data"]["smtp_user"] == "smoke-admin@gmail.com"
        and res["data"]["has_password"] is True
        and res["data"]["dev_mode"] is True
        and res["data"]["code_ttl_seconds"] == 300
        and "smtp_password" not in res["data"],
        str(res)[:200],
    )
    status, res = call("GET", "/admin/email-settings", admin_token)
    check(
        "后台邮箱配置不回传密码",
        res["code"] == 0
        and "smtp_password" not in res["data"]
        and "smtp_password_enc" not in res["data"]
        and res["data"]["has_password"] is True
        and res["data"]["source"] == "database",
        str(res)[:200],
    )
    status, res = call("POST", "/admin/email-settings/test", admin_token, {})
    check(
        "开发模式下拒绝发送测试邮件",
        res["code"] == 4000 and "开发模式" in (res.get("message") or ""),
        str(res),
    )
    status, res = call("GET", "/admin/stats", admin_token)
    check(
        "GET /admin/stats",
        res["code"] == 0
        and res["data"]["user_count"] >= 3
        and res["data"]["invite_count"] >= 300
        and res["data"]["inviter_count"] >= 6
        and len(res["data"]["top_inviters"]) == 6
        and res["data"]["verified_user_count"] >= 1,
        str(res)[:160],
    )
    status, page1 = call("GET", "/admin/users?page=1&size=50", admin_token)
    status2, page2 = call("GET", "/admin/users?page=2&size=50", admin_token)
    check(
        "后台用户列表分页",
        page1["code"] == 0
        and page1["data"]["total"] >= 300
        and page1["data"]["pages"] >= 6
        and len(page1["data"]["list"]) == 50
        and page2["code"] == 0
        and len(page2["data"]["list"]) == 50
        and page1["data"]["list"][0]["id"] != page2["data"]["list"][0]["id"],
        str(page1)[:200],
    )
    status, res = call("POST", "/admin/settle", admin_token)
    check("POST /admin/settle", res["code"] == 0, str(res)[:160])

    status, res = call(
        "GET", "/admin/users?page=1&size=20&keyword=13900000001@example.com", admin_token
    )
    demo_a = (
        next(
            (
                item
                for item in res["data"]["list"]
                if item["email"] == "13900000001@example.com"
            ),
            None,
        )
        if res["code"] == 0
        else None
    )
    if demo_a is not None:
        status, team_res = call(
            "GET", f"/admin/users/{demo_a['id']}/team", admin_token
        )
    else:
        status, team_res = 0, {"code": -1, "data": None}
    team_data = team_res.get("data") or {}
    team_members = team_data.get("members", [])
    check(
        "管理员可查看团队成员详情",
        demo_a is not None
        and team_res["code"] == 0
        and team_data["direct_count"] == 51
        and team_data["team_count"] == 153
        and {m["team_level"] for m in team_members} == {1, 2, 3}
        and sum(1 for m in team_members if m["team_level"] == 1) == 51
        and any(m["email"] == "13900000003@example.com" for m in team_members),
        str(team_res)[:300],
    )

    me = call("GET", "/auth/me", token)[1]["data"]
    user_id = me["id"]
    admin_me = call("GET", "/auth/me", admin_token)[1]["data"]
    admin_id = admin_me["id"]

    status, res = call(
        "GET", f"/admin/users?page=1&size=5&keyword={user_uid}", admin_token
    )
    target_user = (
        next(
            (
                item
                for item in res["data"]["list"]
                if item["uid"] == user_uid
            ),
            None,
        )
        if res["code"] == 0
        else None
    )
    check(
        "GET /admin/users 支持搜索并返回团队人数",
        target_user is not None
        and target_user["uid"] == user_uid
        and target_user["level"] == "vip"
        and bool(target_user["invite_code"])
        and target_user["inviter"] is not None
        and target_user["inviter"]["email"] == "13900000002@example.com"
        and "invite_reward_total" not in target_user
        and target_user["identity_verified"] is True
        and target_user["identity_name"] == "冒烟用户"
        and target_user["identity_number_masked"] == "110***********1237"
        and target_user["fragments"] == 4
        and target_user["direct_count"] == 1
        and target_user["team_count"] == 1,
        str(res)[:200],
    )

    status, res = call(
        "PUT",
        f"/admin/users/{user_id}/level",
        admin_token,
        {"level": "vip"},
    )
    check(
        "管理员设置用户等级",
        res["code"] == 0 and res["data"]["level"] == "vip",
        str(res)[:200],
    )
    status, res = call("GET", "/auth/me", token)
    check(
        "用户等级同步到 /auth/me",
        res["code"] == 0 and res["data"]["level"] == "vip",
        str(res)[:200],
    )
    call(
        "PUT",
        f"/admin/users/{user_id}/level",
        admin_token,
        {"level": "normal"},
    )

    before_points = call("GET", "/wallet", token)[1]["data"]["points"]
    status, res = call(
        "POST",
        f"/admin/users/{user_id}/points",
        admin_token,
        {"amount": 50, "remark": "管理员测试加分"},
    )
    check(
        "管理员调整积分",
        res["code"] == 0 and res["data"]["points"] == before_points + 50,
        str(res)[:200],
    )
    check(
        "调整后用户余额一致",
        call("GET", "/wallet", token)[1]["data"]["points"] == before_points + 50,
    )

    status, res = call("GET", "/orders?page=1&size=50&status=running", token)
    running_before = res["data"]["total"] if res["code"] == 0 else 0
    check(
        "管理员禁用前存在运行中的计划",
        res["code"] == 0 and running_before > 0,
        str(res)[:160],
    )
    status, res = call(
        "PUT",
        f"/admin/users/{user_id}/status",
        admin_token,
        {"status": 0},
    )
    check(
        "禁用普通用户",
        res["code"] == 0
        and res["data"]["status"] == 0
        and res["data"].get("stopped_orders") == running_before,
        str(res)[:200],
    )
    status, res = call("GET", "/auth/me", token)
    check("禁用后用户不能访问接口", status == 401, f"status={status}")
    status, res = call(
        "PUT",
        f"/admin/users/{user_id}/status",
        admin_token,
        {"status": 1},
    )
    check(
        "重新启用用户",
        res["code"] == 0 and res["data"]["status"] == 1,
        str(res)[:200],
    )
    check("重新启用后可访问", call("GET", "/auth/me", token)[0] == 200)
    status, res = call("GET", "/orders?page=1&size=50&status=cancelled", token)
    cancelled_orders = res["data"]["list"] if res["code"] == 0 else []
    status_run, run_res = call(
        "GET", "/orders?page=1&size=50&status=running", token
    )
    check(
        "禁用后运行中计划停止产出",
        status_run == 200
        and run_res["code"] == 0
        and run_res["data"]["total"] == 0
        and res["code"] == 0
        and len(cancelled_orders) >= running_before
        and all(order["status"] == "cancelled" for order in cancelled_orders),
        str(run_res)[:200],
    )

    status, res = call(
        "PUT",
        f"/admin/users/{admin_id}/status",
        admin_token,
        {"status": 0},
    )
    check("不能禁用管理员账号", res["code"] == 4000, str(res))

    status, res = call(
        "POST",
        f"/admin/users/{invitee_internal_id}/identity/revoke",
        admin_token,
    )
    check(
        "撤销认证同时撤销体验赠送订单",
        res["code"] == 0
        and res["data"]["identity_verified"] is False
        and res["data"]["revoked_gift_orders"] == 1,
        str(res)[:200],
    )
    status, res = call("GET", f"/orders/{gift_order_id}", invitee_token)
    check(
        "被撤销的赠送订单为已撤销状态",
        res["code"] == 0
        and res["data"]["status"] == "cancelled"
        and all(r["status"] == "cancelled" for r in res["data"].get("rewards", [])),
        str(res)[:200],
    )
    status, res = call("GET", "/auth/me", token)
    check(
        "撤销赠送订单后退回上级碎片",
        res["code"] == 0 and res["data"]["fragments"] == 5,
        str(res)[:200],
    )
    status, res = call("GET", "/auth/me", invitee_token)
    check(
        "撤销认证后受邀用户等级回退",
        res["code"] == 0
        and res["data"]["identity_verified"] is False
        and res["data"]["level"] == "normal",
        str(res)[:200],
    )

    status, res = call(
        "POST",
        f"/admin/users/{user_id}/identity/revoke",
        admin_token,
    )
    check(
        "管理员撤销用户实名认证",
        res["code"] == 0
        and res["data"]["identity_verified"] is False
        and res["data"]["identity_name"] is None
        and res["data"]["identity_number_masked"] is None
        and res["data"]["identity_verified_at"] is None,
        str(res)[:200],
    )
    status, res = call("GET", "/auth/me", token)
    check(
        "撤销后用户变为未认证",
        res["code"] == 0
        and res["data"]["identity_verified"] is False
        and not res["data"].get("identity_name"),
        str(res)[:200],
    )
    status, res = call(
        "POST", "/wallet/transfer", token, {"amount": 1, "uid": "100001"}
    )
    check(
        "撤销后需重新认证",
        res["code"] == 4000 and "身份认证" in (res.get("message") or ""),
        str(res),
    )
    status, res = call(
        "POST",
        "/auth/identity",
        token,
        {"real_name": "冒烟用户", "id_number": full_id_number},
    )
    check(
        "撤销后可以重新认证",
        res["code"] == 0
        and res["data"]["identity_verified"] is True
        and res["data"]["identity_name"] == "冒烟用户",
        str(res)[:200],
    )

    task_payload = {
        "title": "后台测试计划",
        "subtitle": "由管理员创建",
        "cover": "🧪",
        "tag": "测试",
        "plan_type": "trial",
        "fragment_reward": 7,
        "cycle_days": 2,
        "unit_points": 50,
        "total_rate": 12.5,
        "total_units": 10,
        "min_units": 1,
        "per_user_limit": 2,
        "status": 1,
        "description": "后台测试用计划",
    }
    status, res = call("POST", "/admin/tasks", admin_token, task_payload)
    check(
        "管理员创建计划",
        res["code"] == 0
        and bool(res["data"]["id"])
        and res["data"]["total_rate"] == 12.5
        and res["data"]["plan_type"] == "trial"
        and res["data"]["fragment_reward"] == 7,
        str(res)[:200],
    )
    admin_task_id = res["data"]["id"] if res["code"] == 0 else 0
    status, res = call(
        "PUT",
        f"/admin/tasks/{admin_task_id}",
        admin_token,
        {**task_payload, "title": "后台测试计划-已修改", "status": 0},
    )
    check(
        "管理员修改计划",
        res["code"] == 0 and res["data"]["status"] == 0,
        str(res)[:200],
    )

    product_payload = {
        "title": "后台测试商品",
        "cover": "/products/notebook.svg",
        "points_price": 10,
        "stock": 1,
        "status": 1,
        "description": "后台测试用商品",
    }
    status, res = call("POST", "/admin/products", admin_token, product_payload)
    check(
        "管理员创建商品",
        res["code"] == 0
        and bool(res["data"]["id"])
        and res["data"]["cover"] == "/products/notebook.svg",
        str(res)[:200],
    )
    admin_product_id = res["data"]["id"] if res["code"] == 0 else 0
    status, res = call(
        "PUT",
        f"/admin/products/{admin_product_id}",
        admin_token,
        {
            **product_payload,
            "title": "后台测试商品-已修改",
            "points_price": 20,
            "status": 0,
        },
    )
    check(
        "管理员修改商品",
        res["code"] == 0 and res["data"]["points_price"] == 20,
        str(res)[:200],
    )
    status, res = call(
        "PUT",
        f"/admin/products/{admin_product_id}",
        admin_token,
        {
            **product_payload,
            "cover": "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==",
        },
    )
    check("非法商品图片被拒绝（4000）", res["code"] == 4000, str(res))

    announcement_payload = {
        "title": "后台测试公告",
        "content": "这是一条测试公告",
        "type": "notice",
        "is_top": False,
    }
    status, res = call(
        "POST", "/admin/announcements", admin_token, announcement_payload
    )
    check(
        "管理员发布公告",
        res["code"] == 0 and bool(res["data"]["id"]),
        str(res)[:200],
    )
    admin_announcement_id = res["data"]["id"] if res["code"] == 0 else 0
    status, res = call(
        "PUT",
        f"/admin/announcements/{admin_announcement_id}",
        admin_token,
        {
            **announcement_payload,
            "title": "后台测试公告-已修改",
            "type": "news",
            "is_top": True,
        },
    )
    check(
        "管理员修改公告",
        res["code"] == 0 and res["data"]["is_top"] is True,
        str(res)[:200],
    )
    status, res = call(
        "DELETE", f"/admin/announcements/{admin_announcement_id}", admin_token
    )
    check("管理员删除公告", res["code"] == 0, str(res)[:200])

    status, res = call("GET", "/admin/stats", token)
    check("普通用户不能访问管理员接口", status == 403, f"status={status}")

    section("账号安全")
    status, res = call(
        "PUT",
        "/auth/payment-password",
        token,
        {"old_password": "000000", "new_password": "654321"},
    )
    check("原支付密码错误被拒绝（4000）", res["code"] == 4000, str(res))
    status, res = call(
        "PUT",
        "/auth/payment-password",
        token,
        {"old_password": "123456", "new_password": "654321"},
    )
    check(
        "修改支付密码",
        res["code"] == 0 and res["data"]["has_pay_password"] is True,
        str(res)[:160],
    )
    status, res = call("POST", "/auth/change-password-code", token)
    password_change_code = (
        res["data"].get("dev_code") if res["code"] == 0 else ""
    )
    check(
        "发送修改登录密码验证码",
        res["code"] == 0 and bool(password_change_code),
        str(res)[:160],
    )
    status, res = call(
        "PUT",
        "/auth/password",
        token,
        {
            "old_password": "123456",
            "new_password": "654321",
            "email_code": password_change_code,
        },
    )
    check("修改登录密码", res["code"] == 0, str(res)[:160])
    status, res = call(
        "POST",
        "/auth/login",
        body={"email": email, "password": "123456"},
    )
    check("旧登录密码失效", res["code"] == 4011, str(res)[:160])
    status, res = call(
        "POST",
        "/auth/login",
        body={"email": email, "password": "654321"},
    )
    check(
        "新登录密码可以登录",
        res["code"] == 0 and bool(res["data"]["token"]),
        str(res)[:160],
    )

    print(f"\n通过 {passed} 项，失败 {len(failed)} 项")
    for item in failed:
        print("  FAIL:", item)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
