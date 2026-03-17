"""
Alpha Token Scout v3.0 - LLM Analysis Engine
Uses Claude API for intelligent investment analysis.
Falls back to rule-based analysis when no API key is configured.
"""

import json
import sys
import urllib.request
from config import CLAUDE_API_KEY, CLAUDE_API_BASE, CLAUDE_MODEL, T1_SYMBOLS, T2_SYMBOLS, TIER_LABELS


# ═══════════════════════════════════════════════════════════════════════════════
#  Tier Classification
# ═══════════════════════════════════════════════════════════════════════════════

def detect_tier(symbol, mcap, is_alpha, on_spot):
    """Classify token into T1-T5 tiers."""
    sym = symbol.upper()
    if sym in T1_SYMBOLS or mcap >= 10_000_000_000:
        return "T1"
    if sym in T2_SYMBOLS or mcap >= 500_000_000 or (on_spot and mcap >= 50_000_000):
        return "T2"
    if is_alpha and mcap >= 5_000_000:
        return "T3"
    if is_alpha or mcap >= 1_000_000:
        return "T4"
    return "T5"


# ═══════════════════════════════════════════════════════════════════════════════
#  LLM Analysis (Claude API)
# ═══════════════════════════════════════════════════════════════════════════════

def _call_claude(system_prompt, user_prompt, max_tokens=4000):
    """Call Claude API directly via HTTP (no SDK needed)."""
    if not CLAUDE_API_KEY:
        return None

    base = CLAUDE_API_BASE.rstrip("/")
    url = f"{base}/v1/messages"
    body = {
        "model": CLAUDE_MODEL,
        "max_tokens": max_tokens,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": CLAUDE_API_KEY,
        "anthropic-version": "2023-06-01",
    }
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode())
            content = result.get("content", [])
            if content and isinstance(content, list):
                return content[0].get("text", "")
            return None
    except Exception as e:
        print(f"  [WARN] Claude API error: {e}", file=sys.stderr)
        return None


SYSTEM_PROMPT = """你是 Alpha Token Scout 的 AI 分析引擎,一个专业的加密货币投研助手。

你的任务是基于多维度数据,为用户提供专业、客观、全面的代币投资分析报告。

分析框架:
1. **代币定位**: 判断代币属于什么级别(蓝筹/成熟/热门/小币/垃圾),给出明确定位
2. **数据解读**: 解读价格、市值、流动性、持仓分布、链上数据的含义
3. **风险识别**: 识别所有潜在风险(集中度、蜜罐、投机过热、解锁抛压等)
4. **机会发现**: 发现潜在机会(低估值、Smart Money流入、热度上升等)
5. **综合评分**: 给出 0-100 分和 A/B/C/D 评级
6. **个性化建议**: 根据用户画像(预算/风险偏好/策略)给出针对性建议

评分标准:
- A (80-100): 优质标的,值得重点关注
- B (60-79): 有亮点,可适量参与
- C (40-59): 风险偏高,谨慎观望
- D (0-39): 风险极高,建议回避

重要规则:
- 你必须客观,不能无脑吹或无脑黑
- 蓝筹代币(BTC/ETH/BNB等)天然应该获得较高基础分
- 小市值代币必须充分警示风险
- 如果用户的买入逻辑有明显漏洞,要直接指出
- 输出必须是中文
- 报告格式要清晰、结构化、重点突出"""


