"""
Alpha Token Scout v3.0 - Multi-Source Data Aggregator
Fetches and merges data from CoinMarketCap, RootData, GMGN.ai, and Binance.
Zero external dependencies - uses only Python stdlib.
"""

import json
import sys
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from config import (
    CMC_API_KEY, ROOTDATA_API_KEY,
    CMC_BASE, ROOTDATA_BASE, GMGN_BASE,
    BINANCE_SKILLS_BASE, BINANCE_ALPHA_BASE, BINANCE_SPOT_BASE,
    CHAIN_ID_MAP, GMGN_TO_CHAIN_ID,
)

UTC8 = timezone(timedelta(hours=8))


# ─── HTTP Helpers ────────────────────────────────────────────────────────────

def _get(url, headers=None, timeout=12):
    h = headers or {"User-Agent": "AlphaScout/3.0", "Accept": "application/json"}
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [WARN] GET {url[:80]}... => {e}", file=sys.stderr)
        return None


def _post(url, body, headers=None, timeout=12):
    h = headers or {"Content-Type": "application/json", "User-Agent": "AlphaScout/3.0"}
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [WARN] POST {url[:80]}... => {e}", file=sys.stderr)
        return None


def _safe_float(val, default=0.0):
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def _safe_int(val, default=0):
    try:
        return int(float(val)) if val is not None else default
    except (ValueError, TypeError):
        return default


def _fmt_usd(val):
    if val >= 1e9: return f"${val/1e9:.2f}B"
    if val >= 1e6: return f"${val/1e6:.2f}M"
    if val >= 1e3: return f"${val/1e3:.0f}K"
    return f"${val:.2f}"


# ═══════════════════════════════════════════════════════════════════════════════
#  1. CoinMarketCap
# ═══════════════════════════════════════════════════════════════════════════════

def cmc_quote(symbol):
    """Get CMC quote data for a token symbol."""
    url = f"{CMC_BASE}/cryptocurrency/quotes/latest?symbol={symbol.upper()}"
    resp = _get(url, headers={
        "X-CMC_PRO_API_KEY": CMC_API_KEY,
        "Accept": "application/json",
    })
    if not resp or resp.get("status", {}).get("error_code") != 0:
        return None
    data = resp.get("data", {})
    # CMC returns dict keyed by symbol
    token_data = data.get(symbol.upper())
    if not token_data:
        # might be list format
        for k, v in data.items():
            token_data = v
            break
    if not token_data:
        return None

    quote = token_data.get("quote", {}).get("USD", {})
    return {
        "source": "coinmarketcap",
        "name": token_data.get("name"),
        "symbol": token_data.get("symbol"),
        "cmc_rank": token_data.get("cmc_rank"),
        "num_market_pairs": token_data.get("num_market_pairs"),
        "max_supply": _safe_float(token_data.get("max_supply")),
        "circulating_supply": _safe_float(token_data.get("circulating_supply")),
        "total_supply": _safe_float(token_data.get("total_supply")),
        "tags": token_data.get("tags", []),
        "price": _safe_float(quote.get("price")),
        "volume_24h": _safe_float(quote.get("volume_24h")),
        "cex_volume_24h": _safe_float(quote.get("cex_volume_24h")),
        "dex_volume_24h": _safe_float(quote.get("dex_volume_24h")),
        "market_cap": _safe_float(quote.get("market_cap")),
        "fully_diluted_market_cap": _safe_float(quote.get("fully_diluted_market_cap")),
        "market_cap_dominance": _safe_float(quote.get("market_cap_dominance")),
        "percent_change_1h": _safe_float(quote.get("percent_change_1h")),
        "percent_change_24h": _safe_float(quote.get("percent_change_24h")),
        "percent_change_7d": _safe_float(quote.get("percent_change_7d")),
        "percent_change_30d": _safe_float(quote.get("percent_change_30d")),
        "percent_change_60d": _safe_float(quote.get("percent_change_60d")),
        "percent_change_90d": _safe_float(quote.get("percent_change_90d")),
    }


def cmc_search(symbol):
    """Search CMC for token ID/platform info."""
    url = f"{CMC_BASE}/cryptocurrency/map?symbol={symbol.upper()}"
    resp = _get(url, headers={
        "X-CMC_PRO_API_KEY": CMC_API_KEY,
        "Accept": "application/json",
    })
    if not resp or not resp.get("data"):
        return None
    # Return active entries only, sorted by rank
    active = [d for d in resp["data"] if d.get("is_active") == 1]
    active.sort(key=lambda x: x.get("rank") or 99999)
    return active


# ═══════════════════════════════════════════════════════════════════════════════
#  2. RootData
# ═══════════════════════════════════════════════════════════════════════════════

def rootdata_search(keyword):
    """Search RootData for project info."""
    resp = _post(f"{ROOTDATA_BASE}/open/ser_inv",
                 {"query": keyword, "page": 1, "page_size": 5},
                 headers={
                     "apikey": ROOTDATA_API_KEY,
                     "Content-Type": "application/json",
                     "language": "cn",
                 })
    if not resp or not resp.get("data"):
        return None
    return resp["data"]


