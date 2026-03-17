#!/usr/bin/env python3
"""
Alpha Token Scout v2.0 - 新币投研助手
Tier-aware scoring engine with risk labels and personalized advice.
"""

import argparse
import json
import sys
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

UTC8 = timezone(timedelta(hours=8))

HEADERS_V1 = {"Accept-Encoding": "identity", "User-Agent": "binance-web3/1.0 (Skill)"}
HEADERS_V2 = {"Accept-Encoding": "identity", "User-Agent": "binance-web3/2.0 (Skill)", "Content-Type": "application/json"}
HEADERS_ALPHA = {"Accept-Encoding": "identity", "User-Agent": "binance-alpha/1.0.0 (Skill)"}

BASE = "https://web3.binance.com/bapi/defi"
ALPHA_BASE = "https://www.binance.com/bapi/defi/v1/public"

CHAIN_NAMES = {"56": "BSC", "8453": "Base", "CT_501": "Solana", "1": "Ethereum"}
CHAIN_PLATFORMS = {"56": "bsc", "8453": "base", "CT_501": "solana", "1": "ethereum"}


# ─── Utilities ───────────────────────────────────────────────────────────────

def api_get(url, headers=None, timeout=15):
    h = headers or HEADERS_V1
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [WARN] GET failed: {e}", file=sys.stderr)
        return None


def api_post(url, body, headers=None, timeout=15):
    h = headers or HEADERS_V2
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [WARN] POST failed: {e}", file=sys.stderr)
        return None


def safe_float(val, default=0.0):
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def safe_int(val, default=0):
    try:
        return int(float(val)) if val is not None else default
    except (ValueError, TypeError):
        return default


def format_usd(val):
    if val >= 1e9:
        return f"${val/1e9:.2f}B"
    if val >= 1e6:
        return f"${val/1e6:.2f}M"
    if val >= 1e3:
        return f"${val/1e3:.0f}K"
    return f"${val:.2f}"


def format_price(val):
    if val == 0:
        return "$0"
    if val >= 1:
        return f"${val:,.2f}"
    return f"${val:.8f}".rstrip("0")


# ─── Data Collection ─────────────────────────────────────────────────────────

def search_token(keyword, preferred_chain=""):
    params = urllib.parse.urlencode({
        "keyword": keyword,
        "chainIds": preferred_chain or "56,8453,CT_501,1",
        "orderBy": "volume_24h_usd",
    })
    url = f"{BASE}/v5/public/wallet-direct/buw/wallet/market/token/search?{params}"
    resp = api_get(url)
    if not resp or not resp.get("data"):
        return None
    tokens = resp["data"]
    if isinstance(tokens, dict):
        tokens = tokens.get("tokens", [])
    if not isinstance(tokens, list) or not tokens:
        return None
    keyword_upper = keyword.upper()
    exact_matches = [t for t in tokens if (t.get("symbol") or "").upper() == keyword_upper]
    candidates = exact_matches if exact_matches else tokens
    if preferred_chain:
        chain_matches = [t for t in candidates if str(t.get("chainId", "")) == preferred_chain]
        if chain_matches:
            candidates = chain_matches
    candidates.sort(key=lambda t: safe_float(t.get("marketCap")), reverse=True)
    return candidates[0]


def get_btc_price():
    try:
        url = "https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            d = json.loads(resp.read().decode())
            return {"price": safe_float(d.get("lastPrice")), "change_24h": safe_float(d.get("priceChangePercent"))}
    except:
        return {"price": 0, "change_24h": 0}


def get_fear_greed():
    try:
        url = "https://api.alternative.me/fng/?limit=1"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            item = data["data"][0]
            return {"value": int(item["value"]), "classification": item["value_classification"]}
    except:
        return {"value": 50, "classification": "Neutral"}


def get_smart_money_inflow(chain_id="56"):
    url = f"{BASE}/v1/public/wallet-direct/tracker/wallet/token/inflow/rank/query"
    return api_post(url, {"chainId": chain_id, "period": "24h", "tagType": 2, "page": 1, "size": 50})


def get_token_metadata(chain_id, address):
    params = urllib.parse.urlencode({"chainId": chain_id, "contractAddress": address})
    url = f"{BASE}/v1/public/wallet-direct/buw/wallet/dex/market/token/meta/info?{params}"
    return api_get(url)


def get_token_dynamic(chain_id, address):
    params = urllib.parse.urlencode({"chainId": chain_id, "contractAddress": address})
    url = f"{BASE}/v4/public/wallet-direct/buw/wallet/market/token/dynamic/info?{params}"
    return api_get(url)


def get_unified_rank(rank_type, chain_id="", size=100):
    url = f"{BASE}/v1/public/wallet-direct/buw/wallet/market/token/pulse/unified/rank/list"
    return api_post(url, {"rankType": rank_type, "chainId": chain_id, "page": 1, "size": size})


