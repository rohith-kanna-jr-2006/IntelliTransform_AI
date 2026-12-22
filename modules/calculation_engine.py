from decimal import Decimal, ROUND_HALF_UP

def _r(x):
    return float(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def scenario(price, cost, discount):
    if price <= 0 or cost < 0 or not 0 <= discount <= 100:
        raise ValueError("Price must be > 0, cost >= 0, discount 0-100.")
    p, c, d = (Decimal(str(v)) for v in (price, cost, discount))
    sell = p * (1 - d / 100)
    profit = sell - c
    return {"discount_%": float(d), "selling_price": _r(sell), "profit": _r(profit),
            "margin_%": _r(profit / sell * 100) if sell else None}