def analyze_with_llm(aggregated_data, user_profile=None, user_reasoning=None):
    """
    Use Claude to analyze aggregated token data.

    Args:
        aggregated_data: Output from data_sources.aggregate_token_data()
        user_profile: dict with budget, risk_preference, strategy
        user_reasoning: str, user's reasoning for wanting to buy (Mode B)

    Returns:
        dict with score, rating, analysis text, risks, opportunities, advice
    """
    if not CLAUDE_API_KEY:
        return _rule_based_analysis(aggregated_data, user_profile, user_reasoning)

    # Build the analysis prompt
    prompt_parts = []

    # Token data summary
    prompt_parts.append("## 待分析代币数据\n")
    prompt_parts.append(f"```json\n{json.dumps(aggregated_data, indent=2, ensure_ascii=False)}\n```\n")

    # User profile
    if user_profile:
        prompt_parts.append("## 用户画像\n")
        prompt_parts.append(f"- 预算: ${user_profile.get('budget', 'N/A')}")
        prompt_parts.append(f"- 风险偏好: {user_profile.get('risk_preference', 'moderate')}")
        prompt_parts.append(f"- 策略: {user_profile.get('strategy', 'swing')}")
        prompt_parts.append(f"- 经验: {user_profile.get('experience', 'intermediate')}\n")

    # User reasoning (Mode B)
    if user_reasoning:
        prompt_parts.append("## 用户的买入理由\n")
        prompt_parts.append(f"用户说: \"{user_reasoning}\"\n")
        prompt_parts.append("请评估用户的买入逻辑是否合理,指出其中的亮点和盲点。\n")

    prompt_parts.append("""
## 输出要求

请输出严格的 JSON 格式(不要 markdown 代码块),包含以下字段:
{
  "score": 0-100的整数,
  "rating": "A"或"B"或"C"或"D",
  "tier": "T1"到"T5",
  "tier_label": "对应的中文标签",
  "summary": "一句话总结",
  "analysis": {
    "positioning": "代币定位分析(2-3句话)",
    "market_assessment": "市场数据解读(2-3句话)",
    "on_chain_insight": "链上数据分析(如有GMGN数据)(2-3句话)",
    "funding_background": "融资/项目背景分析(如有RootData数据)(2-3句话)"
  },
  "risks": ["风险1", "风险2", ...],
  "opportunities": ["机会1", "机会2", ...],
  "reasoning_evaluation": "对用户买入逻辑的评价(仅在用户提供了买入理由时)",
  "advice": ["建议1", "建议2", ...],
  "score_breakdown": {
    "base": "基础分(T1=60, T2=45, T3=20, T4=10, T5=0)",
    "macro": "宏观环境加分(0-15)",
    "market": "市场数据加分(0-20或0-30)",
    "fundamentals": "基本面加分(0-15或0-25)",
    "penalty": "风险扣分"
  }
}""")

    user_prompt = "\n".join(prompt_parts)

    # Call Claude
    llm_response = _call_claude(SYSTEM_PROMPT, user_prompt, max_tokens=3000)
    if not llm_response:
        return _rule_based_analysis(aggregated_data, user_profile, user_reasoning)

    # Parse LLM response
    try:
        # Try to extract JSON from response
        text = llm_response.strip()
        # Remove potential markdown code blocks
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text[:-3]
        result = json.loads(text)
        result["llm_powered"] = True
        result["raw_response"] = llm_response
        return result
    except json.JSONDecodeError:
        # If JSON parsing fails, return the raw text as analysis
        return {
            "score": 50,
            "rating": "C",
            "tier": "T3",
            "summary": "LLM分析完成,但格式解析失败",
            "analysis": {"raw": llm_response},
            "risks": [],
            "opportunities": [],
            "advice": [llm_response[:500]],
            "llm_powered": True,
            "parse_error": True,
        }


# ═══════════════════════════════════════════════════════════════════════════════
#  Rule-Based Analysis (Fallback)
# ═══════════════════════════════════════════════════════════════════════════════

def _fmt(val):
    if val >= 1e9: return f"${val/1e9:.2f}B"
    if val >= 1e6: return f"${val/1e6:.2f}M"
    if val >= 1e3: return f"${val/1e3:.0f}K"
    return f"${val:.2f}"