def get_smart_money_signals(chain_id="56"):
    url = f"{BASE}/v1/public/wallet-direct/buw/wallet/web/signal/smart-money"
    headers = {**HEADERS_V1, "Content-Type": "application/json"}
    return api_post(url, {"chainId": chain_id, "page": 1, "pageSize": 100, "smartSignalType": ""}, headers=headers)


def get_alpha_token_list():
    url = f"{ALPHA_BASE}/wallet-direct/buw/wallet/cex/alpha/all/token/list"
    return api_get(url, headers=HEADERS_ALPHA)


def find_alpha_token(alpha_list_resp, keyword):
    if not alpha_list_resp or not alpha_list_resp.get("data"):
        return None
    tokens = alpha_list_resp["data"]
    if not isinstance(tokens, list):
        return None
    kw = keyword.strip().lower()
    if kw.startswith("0x") or len(kw) > 20:
        for t in tokens:
            if (t.get("contractAddress") or "").lower() == kw:
                return t
    for t in tokens:
        if (t.get("symbol") or "").lower() == kw:
            return t
    for t in tokens:
        if (t.get("name") or "").lower() == kw:
            return t
    return None


def get_binance_spot_ticker(symbol):
    """Get ticker from Binance spot market to detect CEX listing."""
    pair = f"{symbol.upper()}USDT"
    try:
        url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={pair}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=8) as resp:
            d = json.loads(resp.read().decode())
            return {
                "price": safe_float(d.get("lastPrice")),
                "change_24h": safe_float(d.get("priceChangePercent")),
                "volume_usd": safe_float(d.get("quoteVolume")),
                "high_24h": safe_float(d.get("highPrice")),
                "low_24h": safe_float(d.get("lowPrice")),
                "trades_24h": safe_int(d.get("count")),
                "on_spot": True,
            }
    except:
        return None


def _extract_list(data):
    if not data or not data.get("data"):
        return []
    d = data["data"]
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        return d.get("tokens") or d.get("list") or d.get("data") or []
    return []


def find_in_rank(rank_data, target_address):
    tokens = _extract_list(rank_data)
    target = target_address.lower()
    for i, item in enumerate(tokens):
        if isinstance(item, dict) and (item.get("contractAddress") or "").lower() == target:
            return i
    return -1


def find_symbol_in_rank(rank_data, target_symbol):
    tokens = _extract_list(rank_data)
    target = target_symbol.upper()
    for i, item in enumerate(tokens):
        if isinstance(item, dict) and (item.get("symbol") or item.get("ticker") or "").upper() == target:
            return i
    return -1


# ─── Token Tier Classification ──────────────────────────────────────────────

T1_SYMBOLS = {
    "BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "AVAX", "DOT",
    "MATIC", "POL", "LINK", "UNI", "LTC", "SHIB", "TRX", "NEAR", "ATOM",
    "FIL", "APT", "SUI", "ARB", "OP", "IMX", "INJ", "SEI", "TIA",
    "RENDER", "FET", "TAO", "GRT", "AAVE", "MKR", "CRV", "TON",
    "PEPE", "WIF", "BONK", "FLOKI", "HBAR", "VET", "ALGO", "ICP",
    "STX", "ETC", "BCH", "XLM", "EOS", "KAVA", "DYDX",
}

T2_SYMBOLS = {
    "CAKE", "JUP", "PENDLE", "ETHFI", "ENA", "W", "STRK", "ZK",
    "PYTH", "JTO", "ONDO", "EIGEN", "PIXEL", "PORTAL", "ACE", "XAI",
    "ALT", "DYM", "MANTA", "NFP", "BOME", "POPCAT", "MEW", "TURBO",
    "ORDI", "NEIRO", "DOGS", "HMSTR", "CATI", "BANANA", "HOOK",
    "EDU", "ID", "CYBER", "ARKM", "BLUR",
}

TIER_LABELS = {
    "T1": "主流蓝筹", "T2": "成熟项目", "T3": "Alpha热门",
    "T4": "小市值", "T5": "微市值/高风险",
}


def detect_tier(symbol, mcap, alpha_token, spot_ticker=None):
    sym = symbol.upper()
    on_spot = spot_ticker is not None
    if sym in T1_SYMBOLS or mcap >= 10_000_000_000:
        return "T1"
    if sym in T2_SYMBOLS or mcap >= 500_000_000 or (on_spot and mcap >= 50_000_000):
        return "T2"
    if alpha_token and mcap >= 5_000_000:
        return "T3"
    if alpha_token or mcap >= 1_000_000:
        return "T4"
    return "T5"


# ─── Metrics Extraction ─────────────────────────────────────────────────────

