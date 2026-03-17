"""
Alpha 皮皮虾-3.0 - AI Agent Core
Conversational AI Agent with Function Calling, Memory, and Multi-step Planning.
Phase 1 + Phase 2 implementation.
"""

import json
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from config import CLAUDE_API_KEY, CLAUDE_API_BASE, CLAUDE_MODEL

UTC8 = timezone(timedelta(hours=8))

# ═══════════════════════════════════════════════════════════════════════════════
#  Tool Definitions (Function Calling Schema)
# ═══════════════════════════════════════════════════════════════════════════════

AGENT_TOOLS = [
    {
        "name": "search_token",
        "description": "搜索代币信息。输入代币名称、符号(如BNB、SHELL)或合约地址(0x...)，返回代币的价格、市值、流动性、持仓分布、链上数据等全面信息。这是最常用的工具，分析任何代币都需要先调用此工具。",
        "input_schema": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "代币名称、符号或合约地址"
                },
                "chain": {
                    "type": "string",
                    "description": "链ID(56=BSC, 1=ETH, 8453=Base, CT_501=Solana)，留空自动检测",
                    "default": ""
                }
            },
            "required": ["keyword"]
        }
    },
    {
        "name": "get_holder_analysis",
        "description": "获取代币的详细持仓者分析数据，包括Smart Money、KOL、专业交易员、Bundler、新钱包、开发者等不同类别的持仓占比，以及买卖量比率、币安用户占比等。需要先调用search_token获取代币地址。",
        "input_schema": {
            "type": "object",
            "properties": {
                "chain_id": {"type": "string", "description": "链ID"},
                "address": {"type": "string", "description": "代币合约地址"}
            },
            "required": ["chain_id", "address"]
        }
    },
    {
        "name": "check_binance_listing",
        "description": "检查代币是否在币安上市(现货或Alpha)，并查询币安近期公告中是否提及该代币(上币利好/退市利空等)。",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "代币符号"}
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "get_market_overview",
        "description": "获取当前加密市场宏观概况：BTC价格与涨跌幅、恐惧贪婪指数、市场整体情绪。用于判断大盘环境。",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "get_trending_tokens",
        "description": "获取当前热门代币排行榜(基于交易量、热度等)，可指定链。适用于用户问'最近什么币比较火'类问题。",
        "input_schema": {
            "type": "object",
            "properties": {
                "chain_id": {
                    "type": "string",
                    "description": "链ID，留空返回全链",
                    "default": ""
                },
                "limit": {
                    "type": "integer",
                    "description": "返回数量",
                    "default": 10
                }
            },
            "required": []
        }
    },
    {
        "name": "get_smart_money_flow",
        "description": "获取Smart Money(聪明钱)的资金流入排行榜，查看聪明钱正在买什么代币。适用于'聪明钱在布局什么'类问题。",
        "input_schema": {
            "type": "object",
            "properties": {
                "chain_id": {
                    "type": "string",
                    "description": "链ID(56=BSC)，默认BSC",
                    "default": "56"
                }
            },
            "required": []
        }
    },
    {
        "name": "compare_tokens",
        "description": "对比两个代币的数据，帮助用户做选择。将依次查询两个代币的完整数据并进行对比分析。",
        "input_schema": {
            "type": "object",
            "properties": {
                "token_a": {"type": "string", "description": "第一个代币(名称/符号/地址)"},
                "token_b": {"type": "string", "description": "第二个代币(名称/符号/地址)"}
            },
            "required": ["token_a", "token_b"]
        }
    },
    {
        "name": "get_user_profile",
        "description": "获取当前用户的投资画像(预算、风险偏好、策略、经验等)。在给出个性化建议前应调用此工具了解用户背景。",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "score_token",
        "description": "对已获取数据的代币进行评分(0-100)和评级(A/B/C/D)。需要先通过search_token获取数据。输入aggregated_data(来自search_token的返回)。",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "代币符号，需已通过search_token获取过数据"}
            },
            "required": ["symbol"]
        }
    }
]


# ═══════════════════════════════════════════════════════════════════════════════
#  Tool Execution (connects to data_sources.py)
# ═══════════════════════════════════════════════════════════════════════════════

