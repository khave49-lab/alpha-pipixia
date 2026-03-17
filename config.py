"""
Alpha Token Scout v3.0 - Configuration
API keys and constants for all data sources.
"""
import os

# ─── API Keys ────────────────────────────────────────────────────────────────
# Set via environment variables for production, fallback to defaults for dev

# Load .env file for local development (if exists)
_env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
if os.path.exists(_env_file):
    with open(_env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip())

CMC_API_KEY = os.environ.get("CMC_API_KEY", "")
ROOTDATA_API_KEY = os.environ.get("ROOTDATA_API_KEY", "")

# LLM API Configuration
# Supports Anthropic-compatible APIs (Claude, DashScope/kimi, etc.)
CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY", "")
CLAUDE_API_BASE = os.environ.get("CLAUDE_API_BASE", "https://coding.dashscope.aliyuncs.com/apps/anthropic")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "kimi-k2.5")

# ─── API Endpoints ───────────────────────────────────────────────────────────

CMC_BASE = "https://pro-api.coinmarketcap.com/v1"
ROOTDATA_BASE = "https://api.rootdata.com"
GMGN_BASE = "https://gmgn.ai/defi/quotation/v1"
BINANCE_SKILLS_BASE = "https://web3.binance.com/bapi/defi"
BINANCE_ALPHA_BASE = "https://www.binance.com/bapi/defi/v1/public"
BINANCE_SPOT_BASE = "https://api.binance.com/api/v3"

# ─── Chain Mappings ──────────────────────────────────────────────────────────

CHAIN_ID_MAP = {
    "56": {"name": "BSC", "gmgn": "bsc", "cmc_platform": "BNB Smart Chain (BEP20)"},
    "8453": {"name": "Base", "gmgn": "base", "cmc_platform": "Base"},
    "CT_501": {"name": "Solana", "gmgn": "sol", "cmc_platform": "Solana"},
    "1": {"name": "Ethereum", "gmgn": "eth", "cmc_platform": "Ethereum"},
}

# Reverse: gmgn chain code -> Binance chain ID
GMGN_TO_CHAIN_ID = {v["gmgn"]: k for k, v in CHAIN_ID_MAP.items()}

# ─── Tier Classification ────────────────────────────────────────────────────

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
    "T1": "Blue Chip", "T2": "Established",
    "T3": "Alpha Hot", "T4": "Small Cap", "T5": "Micro/High Risk",
}

TIER_LABELS_CN = {
    "T1": "蓝筹", "T2": "成熟项目",
    "T3": "Alpha热门", "T4": "小市值", "T5": "微市值/高风险",
}

# ─── Server Config ───────────────────────────────────────────────────────────
WEB_PORT = int(os.environ.get("PORT", 8888))