def extract_metrics(dynamic_data, search_data, alpha_token, spot_ticker=None):
    """Extract unified market metrics from all data sources."""
    d = {}
    if dynamic_data and dynamic_data.get("data") and isinstance(dynamic_data["data"], dict):
        d = dynamic_data["data"]

    price = safe_float(d.get("price") or search_data.get("price"))
    mcap = safe_float(d.get("marketCap") or search_data.get("marketCap"))
    fdv = safe_float(d.get("fdv") or mcap)
    volume = safe_float(d.get("volume24h") or search_data.get("volume24h"))
    holders = safe_int(d.get("holders") or search_data.get("holders"))
    top10 = safe_float(d.get("top10HoldersPercentage") or search_data.get("holdersTop10Percent"))
    liquidity = safe_float(d.get("liquidity") or search_data.get("liquidity"))
    change_24h = safe_float(d.get("percentChange24h") or search_data.get("percentChange24h"))
    total_supply = 0
    circulating_supply = 0
    price_high_24h = 0
    price_low_24h = 0
    trade_count_24h = 0
    mul_point = 1

    if alpha_token:
        price = safe_float(alpha_token.get("price")) or price
        mcap = safe_float(alpha_token.get("marketCap")) or mcap
        fdv = safe_float(alpha_token.get("fdv")) or fdv
        volume = safe_float(alpha_token.get("volume24h")) or volume
        liquidity = safe_float(alpha_token.get("liquidity")) or liquidity
        holders = safe_int(alpha_token.get("holders")) or holders
        change_24h = safe_float(alpha_token.get("percentChange24h")) or change_24h
        total_supply = safe_float(alpha_token.get("totalSupply"))
        circulating_supply = safe_float(alpha_token.get("circulatingSupply"))
        price_high_24h = safe_float(alpha_token.get("priceHigh24h"))
        price_low_24h = safe_float(alpha_token.get("priceLow24h"))
        trade_count_24h = safe_int(alpha_token.get("count24h"))
        mul_point = safe_int(alpha_token.get("mulPoint"), 1)

    if spot_ticker:
        price = spot_ticker.get("price") or price
        change_24h = spot_ticker.get("change_24h") or change_24h
        volume = max(volume, spot_ticker.get("volume_usd", 0))
        price_high_24h = spot_ticker.get("high_24h") or price_high_24h
        price_low_24h = spot_ticker.get("low_24h") or price_low_24h
        trade_count_24h = max(trade_count_24h, spot_ticker.get("trades_24h", 0))

    return {
        "price": price, "mcap": mcap, "fdv": fdv, "volume": volume,
        "holders": holders, "top10_pct": top10, "liquidity": liquidity,
        "change_24h": change_24h,
        "total_supply": total_supply, "circulating_supply": circulating_supply,
        "price_high_24h": price_high_24h, "price_low_24h": price_low_24h,
        "trade_count_24h": trade_count_24h, "mul_point": mul_point,
    }


# ─── Scoring Engine v2 ──────────────────────────────────────────────────────

def _score_macro(btc, fng, smart_money_data, token_symbol):
    score = 0
    details = []

    bc = btc.get("change_24h", 0)
    s = 5 if bc > 3 else (3 if bc > 0 else (1 if bc > -3 else 0))
    score += s
    details.append(f"BTC 24h: {bc:+.1f}% → +{s}")

    fv = fng.get("value", 50)
    fc = fng.get("classification", "?")
    s = 5 if 55 <= fv <= 75 else (3 if 45 <= fv <= 55 else (1 if 25 <= fv < 45 else 0))
    score += s
    details.append(f"恐慌贪婪: {fv} ({fc}) → +{s}")

    pos = find_symbol_in_rank(smart_money_data, token_symbol)
    s = 5 if 0 <= pos < 20 else (3 if 0 <= pos < 50 else 0)
    score += s
    details.append(f"Smart Money流入: {'#' + str(pos + 1) if pos >= 0 else '未上榜'} → +{s}")

    return score, details, pos


def _score_market_t1t2(m, spot_ticker):
    """Market scoring for established tokens (T1/T2). Max 20."""
    score = 0
    details = []
    vol = m["volume"]

    # Volume (0-7)
    s = 7 if vol > 100_000_000 else (5 if vol > 10_000_000 else (3 if vol > 1_000_000 else 1))
    score += s
    details.append(f"交易量: {s}/7 ({format_usd(vol)})")

    # Liquidity (0-7)
    liq = m["liquidity"]
    on_spot = spot_ticker is not None
    if liq > 10_000_000:
        s = 7
    elif liq > 1_000_000:
        s = 5
    elif on_spot:
        s = 6
        liq = 0  # show as CEX
    elif liq > 100_000:
        s = 3
    else:
        s = 1
    score += s
    details.append(f"流动性: {s}/7 ({format_usd(liq) if liq > 0 else '币安现货'})")

    # Momentum (0-6)
    chg = m["change_24h"]
    if -5 <= chg <= 10:
        s = 6
    elif -10 <= chg < -5 or 10 < chg <= 20:
        s = 4
    elif chg > 20:
        s = 3
    else:
        s = 2
    score += s
    details.append(f"价格趋势: {s}/6 (24h: {chg:+.1f}%)")

    return score, details