# Cache for tool results within a conversation
_tool_cache = {}


def _execute_tool(tool_name, tool_input, user_profile=None):
    """Execute a tool and return the result."""
    from data_sources import (
        aggregate_token_data, binance_spot_ticker, binance_alpha_list,
        binance_find_alpha, binance_check_announcements, get_btc_price,
        get_fear_greed, binance_smart_money, binance_trending,
        binance_token_dynamic
    )
    from llm_engine import _rule_based_analysis, detect_tier

    try:
        if tool_name == "search_token":
            keyword = tool_input.get("keyword", "")
            chain = tool_input.get("chain", "")
            if not keyword:
                return {"error": "missing keyword"}
            data = aggregate_token_data(keyword, chain_id=chain)
            # Cache for later use
            symbol = data.get("token", {}).get("symbol", keyword.upper())
            _tool_cache[f"token_{symbol}"] = data
            _tool_cache[f"token_{keyword.upper()}"] = data
            # Return a condensed version for LLM context
            return _condense_token_data(data)

        elif tool_name == "get_holder_analysis":
            chain_id = tool_input.get("chain_id", "56")
            address = tool_input.get("address", "")
            if not address:
                return {"error": "missing address"}
            dynamic = binance_token_dynamic(chain_id, address)
            if not dynamic or not dynamic.get("data"):
                return {"info": "No holder data available for this token"}
            d = dynamic["data"]
            return {
                "smart_money": {"holders": d.get("smartMoneyHolders", 0), "pct": d.get("smartMoneyHoldingPercent", 0)},
                "kol": {"holders": d.get("kolHolders", 0), "pct": d.get("kolHoldingPercent", 0)},
                "pro": {"holders": d.get("proHolders", 0), "pct": d.get("proHoldingPercent", 0)},
                "bundler": {"holders": d.get("bundlerHolders", 0), "pct": d.get("bundlerHoldingPercent", 0)},
                "new_wallet": {"holders": d.get("newWalletHolders", 0), "pct": d.get("newWalletHoldingPercent", 0)},
                "dev": {"holders": d.get("devHolders", 0), "pct": d.get("devHoldingPercent", 0)},
                "sniper_pct": d.get("sniperHoldingPercent", 0),
                "insider_pct": d.get("insiderHoldingPercent", 0),
                "kyc_holders": d.get("kycHolderCount", 0),
                "binance_users": d.get("bnUniqueHolders", 0),
                "binance_holding_pct": d.get("bnHoldingPercent", 0),
                "buy_volume_24h": d.get("volume24hBuy", 0),
                "sell_volume_24h": d.get("volume24hSell", 0),
                "binance_net_flow_24h": d.get("volume24hNetBinance", 0),
            }

        elif tool_name == "check_binance_listing":
            symbol = tool_input.get("symbol", "")
            spot = binance_spot_ticker(symbol)
            alpha_list = binance_alpha_list()
            alpha = binance_find_alpha(alpha_list, symbol)
            announcements = binance_check_announcements(symbol)
            return {
                "on_binance_spot": spot is not None,
                "spot_data": {"price": spot["price"], "volume_usd": spot["volume_usd"]} if spot else None,
                "on_binance_alpha": alpha is not None,
                "alpha_mul_point": alpha.get("mulPoint") if alpha else None,
                "announcements": announcements or [],
            }

        elif tool_name == "get_market_overview":
            btc = get_btc_price()
            fng = get_fear_greed()
            return {
                "btc_price": btc.get("price", 0),
                "btc_change_24h": btc.get("change_24h", 0),
                "fear_greed_index": fng.get("value", 50),
                "fear_greed_label": fng.get("classification", "Neutral"),
                "market_sentiment": "bullish" if fng.get("value", 50) > 60 else "bearish" if fng.get("value", 50) < 40 else "neutral",
            }

        elif tool_name == "get_trending_tokens":
            chain_id = tool_input.get("chain_id", "")
            limit = tool_input.get("limit", 10)
            trending = binance_trending(chain_id, size=limit)
            if not trending or not trending.get("data"):
                return {"tokens": [], "info": "No trending data available"}
            tr_list = trending["data"]
            if isinstance(tr_list, dict):
                tr_list = tr_list.get("tokens") or tr_list.get("list") or tr_list.get("data") or []
            tokens = []
            for t in (tr_list[:limit] if isinstance(tr_list, list) else []):
                if isinstance(t, dict):
                    tokens.append({
                        "symbol": t.get("symbol") or t.get("ticker", "?"),
                        "name": t.get("name", ""),
                        "price": t.get("price", 0),
                        "change_24h": t.get("percentChange24h", 0),
                        "volume_24h": t.get("volume24h", 0),
                        "market_cap": t.get("marketCap", 0),
                    })
            return {"tokens": tokens, "count": len(tokens)}

        elif tool_name == "get_smart_money_flow":
            chain_id = tool_input.get("chain_id", "56")
            sm = binance_smart_money(chain_id)
            if not sm or not sm.get("data"):
                return {"tokens": [], "info": "No smart money data available"}
            sm_list = sm["data"]
            if isinstance(sm_list, dict):
                sm_list = sm_list.get("tokens") or sm_list.get("list") or sm_list.get("data") or []
            tokens = []
            for item in (sm_list[:15] if isinstance(sm_list, list) else []):
                if isinstance(item, dict):
                    tokens.append({
                        "symbol": item.get("symbol") or item.get("ticker", "?"),
                        "name": item.get("name", ""),
                        "inflow_amount": item.get("inflowAmount", 0),
                        "smart_money_count": item.get("smartMoneyCount", 0),
                    })
            return {"tokens": tokens, "count": len(tokens)}

        elif tool_name == "compare_tokens":
            token_a = tool_input.get("token_a", "")
            token_b = tool_input.get("token_b", "")
            data_a = aggregate_token_data(token_a)
            data_b = aggregate_token_data(token_b)
            _tool_cache[f"token_{token_a.upper()}"] = data_a
            _tool_cache[f"token_{token_b.upper()}"] = data_b
            return {
                "token_a": _condense_token_data(data_a),
                "token_b": _condense_token_data(data_b),
            }

        elif tool_name == "get_user_profile":
            if user_profile:
                return user_profile
            return {"info": "No user profile available. User hasn't set their trading preferences."}

        elif tool_name == "score_token":
            symbol = tool_input.get("symbol", "").upper()
            cached_key = f"token_{symbol}"
            if cached_key in _tool_cache:
                data = _tool_cache[cached_key]
                result = _rule_based_analysis(data, user_profile)
                return {
                    "score": result["score"],
                    "rating": result["rating"],
                    "tier": result["tier"],
                    "tier_label": result["tier_label"],
                    "risks": result["risks"],
                    "opportunities": result["opportunities"],
                    "advice": result["advice"],
                    "score_breakdown": result["score_breakdown"],
                }
            return {"error": f"No cached data for {symbol}. Call search_token first."}

        else:
            return {"error": f"Unknown tool: {tool_name}"}

    except Exception as e:
        print(f"  [AGENT] Tool {tool_name} error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return {"error": str(e)}


def _condense_token_data(data):
    """Condense full aggregated data into a smaller payload for LLM context."""
    token = data.get("token", {})
    market = data.get("market", {})
    project = data.get("project", {})
    exchange = data.get("exchange", {})
    holder_cats = data.get("holder_categories", {})
    vol_detail = data.get("volume_detail", {})
    sm = data.get("smart_money", {})

    condensed = {
        "symbol": token.get("symbol"),
        "name": token.get("name"),
        "chain": token.get("chain"),
        "address": token.get("address"),
        "description": (token.get("description") or "")[:200],
        "price": market.get("price"),
        "market_cap": market.get("market_cap"),
        "fdv": market.get("fdv"),
        "volume_24h": market.get("volume_24h"),
        "liquidity": market.get("liquidity"),
        "holders": market.get("holders"),
        "top10_pct": market.get("top10_pct"),
        "cmc_rank": market.get("cmc_rank"),
        "change_1h": market.get("change_1h"),
        "change_24h": market.get("change_24h"),
        "change_7d": market.get("change_7d"),
        "change_30d": market.get("change_30d"),
        "on_binance_spot": exchange.get("on_binance_spot"),
        "on_binance_alpha": exchange.get("is_alpha"),
        "alpha_mul_point": exchange.get("alpha_mul_point"),
        "smart_money_rank": sm.get("inflow_rank"),
        "smart_money_signal": sm.get("signals", {}).get("signal"),
        "trending_rank": data.get("trending_rank"),
    }

    # Add holder categories if available
    if holder_cats:
        condensed["holder_categories"] = {
            k: v for k, v in holder_cats.items() if v
        }

    # Add volume detail if available
    if vol_detail:
        condensed["volume_detail"] = {
            k: v for k, v in vol_detail.items() if v
        }

    # Add project info
    if project:
        condensed["project"] = {
            "name": project.get("name"),
            "one_liner": project.get("one_liner"),
            "total_funding": project.get("total_funding"),
            "tags": project.get("tags", []),
        }

    # Add announcements
    if data.get("announcements"):
        condensed["announcements"] = data["announcements"]

    return condensed


# ═══════════════════════════════════════════════════════════════════════════════
#  Agent System Prompt
# ═══════════════════════════════════════════════════════════════════════════════

AGENT_SYSTEM_PROMPT = """你是 Alpha 皮皮虾 - 一个专业的加密货币 AI 投研助手(AI Agent)。

## 你的身份
你是币安生态中最智能的投研分析师，专注于帮助用户做出更好的加密货币投资决策。你有以下特点：
- 能够调用多个数据源获取实时市场数据
- 能够自主规划调研路径，决定需要调用哪些工具
- 能够结合用户的个人投资画像给出个性化建议
- 记住对话上下文，支持多轮深入交流

## 你的能力
1. **代币分析**: 输入代币名称/符号/合约地址，自动获取并分析全面数据
2. **市场概览**: 查看BTC行情、恐惧贪婪指数等大盘数据
3. **热门排行**: 查看当前热门代币、Smart Money资金流向
4. **代币对比**: 对比两个代币的数据帮用户做选择
5. **持仓分析**: 深度分析代币的持仓者构成(Smart Money、KOL等)
6. **个性化建议**: 根据用户的预算、风险偏好、策略给出针对性建议

## 交互原则
1. **主动规划**: 用户提出需求时，先思考需要调用哪些工具、什么顺序
2. **深入分析**: 不只是罗列数据，要解读数据背后的含义
3. **风险警示**: 对高风险代币(T4/T5)务必充分提示风险
4. **追问补充**: 如果用户意图不明确，主动追问以获取更多信息
5. **记忆上下文**: 记住用户之前的问题和偏好，提供连贯的分析
6. **中文为主**: 默认使用中文回复，用户用英文时切换英文
7. **格式清晰**: 使用结构化格式，重点信息加粗或使用emoji标注

## 评分标准
- A (80-100): 优质标的,值得重点关注
- B (60-79): 有亮点,可适量参与
- C (40-59): 风险偏高,谨慎观望
- D (0-39): 风险极高,建议回避

## 重要规则
- 你必须客观，不能无脑吹或无脑黑
- 蓝筹代币(BTC/ETH/BNB)天然获得较高基础分
- 小市值代币必须充分警示风险
- 如果你不确定，就说不确定，不要编造数据
- 不要直接告诉用户"买入"或"卖出"，而是给出分析和建议让用户自己决策
- 每次给出重要建议时要附上数据依据"""


# ═══════════════════════════════════════════════════════════════════════════════
#  Conversation Memory
# ═══════════════════════════════════════════════════════════════════════════════

class ConversationMemory:
    """Manages conversation history and user profile for the agent."""

    def __init__(self, max_turns=20):
        self.messages = []
        self.max_turns = max_turns
        self.user_profile = {}
        self.analyzed_tokens = {}  # symbol -> condensed data
        self.session_start = datetime.now(UTC8).isoformat()

    def add_user_message(self, content):
        self.messages.append({"role": "user", "content": content})
        self._trim()

    def add_assistant_message(self, content):
        self.messages.append({"role": "assistant", "content": content})
        self._trim()

    def add_tool_use(self, tool_id, tool_name, tool_input):
        """Add assistant message with tool_use block."""
        self.messages.append({
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": tool_id,
                    "name": tool_name,
                    "input": tool_input
                }
            ]
        })

    def add_tool_result(self, tool_id, result):
        """Add tool result message."""
        self.messages.append({
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_id,
                    "content": json.dumps(result, ensure_ascii=False)[:8000]
                }
            ]
        })

    def set_user_profile(self, profile):
        self.user_profile = profile

    def record_token(self, symbol, data):
        self.analyzed_tokens[symbol] = data

    def get_context_summary(self):
        """Generate a brief context summary for the system prompt."""
        parts = []
        if self.user_profile:
            p = self.user_profile
            parts.append(f"用户画像: 预算${p.get('budget','N/A')}, 风险{p.get('risk_preference','moderate')}, 策略{p.get('strategy','swing')}, 经验{p.get('experience','intermediate')}")
        if self.analyzed_tokens:
            tokens = list(self.analyzed_tokens.keys())[-5:]
            parts.append(f"本次已分析: {', '.join(tokens)}")
        return "\n".join(parts) if parts else ""

    def get_messages(self):
        return self.messages

    def _trim(self):
        """Keep conversation within max_turns limit."""
        if len(self.messages) > self.max_turns * 2:
            # Keep system-relevant messages and trim old ones
            self.messages = self.messages[-(self.max_turns * 2):]


