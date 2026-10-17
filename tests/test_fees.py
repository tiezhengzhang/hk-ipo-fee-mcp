"""Anchor values shared with hkipo-fees.js (web calculator + Chrome extension)."""
from hk_ipo_fee_mcp._hkipo import calc

def test_amount_payable_anchor():
    r = calc.amount_payable(5.07, 1000)
    assert (r["brokerage"], r["sfc_levy"], r["afrc_levy"], r["trading_fee"], r["total"]) == (50.7, 0.14, 0.01, 0.29, 5121.14)

def test_multi_lot_anchor():
    assert calc.amount_payable(202.5, 100)["total"] == 20454.22

def test_stamp_duty_rounds_up():
    assert calc.sell_costs(10.0, 1000)["stamp_duty"] == 10.0
    assert calc.sell_costs(10.001, 1000)["stamp_duty"] == 11.0

def test_plan_example_from_readme():
    p = calc.ipo_plan(price=8.88, lot=500, lots_applied=20, margin_multiple=10, annual_rate=0.035, days=7, handling_fee=100,
                      allotted_lots=1, allot_valid_apps=120000, allot_success_apps=18000)
    assert (p["entryFee"], p["appliedPayable"], p["interest"], p["fixedCost"], p["breakEvenPrice"], p["breakEvenPct"]) == \
           (4484.78, 89695.55, 54.19, 154.19, 9.289, 4.61)