def rootdata_project_detail(project_id):
    """Get detailed project info from RootData (costs 2 credits)."""
    resp = _post(f"{ROOTDATA_BASE}/open/get_item",
                 {"project_id": project_id},
                 headers={
                     "apikey": ROOTDATA_API_KEY,
                     "Content-Type": "application/json",
                     "language": "cn",
                 })
    if not resp or not resp.get("data"):
        return None
    d = resp["data"]
    return {
        "source": "rootdata",
        "project_name": d.get("project_name"),
        "one_liner": d.get("one_liner"),
        "description": d.get("description"),
        "total_funding": _safe_float(d.get("total_funding")),
        "establishment_date": d.get("establishment_date"),
        "tags": d.get("tags", []),
        "token_symbol": d.get("token_symbol"),
        "rt_score": _safe_float(d.get("rt_score")),
        "social_media": d.get("social_media", {}),
        "similar_projects": [
            {"name": p.get("project_name"), "desc": p.get("brief_description")}
            for p in (d.get("similar_project") or [])[:5]
        ],
        "rootdata_url": d.get("rootdataurl"),
    }


def rootdata_get_project(keyword, symbol=""):
    """Search + get detail in one call. Tries symbol first for better matching."""
    # Skip if keyword looks like a contract address (won't match in RootData)
    if keyword and (keyword.startswith("0x") or keyword.startswith("0X")) and len(keyword) > 20:
        if not symbol or symbol == keyword:
            return None
        # Use symbol instead
        keyword = symbol

    # Try symbol first (e.g. "BNB" → Binance, not BNB Attestation Service)
    if symbol and symbol != keyword:
        results = rootdata_search(symbol)
        if results:
            for r in results:
                if r.get("type") == 1:
                    detail = rootdata_project_detail(r["id"])
                    if detail and (detail.get("token_symbol") or "").upper() == symbol.upper():
                        return detail
            for r in results:
                if r.get("type") == 1:
                    return rootdata_project_detail(r["id"])

    results = rootdata_search(keyword)
    if not results:
        return None
    for r in results:
        if r.get("type") == 1:
            detail = rootdata_project_detail(r["id"])
            if detail:
                if symbol and (detail.get("token_symbol") or ""):
                    if (detail["token_symbol"] or "").upper() == symbol.upper():
                        return detail
                    continue
                return detail
    for r in results:
        if r.get("type") == 1:
            return rootdata_project_detail(r["id"])
    return None


# ═══════════════════════════════════════════════════════════════════════════════
#  3. GMGN.ai (On-chain Data)
# ═══════════════════════════════════════════════════════════════════════════════

_GMGN_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://gmgn.ai/",
    "Accept-Language": "en-US,en;q=0.9",
}


def gmgn_trending(chain="bsc", timeframe="24h", orderby="swaps", limit=50):
    """Get trending tokens from GMGN."""
    url = (f"{GMGN_BASE}/rank/{chain}/swaps/{timeframe}"
           f"?orderby={orderby}&direction=desc&filters[]=not_honeypot")
    resp = _get(url, headers=_GMGN_HEADERS, timeout=15)
    if not resp or resp.get("code") != 0:
        return []
    rank = resp.get("data", {}).get("rank", [])
    return rank[:limit]


def gmgn_token_info(chain, address):
    """Get token details from GMGN trending data."""
    # GMGN doesn't have a direct token lookup endpoint,
    # so we search in the trending list
    for timeframe in ["24h", "6h", "1h"]:
        tokens = gmgn_trending(chain, timeframe, "swaps", 200)
        for t in tokens:
            if (t.get("address") or "").lower() == address.lower():
                return _parse_gmgn_token(t)
    return None


def gmgn_top_buyers(chain, address):
    """Get top buyer analysis for a token."""
    url = f"{GMGN_BASE}/tokens/top_buyers/{chain}/{address}"
    resp = _get(url, headers=_GMGN_HEADERS, timeout=15)
    if not resp or resp.get("code") != 0:
        return None
    holders = resp.get("data", {}).get("holders", {})
    status_now = holders.get("statusNow", {})
    holder_info = holders.get("holderInfo", [])

    # Analyze buyer tags
    sandwich_count = sum(1 for h in holder_info if "sandwich_bot" in (h.get("tags") or []))
    sniper_count = sum(1 for h in holder_info
                       if "sniper" in (h.get("maker_token_tags") or []))
    smart_money_count = sum(1 for h in holder_info
                           if any("smart" in t for t in (h.get("tags") or [])))
    sold_count = sum(1 for h in holder_info if h.get("status") == "sold")
    holding_count = sum(1 for h in holder_info if h.get("status") == "hold")

    return {
        "source": "gmgn_top_buyers",
        "holder_count": holders.get("holder_count", 0),
        "top10_holder_rate": _safe_float(status_now.get("top_10_holder_rate")),
        "sandwich_bots": sandwich_count,
        "snipers": sniper_count,
        "smart_money_buyers": smart_money_count,
        "sold_count": sold_count,
        "holding_count": holding_count,
        "total_analyzed": len(holder_info),
        "sold_ratio": f"{sold_count}/{len(holder_info)}" if holder_info else "N/A",
    }


