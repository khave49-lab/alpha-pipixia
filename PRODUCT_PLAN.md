# Alpha Token Scout - Product Plan & MVP Roadmap

## 1. Product Vision

**Alpha Token Scout** is an intelligent crypto investment research system designed for the Binance Lobster Competition. It transforms complex multi-source data into actionable investment insights, with integrated Binance Web3 Wallet for seamless analysis-to-trade flow.

**Core Value Proposition**: A crypto newbie can paste a token address, get a comprehensive research report with clear risk/opportunity analysis, and trade directly — all in one interface.

---

## 2. Architecture Overview

```
+------------------------------------------------------------------+
|                    Alpha Token Scout v3.0                         |
|                                                                  |
|  +---------------------------+  +-----------------------------+  |
|  |      LEFT PANEL           |  |      RIGHT PANEL            |  |
|  |                           |  |                             |  |
|  |  [User Profile]           |  |  [Binance Web3 Wallet]      |  |
|  |  - Auto-fill from text    |  |  - Connect via              |  |
|  |  - Budget/Risk/Strategy   |  |    binancew3w.ethereum      |  |
|  |                           |  |  - Token info sync          |  |
|  |  [Mode A: Token Lookup]   |  |  - Security checks          |  |
|  |  - Symbol / Contract      |  |  - Buy/Sell (Market/Limit)  |  |
|  |  - Chain auto-detect      |  |  - Direct on-chain trade    |  |
|  |                           |  |                             |  |
|  |  [Mode B: Text Analysis]  |  |  [Wallet Quick Links]       |  |
|  |  - Free-text reasoning    |  |  - View on Binance W3W     |  |
|  |  - Buy logic evaluation   |  |  - Token detail page        |  |
|  |                           |  |  - Swap page                |  |
|  |  [Analysis Results]       |  |                             |  |
|  |  - Score (A/B/C/D)        |  +-----------------------------+  |
|  |  - Market data grid       |                                   |
|  |  - Smart analysis         |                                   |
|  |  - Opportunities          |                                   |
|  |  - Risks                  |                                   |
|  |  - Investment advice      |                                   |
|  |  - Macro environment      |                                   |
|  +---------------------------+                                   |
+------------------------------------------------------------------+
```

---

## 3. Data Flow

```
User Input (symbol / contract / text)
       |
       v
+-- Data Aggregation Layer --+
|                            |
|  1. Binance Skills Hub     |  <- Primary (search, dynamic, metadata, smart money, trending)
|  2. Binance Spot API       |  <- Price authority for listed tokens
|  3. Binance Alpha API      |  <- Alpha token list + mul points
|  4. CoinMarketCap API      |  <- Market data, CMC rank, fear/greed
|  5. RootData API           |  <- Funding, project background, tags
|  6. [Future] LLM API       |  <- Intelligent analysis via Claude
|                            |
+----------------------------+
       |
       v
+-- Analysis Engine ---------+
|                            |
|  Tier Classification:      |
|    T1 Blue Chip (base 60)  |
|    T2 Established (base 45)|
|    T3 Alpha Hot (base 20)  |
|    T4 Small Cap (base 10)  |
|    T5 Micro/Risk (base 0)  |
|                            |
|  Scoring Dimensions:       |
|    - Macro (0-15)          |
|    - Market Data (0-20/30) |
|    - Fundamentals (0-15/25)|
|    - Risk Penalty (0-20)   |
|                            |
|  Output: Score + Analysis  |
+----------------------------+
       |
       v
+-- Presentation Layer ------+
|                            |
|  Left: Research Report     |
|  Right: Binance W3W Trade  |
|  i18n: CN / EN             |
|                            |
+----------------------------+
```

---

## 4. MVP Features (Current Release)

### 4.1 Core Analysis
- [x] Multi-source data aggregation (Binance + CMC + RootData)
- [x] Tier-based scoring system (T1-T5)
- [x] Rule-based analysis engine with detailed scoring
- [x] Contract address auto-detection
- [x] Risk/Opportunity identification
- [x] Personalized investment advice

### 4.2 User Experience
- [x] Bilingual interface (CN/EN) with toggle
- [x] Auto-fill profile from natural text
- [x] Mode A: Token lookup (symbol/contract)
- [x] Mode B: Text analysis with buy logic evaluation
- [x] Responsive layout (desktop: side-by-side, mobile: stacked)

### 4.3 Binance Web3 Wallet Integration
- [x] Correct provider detection (`window.binancew3w.ethereum`)
- [x] Wallet connection with account display
- [x] Token info sync from analysis to wallet panel
- [x] Security risk assessment display
- [x] Buy/Sell UI with market/limit order types
- [x] Quick link to Binance W3W token page
- [x] Direct on-chain swap via Binance Web3 Wallet
- [x] Deeplink support for Binance App browser

### 4.4 Data Sources
- [x] Binance Skills Hub (search, dynamic info, metadata, smart money, trending)
- [x] Binance Spot API (price, volume, 24h stats)
- [x] Binance Alpha API (alpha token list, mul points)
- [x] CoinMarketCap API (quotes, rank, fear/greed index)
- [x] RootData API (funding, project info, tags)

---

## 5. Future Roadmap

### Phase 2: LLM Intelligence
- [ ] Claude API integration for intelligent analysis
- [ ] Natural language research reports
- [ ] Buy logic deep evaluation
- [ ] Market sentiment analysis from X/Twitter

### Phase 3: Advanced Features
- [ ] Token comparison mode (compare 2-3 tokens side by side)
- [ ] Portfolio tracker
- [ ] Alert system (price/smart money/trending alerts)
- [ ] Historical analysis cache

### Phase 4: Competition Features
- [ ] Binance Lobster Competition leaderboard integration
- [ ] Competition-specific scoring adjustments
- [ ] Quick-trade presets for competition

---

## 6. Tech Stack

- **Backend**: Python 3.x (zero dependencies, stdlib only)
- **Frontend**: Vanilla HTML/CSS/JS (single-file, no build step)
- **Wallet**: Binance Web3 Wallet Provider (`window.binancew3w.ethereum`)
- **APIs**: REST (urllib), no SDK dependencies
- **i18n**: Client-side JS dictionary
- **Deployment**: Single `python3 web_server.py` command

---

## 7. API Keys & Config

| Service | Key | Status |
|---------|-----|--------|
| CoinMarketCap | `8ecbb6b9...` | Active |
| RootData | `rCFJxv75...` | Active |
| Claude API | (not set) | Pending |
| Binance APIs | Public | No key needed |

---

## 8. File Structure

```
alpha-token-scout/
  config.py          - API keys, constants, tier config
  data_sources.py    - Multi-source data aggregator
  llm_engine.py      - Analysis engine (rule-based + LLM)
  web_server.py      - HTTP server + HTML frontend
  PRODUCT_PLAN.md    - This document
  .claude/
    launch.json      - Dev server config
```
