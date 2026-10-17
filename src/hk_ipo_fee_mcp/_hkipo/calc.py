"""HK IPO fee maths — Python mirror of shared/hkipo-fees.js (same integer algorithm, same
float operation order). Cross-checked against JS by tests/test_fee_parity.py using
shared/test-vectors.json. Rates verified 2026-10-17 (see shared/hkipo-fees.js header)."""
from __future__ import annotations
import math

VERSION = "1.0"
E7 = 10_000_000
IPO_RATES = {"brokerage": 100_000, "sfc_levy": 270, "afrc_levy": 15, "trading_fee": 565}
SELL_STATUTORY = {"trading_fee": 565, "sfc_levy": 270, "afrc_levy": 15}
STAMP_RATE = 10_000
EPS = 2.220446049250313e-16
RATES_SOURCE = ("IPO: brokerage 1% + SFC levy 0.0027% + AFRC levy 0.00015% + HKEX trading fee 0.00565% "
                "(each rounded to the cent). Sale: stamp duty 0.1% (rounded up to HK$1) + trading fee 0.00565% "
                "+ SFC 0.0027% + AFRC 0.00015% + broker charges.")

def _jsround(x: float) -> int:          # JS Math.round semantics
    return math.floor(x + 0.5)
def _mills(x) -> int:
    x = float(x)
    if not math.isfinite(x) or x < 0: raise ValueError(f"invalid amount {x}")
    return _jsround(x * 1000)
def _div_half_up(a: int, b: int) -> int: return (a * 2 + b) // (2 * b)
def _div_ceil(a: int, b: int) -> int: return (a + b - 1) // b
def _cents_rate(mills: int, rate: int) -> int: return _div_half_up(mills * rate, E7 * 10)
def _m2c(m: int) -> int: return _div_half_up(m, 10)
def _r2(x: float) -> float: return math.floor((x + EPS) * 100 + 0.5) / 100

def _payable_cents(price, shares):
    money = _mills(price) * int(shares)
    parts = {k: _cents_rate(money, r) for k, r in IPO_RATES.items()}
    total = _m2c(money + sum(parts.values()) * 10)
    return money, parts, total

def amount_payable(offer_price, shares) -> dict:
    money, parts, total = _payable_cents(offer_price, shares)
    return {"application_money": _m2c(money) / 100, **{k: v / 100 for k, v in parts.items()}, "total": total / 100}

def entry_fee(offer_price, lot_size) -> float:
    return amount_payable(offer_price, lot_size)["total"]

def sell_costs(price, shares, commission_rate=0.0, min_commission=0.0, platform_fee=0.0,
               settlement_rate=0.0, min_settlement=0.0, max_settlement=0.0) -> dict:
    cons = _mills(price) * int(shares)
    stamp = _div_ceil(cons * STAMP_RATE, E7 * 1000) * 100
    tf = _cents_rate(cons, SELL_STATUTORY["trading_fee"])
    trading = 1 if cons > 0 and tf < 1 else tf
    sfc = _cents_rate(cons, SELL_STATUTORY["sfc_levy"]); afrc = _cents_rate(cons, SELL_STATUTORY["afrc_levy"])
    cons_c = _m2c(cons)
    comm = max(_jsround(cons_c * (commission_rate or 0)), _jsround((min_commission or 0) * 100))
    settle = _jsround(cons_c * (settlement_rate or 0))
    if min_settlement: settle = max(settle, _jsround(min_settlement * 100))
    if max_settlement: settle = min(settle, _jsround(max_settlement * 100))
    plat = _jsround((platform_fee or 0) * 100)
    total = stamp + trading + sfc + afrc + comm + settle + plat
    return {"consideration": cons_c / 100, "stamp_duty": stamp / 100, "trading_fee": trading / 100,
            "sfc_levy": sfc / 100, "afrc_levy": afrc / 100, "commission": comm / 100, "settlement": settle / 100,
            "platform_fee": plat / 100, "total": total / 100, "net": (cons_c - total) / 100, "_net_cents": cons_c - total}

_SELL_KEYS = {"commissionRate": "commission_rate", "minCommission": "min_commission", "platformFee": "platform_fee",
              "settlementRate": "settlement_rate", "minSettlement": "min_settlement", "maxSettlement": "max_settlement"}
def _sell_kw(sell: dict | None) -> dict:
    return {_SELL_KEYS.get(k, k): v for k, v in (sell or {}).items()}