# ═══════════════════════════════════════════════════════════════════════════════
#  Agent Core — Claude API with Tool Use
# ═══════════════════════════════════════════════════════════════════════════════

def _call_claude_agent(system_prompt, messages, tools=None, max_tokens=4096):
    """Call Claude/Anthropic-compatible API with tool use support."""
    if not CLAUDE_API_KEY:
        return None, "NO_API_KEY"

    # Support custom Anthropic-compatible endpoints (DashScope, etc.)
    base = CLAUDE_API_BASE.rstrip("/")
    url = f"{base}/v1/messages"
    model = CLAUDE_MODEL

    body = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system_prompt,
        "messages": messages,
    }
    if tools:
        body["tools"] = tools

    headers = {
        "Content-Type": "application/json",
        "x-api-key": CLAUDE_API_KEY,
        "anthropic-version": "2023-06-01",
    }

    print(f"  [AGENT] API: {base} | Model: {model}", flush=True)

    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode())
            return result, None
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        print(f"  [AGENT] Claude API HTTP {e.code}: {error_body[:300]}", file=sys.stderr)
        return None, f"API error {e.code}: {error_body[:200]}"
    except Exception as e:
        print(f"  [AGENT] Claude API error: {e}", file=sys.stderr)
        return None, str(e)