def gmgn_search_in_trending(symbol, chain="bsc"):
    """Search for a token by symbol in GMGN trending lists."""
    sym_upper = symbol.upper()
    for timeframe in ["24h", "6h"]:
        for orderby in ["swaps", "volume"]:
            tokens = gmgn_trending(chain, timeframe, orderby, 200)
            for t in tokens:
                if (t.get("symbol") or "").upper() == sym_upper:
                    return _parse_gmgn_token(t)
    return None


def _parse_gmgn_token(t):
    """Parse a GMGN token entry into our standard format."""
    social = t.get("social_links") or {}
    lock_info = t.get("lockInfo") or {}
    return {
        "source": "gmgn",
        "chain": t.get("chain"),
        "address": t.get("address"),
        "symbol": t.get("symbol"),
        "price": _safe_float(t.get("price")),
        "price_change_24h": _safe_float(t.get("price_change_percent")) * 100,
        "price_change_1h": _safe_float(t.get("price_change_percent1h")) * 100,
        "price_change_5m": _safe_float(t.get("price_change_percent5m")) * 100,
        "volume_24h": _safe_float(t.get("volume")),
        "liquidity": _safe_float(t.get("liquidity")),
        "market_cap": _safe_float(t.get("market_cap")),
        "holder_count": _safe_int(t.get("holder_count")),
        "total_supply": t.get("total_supply"),
        "swaps_24h": _safe_int(t.get("swaps")),
        "swaps_1h": _safe_int(t.get("swaps_1h")),
        "buys_24h": _safe_int(t.get("buys")),
        "sells_24h": _safe_int(t.get("sells")),
        "smart_buy_24h": _safe_int(t.get("smart_buy_24h")),
        "smart_sell_24h": _safe_int(t.get("smart_sell_24h")),
        "top10_holder_rate": _safe_float(t.get("top_10_holder_rate")),
        "is_honeypot": bool(t.get("is_honeypot")),
        "is_open_source": bool(t.get("is_open_source")),
        "renounced": bool(t.get("renounced")),
        "buy_tax": _safe_float(t.get("buy_tax")),
        "sell_tax": _safe_float(t.get("sell_tax")),
        "lock_percent": _safe_float(lock_info.get("lockPercent")),
        "hot_level": _safe_int(t.get("hot_level")),
        "call_number": _safe_int(t.get("call_number")),
        "twitter": social.get("twitter_username"),
        "website": social.get("website"),
        "telegram": social.get("telegram"),
        "pool_creation_time": t.get("pool_creation_timestamp"),
        "initial_liquidity": _safe_float(t.get("initial_liquidity")),
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  4. Binance (Skills Hub + Spot + Alpha)
# ═══════════════════════════════════════════════════════════════════════════════

_BN_HEADERS = {"Accept-Encoding": "identity", "User-Agent": "binance-web3/1.0 (Skill)"}
_BN_HEADERS_V2 = {**_BN_HEADERS, "User-Agent": "binance-web3/2.0 (Skill)", "Content-Type": "application/json"}
_BN_ALPHA_HEADERS = {"Accept-Encoding": "identity", "User-Agent": "binance-alpha/1.0.0 (Skill)"}


def binance_search(keyword, chain_id=""):
    """Search token via Binance Skills Hub."""
    params = urllib.parse.urlencode({
        "keyword": keyword,
        "chainIds": chain_id or "56,8453,CT_501,1",
        "orderBy": "volume_24h_usd",
    })
    url = f"{BINANCE_SKILLS_BASE}/v5/public/wallet-direct/buw/wallet/market/token/search?{params}"
    resp = _get(url, headers=_BN_HEADERS)
    if not resp or not resp.get("data"):
        return None
    tokens = resp["data"]
    if isinstance(tokens, dict):
        tokens = tokens.get("tokens", [])
    if not isinstance(tokens, list) or not tokens:
        return None
    kw = keyword.upper()
    exact = [t for t in tokens if (t.get("symbol") or "").upper() == kw]
    candidates = exact if exact else tokens
    if chain_id:
        chain_matches = [t for t in candidates if str(t.get("chainId", "")) == chain_id]
        if chain_matches:
            candidates = chain_matches
    candidates.sort(key=lambda t: _safe_float(t.get("marketCap")), reverse=True)
    return candidates[0] if candidates else None


def binance_token_dynamic(chain_id, address):
    """Get dynamic token data from Binance Skills Hub."""
    params = urllib.parse.urlencode({"chainId": chain_id, "contractAddress": address})
    url = f"{BINANCE_SKILLS_BASE}/v4/public/wallet-direct/buw/wallet/market/token/dynamic/info?{params}"
    return _get(url, headers=_BN_HEADERS)


def binance_token_metadata(chain_id, address):
    """Get token metadata from Binance Skills Hub."""
    params = urllib.parse.urlencode({"chainId": chain_id, "contractAddress": address})
    url = f"{BINANCE_SKILLS_BASE}/v1/public/wallet-direct/buw/wallet/dex/market/token/meta/info?{params}"
    return _get(url, headers=_BN_HEADERS)


def binance_spot_ticker(symbol):
    """Check if token is on Binance spot market."""
    pair = f"{symbol.upper()}USDT"
    url = f"{BINANCE_SPOT_BASE}/ticker/24hr?symbol={pair}"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=8) as resp:
            d = json.loads(resp.read().decode())
            return {
                "source": "binance_spot",
                "on_spot": True,
                "price": _safe_float(d.get("lastPrice")),
                "change_24h": _safe_float(d.get("priceChangePercent")),
                "volume_usd": _safe_float(d.get("quoteVolume")),
                "high_24h": _safe_float(d.get("highPrice")),
                "low_24h": _safe_float(d.get("lowPrice")),
                "trades_24h": _safe_int(d.get("count")),
            }
    except:
        return None


