"""hk-ipo-fee-mcp — exact Hong Kong IPO fee maths + open (CC0) listing data, as an MCP server (stdio).
Fee engine = Python mirror of hkipo-fees.js (identical results, cross-checked by 8,000 test values)."""
from __future__ import annotations
import os, pathlib
from typing import Optional
try:                                    # mcp >= 2
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:                     # mcp 1.x
    from mcp.server.fastmcp import FastMCP
from ._hkipo import calc
from ._hkipo.core import HKIPOData
from ._hkipo.sources.wikidata import WikidataSource

mcp = FastMCP("hk-ipo-fee", instructions=(
    "Exact Hong Kong IPO subscription/sale cost calculations and open (Wikidata CC0) HK listing lookups. "
    "All IPO terms (offer price, board lot, allotment results) must come from the user or the prospectus; "
    "never invent them. Output is arithmetic, not investment advice."))
_cache = pathlib.Path(os.environ.get("HK_IPO_FEE_MCP_CACHE", pathlib.Path.home() / ".cache" / "hk-ipo-fee-mcp")) / "listings.json"
_data = None
def _clean(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, [], {})}
def data():
    global _data
    if _data is None:
        _data = HKIPOData(sources=[WikidataSource()], cache_path=_cache, ttl_seconds=24 * 3600)
    return _data

@mcp.tool()
def hk_ipo_amount_payable(offer_price: float, shares: int) -> dict:
    """Amount payable to apply for `shares` HK IPO shares at `offer_price` (HK$): application money + 1% brokerage
    + 0.0027% SFC levy + 0.00015% AFRC levy + 0.00565% HKEX trading fee, each rounded to the cent.
    For the one-lot 'entry fee', pass shares = board lot."""
    return {**calc.amount_payable(offer_price, shares), "basis": calc.RATES_SOURCE}

@mcp.tool()
def hk_ipo_plan(offer_price: float, board_lot: int, lots_applied: int = 1, margin_multiple: float = 1,
                annual_rate: float = 0, interest_days: int = 0, handling_fee: float = 0, financing_fee: float = 0,
                allotted_lots: int = 1, allot_probability: Optional[float] = None,
                valid_applications: Optional[int] = None, successful_applicants: Optional[int] = None,
                scenarios_pct: Optional[list[float]] = None, sell_commission_rate: float = 0,
                sell_min_commission: float = 0, sell_platform_fee: float = 0) -> dict:
    """Full HK IPO subscription plan: entry fee, total payable, own cash vs margin loan, margin interest
    (loan × rate × days / 365), fixed cost, break-even sell price (after 0.1% stamp duty rounded up to HK$1,
    trading fee, levies, broker charges) and P&L / expected value under day-one change scenarios.
    annual_rate and sell_commission_rate are fractions (0.035 = 3.5%). allot_probability is 0..1, or pass
    valid_applications + successful_applicants from the allotment results announcement."""
    return calc.ipo_plan(offer_price, board_lot, lots_applied, margin_multiple=margin_multiple, annual_rate=annual_rate,
                         days=interest_days, handling_fee=handling_fee, financing_fee=financing_fee, allotted_lots=allotted_lots,
                         allot_probability=allot_probability, allot_valid_apps=valid_applications,
                         allot_success_apps=successful_applicants, scenarios=scenarios_pct,
                         sell={"commissionRate": sell_commission_rate, "minCommission": sell_min_commission, "platformFee": sell_platform_fee})

@mcp.tool()
def hk_sell_costs(price: float, shares: int, commission_rate: float = 0, min_commission: float = 0, platform_fee: float = 0) -> dict:
    """Costs of selling HK shares: stamp duty 0.1% (rounded up to HK$1), trading fee 0.00565%, SFC 0.0027%,
    AFRC 0.00015% (each to the cent) + broker commission/platform fee. Returns total and net proceeds."""
    r = calc.sell_costs(price, shares, commission_rate=commission_rate, min_commission=min_commission, platform_fee=platform_fee)
    r.pop("_net_cents", None); return r

RULES = {
    "fees": {"text": "IPO amount payable = application money + 1% brokerage + 0.0027% SFC transaction levy + 0.00015% AFRC transaction levy + 0.00565% HKEX trading fee, each rounded to the nearest cent. No stamp duty on allotment; 0.1% stamp duty applies on later sale (rounded up to HK$1).",
             "sources": ["HKEX Rules & Fees > Securities (Hong Kong) > Trading > Transaction (checked 2026-10-17)", "https://www.gov.hk/en/residents/taxes/stamp/stamp_duty_rates.htm"]},
    "allocation_mechanisms": {"text": "From 4 Aug 2025: Mechanism A = public tranche 5% initial, 15% at >=15x, 25% at >=50x, 35% at >=100x demand. Mechanism B = fixed 10%-60%, no clawback (>=40% must go to bookbuilding placing). Chapter 18C Specialist Technology: 5% initial, 10% at >=10x, 20% at >=50x.",
             "sources": ["https://www.info.gov.hk/gia/general/202605/13/P2026051200604.htm", "SEHK consultation conclusions 1 Aug 2025; Main Board Listing Rules PN18 para 4.2"]},
    "pools": {"text": "Public subscription shares are split equally into Pool A (applications <= HK$5 million) and Pool B (> HK$5 million up to the value of Pool B); undersubscribed pool surplus moves to the other; multiple applications rejected.",
              "sources": ["Main Board Listing Rules Practice Note 18 para 3.1 (rev. 4 Aug 2025)"]},
    "settlement": {"text": "Since FINI (22 Nov 2023) pricing (T) to first trading is T+2; typical public subscription T-4 09:00 to T-1 12:00.",
                   "sources": ["HKEX news release 27 Sep 2023 'HKEX FINI to Launch on 22 November'", "HKEX FINI Information Pack"]},
}
@mcp.tool()
def hk_ipo_rules(topic: str = "all") -> dict:
    """Cited summary of HK IPO rules: topic = fees | allocation_mechanisms | pools | settlement | all."""
    return RULES if topic == "all" else RULES.get(topic, {"error": "topics: " + ", ".join(RULES)})

@mcp.tool()
def hk_company_lookup(query: str, limit: int = 10) -> list[dict]:
    """Find HK-listed companies by English/Chinese name or stock code in Wikidata (CC0, community-maintained;
    verify before relying on it). Returns code, names, listing date, industry, website, Wikidata id."""
    return [_clean(i.to_dict(flat=True)) for i in data().search(query, limit=min(limit, 50))]

@mcp.tool()
def hk_listings(since: Optional[str] = None, until: Optional[str] = None, limit: int = 30) -> list[dict]:
    """HK listings with a listing date in Wikidata (CC0), newest first; since/until are YYYY-MM-DD.
    Coverage of recent IPOs is incomplete; IPO terms are NOT included."""
    return [_clean(i.to_dict(flat=True)) for i in data().list_ipos(since=since, until=until, limit=min(limit, 500))]

def main():
    mcp.run()

if __name__ == "__main__":
    main()