def _score_market_alpha(m, signals_data, funding_info, token_addr, token_sym, tier):
    """Market scoring for Alpha/small-cap tokens (T3-T5). Max 30."""
    score = 0
    details = []
    risks = []
    opps = []

    # Circulation (0-6)
    circ = 0
    if funding_info and "circulation_pct" in funding_info:
        circ = funding_info["circulation_pct"]
    elif m.get("total_supply", 0) > 0 and m.get("circulating_supply", 0) > 0:
        circ = (m["circulating_supply"] / m["total_supply"]) * 100
    if circ > 0:
        s = 6 if 10 <= circ <= 20 else (4 if 20 < circ <= 40 else (3 if circ < 10 else 1))
        if circ < 10:
            risks.append(f"流通率仅{circ:.1f}%，流通量极低")
        elif circ > 50:
            risks.append(f"流通率{circ:.1f}%，解锁抛压风险高")
        details.append(f"流通率: {s}/6 ({circ:.1f}%)")
    else:
        s = 0
        details.append(f"流通率: 0/6 (无数据)")
    score += s

    # FDV (0-6)
    fdv_val = m["fdv"] if m["fdv"] > 0 else m["mcap"]
    if tier == "T5" and fdv_val < 500_000:
        s = 0
        risks.append(f"FDV仅{format_usd(fdv_val)}，极高归零风险")
    elif fdv_val > 0:
        s = 6 if fdv_val < 50_000_000 else (4 if fdv_val < 200_000_000 else (2 if fdv_val < 1_000_000_000 else 1))
        if fdv_val < 50_000_000:
            opps.append(f"FDV {format_usd(fdv_val)}，上升空间充足")
    else:
        s = 0
    details.append(f"FDV: {s}/6 ({format_usd(fdv_val)})")
    score += s

    # Liquidity (0-6)
    liq = m["liquidity"]
    if liq > 500_000:
        s = 6
    elif liq > 100_000:
        s = 4
    elif liq > 10_000:
        s = 2
        risks.append(f"流动性仅{format_usd(liq)}，大额交易滑点大")
    else:
        s = 0
        if liq > 0:
            risks.append(f"流动性极低({format_usd(liq)})，交易风险极大")
        else:
            risks.append("无流动性数据，交易风险未知")
    details.append(f"流动性: {s}/6 ({format_usd(liq)})")
    score += s

    # Price vs institutional cost (0-6)
    s = 0
    if funding_info and "inst_cost" in funding_info and m["price"] > 0:
        cost = funding_info["inst_cost"]
        ratio = m["price"] / cost if cost > 0 else 999
        if ratio < 1:
            s = 6
            opps.append(f"当前价低于机构成本(折价{(1 - ratio) * 100:.0f}%)")
        elif ratio < 2:
            s = 4
        elif ratio < 5:
            s = 2
        else:
            s = 0
            risks.append(f"价格已是机构成本{ratio:.1f}x，获利盘抛压")
        details.append(f"价格/机构成本: {s}/6 ({ratio:.1f}x)")
    else:
        details.append(f"价格/机构成本: 0/6 (无数据)")
    score += s

    # Smart money signals (0-6)
    s = 0
    buy_count = 0
    sell_found = False
    if signals_data and signals_data.get("data"):
        sig_list = signals_data["data"]
        if isinstance(sig_list, dict):
            sig_list = sig_list.get("list") or sig_list.get("data") or []
        if isinstance(sig_list, list):
            for sig in sig_list:
                sig_addr = (sig.get("contractAddress") or "").lower()
                sig_sym = (sig.get("ticker") or sig.get("symbol") or "").upper()
                if sig_addr == token_addr.lower() or sig_sym == token_sym.upper():
                    direction = (sig.get("direction") or "").lower()
                    if direction == "buy":
                        buy_count += safe_int(sig.get("smartMoneyCount"), 1)
                    elif direction == "sell":
                        sell_found = True
    if sell_found:
        s = 0
        risks.append("Smart Money检测到卖出信号")
    elif buy_count >= 3:
        s = 6
        opps.append(f"Smart Money {buy_count}个地址买入")
    elif buy_count >= 1:
        s = 4
    else:
        s = 0
    sig_desc = "卖出" if sell_found else (f"{buy_count}个买入" if buy_count else "无信号")
    details.append(f"Smart Money: {s}/6 ({sig_desc})")
    score += s

    return score, details, risks, opps


