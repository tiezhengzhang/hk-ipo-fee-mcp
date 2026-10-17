"""End-to-end: spawn the server over stdio and call the offline tools (network tools only if HK_IPO_FEE_MCP_NET=1)."""
import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def _run():
    params = StdioServerParameters(command=sys.executable, args=["-c", "from hk_ipo_fee_mcp.server import main; main()"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            names = {t.name for t in (await s.list_tools()).tools}
            assert names == {"hk_ipo_amount_payable", "hk_ipo_plan", "hk_sell_costs", "hk_ipo_rules", "hk_company_lookup", "hk_listings"}
            a = json.loads((await s.call_tool("hk_ipo_amount_payable", {"offer_price": 5.07, "shares": 1000})).content[0].text)
            assert a["total"] == 5121.14
            rules = (await s.call_tool("hk_ipo_rules", {"topic": "pools"})).content[0].text
            assert "Pool A" in rules
            if os.environ.get("HK_IPO_FEE_MCP_NET") == "1":
                c = (await s.call_tool("hk_company_lookup", {"query": "tencent", "limit": 1})).content[0].text
                assert "00700" in c

def test_stdio_end_to_end():
    asyncio.run(_run())