def ipo_plan(price, lot, lots_applied=1, margin_multiple=None, margin_ratio=None, annual_rate=0.0, days=0,
             handling_fee=0.0, financing_fee=0.0, allotted_lots=1, allot_probability=None,
             allot_valid_apps=None, allot_success_apps=None, scenarios=None, sell=None) -> dict:
    lot, lots_applied = int(lot), int(lots_applied or 1)
    if not (price > 0 and lot > 0 and lots_applied > 0): raise ValueError("price, lot, lots_applied must be > 0")
    sk = _sell_kw(sell)
    fee = amount_payable(price, lot)
    _, _, applied_c = _payable_cents(price, lot * lots_applied)
    ratio = margin_ratio if margin_ratio is not None else (1 - 1 / margin_multiple if margin_multiple and margin_multiple > 1 else 0)
    financed_c = _jsround(applied_c * ratio)
    interest_c = _jsround(financed_c * (annual_rate or 0) * (days or 0) / 365)
    fixed_c = interest_c + _jsround(((handling_fee or 0) + (financing_fee or 0)) * 100)
    allotted_lots = int(1 if allotted_lots is None else allotted_lots)
    shares = allotted_lots * lot
    allot_c = _payable_cents(price, shares)[2] if shares > 0 else 0
    cost_c = allot_c + fixed_c
    prob = allot_probability
    if prob is None and allot_valid_apps and allot_success_apps is not None:
        prob = allot_success_apps / allot_valid_apps
    net = lambda pm: sell_costs(pm / 1000, shares, **sk)["_net_cents"]
    be = None
    if shares > 0:
        lo, hi = 0, max(1, _jsround(price * 1000)) * 4 + 1000
        while net(hi) < cost_c: hi *= 2
        while lo < hi:
            mid = (lo + hi) // 2
            if net(mid) >= cost_c: hi = mid
            else: lo = mid + 1
        while lo > 0 and net(lo - 1) >= cost_c: lo -= 1
        be = lo / 1000
    scen = []
    for pct in (scenarios if scenarios is not None else [-20, -10, 0, 10, 20, 50, 100]):
        sp = _jsround(price * (1 + pct / 100) * 1000) / 1000
        win = (sell_costs(sp, shares, **sk)["_net_cents"] - cost_c) / 100 if shares > 0 else None
        lose = -fixed_c / 100
        ev = (_r2(prob * win + (1 - prob) * lose) or 0.0) if prob is not None and win is not None else None
        scen.append({"changePct": pct, "sellPrice": sp, "pnlIfAllotted": win, "pnlIfNotAllotted": lose, "expectedValue": ev})
    return {"version": VERSION, "entryFee": fee["total"], "appliedPayable": applied_c / 100, "marginRatio": ratio,
            "financed": financed_c / 100, "ownCash": (applied_c - financed_c) / 100, "interest": interest_c / 100,
            "fixedCost": fixed_c / 100, "allottedLots": allotted_lots, "allottedShares": shares,
            "allottedPayable": allot_c / 100, "totalCostIfAllotted": cost_c / 100, "breakEvenPrice": be,
            "breakEvenPct": None if be is None else _r2((be / price - 1) * 100),
            "allotProbability": prob, "scenarios": scen}

# ---- backwards-compatible helpers used by api/ and mcp_server/ ----
def funding_cost(total_payable, margin_multiple=1.0, annual_rate=0.0, days=0, handling_fee=0.0, own_cash_rate=0.0) -> dict:
    tc = _jsround(float(total_payable) * 100)
    ratio = 1 - 1 / margin_multiple if margin_multiple and margin_multiple > 1 else 0
    fin = _jsround(tc * ratio); interest = _jsround(fin * (annual_rate or 0) * (days or 0) / 365)
    opp = _jsround((tc - fin) * (own_cash_rate or 0) * (days or 0) / 365); hf = _jsround((handling_fee or 0) * 100)
    return {"own_cash": (tc - fin) / 100, "borrowed": fin / 100, "interest": interest / 100,
            "opportunity_cost": opp / 100, "handling_fee": hf / 100, "total_cost": (interest + opp + hf) / 100}

def breakeven_change(offer_price, lot_size, p_one_lot, total_cost):
    lot_value = float(offer_price) * int(lot_size)
    if p_one_lot <= 0 or lot_value <= 0: return None
    return float(total_cost) / (float(p_one_lot) * lot_value)