def _rule_based_analysis(data, user_profile=None, user_reasoning=None):
    """Fallback rule-based analysis when Claude API is not available."""
    market = data.get("market", {})
    project = data.get("project", {})
    on_chain = data.get("on_chain", {})
    exchange = data.get("exchange", {})
    sm = data.get("smart_money", {})
    token = data.get("token", {})
    macro = data.get("macro", {})
    holder_cats = data.get("holder_categories", {})
    vol_detail = data.get("volume_detail", {})
    tx_detail = data.get("tx_detail", {})
    announcements = data.get("announcements", [])

    symbol = token.get("symbol", "???")
    price = market.get("price", 0)
    mcap = market.get("market_cap", 0)
    fdv = market.get("fdv", 0) or mcap
    volume = market.get("volume_24h", 0)
    liquidity = market.get("liquidity", 0)
    holders = market.get("holders", 0)
    top10 = market.get("top10_pct", 0)
    change_24h = market.get("change_24h", 0)
    change_7d = market.get("change_7d", 0)
    on_spot = exchange.get("on_binance_spot", False)
    is_alpha = exchange.get("is_alpha", False)
    cmc_rank = market.get("cmc_rank", 0)
    num_market_pairs = market.get("num_market_pairs", 0)
    funding = project.get("total_funding", 0)

    # Rich holder data from Binance W3W
    sm_holders = holder_cats.get("smart_money", 0)
    sm_pct = holder_cats.get("smart_money_pct", 0)
    kol_holders = holder_cats.get("kol", 0)
    kol_pct = holder_cats.get("kol_pct", 0)
    bundler_pct = holder_cats.get("bundler_pct", 0)
    new_wallet_pct = holder_cats.get("new_wallet_pct", 0)
    bn_holders = holder_cats.get("binance_unique_holders", 0)
    kyc_holders = holder_cats.get("kyc_holders", 0)

    # Buy/Sell ratio
    buy_vol = vol_detail.get("buy_24h", 0)
    sell_vol = vol_detail.get("sell_24h", 0)
    bn_volume = vol_detail.get("binance_24h", 0)
    bn_net = vol_detail.get("binance_net_24h", 0)

    # Tier detection
    tier = detect_tier(symbol, mcap, is_alpha, on_spot)
    base = {"T1": 60, "T2": 45, "T3": 20, "T4": 10, "T5": 0}[tier]

    # ── Macro Score (0-15) ──
    btc_change = macro.get("btc", {}).get("change_24h", 0)
    fng_val = macro.get("fear_greed", {}).get("value", 50)

    macro_s = 0
    macro_s += (5 if btc_change > 3 else 3 if btc_change > 0 else 1 if btc_change > -3 else 0)
    macro_s += (5 if 55 <= fng_val <= 75 else 3 if 45 <= fng_val <= 55 else 1 if 25 <= fng_val < 45 else 0)
    sm_rank = sm.get("inflow_rank", -1)
    macro_s += (5 if 0 <= sm_rank < 20 else 3 if 0 <= sm_rank < 50 else 0)

    # ── Market Score ──
    risks = []
    opps = []
    change_7d = market.get("change_7d", 0)
    change_30d = market.get("change_30d", 0)

    # Circulation calculation
    circ_supply = market.get("circulating_supply", 0)
    total_supply = market.get("total_supply", 0)
    circ_pct = (circ_supply / total_supply * 100) if total_supply > 0 and circ_supply > 0 else 0

    if tier in ("T1", "T2"):
        # T1/T2: volume + liquidity + momentum + multi-period trend (max 20)
        mkt_s = 0
        mkt_s += (7 if volume > 100e6 else 5 if volume > 10e6 else 3 if volume > 1e6 else 1)
        if on_spot:
            mkt_s += 6
        elif liquidity > 10e6:
            mkt_s += 7
        elif liquidity > 1e6:
            mkt_s += 5
        else:
            mkt_s += 2
        # Multi-period momentum for T1/T2 (not just 24h)
        trend_score = 0
        if -5 <= change_24h <= 10:
            trend_score += 3
        elif -10 <= change_24h <= 20:
            trend_score += 2
        else:
            trend_score += 1
        if change_7d > 0:
            trend_score += 2
        elif change_7d > -10:
            trend_score += 1
        if change_30d > 0:
            trend_score += 2
        elif change_30d > -15:
            trend_score += 1
        mkt_s += min(7, trend_score)
        mkt_max = 20

        # T1/T2 opportunities
        if on_spot:
            opps.append("已上币安现货,流动性充足,交易深度有保障")
        if cmc_rank and 0 < cmc_rank <= 10:
            opps.append(f"CMC排名#{cmc_rank},属于市场头部蓝筹资产")
        elif cmc_rank and 0 < cmc_rank <= 50:
            opps.append(f"CMC排名#{cmc_rank},市场认可度高")
        if change_7d > 10:
            opps.append(f"7日涨幅{change_7d:+.1f}%,短期趋势向好")
        if change_30d < -20:
            opps.append(f"30日回调{change_30d:.1f}%,可能存在低吸机会")

        # T1/T2 risks (also needs risk analysis, not just on-chain)
        if change_30d < -30:
            risks.append(f"30日跌幅{change_30d:.1f}%,中期趋势偏弱,需注意止损")
        if change_24h > 15:
            risks.append(f"24h涨幅{change_24h:+.1f}%,短线有回调风险")
        if fng_val <= 25:
            risks.append(f"市场恐慌指数{fng_val},整体情绪低迷,注意系统性风险")
    else:
        # T3-T5: FDV + liquidity + smart money + volume + circulation (max 30)
        mkt_s = 0

        # FDV (0-6)
        if fdv < 50e6:
            mkt_s += 6
            opps.append(f"FDV仅{_fmt(fdv)},相比同赛道项目估值偏低,上升空间充足")
        elif fdv < 200e6:
            mkt_s += 4
        elif fdv < 1e9:
            mkt_s += 2
        else:
            mkt_s += 1

        # Liquidity (0-6)
        if liquidity > 500e3:
            mkt_s += 6
        elif liquidity > 100e3:
            mkt_s += 4
        elif liquidity > 10e3:
            mkt_s += 2
            risks.append(f"流动性仅{_fmt(liquidity)},大额交易(>$1K)可能产生5%+滑点")
        else:
            risks.append(f"流动性极低({_fmt(liquidity)}),基本无法正常交易,极大概率亏损")

        # Smart money signals (0-6)
        sig = sm.get("signals", {})
        if sig.get("signal") == "sell":
            risks.append("Smart Money检测到卖出信号,聪明钱正在撤离")
        elif sig.get("signal") == "strong_buy":
            mkt_s += 6
            opps.append(f"Smart Money {sig.get('buy_count', 0)}个地址买入,聪明钱正在布局")
        elif sig.get("signal") == "buy":
            mkt_s += 4

        # Volume (0-6)
        if volume > 10e6:
            mkt_s += 6
        elif volume > 1e6:
            mkt_s += 4
        elif volume > 100e3:
            mkt_s += 2

        # Circulation (0-6) - with corrected risk descriptions
        if circ_pct > 0:
            if 10 <= circ_pct <= 20:
                mkt_s += 6
            elif 20 < circ_pct <= 40:
                mkt_s += 4
            elif circ_pct < 10:
                risks.append(f"流通率仅{circ_pct:.1f}%,流通量极低,价格易被操控")
                mkt_s += 2
            elif circ_pct >= 90:
                # 流通率接近100% - 不是解锁抛压,而是前排获利风险
                risks.append(f"流通率{circ_pct:.1f}%,代币几乎全流通,前排持有者获利卖出压力大,需关注换手率")
                mkt_s += 2
            elif circ_pct > 50:
                risks.append(f"流通率{circ_pct:.1f}%,后续可能有解锁抛压,建议查看解锁时间表")
                mkt_s += 1

        mkt_max = 30

    # ── Fundamentals Score ──
    if tier in ("T1", "T2"):
        fund_s = 0
        fund_s += (5 if on_spot else 2)
        fund_s += (5 if holders > 100000 else 4 if holders > 10000 else 2 if holders > 0 else 1)
        tr = data.get("trending_rank", -1)
        fund_s += (5 if 0 <= tr < 10 else 3 if 0 <= tr < 50 else 1)
        fund_max = 15

        # T1/T2 additional opportunities
        if num_market_pairs > 100:
            opps.append(f"上架{num_market_pairs}个交易对,全球主流交易所均已覆盖")
        if holders > 100000:
            opps.append(f"持有人{holders:,},社区基础扎实")
        if funding > 0:
            opps.append(f"项目融资${funding/1e6:.0f}M,资金背景雄厚")
    else:
        fund_s = 0
        # Funding (0-8)
        if funding >= 10e6:
            fund_s += 8
            opps.append(f"融资${funding/1e6:.0f}M,有顶级资本背书,项目发展有资金保障")
        elif funding >= 5e6:
            fund_s += 6
            opps.append(f"融资${funding/1e6:.0f}M,资金实力较强")
        elif funding >= 1e6:
            fund_s += 3
        elif funding > 0:
            fund_s += 1
        else:
            risks.append("未查到融资记录,项目资金背景不明")

        # Trending (0-5)
        tr = data.get("trending_rank", -1)
        if 0 <= tr < 10:
            fund_s += 5
            opps.append(f"热门榜Top{tr+1},市场关注度极高")
        elif 0 <= tr < 30:
            fund_s += 4
        elif 0 <= tr < 100:
            fund_s += 2

        # Community (0-4)
        fund_s += (4 if holders > 50000 else 3 if holders > 10000 else 2 if holders > 1000 else 1 if holders > 0 else 0)

        # Alpha (0-3)
        if is_alpha:
            fund_s += 3
            mul = exchange.get("alpha_mul_point", 1)
            if mul >= 3:
                opps.append(f"Alpha {mul}x积分加成,积分收益可观")

        # Tags/sector (0-5)
        tags = project.get("tags", [])
        hot_sectors = ["AI", "AI 代理", "AIGC", "DePIN", "RWA", "Meme", "Layer 2", "Layer 1"]
        matched = [t for t in tags if t in hot_sectors]
        if matched:
            fund_s += min(5, len(matched) * 2)
            opps.append(f"属于当前热门赛道({', '.join(matched)}),叙事有市场共识")

        fund_max = 25

    # ── Rich Holder Analysis (Binance W3W data) ──
    if sm_holders > 0:
        if sm_holders >= 50:
            opps.append(f"Smart Money {sm_holders}个地址持仓(占{sm_pct:.1f}%),聪明钱深度参与")
        elif sm_holders >= 10:
            opps.append(f"Smart Money {sm_holders}个地址持仓(占{sm_pct:.1f}%),有聪明钱关注")
    if kol_holders >= 10:
        opps.append(f"KOL {kol_holders}个地址持仓(占{kol_pct:.1f}%),有意见领袖背书")
    if bn_holders > 0 and holders > 0:
        bn_ratio = bn_holders / holders * 100
        if bn_ratio > 20:
            opps.append(f"币安用户占比{bn_ratio:.0f}%({bn_holders:,}人),币安生态深度绑定")
    if bundler_pct > 20:
        risks.append(f"Bundler持仓占{bundler_pct:.1f}%,存在批量操作风险")
    if new_wallet_pct > 15:
        risks.append(f"新钱包持仓占{new_wallet_pct:.1f}%,可能有刷量或女巫攻击")

    # ── Buy/Sell Ratio Analysis ──
    if buy_vol > 0 and sell_vol > 0:
        ratio = buy_vol / sell_vol
        if ratio > 1.3:
            opps.append(f"24h买入量>卖出量({ratio:.1f}x),买盘力量占优")
        elif ratio < 0.7:
            risks.append(f"24h卖出量>买入量(买卖比{ratio:.2f}),卖压偏重")
    if bn_net > 0 and bn_net > 10000:
        opps.append(f"币安用户24h净买入${bn_net/1000:.0f}K,币安用户看多")
    elif bn_net < -10000:
        risks.append(f"币安用户24h净卖出${abs(bn_net)/1000:.0f}K,币安用户在撤离")

    # ── Binance Announcements ──
    for ann in announcements:
        if ann.get("type") == "bullish":
            opps.append(f"币安公告利好: {ann['title'][:60]}")
        elif ann.get("type") == "bearish":
            risks.append(f"币安公告利空: {ann['title'][:60]}")

    # ── Penalties ──
    penalty = 0
    if top10 > 90 and tier not in ("T1", "T2"):
        penalty += 5
        risks.append(f"Top10地址持仓{top10:.1f}%,代币高度集中,存在庄家砸盘风险")
    elif top10 > 70 and tier in ("T4", "T5"):
        penalty += 3
        risks.append(f"Top10地址持仓{top10:.1f}%,筹码集中度偏高")

    if mcap > 0 and mcap < 100000 and tier == "T5":
        penalty += 8
        risks.append("市值不足$100K,项目随时可能归零,仅适合赌博型投入")

    if mcap > 0 and volume > 0 and volume / mcap > 5:
        penalty += 3
        risks.append("交易量/市值比>500%,市场投机情绪极度过热,追涨风险大")

    if change_24h > 50 and tier not in ("T1", "T2"):
        penalty += 2
        risks.append(f"24h暴涨{change_24h:+.1f}%,短期冲高回落概率大,此时追入风险极高")
    elif change_24h < -30 and tier not in ("T1", "T2"):
        penalty += 2
        risks.append(f"24h暴跌{change_24h:.1f}%,可能存在恐慌性抛售,不建议抄底")

    # ── Total Score ──
    total = max(0, min(100, base + macro_s + mkt_s + fund_s - penalty))
    rating = "A" if total >= 80 else "B" if total >= 60 else "C" if total >= 40 else "D"

    # ── Analysis Text (更详细) ──
    analysis = {}

    # 代币定位
    pos_parts = [f"${symbol}属于{TIER_LABELS[tier]}级别代币"]
    if cmc_rank:
        pos_parts.append(f"CMC全球排名第{cmc_rank}位")
    if mcap:
        pos_parts.append(f"当前市值{_fmt(mcap)}")
    if on_spot:
        pos_parts.append("已上线币安现货交易")
    elif is_alpha:
        pos_parts.append("已上线币安Alpha")
    analysis["positioning"] = ",".join(pos_parts) + "。"

    # 市场解读
    mkt_parts = [f"当前价格{_fmt(price)}"]
    if change_24h:
        mkt_parts.append(f"24h{'上涨' if change_24h > 0 else '下跌'}{abs(change_24h):.2f}%")
    if change_7d:
        mkt_parts.append(f"7日{'涨' if change_7d > 0 else '跌'}{abs(change_7d):.2f}%")
    if change_30d:
        mkt_parts.append(f"30日{'涨' if change_30d > 0 else '跌'}{abs(change_30d):.2f}%")
    mkt_parts.append(f"24h交易量{_fmt(volume)}")
    if num_market_pairs:
        mkt_parts.append(f"覆盖{num_market_pairs}个交易对")
    analysis["market_assessment"] = ",".join(mkt_parts) + "。"

    # 链上持仓分析 (from Binance W3W)
    if sm_holders > 0 or kol_holders > 0 or bn_holders > 0:
        chain_parts = []
        if sm_holders > 0:
            chain_parts.append(f"Smart Money {sm_holders}个地址(持仓{sm_pct:.1f}%)")
        if kol_holders > 0:
            chain_parts.append(f"KOL {kol_holders}个地址(持仓{kol_pct:.1f}%)")
        if bn_holders > 0:
            chain_parts.append(f"币安用户{bn_holders:,}人")
        if kyc_holders > 0:
            chain_parts.append(f"KYC用户{kyc_holders:,}人")
        if buy_vol > 0 and sell_vol > 0:
            ratio = buy_vol / sell_vol
            chain_parts.append(f"24h买卖比{ratio:.2f}")
        analysis["on_chain_insight"] = ",".join(chain_parts) + "。"

    # 融资/项目背景
    if project.get("name") and project.get("description"):
        bg_parts = [f"{project['name']}: {project.get('one_liner', project['description'][:100])}"]
        if funding > 0:
            bg_parts.append(f"累计融资${funding/1e6:.1f}M")
        if project.get("established"):
            bg_parts.append(f"成立于{project['established']}年")
        if project.get("tags"):
            bg_parts.append(f"赛道标签: {', '.join(project['tags'][:5])}")
        analysis["funding_background"] = "。".join(bg_parts) + "。"
    elif funding > 0:
        analysis["funding_background"] = f"融资总额${funding/1e6:.1f}M" + (
            f",项目标签: {', '.join(project.get('tags', []))}" if project.get("tags") else "") + "。"

    # ── Advice (更详细) ──
    advice = []

    # 总评
    rating_detail = {
        "A": f"综合评价优秀({total}/100),各维度表现均衡,值得重点关注和配置",
        "B": f"综合评价良好({total}/100),有明确亮点但也存在一些不确定因素,可考虑适量参与",
        "C": f"综合评价一般({total}/100),风险因素较多,建议谨慎观望或仅小仓位试探",
        "D": f"综合评价较差({total}/100),风险远大于收益,强烈建议回避",
    }
    advice.append(rating_detail[rating])

    # Tier解读
    tier_detail = {
        "T1": "作为主流蓝筹资产,适合作为投资组合的核心底仓。长期持有风险相对可控,但也需要关注宏观经济和监管政策的影响",
        "T2": "成熟项目代币,有基本面支撑。建议结合市场周期择时,在市场回调时分批建仓",
        "T3": "Alpha热门代币,已获得一定市场验证。波动较大,建议设定明确的止盈止损位,不宜重仓",
        "T4": "小市值代币,价格波动剧烈。高风险高收益,建议控制在总资金5%以内,做好归零准备",
        "T5": "微市值/高风险代币,随时可能归零。仅建议用极小金额参与,切勿投入超出承受能力的资金",
    }
    advice.append(tier_detail[tier])

    # 基于市场状态的具体建议
    if change_24h > 20 and tier not in ("T1", "T2"):
        advice.append(f"当前24h已涨{change_24h:.1f}%,不建议追高。如果看好可以等回调20-30%后再考虑入场")
    elif change_24h < -20:
        advice.append(f"当前24h跌{abs(change_24h):.1f}%,不要急于抄底。观察是否能在当前价位企稳,确认止跌后再考虑")
    elif change_7d > 30 and tier not in ("T1",):
        advice.append(f"7日涨幅{change_7d:.1f}%,短期涨幅过大,建议等待回调后再参与")

    if user_profile:
        budget = user_profile.get("budget", 0)
        risk_pref = user_profile.get("risk_preference", "moderate")
        strategy = user_profile.get("strategy", "swing")

        if risk_pref == "conservative" and tier in ("T4", "T5"):
            advice.append("!! 重要提醒: 该代币风险等级远超您的保守偏好,强烈建议回避。如果一定要参与,请将金额控制在预算的5%以内")
        elif risk_pref == "conservative" and rating in ("C", "D"):
            advice.append("以您的保守风格,不建议参与C/D级代币。建议关注A级或B级的T1-T2代币")
        elif risk_pref == "aggressive" and tier in ("T1", "T2") and rating == "A":
            advice.append("符合您的激进风格,可作为投资组合的底仓配置,建议仓位20-40%")

        if budget > 0 and liquidity > 0 and tier not in ("T1", "T2"):
            safe_size = liquidity * 0.02
            if budget > safe_size:
                advice.append(f"流动性提醒: 当前池子深度{_fmt(liquidity)},您的预算{_fmt(budget)}可能造成较大滑点。建议单次投入不超过{_fmt(safe_size)}")
            else:
                advice.append(f"您的预算{_fmt(budget)}在安全交易范围内(流动性{_fmt(liquidity)}的{budget/liquidity*100:.1f}%)")

        if strategy == "short" and tier in ("T1", "T2"):
            advice.append("短线策略提醒: 蓝筹代币日内波动通常<5%,短线空间有限。建议调整为波段策略或降低收益预期")
        elif strategy == "long" and tier in ("T4", "T5"):
            advice.append("长线策略提醒: 小市值代币90%在6个月内归零,长线持有风险极大。建议设定30%止损线,翻倍后先出本金")
        elif strategy == "swing" and tier in ("T3", "T4"):
            if change_24h > 0 and change_7d > 0:
                advice.append("波段策略建议: 当前短期趋势向上,可考虑择机进场。建议在涨30-50%时分批止盈,跌20%时止损")
            else:
                advice.append("波段策略建议: 当前趋势偏弱,建议观望等待底部确认信号后再入场")

    # ── User Reasoning Evaluation (Mode B) ──
    reasoning_eval = None
    if user_reasoning:
        reasoning_eval = _evaluate_reasoning(user_reasoning, data, risks, opps, tier)

    return {
        "score": total,
        "rating": rating,
        "tier": tier,
        "tier_label": TIER_LABELS[tier],
        "summary": f"${symbol} [{tier}] {TIER_LABELS[tier]} → {rating}级 ({total}/100)",
        "analysis": analysis,
        "risks": risks,
        "opportunities": opps,
        "advice": advice,
        "reasoning_evaluation": reasoning_eval,
        "score_breakdown": {
            "base": base,
            "macro": macro_s,
            "market": mkt_s,
            "fundamentals": fund_s,
            "penalty": penalty,
            "market_max": mkt_max,
            "fund_max": fund_max,
        },
        "llm_powered": False,
    }


