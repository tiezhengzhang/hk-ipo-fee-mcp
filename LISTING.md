# hk-ipo-fee-mcp 上架材料

## 定位与定价
- **免费开源（MIT）**：主打精确费用计算和开放数据。MCP 现在很难直接收费，它的作用是**获客入口**：README、工具描述和网站互相链接，把用户导向 Chrome 插件 Pro（¥39/年、¥89 终身）和 PDF 报告。
- 可选的付费层（后续再做）：托管版 HTTP MCP，免安装、带 API key；或者在 Apify 上按次计费（Apify 已暂缓）。

## 可上架平台（2026-10 公开资料，标注收款情况）
| 平台 | 类型 | 费用 | 能否收款 / 是否支持大陆个人 |
|---|---|---|---|
| 官方 MCP Registry（registry.modelcontextprotocol.io） | 官方目录，其他客户端和目录都从这里同步 | 免费 | 不收款。需要 GitHub 账号 + PyPI 包；名称格式为 `io.github.<user>/hk-ipo-fee-mcp`，README 中要写明 `mcp-name` |
| PyPI | 安装渠道（uvx/pipx） | 免费 | 不收款 |
| Smithery、mcp.so、Glama、PulseMCP、MCP Market 等 | 目录或托管 | 免费收录 | 一般只展示，不收款 |
| MCPize | 付费 MCP 市场（订阅制，开发者分成 80%） | 平台抽成 | 通过 **Stripe Connect** 打款。Stripe 不支持中国大陆，**大陆个人无法直接收款**，需要香港或海外主体 / 银行账户 |
| MCP Marketplace（mcp-marketplace.io） | 付费市场（开发者分成 85%） | 平台抽成 | 同样用 **Stripe Connect** 打款，大陆个人同上 |
| Apify（Actor 同时也是 MCP 工具） | 按次计费（开发者分成 80%） | 平台抽成 | 打款方式为 PayPal 或电汇，**大陆个人能否开通要本人注册时确认**（已暂缓） |
| 自建收费 | 网站 + Waffo Pancake 发授权码 | Waffo 抽成 | Waffo 支持大陆身份证，可提现到大陆银行卡 / 支付宝（见 extension/03_付费方案.md） |

结论：MCP 本身免费上架（Registry、PyPI、Smithery、mcp.so、Glama），统一导流到 Waffo 收款的插件 Pro。

## 发布步骤（需要你本人的账号）
1. 在 GitHub 新建公开仓库，把 `README.md` 和 `server.json` 里的 `REPLACE_GITHUB_USER` 替换成你的用户名。
2. 注册 PyPI 账号并开启 2FA，执行 `python -m build && twine upload dist/*`。
3. 安装 `mcp-publisher`（MCP 官方 CLI），依次执行 `mcp-publisher login github` 和 `mcp-publisher publish`。
4. 用 GitHub 账号在 Smithery、Glama、mcp.so 提交仓库链接。

## 本地验证（已通过）
- 构建 wheel 后在全新 venv 里安装，用 `hk-ipo-fee-mcp` 命令通过 stdio 端到端测试了 6 个工具：`tests/stdio_e2e.py`。
- 费用引擎与网站 / 插件的 JS 实现在 8,000 个数值上完全一致：`shared/test-parity.js`、`tests/test_fee_parity.py`。