def binance_alpha_list():
    """Get all Alpha tokens."""
    url = f"{BINANCE_ALPHA_BASE}/wallet-direct/buw/wallet/cex/alpha/all/token/list"
    return _get(url, headers=_BN_ALPHA_HEADERS)


def binance_find_alpha(alpha_resp, keyword):
    """Find token in Alpha list."""
    if not alpha_resp or not alpha_resp.get("data"):
        return None
    tokens = alpha_resp["data"]
    if not isinstance(tokens, list):
        return None
    kw = keyword.strip().lower()
    is_address = kw.startswith("0x") or len(kw) > 20
    for t in tokens:
        if is_address and (t.get("contractAddress") or "").lower() == kw:
            return t
    for t in tokens:
        if (t.get("symbol") or "").lower() == kw:
            return t
    for t in tokens:
        if (t.get("name") or "").lower() == kw:
            return t
    return None


def binance_smart_money(chain_id="56"):
    """Get smart money inflow rankings."""
    url = f"{BINANCE_SKILLS_BASE}/v1/public/wallet-direct/tracker/wallet/token/inflow/rank/query"
    return _post(url, {"chainId": chain_id, "period": "24h", "tagType": 2, "page": 1, "size": 50},
                 headers=_BN_HEADERS_V2)


def binance_smart_signals(chain_id="56"):
    """Get smart money buy/sell signals."""
    url = f"{BINANCE_SKILLS_BASE}/v1/public/wallet-direct/buw/wallet/web/signal/smart-money"
    return _post(url, {"chainId": chain_id, "page": 1, "pageSize": 100, "smartSignalType": ""},
                 headers=_BN_HEADERS_V2)


def binance_trending(chain_id="", size=100):
    """Get trending tokens."""
    url = f"{BINANCE_SKILLS_BASE}/v1/public/wallet-direct/buw/wallet/market/token/pulse/unified/rank/list"
    return _post(url, {"rankType": 10, "chainId": chain_id, "page": 1, "size": size},
                 headers=_BN_HEADERS_V2)


# ═══════════════════════════════════════════════════════════════════════════════
#  5. Binance Announcements (Token signal detection)
# ═══════════════════════════════════════════════════════════════════════════════