def _score_fund_t1t2(m, spot_ticker, trending_data, token_addr, token_sym):
    """Fundamentals for established tokens. Max 15."""
    score = 0
    details = []

    # On Binance spot (0-5)
    s = 5 if spot_ticker else 2
    score += s
    details.append(f"币安上架: {s}/5 ({'现货交易' if spot_ticker else '仅DEX'})")

    # Community scale (0-5)
    h = m["holders"]
    s = 5 if h > 100_000 else (4 if h > 10_000 else (2 if h > 0 else 1))
    score += s
    details.append(f"社区规模: {s}/5 ({'持有人: ' + f'{h:,}' if h > 0 else '数据缺失'})")

    # Trending (0-5)
    pos = find_in_rank(trending_data, token_addr)
    if pos < 0:
        pos = find_symbol_in_rank(trending_data, token_sym)
    s = 5 if 0 <= pos < 10 else (3 if 0 <= pos < 50 else 1)
    score += s
    details.append(f"热度排名: {s}/5 ({'#' + str(pos + 1) if pos >= 0 else '未上榜'})")

    return score, details


def _score_fund_alpha(m, trending_data, alpha_token, funding_info, search_data,
                      token_addr, token_sym):
    """Fundamentals for Alpha/small tokens. Max 25."""
    score = 0
    details = []
    risks = []
    opps = []

    # Funding (0-8)
    s = 0
    if funding_info:
        amount = funding_info.get("total_raised_usd", 0)
        top_vc = funding_info.get("top_vc", False)
        s = 8 if (amount >= 10_000_000 and top_vc) else (6 if amount >= 5_000_000 else (3 if amount >= 1_000_000 else 1))
        desc = f"${amount / 1e6:.1f}M" + (" + 知名VC" if top_vc else "")
        if amount >= 5_000_000:
            opps.append(f"融资${amount / 1e6:.0f}M，资金实力强")
    else:
        desc = "无数据"
    details.append(f"融资背景: {s}/8 ({desc})")
    score += s

    # Trending (0-5)
    pos = find_in_rank(trending_data, token_addr)
    if pos < 0:
        pos = find_symbol_in_rank(trending_data, token_sym)
    s = 5 if 0 <= pos < 10 else (4 if 0 <= pos < 30 else (2 if 0 <= pos < 100 else 0))
    if 0 <= pos < 10:
        opps.append(f"热门榜Top{pos + 1}，赛道关注度高")
    details.append(f"赛道热度: {s}/5 ({'#' + str(pos + 1) if pos >= 0 else '未上榜'})")
    score += s

    # Token distribution (0-5)
    s = 0
    if funding_info and "team_pct" in funding_info:
        team = funding_info["team_pct"]
        community = funding_info.get("community_pct", 0)
        s = 5 if (team <= 15 and community >= 40) else (3 if (team <= 25 and community >= 30) else 1)
        if team > 25:
            risks.append(f"团队持仓{team}%，占比偏高")
        details.append(f"代币分配: {s}/5 (团队{team}%, 社区{community}%)")
    else:
        details.append(f"代币分配: 0/5 (无数据)")
    score += s

    # Community (0-4)
    h = m["holders"]
    s = 4 if h > 50_000 else (3 if h > 10_000 else (2 if h > 1_000 else (1 if h > 0 else 0)))
    details.append(f"社区热度: {s}/4 ({'持有人: ' + f'{h:,}' if h > 0 else '无数据'})")
    score += s

    # Alpha listing (0-3)
    if alpha_token:
        s = 3
        mul = safe_int(alpha_token.get("mulPoint"), 1)
        listing_str = ""
        ts = alpha_token.get("listingTime")
        if ts:
            listing_str = f", 上线: {datetime.fromtimestamp(ts / 1000, tz=UTC8).strftime('%m/%d %H:%M')}"
        if mul >= 3:
            opps.append(f"Alpha {mul}x积分，积分收益可观")
        details.append(f"Alpha上架: {s}/3 ({mul}x积分{listing_str})")
    else:
        s = 0
        details.append(f"Alpha上架: 0/3 (未上架)")
    score += s

    return score, details, risks, opps


