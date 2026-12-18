"""积分精度：所有积分和收益最多保留两位小数。"""

from decimal import ROUND_HALF_UP, Decimal

POINTS_QUANT = Decimal("0.01")


def round_points(value) -> Decimal:
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value.quantize(POINTS_QUANT, rounding=ROUND_HALF_UP)