def binance_check_announcements(symbol):
    """
    Check if a token appears in recent Binance announcements.

    Key distinction:
    - For regular tokens (SHELL, TST etc): any title mention = listing/news signal
    - For BNB/BTC/ETH: only count announcements that are DIRECTLY about the token
      (burns, upgrades, staking) — NOT mentions inside "BNB Chain" or generic exchange news.
    """
    import re
    try:
        url = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=50"
        resp = _get(url, timeout=8)
        if not resp or not resp.get("data"):
            return None

        catalogs = resp["data"].get("catalogs", [])
        signals = []
        sym_upper = symbol.upper()

        # Tokens that are tightly coupled to "Binance" branding — raw mentions are NOT catalysts
        NATIVE_TOKENS = {"BNB", "BTC", "ETH", "USDT", "USDC"}

        for cat in catalogs:
            cat_name = cat.get("catalogName", "")
            for article in (cat.get("articles") or []):
                title_raw = article.get("title") or ""
                title = title_raw.upper()

                if sym_upper not in title:
                    continue

                # ── Special handling for native/infrastructure tokens ──
                if sym_upper in NATIVE_TOKENS:
                    # Only count if the announcement is DIRECTLY about this token
                    # Skip if another token symbol appears in parentheses — that's the real subject
                    # e.g. "Introducing NIGHT on HODLer! Earn with BNB" → about NIGHT, not BNB
                    other_token_in_parens = re.search(r'\(([A-Z]{2,10})\)', title)
                    if other_token_in_parens:
                        parens_sym = other_token_in_parens.group(1)
                        if parens_sym != sym_upper:
                            continue  # announcement is about another token

                    # Also skip common chain/payment noise patterns
                    NOISE_PATTERNS = [
                        sym_upper + r"\s+CHAIN",         # "BNB Chain"
                        sym_upper + r"\s+SMART",         # "BNB Smart Chain"
                        r"LOCKING\s+" + sym_upper,       # "Locking BNB"
                        r"LOCK\s+" + sym_upper,
                        r"HOLDING\s+" + sym_upper,       # "Holding BNB"
                        r"USING\s+" + sym_upper,         # "Using BNB"
                        r"WITH\s+" + sym_upper + r"\b",  # "with BNB"
                        r"IN\s+" + sym_upper + r"\b",    # "in BNB"
                        r"BY\s+" + sym_upper + r"\b",    # "by BNB"
                        r"VIA\s+" + sym_upper + r"\b",
                    ]
                    # Keep if it's a direct BNB event
                    DIRECT_KEYWORDS = ["BURN", "AUTO-BURN", "UPGRADE", "STAKING REWARD",
                                       "HARD FORK", "HALVING", "BUYBACK", "BOOST",
                                       sym_upper + " VAULT", sym_upper + " EARN"]
                    is_noise = any(re.search(pat, title) for pat in NOISE_PATTERNS)
                    is_direct = any(kw in title for kw in DIRECT_KEYWORDS)
                    if is_noise and not is_direct:
                        continue

                signal_type = "neutral"
                cat_name_upper = cat_name.upper()
                if "LIST" in cat_name_upper or "NEW" in cat_name_upper or "LISTING" in title:
                    signal_type = "bullish"
                elif "DELIST" in cat_name_upper or "DELIST" in title or "REMOV" in title:
                    signal_type = "bearish"
                elif "AIRDROP" in title or "EARN" in title or "BURN" in title:
                    signal_type = "bullish"

                signals.append({
                    "title": title_raw,
                    "type": signal_type,
                    "date": article.get("releaseDate"),
                    "category": cat_name,
                })
        return signals if signals else None
    except:
        return None


# ═══════════════════════════════════════════════════════════════════════════════
#  6. Market Macro Data
# ═══════════════════════════════════════════════════════════════════════════════

def get_btc_price():
    """Get BTC price and 24h change."""
    try:
        url = f"{BINANCE_SPOT_BASE}/ticker/24hr?symbol=BTCUSDT"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            d = json.loads(resp.read().decode())
            return {"price": _safe_float(d.get("lastPrice")), "change_24h": _safe_float(d.get("priceChangePercent"))}
    except:
        return {"price": 0, "change_24h": 0}


def get_fear_greed():
    """Get Crypto Fear & Greed Index from CoinMarketCap (more accurate)."""
    # Primary: CMC Fear & Greed
    try:
        url = f"{CMC_BASE}/../v3/fear-and-greed/latest"
        url = "https://pro-api.coinmarketcap.com/v3/fear-and-greed/latest"
        resp = _get(url, headers={
            "X-CMC_PRO_API_KEY": CMC_API_KEY,
            "Accept": "application/json",
        })
        if resp and resp.get("data"):
            d = resp["data"]
            return {
                "value": int(d.get("value", 50)),
                "classification": d.get("value_classification", "Neutral"),
                "source": "coinmarketcap",
            }
    except:
        pass
    # Fallback: Alternative.me
    try:
        url = "https://api.alternative.me/fng/?limit=1"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            item = data["data"][0]
            return {"value": int(item["value"]), "classification": item["value_classification"], "source": "alternative.me"}
    except:
        return {"value": 50, "classification": "Neutral", "source": "fallback"}


# ═══════════════════════════════════════════════════════════════════════════════
#  6. Unified Data Aggregator
# ═══════════════════════════════════════════════════════════════════════════════