def score_token(tier, metrics, btc, fng, smart_money_data, trending_data,
                signals_data, alpha_token, spot_ticker, funding_info,
                token_addr, token_sym, search_data=None):
    """
    Tier-aware scoring engine.
    Returns (total, breakdown, risks, opportunities)
    """
    m = metrics
    all_risks = []
    all_opps = []

    # Tier base
    base = {"T1": 60, "T2": 45, "T3": 20, "T4": 10, "T5": 0}[tier]

    # 1. Macro (0-15)
    macro_s, macro_d, sm_pos = _score_macro(btc, fng, smart_money_data, token_sym)
    if 0 <= sm_pos < 20:
        all_opps.append(f"Smart Money资金流入Top{sm_pos + 1}")

    # 2. Market (tier-specific)
    if tier in ("T1", "T2"):
        mkt_s, mkt_d = _score_market_t1t2(m, spot_ticker)
        mkt_max = 20
    else:
        mkt_s, mkt_d, m_risks, m_opps = _score_market_alpha(
            m, signals_data, funding_info, token_addr, token_sym, tier)
        mkt_max = 30
        all_risks.extend(m_risks)
        all_opps.extend(m_opps)

    # 3. Fundamentals (tier-specific)
    if tier in ("T1", "T2"):
        fund_s, fund_d = _score_fund_t1t2(m, spot_ticker, trending_data, token_addr, token_sym)
        fund_max = 15
        if spot_ticker:
            all_opps.append("已上币安现货，流动性有保障")
    else:
        fund_s, fund_d, f_risks, f_opps = _score_fund_alpha(
            m, trending_data, alpha_token, funding_info, search_data,
            token_addr, token_sym)
        fund_max = 25
        all_risks.extend(f_risks)
        all_opps.extend(f_opps)

    # 4. Risk penalties
    penalty = 0
    if m.get("top10_pct", 0) > 90 and tier not in ("T1", "T2"):
        penalty += 5
        all_risks.append(f"Top10持仓{m['top10_pct']:.1f}%，代币高度集中")
    elif m.get("top10_pct", 0) > 70 and tier in ("T4", "T5"):
        penalty += 3
        all_risks.append(f"Top10持仓{m['top10_pct']:.1f}%，集中度偏高")

    if m["mcap"] > 0 and m["mcap"] < 100_000 and tier == "T5":
        penalty += 8
        all_risks.append("市值<$100K，极高归零风险")

    if m["mcap"] > 0 and m["volume"] > 0 and m["volume"] / m["mcap"] > 5:
        penalty += 3
        all_risks.append("交易量/市值>500%，投机情绪极度过热")

    # Momentum risks/opps for T3-T5
    if tier not in ("T1", "T2"):
        chg = m["change_24h"]
        if chg > 50:
            all_risks.append(f"24h涨幅{chg:+.1f}%，追高风险极大")
            penalty += 2
        elif chg < -30:
            all_risks.append(f"24h跌幅{chg:.1f}%，恐慌性下跌")
            penalty += 2

    total = max(0, min(100, base + macro_s + mkt_s + fund_s - penalty))

    breakdown = {
        "tier": {"name": tier, "label": TIER_LABELS[tier], "base": base},
        "macro": {"score": macro_s, "max": 15, "details": macro_d},
        "market": {"score": mkt_s, "max": mkt_max, "details": mkt_d},
        "fundamentals": {"score": fund_s, "max": fund_max, "details": fund_d},
        "penalty": penalty,
    }

    return total, breakdown, all_risks, all_opps


def get_rating(total):
    if total >= 80:
        return "A"
    elif total >= 60:
        return "B"
    elif total >= 40:
        return "C"
    return "D"


# ─── Personalized Advice ────────────────────────────────────────────────────

def personalized_advice(total, rating, tier, metrics, risks, opps,
                        user_profile=None):
    """Generate advice based on score + user profile."""
    m = metrics
    advice_lines = []

    # Base rating advice
    rating_advice = {
        "A": "综合评价优秀，值得重点关注",
        "B": "有一定亮点，可考虑适量参与",
        "C": "风险偏高，建议谨慎观望",
        "D": "风险极高，不建议参与",
    }
    advice_lines.append(rating_advice[rating])

    # Tier context
    tier_context = {
        "T1": "作为主流蓝筹代币，长期持有风险相对可控",
        "T2": "成熟项目代币，基本面有支撑但需关注市场周期",
        "T3": "Alpha热门代币，有一定市场验证，仍需关注波动风险",
        "T4": "小市值代币，波动剧烈，注意仓位控制",
        "T5": "微市值代币，随时可能归零，仅适合极高风险偏好者",
    }
    advice_lines.append(tier_context[tier])

    # User-specific advice
    if user_profile:
        budget = user_profile.get("budget", 0)
        risk_pref = user_profile.get("risk_preference", "moderate")
        strategy = user_profile.get("strategy", "swing")

        # Risk mismatch warning
        if risk_pref == "conservative" and tier in ("T4", "T5"):
            advice_lines.append("!! 该代币风险等级远超您的保守偏好，强烈建议回避")
        elif risk_pref == "conservative" and tier == "T3" and rating in ("C", "D"):
            advice_lines.append("!! 该代币评分偏低，不符合您的保守风格")
        elif risk_pref == "aggressive" and tier in ("T1", "T2") and rating == "A":
            advice_lines.append("符合您的风险偏好，可作为底仓配置")

        # Budget advice
        if budget > 0 and m["liquidity"] > 0:
            safe_size = m["liquidity"] * 0.02
            if budget > safe_size:
                advice_lines.append(
                    f"建议投入不超过 {format_usd(safe_size)} (流动性的2%)，"
                    f"您的预算 {format_usd(budget)} 可能产生较大滑点")
            elif budget > 0:
                advice_lines.append(f"您的预算 {format_usd(budget)} 在安全交易范围内")

        # Strategy-specific
        if strategy == "short" and tier in ("T1", "T2"):
            advice_lines.append("主流币短线波动较小，短线收益预期需适当降低")
        elif strategy == "long" and tier in ("T4", "T5"):
            advice_lines.append("小市值代币长线持有风险极大，建议设定严格止损")
        elif strategy == "swing":
            if m["price_high_24h"] > 0 and m["price_low_24h"] > 0 and m["price"] > 0:
                amplitude = (m["price_high_24h"] - m["price_low_24h"]) / m["price"] * 100
                if amplitude > 20:
                    advice_lines.append(
                        f"24h振幅{amplitude:.1f}%，波段操作空间充足，"
                        f"参考区间: {format_price(m['price_low_24h'])} - {format_price(m['price_high_24h'])}")

    return advice_lines


