# Alpha Token Scout v2.0

**智能代币分级投研助手** -- Binance Alpha Token Research Tool

## What's New in v2.0

- **代币分级系统 (T1-T5)** -- 自动识别蓝筹/成熟/Alpha热门/小市值/微市值代币，不同级别使用不同评分标准
- **用户画像** -- 输入预算、风险偏好、策略，获得个性化投资建议
- **风险/机会标签** -- 明确标注 "Top10持仓97%，极度集中" 等具体风险
- **Binance现货检测** -- 自动检测代币是否已上Binance现货，辅助分级判断
- **零依赖 Web UI** -- Binance暗色主题，纯Python标准库，2G内存即可运行

## 解决什么问题

散户在面对代币投资时，往往：
- 费时费力，需在多个平台间手动收集数据
- 缺乏量化标准，完全依赖主观感觉
- 不同级别代币（BNB vs meme coin vs 微市值）用同一套标准评估，结果失真

**Alpha Token Scout v2.0** 解决了这些问题：一次搜索即可获得**分级评分、风险标注、个性化建议**的完整投研报告。

## 代币分级体系

| 级别 | 名称 | 基础分 | 分数范围 | 示例 |
|------|------|--------|----------|------|
| T1 | 主流蓝筹 | 60 | 60-95 | BTC, ETH, BNB, SOL |
| T2 | 成熟项目 | 45 | 45-85 | CAKE, JUP, PENDLE |
| T3 | Alpha热门 | 20 | 20-80 | Alpha上架的热门代币 |
| T4 | 小市值 | 10 | 10-70 | 市值$1M-$10M |
| T5 | 微市值/高风险 | 0 | 0-50 | 市值<$1M |

## 评分模型

### T1/T2 评分 (Base 60/45 + 最高35分)

| 维度 | 最高分 | 指标 |
|------|--------|------|
| Macro | 15 | BTC走势、恐慌贪婪、Smart Money流入 |
| Market | 20 | 交易量、流动性、价格趋势 |
| Fundamentals | 15 | 交易所上架、社区规模、热度排名 |

### T3-T5 评分 (Base 20/10/0 + 最高70分)

| 维度 | 最高分 | 指标 |
|------|--------|------|
| Macro | 15 | BTC走势、恐慌贪婪、Smart Money流入 |
| Market | 30 | 流通率、FDV、流动性、机构成本、Smart Money信号 |
| Fundamentals | 25 | 融资背景、赛道热度、代币分配、社区、Alpha上架 |

### 风险惩罚

- Top10持仓 > 90%: -5分
- 市值 < $100K: -5分
- 交易量/市值 > 500%: -3分

### 评级标准

| 等级 | 分数 | 建议 |
|------|------|------|
| A | 80+ | 综合优秀，值得重点关注 |
| B | 60-79 | 有亮点但需谨慎，小仓位试探 |
| C | 40-59 | 风险偏高，建议谨慎观望 |
| D | 0-39 | 风险过高，不建议参与 |

## 三种使用方式

### 方式一：Web 界面（推荐）

```bash
python3 web_server.py          # 默认端口 8888
python3 web_server.py 9999     # 自定义端口
```

打开浏览器访问 `http://localhost:8888`，支持：
- 输入代币名称/合约地址搜索
- 展开 My Profile 填入预算、风险偏好、策略
- 展开 Funding Data 补充融资数据
- 查看分级评分、风险/机会标签、个性化建议

### 方式二：Python 命令行

```bash
# 基础分析
python3 token_research.py BNB

# 指定链
python3 token_research.py SHELL --chain 1

# 补充融资数据
python3 token_research.py UP --chain 56 --funding '{
  "total_raised_usd": 13330000,
  "top_vc": false,
  "inst_cost": 0.0606,
  "circulation_pct": 14.6
}'

# JSON 输出
python3 token_research.py UP --json
```

### 方式三：AI Agent Skill

安装到支持 Binance Skills Hub 的 AI Agent，直接对话即可分析代币。

## 项目结构

```
alpha-token-scout/
├── token_research.py    # 核心分析引擎（分级、评分、建议）
├── web_server.py        # Web UI 服务器（零依赖）
├── skills/
│   └── binance-web3/
│       └── alpha-token-research/
│           └── SKILL.md # AI Agent Skill 定义
└── README.md
```

## 数据来源

| API | 用途 |
|-----|------|
| Binance Spot `/api/v3/ticker/24hr` | 检测CEX上架、获取交易数据 |
| Binance Skills Hub - Token Search | 搜索代币基础信息 |
| Binance Skills Hub - Token Metadata | 项目描述、社交链接 |
| Binance Skills Hub - Dynamic Info | 实时价格、市值、持有人 |
| Binance Skills Hub - Unified Rank | 热门/Alpha排名 |
| Binance Skills Hub - Smart Money | 资金流入/交易信号 |
| Alternative.me | 恐慌贪婪指数 |

## 环境要求

- Python 3.9+（零依赖，仅使用标准库）
- 网络连接（需访问 Binance API）
- 最低 2G RAM

## v2.0 实测效果

| 代币 | v1评级 | v2评级 | 说明 |
|------|--------|--------|------|
| BNB | C (55) | **A (92)** | 主流蓝筹，Market满分20/20 |
| SHELL | C (50) | **C (40)** | Alpha热门但Top10持仓94.5%，风险-5 |
| UP | C (48) | **C (45)** | Alpha热门，趋势排名#3，缺融资数据 |

v1的问题：所有代币都落在C区间（"C引力井"）。v2通过分级+零默认策略，实现了合理的区分度。

## License

MIT
