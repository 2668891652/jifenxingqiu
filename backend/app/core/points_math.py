"""积分精度：所有积分和收益最多保留两位小数。"""

from decimal import ROUND_HALF_UP, Decimal

POINTS_QUANT = Decimal("0.01")

# 钱包规则：提现/转赠最低 1 个积分，充值最低 0.01 个积分
MIN_WITHDRAW_TRANSFER_AMOUNT = Decimal("1")
MIN_RECHARGE_AMOUNT = Decimal("0.01")


def round_points(value) -> Decimal:
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value.quantize(POINTS_QUANT, rounding=ROUND_HALF_UP)