# ─── Report Generator ────────────────────────────────────────────────────────

def generate_report(token_info, btc, fng, total, rating, breakdown, risks, opps,
                    metrics, metadata, alpha_token, advice_lines):
    symbol = token_info.get("symbol", "???")
    name = token_info.get("name", symbol)
    chain_id = str(token_info.get("chainId", ""))
    address = token_info.get("contractAddress", "")
    m = metrics
    tier_info = breakdown["tier"]

    links = token_info.get("links") or []
    twitter = website = ""
    for link in links:
        if isinstance(link, dict):
            label = link.get("label", "")
            url = link.get("link", "")
            if label in ("x", "twitter") and not twitter:
                twitter = url
            elif label == "website" and not website:
                website = url

    desc_text = ""
    if metadata and metadata.get("data") and isinstance(metadata["data"], dict):
        desc_text = (metadata["data"].get("description") or "")[:300]

    chain_name = CHAIN_NAMES.get(chain_id, chain_id)
    now = datetime.now(UTC8).strftime("%Y-%m-%d %H:%M")
    bar_len = 20
    filled = int(total / 100 * bar_len)
    bar = "#" * filled + "-" * (bar_len - filled)

    L = []
    L.append("")
    L.append("=" * 56)
    L.append("   Alpha Token Scout v2.0")
    L.append("=" * 56)
    L.append("")
    L.append(f"  ${symbol} ({name})  [{tier_info['name']}] {tier_info['label']}")
    if twitter:
        L.append(f"  Twitter: {twitter}")
    if website:
        L.append(f"  Website: {website}")
    L.append(f"  Chain: {chain_name} | Contract: {address}")

    L.append("")
    L.append("-" * 56)
    L.append("  [宏观环境]")
    L.append(f"  BTC: ${btc['price']:,.0f} (24h: {btc['change_24h']:+.1f}%)")
    L.append(f"  恐慌贪婪: {fng['value']} ({fng['classification']})")

    L.append("")
    L.append("-" * 56)
    L.append("  [市场数据]")
    L.append(f"  价格: {format_price(m['price'])}  (24h: {m['change_24h']:+.1f}%)")
    if m.get("price_high_24h") and m.get("price_low_24h"):
        L.append(f"  24h 高/低: {format_price(m['price_high_24h'])} / {format_price(m['price_low_24h'])}")
    L.append(f"  市值: {format_usd(m['mcap'])}  |  FDV: {format_usd(m['fdv'])}")
    L.append(f"  流动性: {format_usd(m['liquidity'])}  |  24h量: {format_usd(m['volume'])}")
    if m.get("trade_count_24h", 0) > 0:
        L.append(f"  24h交易笔数: {m['trade_count_24h']:,}")
    if m.get("total_supply", 0) > 0:
        circ_pct = (m["circulating_supply"] / m["total_supply"] * 100) if m.get("circulating_supply") else 0
        L.append(f"  总量: {m['total_supply']:,.0f}  |  流通: {m['circulating_supply']:,.0f} ({circ_pct:.1f}%)")
    if m["holders"] > 0:
        L.append(f"  持有人: {m['holders']:,}" + (f"  |  Top10: {m['top10_pct']:.1f}%" if m["top10_pct"] > 0 else ""))
    if m.get("mul_point", 1) > 1:
        L.append(f"  Alpha积分: {m['mul_point']}x")

    if desc_text:
        L.append("")
        L.append("-" * 56)
        L.append("  [项目简介]")
        L.append(f"  {desc_text}")

    L.append("")
    L.append("-" * 56)
    L.append("  [评分明细]")
    L.append(f"  基础分 [{tier_info['name']}]: {tier_info['base']}")
    L.append("")
    for section in ("macro", "market", "fundamentals"):
        b = breakdown[section]
        section_names = {"macro": "宏观环境", "market": "市场数据", "fundamentals": "项目基本面"}
        L.append(f"  {section_names[section]} [{b['score']}/{b['max']}]")
        for d in b["details"]:
            L.append(f"    {d}")
        L.append("")
    if breakdown["penalty"] > 0:
        L.append(f"  风险扣分: -{breakdown['penalty']}")
        L.append("")

    if opps:
        L.append("  [利好因素]")
        for i, o in enumerate(opps[:5], 1):
            L.append(f"    {i}. {o}")
        L.append("")

    if risks:
        L.append("  [风险因素]")
        for i, r in enumerate(risks[:5], 1):
            L.append(f"    {i}. {r}")
        L.append("")

    L.append("=" * 56)
    L.append(f"  综合评级: {rating} 级  [{total}/100]")
    L.append(f"  [{bar}] {total}%")
    L.append("=" * 56)
    L.append("")
    for line in advice_lines:
        L.append(f"  {line}")
    L.append("")
    L.append(f"  报告时间: {now} (UTC+8)")
    L.append("  数据来源: Binance API, Binance Skills Hub, Alternative.me")
    L.append("  免责声明: 本报告仅供参考，不构成投资建议。")
    L.append("")

    return "\n".join(L)


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Alpha Token Scout v2.0 - 新币投研助手",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python token_research.py BNB
  python token_research.py PEPE --chain 56
  python token_research.py UP --funding '{"total_raised_usd":13330000,"inst_cost":0.06}'
        """,
    )
    parser.add_argument("token", help="Token name, symbol, or contract address")
    parser.add_argument("--chain", default="", help="Chain ID (56=BSC, 8453=Base, CT_501=Solana)")
    parser.add_argument("--funding", default="", help="JSON with funding info")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    print(f"\n  Alpha Token Scout v2.0")
    print(f"  Analyzing: {args.token}")
    print(f"  {'─' * 40}\n")

    funding_info = None
    if args.funding:
        try:
            funding_info = json.loads(args.funding)
        except json.JSONDecodeError:
            print("  [WARN] Invalid --funding JSON")

    # Step 1: Search token
    print("  [1/7] Searching token...", end="", flush=True)
    token = search_token(args.token, args.chain)
    if not token:
        print(f"\n  ERROR: '{args.token}' not found.")
        sys.exit(1)
    symbol = token.get("symbol", "???")
    name = token.get("name", symbol)
    chain_id = str(token.get("chainId", "56"))
    address = token.get("contractAddress", "")
    print(f" ${symbol} ({name}) on {CHAIN_NAMES.get(chain_id, chain_id)}")

    # Step 2: Alpha + Binance Spot
    print("  [2/7] Alpha & spot check...", end="", flush=True)
    alpha_list = get_alpha_token_list()
    alpha_token = find_alpha_token(alpha_list, args.token) or find_alpha_token(alpha_list, address)
    spot_ticker = get_binance_spot_ticker(symbol)
    if alpha_token:
        print(f" Alpha({alpha_token.get('mulPoint', 1)}x)", end="")
    if spot_ticker:
        print(f" Spot(${spot_ticker['price']:,.2f})", end="")
    print(" done")

    # Step 3: Macro
    print("  [3/7] Macro data...", end="", flush=True)
    btc = get_btc_price()
    fng = get_fear_greed()
    smart_money = get_smart_money_inflow(chain_id)
    print(" done")

    # Step 4: Project data
    print("  [4/7] Project data...", end="", flush=True)
    metadata = get_token_metadata(chain_id, address)
    trending = get_unified_rank(10, chain_id)
    print(" done")

    # Step 5: Market data
    print("  [5/7] Market data...", end="", flush=True)
    dynamic = get_token_dynamic(chain_id, address)
    signals = get_smart_money_signals(chain_id)
    print(" done")

    # Step 6: Extract metrics & classify
    print("  [6/7] Scoring...", end="", flush=True)
    metrics = extract_metrics(dynamic, token, alpha_token, spot_ticker)
    tier = detect_tier(symbol, metrics["mcap"], alpha_token, spot_ticker)
    total, breakdown, risks, opps = score_token(
        tier, metrics, btc, fng, smart_money, trending, signals,
        alpha_token, spot_ticker, funding_info, address, symbol, token)
    rating = get_rating(total)
    advice = personalized_advice(total, rating, tier, metrics, risks, opps)
    print(f" {tier} → {rating}({total}) done")

    # Step 7: Report
    print("  [7/7] Generating report...\n")

    if args.json:
        output = {
            "token": {"symbol": symbol, "name": name, "chain": chain_id, "address": address},
            "tier": {"name": tier, "label": TIER_LABELS[tier]},
            "scores": {
                "total": total, "rating": rating,
                "breakdown": breakdown,
            },
            "risks": risks, "opportunities": opps,
            "advice": advice,
            "market_data": metrics,
            "btc": btc, "fear_greed": fng,
            "alpha_info": {
                "is_alpha": alpha_token is not None,
                "alpha_id": alpha_token.get("alphaId") if alpha_token else None,
                "mul_point": alpha_token.get("mulPoint") if alpha_token else None,
            },
            "generated_at": datetime.now(UTC8).isoformat(),
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        report = generate_report(
            token, btc, fng, total, rating, breakdown, risks, opps,
            metrics, metadata, alpha_token, advice)
        print(report)


if __name__ == "__main__":
    main()