def aggregate_token_data(keyword, chain_id="", contract_address=""):
    """
    Core function: Fetch data from ALL sources and merge into one report.
    Returns a comprehensive dict with all available data.
    """
    print(f"  [1/6] Searching token '{keyword}'...", flush=True)

    # Detect if keyword is a contract address
    is_contract = (keyword.startswith("0x") or keyword.startswith("0X")) and len(keyword) >= 40
    if is_contract and not contract_address:
        contract_address = keyword

    # Step 1: Binance search to identify token
    token_info = binance_search(keyword, chain_id)
    if not token_info and contract_address and contract_address != keyword:
        token_info = binance_search(contract_address, chain_id)
    if not token_info:
        # Fallback: use raw info
        fallback_symbol = keyword.upper() if not is_contract else "UNKNOWN"
        token_info = {
            "symbol": fallback_symbol, "name": keyword,
            "chainId": chain_id or "56", "contractAddress": contract_address,
        }

    symbol = (token_info.get("symbol") or keyword).upper()
    # Clean up symbol if it's an address (shouldn't be used as symbol)
    if symbol.startswith("0X") and len(symbol) > 20:
        symbol = "UNKNOWN"
    name = token_info.get("name") or symbol
    chain = str(token_info.get("chainId") or chain_id or "56")
    address = token_info.get("contractAddress") or contract_address or ""
    chain_info = CHAIN_ID_MAP.get(chain, {"name": chain, "gmgn": "bsc"})

    print(f"  Found: ${symbol} ({name}) on {chain_info['name']}")

    # Step 2: Parallel data fetch from all sources
    print(f"  [2/6] CoinMarketCap...", end="", flush=True)
    cmc_data = cmc_quote(symbol)
    print(f" {'OK' if cmc_data else 'N/A'}")

    print(f"  [3/5] RootData...", end="", flush=True)
    rootdata = rootdata_get_project(name if len(name) > 2 else symbol, symbol=symbol)
    print(f" {'OK' if rootdata else 'N/A'}")

    # GMGN deferred - Cloudflare protection, not stable enough for production
    gmgn_data = None
    gmgn_buyers = None

    print(f"  [4/5] Binance data...", end="", flush=True)
    spot = binance_spot_ticker(symbol)
    alpha_list = binance_alpha_list()
    alpha_token = binance_find_alpha(alpha_list, keyword) or binance_find_alpha(alpha_list, address)
    dynamic = binance_token_dynamic(chain, address) if address else None
    metadata = binance_token_metadata(chain, address) if address else None
    smart_money = binance_smart_money(chain)
    signals = binance_smart_signals(chain)
    trending = binance_trending(chain)
    print(" OK")

    print(f"  [5/6] Binance announcements...", end="", flush=True)
    announcements = binance_check_announcements(symbol)
    print(f" {'Found '+str(len(announcements)) if announcements else 'None'}")

    print(f"  [6/6] Market macro...", end="", flush=True)
    btc = get_btc_price()
    fng = get_fear_greed()
    print(" OK")

    # Step 3: Merge into unified report
    report = _merge_data(
        symbol=symbol, name=name, chain_id=chain, address=address,
        token_info=token_info, cmc_data=cmc_data, rootdata=rootdata,
        gmgn_data=gmgn_data, gmgn_buyers=gmgn_buyers,
        spot=spot, alpha_token=alpha_token, dynamic=dynamic,
        metadata=metadata, smart_money=smart_money, signals=signals,
        trending=trending, btc=btc, fng=fng,
    )

    # Add announcements and extra data to report
    report["announcements"] = announcements or []

    return report