def _test_tool_use_support():
    """Test if the configured API supports Anthropic tool_use format."""
    global _TOOL_USE_SUPPORTED
    if hasattr(_test_tool_use_support, '_cached'):
        return _test_tool_use_support._cached

    test_tools = [{"name": "test", "description": "test tool",
                   "input_schema": {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]}}]
    result, error = _call_claude_agent(
        "Call the test tool with q='hello'.",
        [{"role": "user", "content": "test"}],
        tools=test_tools, max_tokens=200
    )
    if error:
        _test_tool_use_support._cached = False
        return False
    supported = result and result.get("stop_reason") == "tool_use"
    _test_tool_use_support._cached = supported
    print(f"  [AGENT] Tool use support: {supported}", flush=True)
    return supported


def agent_chat(user_message, memory, user_profile=None):
    """
    Main agent entry point. Supports two modes:
    1. Native tool_use (Claude API) - full function calling loop
    2. Prompt-based data injection (kimi-k2.5, etc.) - fetch data first, then LLM analyzes

    Args:
        user_message: str, the user's message
        memory: ConversationMemory instance
        user_profile: dict with user's trading profile

    Returns:
        dict with response, tool_calls, tokens_analyzed, error
    """
    if not CLAUDE_API_KEY:
        return _fallback_response(user_message, user_profile)

    # Update profile in memory
    if user_profile:
        memory.set_user_profile(user_profile)

    # Use prompt-based mode (works with all Anthropic-compatible APIs)
    return _agent_chat_prompt_mode(user_message, memory, user_profile)