def _evaluate_reasoning(reasoning, data, risks, opps, tier):
    """Simple rule-based evaluation of user's buy reasoning."""
    points = []
    warnings = []

    text = reasoning.lower()

    # Check for common reasoning patterns
    if any(w in text for w in ["热门", "火", "爆", "涨", "热度"]):
        if data.get("trending_rank", -1) >= 0:
            points.append("市场热度确实较高,与数据吻合")
        else:
            warnings.append("你说的热度在链上数据中未体现,需验证信息来源")

    if any(w in text for w in ["cz", "币安", "binance", "创始人"]):
        if data.get("exchange", {}).get("is_alpha") or data.get("exchange", {}).get("on_binance_spot"):
            points.append("确实有币安生态关联")
        else:
            warnings.append("该代币未在币安Alpha或现货上架,币安关联度需验证")

    if any(w in text for w in ["融资", "投资", "vc", "机构"]):
        funding = data.get("project", {}).get("total_funding", 0)
        if funding > 0:
            points.append(f"融资数据已验证: ${funding/1e6:.1f}M")
        else:
            warnings.append("未查到融资数据,请核实信息来源")

    if any(w in text for w in ["翻倍", "10x", "百倍", "涨"]):
        if tier in ("T4", "T5"):
            warnings.append("小市值代币确实有暴涨可能,但归零风险同样极高")
        elif tier in ("T1", "T2"):
            warnings.append("蓝筹代币短期翻倍概率较低,预期需合理化")

    if any(w in text for w in ["止损", "止盈", "出本金"]):
        points.append("有明确的风控计划,这是好习惯")

    if any(w in text for w in ["合约", "杠杆", "做多", "做空"]):
        warnings.append("合约交易风险极高,建议控制杠杆倍数")

    if any(w in text for w in ["社区", "流量", "kol"]):
        holders = data.get("market", {}).get("holders", 0)
        if holders > 10000:
            points.append(f"社区确实有一定规模({holders:,}持有人)")
        else:
            warnings.append(f"持有人仅{holders:,},社区规模有限")

    # Check for missing considerations
    if risks and not any(w in text for w in ["风险", "小心", "注意", "可能跌"]):
        warnings.append(f"你的分析未提及风险因素,但系统检测到{len(risks)}个风险点")

    if not points and not warnings:
        points.append("输入信息有限,建议提供更多买入理由以获得更精准评估")

    return {
        "valid_points": points,
        "warnings": warnings,
        "overall": "合理" if len(points) > len(warnings) else "需谨慎" if warnings else "信息不足",
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  User Profile Analysis
# ═══════════════════════════════════════════════════════════════════════════════

def analyze_user_profile(profile):
    """Analyze user profile to determine investor type."""
    if not profile:
        return {"type": "moderate", "label": "稳健型投资者", "advice": "建议以中低风险标的为主"}

    budget = profile.get("budget", 0)
    risk = profile.get("risk_preference", "moderate")
    strategy = profile.get("strategy", "swing")
    experience = profile.get("experience", "intermediate")

    type_label = {
        "conservative": "保守型投资者",
        "moderate": "稳健型投资者",
        "aggressive": "激进型投资者",
    }.get(risk, "稳健型投资者")

    advice_map = {
        ("conservative", "long"): "适合关注T1-T2蓝筹代币,长期持有获取稳定收益",
        ("conservative", "swing"): "建议以T1-T2代币为主,波段操作控制回撤",
        ("conservative", "short"): "短线+保守策略较矛盾,建议调整为波段策略",
        ("moderate", "long"): "可配置T1-T3代币,核心仓位蓝筹+小仓位Alpha",
        ("moderate", "swing"): "适合T2-T3代币的波段操作,注意止盈止损",
        ("moderate", "short"): "短线建议关注T3-T4热门代币,严格止损",
        ("aggressive", "long"): "激进+长线可考虑T3-T4高潜力代币,但要分散配置",
        ("aggressive", "swing"): "适合T3-T4代币的波段,可承受较大回撤",
        ("aggressive", "short"): "高风险短线,关注GMGN热度榜T4-T5代币,严控仓位",
    }

    return {
        "type": risk,
        "label": type_label,
        "budget_tier": "small" if budget < 1000 else "medium" if budget < 10000 else "large",
        "advice": advice_map.get((risk, strategy), "建议根据自身情况合理配置"),
        "suitable_tiers": {
            "conservative": ["T1", "T2"],
            "moderate": ["T1", "T2", "T3"],
            "aggressive": ["T2", "T3", "T4"],
        }.get(risk, ["T1", "T2", "T3"]),
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  Extract Token from Free Text (Mode B helper)
# ═══════════════════════════════════════════════════════════════════════════════

def extract_token_from_text(text):
    """
    Try to extract token symbol or contract address from free text.
    Returns (token_keyword, chain_hint) or (None, None)
    """
    import re

    # Check for contract address (0x...)
    addr_match = re.search(r'(0x[a-fA-F0-9]{40})', text)
    if addr_match:
        return addr_match.group(1), ""

    # Check for Solana-style addresses (base58, 32-44 chars)
    sol_match = re.search(r'\b([1-9A-HJ-NP-Za-km-z]{32,44})\b', text)
    if sol_match and not any(c in sol_match.group(1) for c in ' ,.!?'):
        candidate = sol_match.group(1)
        if len(candidate) >= 32 and not candidate.isalpha():
            return candidate, "CT_501"

    # Check for $ prefixed symbols (e.g., $SHELL, $BNB)
    dollar_match = re.findall(r'\$([A-Za-z]{2,10})', text)
    if dollar_match:
        return dollar_match[0].upper(), ""

    # Look for Chinese token names (common patterns) - check BEFORE ticker matching
    cn_patterns = [
        (r'龙虾', 'lobster'),
        (r'狗狗币', 'DOGE'),
        (r'狗狗', 'DOGE'),
        (r'比特币', 'BTC'),
        (r'以太坊', 'ETH'),
        (r'以太', 'ETH'),
        (r'柴犬', 'SHIB'),
        (r'马斯克', 'DOGE'),
    ]
    for pattern, token in cn_patterns:
        if pattern in text:
            return token, ""

    # Check for token names/tickers mixed with Chinese text
    # Match 2-10 letter words (could be uppercase, lowercase, or mixed)
    # This handles "我想买BNB" or "SHELL代币" etc.
    all_tokens = re.findall(r'([A-Za-z]{2,10})', text)
    common_words = {"the", "and", "for", "are", "but", "not", "you", "all",
                    "can", "her", "was", "one", "our", "out", "day", "get",
                    "has", "him", "how", "man", "new", "now", "old", "see",
                    "way", "who", "boy", "did", "its", "let", "put", "say",
                    "she", "too", "use", "top", "buy", "sell", "usd", "usdt",
                    "http", "https", "www", "com", "org", "net", "ai",
                    "btc", "bsc", "because", "think", "want", "plan"}
    # Keep tokens that look like tickers (not common English words)
    candidates = [t for t in all_tokens if t.lower() not in common_words and len(t) >= 2]
    if candidates:
        # Prefer all-uppercase matches (more likely to be tickers)
        upper_candidates = [t for t in candidates if t.isupper()]
        if upper_candidates:
            return upper_candidates[0], ""
        # Otherwise use first candidate
        return candidates[0].upper(), ""

    return None, None