def _merge_data(symbol, name, chain_id, address, token_info, cmc_data, rootdata,
                gmgn_data, gmgn_buyers, spot, alpha_token, dynamic,
                metadata, smart_money, signals, trending, btc, fng):
    """Merge all data sources into a unified report dict."""

    chain_info = CHAIN_ID_MAP.get(chain_id, {"name": chain_id})

    # ── Price & Market Data (priority: CMC > Binance Spot > GMGN > Binance Skills) ──
    price = 0
    mcap = 0
    fdv = 0
    volume_24h = 0
    change_1h = 0
    change_24h = 0
    change_7d = 0
    change_30d = 0
    liquidity = 0
    holders = 0
    top10_pct = 0
    cmc_rank = 0
    num_market_pairs = 0
    circ_supply = 0
    total_supply = 0
    max_supply = 0

    # Layer 1: Binance Skills Hub search data
    price = _safe_float(token_info.get("price"))
    mcap = _safe_float(token_info.get("marketCap"))
    volume_24h = _safe_float(token_info.get("volume24h"))
    holders = _safe_int(token_info.get("holders"))
    liquidity = _safe_float(token_info.get("liquidity"))
    change_24h = _safe_float(token_info.get("percentChange24h"))
    top10_pct = _safe_float(token_info.get("holdersTop10Percent"))

    # Layer 2: Binance dynamic data (RICHEST source for on-chain tokens)
    bn_holder_cats = {}
    bn_volume_detail = {}
    bn_tx_detail = {}
    if dynamic and dynamic.get("data") and isinstance(dynamic["data"], dict):
        d = dynamic["data"]
        price = _safe_float(d.get("price")) or price
        mcap = _safe_float(d.get("marketCap")) or mcap
        fdv = _safe_float(d.get("fdv")) or fdv
        volume_24h = _safe_float(d.get("volume24h")) or volume_24h
        holders = _safe_int(d.get("holders")) or holders
        liquidity = _safe_float(d.get("liquidity")) or liquidity
        change_24h = _safe_float(d.get("percentChange24h")) or change_24h
        top10_pct = _safe_float(d.get("top10HoldersPercentage")) or top10_pct

        # Rich holder categories from Binance W3W
        bn_holder_cats = {
            "smart_money": _safe_int(d.get("smartMoneyHolders")),
            "smart_money_pct": _safe_float(d.get("smartMoneyHoldingPercent")),
            "kol": _safe_int(d.get("kolHolders")),
            "kol_pct": _safe_float(d.get("kolHoldingPercent")),
            "pro": _safe_int(d.get("proHolders")),
            "pro_pct": _safe_float(d.get("proHoldingPercent")),
            "bundler": _safe_int(d.get("bundlerHolders")),
            "bundler_pct": _safe_float(d.get("bundlerHoldingPercent")),
            "new_wallet": _safe_int(d.get("newWalletHolders")),
            "new_wallet_pct": _safe_float(d.get("newWalletHoldingPercent")),
            "dev": _safe_int(d.get("devHolders")),
            "dev_pct": _safe_float(d.get("devHoldingPercent")),
            "sniper_pct": _safe_float(d.get("sniperHoldingPercent")),
            "insider_pct": _safe_float(d.get("insiderHoldingPercent")),
            "kyc_holders": _safe_int(d.get("kycHolderCount")),
            "binance_unique_holders": _safe_int(d.get("bnUniqueHolders")),
            "binance_holding_pct": _safe_float(d.get("bnHoldingPercent")),
        }

        # Buy/Sell volume breakdown
        bn_volume_detail = {
            "buy_24h": _safe_float(d.get("volume24hBuy")),
            "sell_24h": _safe_float(d.get("volume24hSell")),
            "binance_24h": _safe_float(d.get("volume24hBinance")),
            "binance_net_24h": _safe_float(d.get("volume24hNetBinance")),
            "buy_1h": _safe_float(d.get("volume1hBuy")),
            "sell_1h": _safe_float(d.get("volume1hSell")),
            "volume_1h": _safe_float(d.get("volume1h")),
            "volume_4h": _safe_float(d.get("volume4h")),
        }

        # Transaction counts
        bn_tx_detail = {
            "tx_24h": _safe_int(d.get("count24h")),
            "buy_24h": _safe_int(d.get("count24hBuy")),
            "sell_24h": _safe_int(d.get("count24hSell")),
            "tx_1h": _safe_int(d.get("count1h")),
            "binance_tx_24h": _safe_int(d.get("count24hBinance")),
        }

        # Extra price data
        change_1h = _safe_float(d.get("percentChange1h")) or change_1h

    # Layer 3: Alpha token data
    if alpha_token:
        price = _safe_float(alpha_token.get("price")) or price
        mcap = _safe_float(alpha_token.get("marketCap")) or mcap
        fdv = _safe_float(alpha_token.get("fdv")) or fdv
        volume_24h = _safe_float(alpha_token.get("volume24h")) or volume_24h
        liquidity = _safe_float(alpha_token.get("liquidity")) or liquidity
        holders = _safe_int(alpha_token.get("holders")) or holders
        circ_supply = _safe_float(alpha_token.get("circulatingSupply"))
        total_supply = _safe_float(alpha_token.get("totalSupply"))

    # Layer 4: CoinMarketCap (richest data for established tokens)
    if cmc_data:
        price = cmc_data["price"] or price
        mcap = cmc_data["market_cap"] or mcap
        fdv = cmc_data["fully_diluted_market_cap"] or fdv
        volume_24h = cmc_data["volume_24h"] or volume_24h
        change_1h = cmc_data["percent_change_1h"] or change_1h
        change_24h = cmc_data["percent_change_24h"] or change_24h
        change_7d = cmc_data["percent_change_7d"]
        change_30d = cmc_data["percent_change_30d"]
        cmc_rank = cmc_data["cmc_rank"]
        num_market_pairs = cmc_data["num_market_pairs"]
        circ_supply = cmc_data["circulating_supply"] or circ_supply
        total_supply = cmc_data["total_supply"] or total_supply
        max_supply = cmc_data["max_supply"]

    # Layer 5: Binance Spot (most accurate real-time price for listed tokens)
    if spot:
        price = spot["price"] or price
        change_24h = spot["change_24h"] or change_24h
        volume_24h = max(volume_24h, spot.get("volume_usd", 0))

    # GMGN on-chain data (deferred)
    gmgn_extra = {}

    if not fdv:
        fdv = mcap

    # ── Project/Funding Data ──
    project_info = {}
    if rootdata:
        project_info = {
            "name": rootdata.get("project_name"),
            "description": rootdata.get("description"),
            "one_liner": rootdata.get("one_liner"),
            "total_funding": rootdata.get("total_funding", 0),
            "established": rootdata.get("establishment_date"),
            "tags": rootdata.get("tags", []),
            "rt_score": rootdata.get("rt_score", 0),
            "social_media": rootdata.get("social_media", {}),
            "similar_projects": rootdata.get("similar_projects", []),
            "rootdata_url": rootdata.get("rootdata_url"),
        }

    # ── Smart Money Analysis ──
    smart_money_rank = -1
    if smart_money and smart_money.get("data"):
        sm_list = smart_money["data"]
        if isinstance(sm_list, dict):
            sm_list = sm_list.get("tokens") or sm_list.get("list") or sm_list.get("data") or []
        if isinstance(sm_list, list):
            for i, item in enumerate(sm_list):
                if isinstance(item, dict):
                    if (item.get("contractAddress") or "").lower() == address.lower():
                        smart_money_rank = i
                        break
                    if (item.get("symbol") or "").upper() == symbol:
                        smart_money_rank = i
                        break

    # ── Trending Rank ──
    trending_rank = -1
    if trending and trending.get("data"):
        tr_list = trending["data"]
        if isinstance(tr_list, dict):
            tr_list = tr_list.get("tokens") or tr_list.get("list") or tr_list.get("data") or []
        if isinstance(tr_list, list):
            for i, item in enumerate(tr_list):
                if isinstance(item, dict):
                    if (item.get("contractAddress") or "").lower() == address.lower():
                        trending_rank = i
                        break
                    if (item.get("symbol") or item.get("ticker") or "").upper() == symbol:
                        trending_rank = i
                        break

    # ── Smart Money Signals (buy/sell specific) ──
    smart_signals = {"buy_count": 0, "sell_count": 0, "signal": "none"}
    if signals and signals.get("data"):
        sig_list = signals["data"]
        if isinstance(sig_list, dict):
            sig_list = sig_list.get("list") or sig_list.get("data") or []
        if isinstance(sig_list, list):
            for sig in sig_list:
                sig_addr = (sig.get("contractAddress") or "").lower()
                sig_sym = (sig.get("ticker") or sig.get("symbol") or "").upper()
                if sig_addr == address.lower() or sig_sym == symbol:
                    direction = (sig.get("direction") or "").lower()
                    count = _safe_int(sig.get("smartMoneyCount"), 1)
                    if direction == "buy":
                        smart_signals["buy_count"] += count
                    elif direction == "sell":
                        smart_signals["sell_count"] += count
    if smart_signals["sell_count"] > 0:
        smart_signals["signal"] = "sell"
    elif smart_signals["buy_count"] >= 3:
        smart_signals["signal"] = "strong_buy"
    elif smart_signals["buy_count"] >= 1:
        smart_signals["signal"] = "buy"

    # ── Buyer Analysis ──
    buyer_analysis = {}
    if gmgn_buyers:
        buyer_analysis = gmgn_buyers

    # ── Token description ──
    description = ""
    if metadata and metadata.get("data") and isinstance(metadata["data"], dict):
        description = (metadata["data"].get("description") or "")[:500]
    if not description and rootdata:
        description = rootdata.get("description", "")

    # ── Links ──
    links = {}
    if rootdata and rootdata.get("social_media"):
        sm = rootdata["social_media"]
        links["website"] = sm.get("website", "")
        links["twitter"] = sm.get("X", "")
        links["github"] = sm.get("github", "")
    if gmgn_data:
        links["twitter"] = links.get("twitter") or (f"https://x.com/{gmgn_data['twitter']}" if gmgn_data.get("twitter") else "")
        links["website"] = links.get("website") or gmgn_data.get("website", "")
    # From token_info links
    for link in (token_info.get("links") or []):
        if isinstance(link, dict):
            label = link.get("label", "")
            url = link.get("link", "")
            if label in ("x", "twitter") and not links.get("twitter"):
                links["twitter"] = url
            elif label == "website" and not links.get("website"):
                links["website"] = url

    # ── Final Report ──
    return {
        "token": {
            "symbol": symbol,
            "name": name,
            "chain": chain_info.get("name", chain_id),
            "chain_id": chain_id,
            "address": address,
            "description": description,
            "links": links,
        },
        "market": {
            "price": price,
            "market_cap": mcap,
            "fdv": fdv,
            "volume_24h": volume_24h,
            "liquidity": liquidity,
            "holders": holders,
            "top10_pct": top10_pct,
            "cmc_rank": cmc_rank,
            "num_market_pairs": num_market_pairs,
            "circulating_supply": circ_supply,
            "total_supply": total_supply,
            "max_supply": max_supply,
            "change_1h": change_1h,
            "change_24h": change_24h,
            "change_7d": change_7d,
            "change_30d": change_30d,
        },
        "on_chain": gmgn_extra,
        "holder_categories": bn_holder_cats,
        "volume_detail": bn_volume_detail,
        "tx_detail": bn_tx_detail,
        "project": project_info,
        "exchange": {
            "on_binance_spot": spot is not None,
            "spot_data": spot,
            "is_alpha": alpha_token is not None,
            "alpha_mul_point": _safe_int(alpha_token.get("mulPoint"), 0) if alpha_token else 0,
        },
        "smart_money": {
            "inflow_rank": smart_money_rank,
            "signals": smart_signals,
            "buyer_analysis": buyer_analysis,
        },
        "trending_rank": trending_rank,
        "macro": {
            "btc": btc,
            "fear_greed": fng,
        },
        "data_sources": {
            "coinmarketcap": cmc_data is not None,
            "rootdata": rootdata is not None,
            "gmgn": gmgn_data is not None,
            "binance_spot": spot is not None,
            "binance_alpha": alpha_token is not None,
            "binance_skills": dynamic is not None,
        },
        "generated_at": datetime.now(UTC8).isoformat(),
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  Quick Test
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    token = sys.argv[1] if len(sys.argv) > 1 else "BNB"
    result = aggregate_token_data(token)
    print("\n" + "=" * 60)
    print(json.dumps(result, indent=2, ensure_ascii=False)[:5000])