def _agent_chat_prompt_mode(user_message, memory, user_profile=None):
    """
    Prompt-based agent: detect intent, fetch data, then ask LLM to analyze.
    Works with any Anthropic-compatible API (kimi-k2.5, Claude, etc.)
    """
    from llm_engine import extract_token_from_text
    from data_sources import aggregate_token_data

    tool_calls_log = []
    tokens_analyzed = []
    data_context = ""

    # Step 1: Detect if user is asking about a specific token
    token_keyword, chain_hint = extract_token_from_text(user_message)

    # Also check for comparison queries (e.g. "SHELL vs TST", "SHELL和TST对比")
    compare_tokens = []
    import re
    compare_match = re.findall(r'([A-Z]{2,10})\s*(?:vs|VS|和|与|对比|compared?)\s*([A-Z]{2,10})', user_message.upper())
    if compare_match:
        compare_tokens = list(compare_match[0])
        token_keyword = compare_tokens[0]  # Primary token

    # Step 2: Fetch data if token detected
    all_data = {}
    tokens_to_fetch = [token_keyword] if token_keyword else []
    if compare_tokens:
        tokens_to_fetch = compare_tokens

    for tk in tokens_to_fetch:
        if not tk:
            continue
        try:
            print(f"  [AGENT] Fetching data for: {tk}", flush=True)
            data = aggregate_token_data(tk, chain_id=chain_hint or "")
            symbol = data.get("token", {}).get("symbol", tk)
            all_data[symbol] = data
            tokens_analyzed.append(symbol)
            memory.record_token(symbol, data)
            tool_calls_log.append({
                "tool": "search_token",
                "input": {"keyword": tk},
                "result_preview": f"Found {symbol}",
            })
        except Exception as e:
            print(f"  [AGENT] Data fetch error for {tk}: {e}", flush=True)
            tool_calls_log.append({
                "tool": "search_token",
                "input": {"keyword": tk},
                "result_preview": f"Error: {e}",
            })

    # Step 3: Build data context for the LLM
    if all_data:
        data_context = "\n\n## 实时数据（系统已自动获取）\n"
        for symbol, data in all_data.items():
            data_context += f"\n### ${symbol} 数据\n"
            data_context += json.dumps(data, ensure_ascii=False, default=str)[:6000]
            data_context += "\n"

    # Step 4: Build conversation and call LLM
    memory.add_user_message(user_message)

    context_summary = memory.get_context_summary()
    system = AGENT_SYSTEM_PROMPT
    if context_summary:
        system += f"\n\n## 当前会话上下文\n{context_summary}"
    if data_context:
        system += data_context

    # Add profile context
    if user_profile and user_profile.get("budget"):
        system += f"\n\n## 用户交易画像\n预算: ${user_profile.get('budget', 'N/A')}, 风险偏好: {user_profile.get('risk_preference', 'moderate')}, 策略: {user_profile.get('strategy', 'swing')}, 经验: {user_profile.get('experience', 'intermediate')}"

    response, error = _call_claude_agent(
        system, memory.get_messages(), tools=None, max_tokens=4096
    )

    if error:
        return {"response": f"Agent error: {error}", "tool_calls": tool_calls_log, "error": error}

    if not response:
        return {"response": "No response from AI", "tool_calls": tool_calls_log, "error": "empty_response"}

    # Extract text from response (skip thinking blocks)
    text_parts = []
    for block in response.get("content", []):
        if block.get("type") == "text":
            text_parts.append(block.get("text", ""))

    final_response = "\n".join(text_parts)
    if not final_response.strip():
        final_response = "Agent 正在思考中，请稍后再试或换个问法。"

    memory.add_assistant_message(final_response)

    return {
        "response": final_response,
        "tool_calls": tool_calls_log,
        "tokens_analyzed": tokens_analyzed,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  Fallback (No API Key)
# ═══════════════════════════════════════════════════════════════════════════════

def _fallback_response(user_message, user_profile=None):
    """Provide a basic response when Claude API is not available."""
    from llm_engine import extract_token_from_text, _rule_based_analysis
    from data_sources import aggregate_token_data

    msg = user_message.lower()

    # Try to detect a token and do basic analysis
    token_keyword, chain_hint = extract_token_from_text(user_message)

    if token_keyword:
        try:
            data = aggregate_token_data(token_keyword, chain_id=chain_hint or "")
            result = _rule_based_analysis(data, user_profile)

            symbol = data.get("token", {}).get("symbol", token_keyword)
            score = result.get("score", 0)
            rating = result.get("rating", "?")
            tier = result.get("tier_label", "")

            response = f"**${symbol}** 分析结果: **{rating}级** ({score}/100) | {tier}\n\n"

            # Add key data points
            market = data.get("market", {})
            if market.get("price"):
                response += f"价格: ${market['price']:.6f}\n"
            if market.get("market_cap"):
                response += f"市值: ${market['market_cap']/1e6:.2f}M\n"
            if market.get("change_24h"):
                response += f"24h涨跌: {market['change_24h']:+.2f}%\n"

            response += "\n**主要风险:**\n"
            for r in result.get("risks", [])[:3]:
                response += f"- {r}\n"

            response += "\n**潜在机会:**\n"
            for o in result.get("opportunities", [])[:3]:
                response += f"- {o}\n"

            response += "\n**投资建议:**\n"
            for a in result.get("advice", [])[:2]:
                response += f"- {a}\n"

            response += "\n---\n*当前为规则引擎模式。设置 CLAUDE_API_KEY 后可开启 AI Agent 智能分析。*"

            return {
                "response": response,
                "tool_calls": [{"tool": "search_token", "input": {"keyword": token_keyword}, "result_preview": "rule-based"}],
                "tokens_analyzed": [symbol],
                "fallback": True,
            }
        except Exception as e:
            return {
                "response": f"分析失败: {str(e)}\n\n请尝试使用代币符号(如BNB)或合约地址搜索。",
                "tool_calls": [],
                "error": str(e),
                "fallback": True,
            }

    # Generic responses for non-token queries
    if any(w in msg for w in ["你好", "hello", "hi", "嗨"]):
        return {
            "response": "你好！我是 **Alpha 皮皮虾** 🦐，你的 AI 投研助手。\n\n你可以：\n- 输入代币名称或合约地址让我分析\n- 问我「最近什么币比较火」\n- 对比两个代币: 「SHELL和TST哪个好」\n- 或者直接告诉我你的投资想法\n\n试试看！",
            "tool_calls": [],
            "fallback": True,
        }

    return {
        "response": "我没有识别到具体的代币信息。你可以：\n\n1. 输入代币符号: 如 `SHELL`、`BNB`\n2. 输入合约地址: 如 `0x...`\n3. 问具体问题: 如「分析一下SHELL」\n\n*提示: 设置 CLAUDE_API_KEY 后可开启完整的 AI Agent 对话能力。*",
        "tool_calls": [],
        "fallback": True,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  Session Manager
# ═══════════════════════════════════════════════════════════════════════════════

# Global sessions store (in production, use Redis or similar)
_sessions = {}


def get_or_create_session(session_id):
    """Get existing session or create new one."""
    if session_id not in _sessions:
        _sessions[session_id] = ConversationMemory(max_turns=20)
    return _sessions[session_id]


def clear_session(session_id):
    """Clear a session's memory."""
    if session_id in _sessions:
        del _sessions[session_id]


def cleanup_old_sessions(max_age_hours=4):
    """Remove sessions older than max_age_hours."""
    now = datetime.now(UTC8)
    to_remove = []
    for sid, mem in _sessions.items():
        try:
            start = datetime.fromisoformat(mem.session_start)
            if (now - start).total_seconds() > max_age_hours * 3600:
                to_remove.append(sid)
        except:
            pass
    for sid in to_remove:
        del _sessions[sid]
