#!/usr/bin/env python3
"""
Alpha \u76ae\u76ae\u867e-3.0 - Intelligent Research System
Multi-source data aggregation + LLM-powered analysis.
Bilingual (CN/EN) + Binance Web3 Wallet Integration.
"""

import json
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime, timezone, timedelta

from config import WEB_PORT, CLAUDE_API_KEY
from data_sources import aggregate_token_data
from llm_engine import (
    analyze_with_llm, analyze_user_profile,
    extract_token_from_text, detect_tier,
)
from agent import agent_chat, get_or_create_session, clear_session

UTC8 = timezone(timedelta(hours=8))


# ═══════════════════════════════════════════════════════════════════════════════
#  HTML Template
# ═══════════════════════════════════════════════════════════════════════════════

HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Alpha \u76ae\u76ae\u867e-3.0</title>
<style>
:root {
  --bg: #0b0e11; --surface: #161a1f; --card: #1e2329; --card2: #2b3139;
  --yellow: #f0b90b; --green: #0ecb81; --red: #f6465d;
  --text: #eaecef; --text2: #848e9c; --border: rgba(255,255,255,0.08);
  --border-gold: rgba(240,185,11,0.3); --blue: #1e88e5;
  --gold-dim: rgba(240,185,11,0.15); --green-dim: rgba(14,203,129,0.15);
  --red-dim: rgba(246,70,93,0.15);
}
* { margin:0; padding:0; box-sizing:border-box; }
html { color-scheme:dark; }
body { background:var(--bg); color:var(--text); font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; min-height:100vh; }

/* Custom Scrollbar */
::-webkit-scrollbar { width:6px; height:6px; }
::-webkit-scrollbar-track { background:var(--surface); }
::-webkit-scrollbar-thumb { background:var(--card2); border-radius:3px; }
::-webkit-scrollbar-thumb:hover { background:var(--yellow); }

/* Circuit Board Background */
.circuit-bg {
  position:fixed; inset:0; pointer-events:none; z-index:0;
  background-image: linear-gradient(rgba(240,185,11,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(240,185,11,0.03) 1px, transparent 1px);
  background-size:32px 32px; opacity:0.6;
}
.circuit-bg::after {
  content:''; position:absolute; inset:0;
  background:radial-gradient(ellipse 80% 60% at 50% 0%, rgba(240,185,11,0.04) 0%, transparent 70%);
}

/* Header with glow border */
.header {
  background:rgba(11,14,17,0.92); backdrop-filter:blur(16px);
  padding:0; position:sticky; top:0; z-index:50;
}
.header::after {
  content:''; position:absolute; bottom:0; left:0; right:0; height:1px;
  background:linear-gradient(90deg, transparent, #f0b90b, #0ecb81, #f0b90b, transparent);
  animation:borderGlow 3s ease-in-out infinite;
}
@keyframes borderGlow { 0%,100%{opacity:0.5} 50%{opacity:1} }
.header-inner {
  max-width:1600px; margin:0 auto; padding:0 24px; height:64px;
  display:flex; align-items:center; justify-content:space-between; gap:16px;
}
.header-left { display:flex; align-items:center; gap:12px; min-width:0; }
.header h1 { color:#fff; font-size:18px; margin:0; font-weight:700; line-height:1.2; }
.header h1 .gold { color:var(--yellow); text-shadow:0 0 20px rgba(240,185,11,0.6), 0 0 40px rgba(240,185,11,0.3); }
.header .subtitle { color:var(--text2); font-size:11px; margin:0; }
.header-right { display:flex; align-items:center; gap:12px; flex-shrink:0; }
.llm-badge { display:inline-flex; align-items:center; gap:4px; background:var(--green); color:#000; padding:2px 8px; border-radius:10px; font-size:10px; font-weight:bold; }
.llm-badge.off { background:var(--text2); }

/* Connection status */
.status-dot { width:8px; height:8px; border-radius:50%; background:var(--green); animation:pulseDot 2s ease-in-out infinite; }
@keyframes pulseDot { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.5;transform:scale(1.3)} }

/* Shrimp Logo Glow */
.shrimp-glow { animation:shrimpShimmer 2.5s ease-in-out infinite; flex-shrink:0; }
@keyframes shrimpShimmer { 0%,100%{filter:drop-shadow(0 0 8px rgba(240,185,11,0.5))} 50%{filter:drop-shadow(0 0 20px rgba(240,185,11,0.9))} }

/* Language toggle */
.lang-toggle {
  display:flex; border-radius:8px; overflow:hidden;
  border:1px solid var(--border-gold);
}
.lang-btn {
  padding:6px 12px; font-size:11px; cursor:pointer; font-weight:600;
  border:none; background:transparent; color:var(--text2); transition:all .2s;
}
.lang-btn.active { background:var(--yellow); color:#000; }

/* OpenClaw Badge */
.openclaw-badge {
  display:none; align-items:center; gap:6px; padding:4px 10px; border-radius:20px;
  font-size:10px; font-weight:600; background:var(--gold-dim); border:1px solid var(--border-gold); color:var(--yellow);
}
@media (min-width:1024px) { .openclaw-badge { display:inline-flex; } }

/* Layout */
.main-layout { display:flex; max-width:1600px; margin:0 auto; padding:20px; gap:20px; position:relative; z-index:1; }
.left-panel { flex:1; min-width:0; }
.right-panel { width:380px; flex-shrink:0; position:sticky; top:84px; align-self:flex-start; }

@media (max-width: 1100px) {
  .main-layout { flex-direction:column; max-width:900px; }
  .right-panel { width:100%; position:static; }
}

/* Glassmorphism Cards */
.card {
  background:rgba(22,26,31,0.8); backdrop-filter:blur(12px);
  border-radius:12px; padding:20px; margin-bottom:16px;
  border:1px solid rgba(255,255,255,0.07); transition:border-color .2s;
}
.card:hover { border-color:rgba(255,255,255,0.12); }
.card-title { color:var(--yellow); font-size:15px; font-weight:bold; margin-bottom:12px; display:flex; align-items:center; gap:8px; }

/* Forms */
.form-row { display:flex; gap:12px; margin-bottom:12px; flex-wrap:wrap; }
.form-group { flex:1; min-width:120px; }
.form-group label { display:block; color:var(--text2); font-size:12px; margin-bottom:4px; }
.form-group input, .form-group select, .form-group textarea {
  width:100%; padding:10px 12px; background:rgba(11,14,17,0.8); border:1px solid rgba(255,255,255,0.08);
  border-radius:8px; color:var(--text); font-size:14px; outline:none; transition:border-color .2s, box-shadow .2s;
}
.form-group input:focus, .form-group select:focus, .form-group textarea:focus {
  border-color:var(--yellow); box-shadow:0 0 0 2px rgba(240,185,11,0.15);
}
.form-group textarea { resize:vertical; min-height:80px; line-height:1.6; }

/* Auto-fill text area */
.autofill-box {
  background:var(--bg); border:1px dashed var(--border); border-radius:8px;
  padding:12px; margin-bottom:12px; cursor:pointer; transition:all .2s;
}
.autofill-box:hover { border-color:var(--yellow); }
.autofill-box textarea {
  width:100%; background:transparent; border:none; color:var(--text);
  font-size:13px; outline:none; resize:none; min-height:50px; line-height:1.5;
}
.autofill-hint { font-size:11px; color:var(--text2); margin-top:4px; }
.autofill-result { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }
.autofill-tag { padding:3px 8px; background:var(--green); color:#000; border-radius:10px; font-size:11px; font-weight:bold; animation:fadeIn .3s; }
@keyframes fadeIn { from{opacity:0;transform:scale(.9)} to{opacity:1;transform:scale(1)} }

.btn {
  width:100%; padding:14px; background:var(--yellow); color:#000;
  border:none; border-radius:8px; font-size:16px; font-weight:bold;
  cursor:pointer; transition:all .2s; position:relative; overflow:hidden;
}
.btn::after {
  content:''; position:absolute; inset:0;
  background:linear-gradient(135deg, transparent 40%, rgba(255,255,255,0.2) 50%, transparent 60%);
  transform:translateX(-100%); transition:transform .5s;
}
.btn:hover { background:#d4a50a; transform:translateY(-1px); box-shadow:0 4px 20px rgba(240,185,11,0.3); }
.btn:hover::after { transform:translateX(100%); }
.btn:disabled { opacity:.5; cursor:not-allowed; transform:none; box-shadow:none; }

/* Mode Tabs */
.mode-tabs { display:flex; gap:0; margin-bottom:20px; border-radius:12px; overflow:hidden; border:1px solid rgba(255,255,255,0.07); }
.mode-tab {
  flex:1; padding:14px; text-align:center; cursor:pointer;
  background:rgba(22,26,31,0.8); backdrop-filter:blur(12px);
  color:var(--text2); font-size:14px; transition:all .2s;
  border-right:1px solid rgba(255,255,255,0.05); position:relative;
}
.mode-tab:last-child { border-right:none; }
.mode-tab:first-child { border-radius:12px 0 0 12px; }
.mode-tab:last-child { border-radius:0 12px 12px 0; }
.mode-tab:hover { background:rgba(240,185,11,0.05); color:var(--text); }
.mode-tab.active { background:var(--yellow); color:#000; font-weight:bold; }

/* Profile Section */
.profile-toggle { cursor:pointer; color:var(--yellow); font-size:13px; }
.profile-content { display:none; margin-top:12px; }
.profile-content.show { display:block; }

/* Results */
#result { display:none; }

.score-hero {
  text-align:center; padding:32px 24px;
  background:rgba(22,26,31,0.9); backdrop-filter:blur(12px);
  border-radius:12px; margin-bottom:16px; border:1px solid var(--border-gold);
  position:relative; overflow:hidden;
}
.score-hero::before {
  content:''; position:absolute; inset:0;
  background:radial-gradient(ellipse 60% 50% at 50% 30%, rgba(240,185,11,0.06) 0%, transparent 70%);
  pointer-events:none;
}
.score-big { font-size:80px; font-weight:900; line-height:1; font-variant-numeric:tabular-nums; position:relative; }
.score-big.a { color:var(--green); animation:scoreGlow 2s ease-in-out infinite; }
.score-big.b { color:var(--yellow); animation:scoreGlow 2s ease-in-out infinite; }
.score-big.c { color:#ff9800; animation:scoreGlow 2s ease-in-out infinite; }
.score-big.d { color:var(--red); animation:scoreGlow 2s ease-in-out infinite; }
@keyframes scoreGlow { 0%,100%{filter:drop-shadow(0 0 16px currentColor)} 50%{filter:drop-shadow(0 0 32px currentColor)} }
.score-label { font-size:14px; color:var(--text2); margin-top:4px; }
.score-num { font-size:36px; font-weight:900; margin-top:8px; font-variant-numeric:tabular-nums; }
.tier-badge {
  display:inline-block; padding:4px 12px; border-radius:20px;
  font-size:13px; font-weight:bold; margin-top:8px;
}
.tier-badge.t1 { background:#0ecb8133; color:var(--green); border:1px solid var(--green); }
.tier-badge.t2 { background:#f0b90b33; color:var(--yellow); border:1px solid var(--yellow); }
.tier-badge.t3 { background:#1e88e533; color:var(--blue); border:1px solid var(--blue); }
.tier-badge.t4 { background:#ff980033; color:#ff9800; border:1px solid #ff9800; }
.tier-badge.t5 { background:#f6465d33; color:var(--red); border:1px solid var(--red); }

.summary-text { font-size:16px; margin-top:12px; color:var(--text); }

/* Analysis sections */
.analysis-section { margin-bottom:8px; }
.analysis-section h4 { color:var(--yellow); font-size:13px; margin-bottom:4px; }
.analysis-section p { color:var(--text2); font-size:14px; line-height:1.6; }

.tag-list { display:flex; flex-wrap:wrap; gap:8px; margin-top:8px; }
.tag { padding:8px 14px; border-radius:8px; font-size:13px; line-height:1.4; transition:transform .15s; }
.tag:hover { transform:translateY(-1px); }
.tag.risk { background:var(--red-dim); color:var(--red); border:1px solid rgba(246,70,93,0.3); }
.tag.opp { background:var(--green-dim); color:var(--green); border:1px solid rgba(14,203,129,0.3); }

.score-bar-row { display:flex; align-items:center; margin-bottom:10px; }
.score-bar-label { width:100px; font-size:12px; color:var(--text2); }
.score-bar-track { flex:1; height:8px; background:rgba(11,14,17,0.6); border-radius:4px; overflow:hidden; border:1px solid rgba(255,255,255,0.04); }
.score-bar-fill { height:100%; border-radius:4px; transition:width .8s ease-out; position:relative; }
.score-bar-fill::after { content:''; position:absolute; inset:0; background:linear-gradient(90deg, transparent, rgba(255,255,255,0.2)); border-radius:4px; }
.score-bar-fill.macro { background:var(--blue); }
.score-bar-fill.market { background:var(--yellow); }
.score-bar-fill.fund { background:var(--green); }
.score-bar-val { width:50px; text-align:right; font-size:12px; color:var(--text2); font-variant-numeric:tabular-nums; }

.advice-box { background:var(--card2); border-radius:8px; padding:16px; margin-top:8px; }
.advice-item { padding:6px 0; font-size:14px; line-height:1.5; border-bottom:1px solid var(--border); }
.advice-item:last-child { border-bottom:none; }
.advice-item.warning { color:var(--red); }

/* Reasoning evaluation */
.eval-box { margin-top:12px; }
.eval-point { color:var(--green); font-size:13px; padding:3px 0; }
.eval-warning { color:var(--red); font-size:13px; padding:3px 0; }

/* Data sources */
.sources { display:flex; gap:6px; flex-wrap:wrap; margin-top:12px; justify-content:center; }
.source-badge { padding:4px 10px; border-radius:6px; font-size:10px; font-weight:600; transition:all .2s; }
.source-badge.on { background:var(--green-dim); color:var(--green); border:1px solid rgba(14,203,129,0.3); }
.source-badge.off { background:rgba(43,49,57,0.5); color:var(--text2); border:1px solid rgba(255,255,255,0.05); }

/* Market data grid */
.data-grid { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.data-item { padding:10px 12px; background:rgba(11,14,17,0.6); border-radius:8px; border:1px solid rgba(255,255,255,0.04); transition:border-color .2s; }
.data-item:hover { border-color:rgba(240,185,11,0.15); }
.data-item .label { font-size:11px; color:var(--text2); }
.data-item .value { font-size:15px; font-weight:bold; margin-top:2px; font-variant-numeric:tabular-nums; }
.data-item .value.up { color:var(--green); }
.data-item .value.down { color:var(--red); }

.loading { text-align:center; padding:40px; color:var(--text2); }
.loading .spinner-wrap { position:relative; display:inline-block; width:56px; height:56px; }
.loading .spinner { display:inline-block; width:56px; height:56px; border:2px solid rgba(240,185,11,0.15); border-top-color:var(--yellow); border-radius:50%; animation:spin 1s linear infinite; }
.loading .spinner-core { position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); width:20px; height:20px; border-radius:50%; background:var(--yellow); box-shadow:0 0 16px rgba(240,185,11,0.8); }
.loading .spinner-ping { position:absolute; inset:8px; border-radius:50%; background:rgba(240,185,11,0.12); animation:ping 1.5s cubic-bezier(0,0,0.2,1) infinite; }
@keyframes spin { to { transform:rotate(360deg); } }
@keyframes ping { 75%,100% { transform:scale(2); opacity:0; } }
.loading .source-pills { display:flex; justify-content:center; gap:6px; margin-top:12px; flex-wrap:wrap; }
.loading .source-pill { font-size:10px; padding:3px 10px; border-radius:4px; background:var(--gold-dim); color:var(--yellow); border:1px solid rgba(240,185,11,0.2); animation:pillPulse 1.5s ease-in-out infinite; }
.loading .source-pill:nth-child(2) { animation-delay:0.3s; }
.loading .source-pill:nth-child(3) { animation-delay:0.6s; }
.loading .source-pill:nth-child(4) { animation-delay:0.9s; }
@keyframes pillPulse { 0%,100%{opacity:0.3} 50%{opacity:1} }

.link-row { display:flex; gap:12px; margin-top:8px; }
.link-row a { color:var(--yellow); text-decoration:none; font-size:13px; }
.link-row a:hover { text-decoration:underline; }

/* ── Binance Web3 Wallet Panel ── */
.wallet-panel { border:1px solid var(--border-gold); background:rgba(22,26,31,0.85); backdrop-filter:blur(12px); }
.wallet-header {
  display:flex; align-items:center; justify-content:space-between;
  padding-bottom:12px; border-bottom:1px solid var(--border); margin-bottom:12px;
}
.wallet-logo { display:flex; align-items:center; gap:8px; }
.wallet-logo img, .wallet-logo svg { width:24px; height:24px; }
.wallet-logo span { font-weight:bold; color:var(--yellow); font-size:15px; }

.wallet-connect-btn {
  padding:8px 20px; background:var(--yellow); color:#000; border:none;
  border-radius:20px; font-size:13px; font-weight:bold; cursor:pointer;
  transition:all .2s;
}
.wallet-connect-btn:hover { background:#d4a50a; }
.wallet-connect-btn.connected { background:var(--green); }

.wallet-status { font-size:12px; color:var(--text2); margin-bottom:12px; }
.wallet-addr { font-family:monospace; font-size:11px; color:var(--green); word-break:break-all; }

.wallet-token-info { margin-bottom:12px; }
.wallet-token-row { display:flex; justify-content:space-between; align-items:center; padding:6px 0; border-bottom:1px solid var(--border); }
.wallet-token-row:last-child { border-bottom:none; }
.wallet-token-label { font-size:12px; color:var(--text2); }
.wallet-token-val { font-size:13px; font-weight:bold; }

/* Trade section */
.trade-tabs { display:flex; gap:0; margin-bottom:12px; }
.trade-tab {
  flex:1; padding:8px; text-align:center; cursor:pointer;
  font-size:13px; font-weight:bold; border:1px solid var(--border);
  transition:all .2s;
}
.trade-tab:first-child { border-radius:6px 0 0 6px; }
.trade-tab:last-child { border-radius:0 6px 6px 0; }
.trade-tab.buy.active { background:var(--green); color:#000; border-color:var(--green); }
.trade-tab.sell.active { background:var(--red); color:#fff; border-color:var(--red); }
.trade-tab:not(.active) { background:var(--card2); color:var(--text2); }

.trade-execute-btn {
  width:100%; padding:12px; border:none; border-radius:8px;
  font-size:15px; font-weight:bold; cursor:pointer; transition:all .2s;
}
.trade-execute-btn.buy { background:var(--green); color:#000; }
.trade-execute-btn.sell { background:var(--red); color:#fff; }
.trade-execute-btn:hover { opacity:.9; }
.trade-execute-btn:disabled { opacity:.4; cursor:not-allowed; }

.wallet-security { margin-top:12px; padding:8px 12px; background:var(--bg); border-radius:6px; }
.wallet-security-item { font-size:11px; padding:2px 0; }
.wallet-security-item.safe { color:var(--green); }
.wallet-security-item.warn { color:var(--red); }

.wallet-placeholder {
  text-align:center; padding:30px 16px; color:var(--text2);
}
.wallet-placeholder p { font-size:13px; margin-top:8px; line-height:1.5; }

/* Chat UI */
.chat-msg { display:flex; gap:10px; margin-bottom:14px; align-items:flex-start; }
.chat-msg.user { flex-direction:row-reverse; }
.chat-avatar { width:32px; height:32px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:18px; flex-shrink:0; }
.chat-msg.agent .chat-avatar { background:rgba(240,185,11,0.15); }
.chat-msg.user .chat-avatar { background:rgba(14,203,129,0.15); }
.chat-bubble { max-width:85%; padding:10px 14px; border-radius:12px; font-size:13px; line-height:1.6; word-break:break-word; white-space:pre-wrap; }
.chat-bubble.agent { background:var(--card2); color:var(--text); border-bottom-left-radius:4px; }
.chat-bubble.user { background:rgba(240,185,11,0.12); color:var(--text); border-bottom-right-radius:4px; }
.chat-bubble.agent strong, .chat-bubble.agent b { color:var(--yellow); }
.chat-bubble .tool-indicator { display:flex; flex-wrap:wrap; gap:4px; margin-bottom:8px; }
.chat-bubble .tool-pill { display:inline-flex; align-items:center; gap:3px; font-size:10px; padding:2px 8px; border-radius:4px; background:var(--gold-dim); color:var(--yellow); border:1px solid rgba(240,185,11,0.2); font-weight:600; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
.chat-typing { display:flex; gap:4px; padding:8px 14px; }
.chat-typing span { width:6px; height:6px; background:var(--yellow); border-radius:50%; animation:typing 1.2s infinite; }
.chat-typing span:nth-child(2) { animation-delay:0.2s; }
.chat-typing span:nth-child(3) { animation-delay:0.4s; }
@keyframes typing { 0%,100%{opacity:0.3;transform:translateY(0)} 50%{opacity:1;transform:translateY(-4px)} }
.chat-suggest-btn { background:rgba(22,26,31,0.8); border:1px solid rgba(255,255,255,0.08); color:var(--text2); padding:8px 14px; border-radius:20px; font-size:12px; cursor:pointer; transition:all .2s; backdrop-filter:blur(8px); }
.chat-suggest-btn:hover { border-color:var(--yellow); color:var(--yellow); background:var(--gold-dim); transform:translateY(-1px); }
</style>
</head>
<body>

<!-- Circuit Board Background -->
<div class="circuit-bg" aria-hidden="true"></div>

<div class="header">
  <div class="header-inner">
    <div class="header-left">
      <!-- Mantis Shrimp SVG Logo -->
      <div class="shrimp-glow">
        <svg width="40" height="40" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Alpha PiPiXia mascot">
          <ellipse cx="20" cy="22" rx="11" ry="7" fill="#F0B90B" opacity="0.15"/>
          <path d="M10 22 Q14 16 20 15 Q26 16 30 22 Q26 28 20 29 Q14 28 10 22Z" fill="#F0B90B" opacity="0.9"/>
          <path d="M13 20 Q20 18 27 20" stroke="#0B0E11" stroke-width="0.8" opacity="0.5"/>
          <path d="M12 23 Q20 21 28 23" stroke="#0B0E11" stroke-width="0.8" opacity="0.5"/>
          <path d="M13 26 Q20 24 27 26" stroke="#0B0E11" stroke-width="0.8" opacity="0.4"/>
          <circle cx="20" cy="13" r="5" fill="#F0B90B"/>
          <circle cx="17.5" cy="11.5" r="1.5" fill="#0B0E11"/>
          <circle cx="22.5" cy="11.5" r="1.5" fill="#0B0E11"/>
          <circle cx="17.8" cy="11.2" r="0.5" fill="#F0B90B"/>
          <circle cx="22.8" cy="11.2" r="0.5" fill="#F0B90B"/>
          <path d="M15 14 L10 10 L8 13 L12 15" fill="#F0B90B" opacity="0.85"/>
          <path d="M25 14 L30 10 L32 13 L28 15" fill="#F0B90B" opacity="0.85"/>
          <path d="M18 9 Q16 5 12 3" stroke="#F0B90B" stroke-width="1" stroke-linecap="round" opacity="0.7"/>
          <path d="M22 9 Q24 5 28 3" stroke="#F0B90B" stroke-width="1" stroke-linecap="round" opacity="0.7"/>
          <path d="M14 27 L11 33 L13 33 L15 30" fill="#F0B90B" opacity="0.75"/>
          <path d="M26 27 L29 33 L27 33 L25 30" fill="#F0B90B" opacity="0.75"/>
          <path d="M18 28 L17 35 L20 34 L23 35 L22 28" fill="#F0B90B" opacity="0.8"/>
          <circle cx="20" cy="20" r="19" stroke="#F0B90B" stroke-width="0.5" opacity="0.2"/>
        </svg>
      </div>
      <div>
        <h1>Alpha <span class="gold">\u76ae\u76ae\u867e-3.0</span></h1>
        <p class="subtitle">Multi-source AI Research System <span style="opacity:0.5">|</span> \u591a\u6e90\u667a\u80fd\u6295\u7814\u7cfb\u7edf</p>
      </div>
    </div>
    <div class="header-right">
      <div style="display:flex;align-items:center;gap:6px">
        <span class="status-dot"></span>
        <span style="font-size:11px;color:var(--text2)">Live</span>
      </div>
      <div style="width:1px;height:20px;background:rgba(255,255,255,0.1)"></div>
      <span class="llm-badge """ + ("" if CLAUDE_API_KEY else "off") + """">""" + ("\u2728 AI Agent" if CLAUDE_API_KEY else "Rule Engine") + """</span>
      <div class="lang-toggle">
        <button class="lang-btn active" onclick="setLang('cn')" id="langCn">CN</button>
        <button class="lang-btn" onclick="setLang('en')" id="langEn">EN</button>
      </div>
      <div class="openclaw-badge">&#x1F99E; \u5c0f\u9f99\u867e\u5927\u8d5b</div>
    </div>
  </div>
</div>

<div class="main-layout">
<div class="left-panel">

  <!-- User Profile -->
  <div class="card">
    <div class="card-title">
      <span>&#x1F464;</span> <span data-i="profile_title">My Trading Style</span>
      <span class="profile-toggle" onclick="toggleProfile()" data-i="toggle">[Show/Hide]</span>
    </div>
    <div class="profile-content show" id="profileSection">
      <!-- Auto-fill box -->
      <div class="autofill-box" id="autofillBox">
        <textarea id="autofillInput" placeholder="" data-i-ph="autofill_ph" oninput="autoFillDebounce()"></textarea>
        <div class="autofill-hint" data-i="autofill_hint">Type naturally and we'll auto-detect your preferences</div>
        <div class="autofill-result" id="autofillResult"></div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label data-i="budget_label">Budget (USD)</label>
          <input type="number" id="budget" placeholder="e.g. 1000" value="">
        </div>
        <div class="form-group">
          <label data-i="risk_label">Risk Tolerance</label>
          <select id="riskPref">
            <option value="conservative" data-i-opt="risk_conservative">Can't afford to lose</option>
            <option value="moderate" selected data-i-opt="risk_moderate">OK with some volatility</option>
            <option value="aggressive" data-i-opt="risk_aggressive">High risk high reward</option>
          </select>
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label data-i="strategy_label">Strategy</label>
          <select id="strategy">
            <option value="short" data-i-opt="strat_short">Scalping - quick in/out</option>
            <option value="swing" selected data-i-opt="strat_swing">Swing - ride the wave</option>
            <option value="long" data-i-opt="strat_long">HODL - long term hold</option>
          </select>
        </div>
        <div class="form-group">
          <label data-i="exp_label">Experience</label>
          <select id="experience">
            <option value="beginner" data-i-opt="exp_beginner">Newbie (&lt;1yr)</option>
            <option value="intermediate" data-i-opt="exp_intermediate">Some experience (1-3yr)</option>
            <option value="expert" selected data-i-opt="exp_expert">Veteran (3yr+)</option>
          </select>
        </div>
      </div>
    </div>
  </div>

  <!-- Mode Tabs -->
  <div class="mode-tabs">
    <div class="mode-tab active" onclick="switchMode('query')" id="tabQuery" data-i="mode_a">Mode A: Token Lookup</div>
    <div class="mode-tab" onclick="switchMode('text')" id="tabText" data-i="mode_b">Mode B: Text Analysis</div>
    <div class="mode-tab" onclick="switchMode('chat')" id="tabChat" data-i="mode_c" style="color:var(--yellow)">Mode C: AI Agent</div>
  </div>

  <!-- Mode A: Token Query -->
  <div id="modeQuery">
    <div class="card">
      <div class="card-title"><span>&#x1F50D;</span> <span data-i="query_title">Enter token name, symbol, or contract address</span></div>
      <div class="form-row">
        <div class="form-group" style="flex:3">
          <input type="text" id="tokenInput" placeholder="e.g. SHELL / BNB / 0x..." data-i-ph="query_ph" onkeydown="if(event.key==='Enter')doAnalyze()">
        </div>
        <div class="form-group" style="flex:1">
          <select id="chainSelect">
            <option value="" data-i-opt="chain_auto">Auto Detect</option>
            <option value="56">BSC</option>
            <option value="1">Ethereum</option>
            <option value="8453">Base</option>
            <option value="CT_501">Solana</option>
          </select>
        </div>
      </div>
      <button class="btn" onclick="doAnalyze()" id="btnAnalyze" data-i="btn_analyze">Start Analysis</button>
    </div>
  </div>

  <!-- Mode B: Text Analysis -->
  <div id="modeText" style="display:none">
    <div class="card">
      <div class="card-title"><span>&#x1F4AC;</span> <span data-i="text_title">Describe the token you want to buy and why</span></div>
      <div class="form-group">
        <textarea id="textInput" placeholder="" data-i-ph="text_ph" style="min-height:120px"></textarea>
      </div>
      <button class="btn" onclick="doTextAnalyze()" id="btnTextAnalyze" data-i="btn_text_analyze">AI Analysis</button>
    </div>
  </div>

  <!-- Mode C: AI Agent Chat -->
  <div id="modeChat" style="display:none">
    <div class="card" style="padding:0;overflow:hidden">
      <div style="padding:12px 16px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center">
        <div>
          <span style="font-size:14px;font-weight:bold;color:var(--yellow)" data-i="chat_title">AI Agent Dialogue</span>
          <span id="agentStatusBadge" style="margin-left:8px;font-size:10px;padding:2px 8px;border-radius:10px;background:rgba(240,185,11,0.15);color:var(--yellow)">Agent</span>
        </div>
        <button onclick="clearChat()" style="background:none;border:1px solid var(--border);color:var(--text2);padding:4px 10px;border-radius:6px;cursor:pointer;font-size:11px" data-i="chat_clear">Clear</button>
      </div>
      <div id="chatMessages" style="height:420px;overflow-y:auto;padding:16px;scroll-behavior:smooth">
        <div class="chat-msg agent">
          <div class="chat-avatar">&#x1F990;</div>
          <div class="chat-bubble agent" data-i="chat_welcome">Hi! I'm Alpha PiPiXia Agent. Ask me anything about crypto tokens, market trends, or investment analysis. Try: "Analyze SHELL" or "What's trending today?"</div>
        </div>
      </div>
      <div style="padding:12px 16px;border-top:1px solid var(--border);display:flex;gap:8px">
        <input type="text" id="chatInput" placeholder="" data-i-ph="chat_input_ph" style="flex:1;background:var(--bg2);border:1px solid var(--border);border-radius:8px;padding:10px 14px;color:var(--text);font-size:13px;outline:none" onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();sendChat()}">
        <button onclick="sendChat()" id="chatSendBtn" style="background:var(--yellow);color:#000;border:none;padding:10px 20px;border-radius:8px;font-weight:bold;cursor:pointer;font-size:13px;white-space:nowrap" data-i="chat_send">Send</button>
      </div>
    </div>
    <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap" id="chatSuggestions">
      <button class="chat-suggest-btn" onclick="quickChat(this.textContent)">&#x1F50D; Analyze SHELL</button>
      <button class="chat-suggest-btn" onclick="quickChat(this.textContent)">&#x1F525; What's trending?</button>
      <button class="chat-suggest-btn" onclick="quickChat(this.textContent)">&#x1F4B0; Smart Money flow</button>
      <button class="chat-suggest-btn" onclick="quickChat(this.textContent)">&#x1F4CA; Market overview</button>
    </div>
  </div>

  <!-- Loading -->
  <div id="loading" style="display:none">
    <div class="loading card">
      <div class="spinner-wrap">
        <div class="spinner"></div>
        <div class="spinner-ping"></div>
        <div class="spinner-core"></div>
      </div>
      <p style="margin-top:16px;font-weight:600;color:#fff" data-i="loading_text">Fetching data from multiple sources...</p>
      <p style="font-size:12px;margin-top:4px;color:var(--text2)">CoinMarketCap + RootData + Binance</p>
      <div class="source-pills">
        <span class="source-pill">CMC</span>
        <span class="source-pill">RootData</span>
        <span class="source-pill">Binance</span>
        <span class="source-pill">W3W</span>
      </div>
    </div>
  </div>

  <!-- Results -->
  <div id="result"></div>

</div>

<!-- Right Panel: Binance Web3 Wallet -->
<div class="right-panel">
  <div class="card wallet-panel" id="walletPanel">
    <div class="wallet-header">
      <div class="wallet-logo">
        <svg viewBox="0 0 24 24" fill="var(--yellow)" xmlns="http://www.w3.org/2000/svg"><path d="M12 2L6.5 7.5L8.62 9.62L12 6.24L15.38 9.62L17.5 7.5L12 2ZM2 12L4.12 9.88L6.24 12L4.12 14.12L2 12ZM6.5 16.5L12 22L17.5 16.5L15.38 14.38L12 17.76L8.62 14.38L6.5 16.5ZM17.76 12L19.88 9.88L22 12L19.88 14.12L17.76 12ZM12 9.76L9.76 12L12 14.24L14.24 12L12 9.76Z"/></svg>
        <span>Binance Web3</span>
      </div>
      <button class="wallet-connect-btn" id="walletConnectBtn" onclick="connectWallet()" data-i="wallet_connect">Connect Wallet</button>
    </div>

    <!-- Wallet not connected state -->
    <div id="walletDisconnected">
      <div class="wallet-placeholder">
        <svg viewBox="0 0 48 48" fill="var(--yellow)" xmlns="http://www.w3.org/2000/svg" style="width:48px;height:48px;opacity:0.6"><path d="M24 4L13 15L17.24 19.24L24 12.48L30.76 19.24L35 15L24 4ZM4 24L8.24 19.76L12.48 24L8.24 28.24L4 24ZM13 33L24 44L35 33L30.76 28.76L24 35.52L17.24 28.76L13 33ZM35.52 24L39.76 19.76L44 24L39.76 28.24L35.52 24ZM24 19.52L19.52 24L24 28.48L28.48 24L24 19.52Z"/></svg>
        <p data-i="wallet_desc" style="margin:12px 0 0 0;font-size:13px;line-height:1.6">Connect your Binance Web3 Wallet to trade directly from analysis results. Supports buy/sell, security checks, and real-time prices.</p>
        <div style="margin-top:16px">
          <a href="https://www.binance.com/zh-CN/web3wallet" target="_blank" style="color:var(--yellow);font-size:12px;text-decoration:none">Download Binance Web3 Wallet &#x2192;</a>
        </div>
      </div>
    </div>

    <!-- Wallet connected state -->
    <div id="walletConnected" style="display:none">
      <div class="wallet-status" style="margin-bottom:12px">
        <div style="display:flex;align-items:center;gap:6px;margin-bottom:4px">
          <span style="width:6px;height:6px;border-radius:50%;background:var(--green);display:inline-block"></span>
          <span style="font-size:11px;color:var(--green);font-weight:600" data-i="wallet_connected_label">Connected</span>
          <span style="font-size:11px;color:var(--yellow);font-weight:600" id="walletChainInfo">BSC</span>
        </div>
        <span class="wallet-addr" id="walletAddr" style="font-family:monospace;font-size:11px;color:var(--text2);word-break:break-all">0x...1234</span>
      </div>

      <!-- Wallet Balance Card -->
      <div style="background:linear-gradient(135deg,rgba(240,185,11,0.12),rgba(14,203,129,0.08));border:1px solid rgba(240,185,11,0.25);border-radius:10px;padding:16px;margin-bottom:16px">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
          <span style="font-size:11px;color:var(--text2);font-weight:600;text-transform:uppercase;letter-spacing:0.5px" data-i="w_balance_label">Wallet Balance</span>
          <button onclick="refreshBalance()" style="background:rgba(240,185,11,0.15);border:1px solid rgba(240,185,11,0.3);color:var(--yellow);cursor:pointer;font-size:10px;padding:3px 10px;border-radius:12px;font-weight:600" data-i="w_refresh">Refresh</button>
        </div>
        <div style="font-size:28px;font-weight:800;color:#fff;margin:4px 0;font-variant-numeric:tabular-nums" id="walletBnbBalance">-- BNB</div>
        <div style="font-size:13px;color:var(--text2)" id="walletBnbUsd">&#x2248; $--</div>
        <div id="balanceDebug" style="font-size:10px;color:var(--text2);margin-top:4px;display:none"></div>
      </div>

      <!-- Token info synced from analysis -->
      <div id="walletTokenInfo" style="display:none">
        <div style="font-size:14px;font-weight:700;color:var(--yellow);margin-bottom:10px;display:flex;align-items:center;gap:6px">
          <span>&#x1F4CA;</span> <span id="walletTokenName">--</span>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:12px">
          <div style="background:rgba(11,14,17,0.5);border-radius:6px;padding:8px 10px">
            <div style="font-size:10px;color:var(--text2)" data-i="w_price">Price</div>
            <div style="font-size:13px;font-weight:700;margin-top:2px" id="wPrice">--</div>
          </div>
          <div style="background:rgba(11,14,17,0.5);border-radius:6px;padding:8px 10px">
            <div style="font-size:10px;color:var(--text2)" data-i="w_mcap">Market Cap</div>
            <div style="font-size:13px;font-weight:700;margin-top:2px" id="wMcap">--</div>
          </div>
          <div style="background:rgba(11,14,17,0.5);border-radius:6px;padding:8px 10px">
            <div style="font-size:10px;color:var(--text2)" data-i="w_liq">Liquidity</div>
            <div style="font-size:13px;font-weight:700;margin-top:2px" id="wLiq">--</div>
          </div>
          <div style="background:rgba(11,14,17,0.5);border-radius:6px;padding:8px 10px">
            <div style="font-size:10px;color:var(--text2)" data-i="w_score">Scout Score</div>
            <div style="font-size:13px;font-weight:700;margin-top:2px" id="wScore">--</div>
          </div>
        </div>

        <!-- Security checks -->
        <div id="wSecurity" style="background:rgba(11,14,17,0.4);border-radius:8px;padding:10px 12px;margin-bottom:12px">
          <div style="font-size:11px;color:var(--yellow);font-weight:bold;margin-bottom:6px" data-i="w_security">Security Check</div>
        </div>

        <!-- Trade Action Buttons -->
        <div style="display:flex;gap:8px;margin-bottom:8px">
          <button onclick="executeTrade('buy')" style="flex:1;padding:12px;border-radius:10px;border:none;cursor:pointer;font-size:14px;font-weight:700;background:var(--green);color:#fff;transition:all .2s" onmouseover="this.style.opacity='0.85'" onmouseout="this.style.opacity='1'">
            <span data-i="trade_buy">Buy</span> &#x2192; Binance
          </button>
          <button onclick="executeTrade('sell')" style="flex:1;padding:12px;border-radius:10px;border:none;cursor:pointer;font-size:14px;font-weight:700;background:var(--red);color:#fff;transition:all .2s" onmouseover="this.style.opacity='0.85'" onmouseout="this.style.opacity='1'">
            <span data-i="trade_sell">Sell</span> &#x2192; Binance
          </button>
        </div>
        <div style="text-align:center">
          <a href="#" id="viewOnBinanceW3W" onclick="openTokenInW3W();return false" style="color:var(--text2);font-size:11px;text-decoration:none;transition:color .2s" onmouseover="this.style.color='var(--yellow)'" onmouseout="this.style.color='var(--text2)'" data-i="view_on_w3w">View on Binance Web3 &#x2192;</a>
        </div>
      </div>

      <!-- No token analyzed yet -->
      <div id="walletNoToken" style="text-align:center;padding:20px 0;color:var(--text2);font-size:12px;line-height:1.6">
        <span style="font-size:24px;display:block;margin-bottom:8px">&#x1F50D;</span>
        <span data-i="w_no_token">Search a token first, then trade here</span>
      </div>
    </div>
  </div>
</div>
</div>

<script>
// ═══════════════════════════════════════════════════════════════════════════
//  i18n System
// ═══════════════════════════════════════════════════════════════════════════
var LANG = 'cn';
var I18N = {
  cn: {
    profile_title: "\\u6211\\u7684\\u4ea4\\u6613\\u98ce\\u683c",
    toggle: "[\\u5c55\\u5f00/\\u6536\\u8d77]",
    autofill_ph: "\\u4f8b\\u5982\\uff1a\\u6211\\u6253\\u7b97\\u62ff2000U\\u505a\\u6ce2\\u6bb5\\uff0c\\u80fd\\u63a5\\u53d7\\u4e8e\\u4e00\\u5b9a\\u98ce\\u9669\\uff0c\\u73a9\\u4e86\\u4e09\\u5e74\\u4e86",
    autofill_hint: "\\u76f4\\u63a5\\u7528\\u5927\\u767d\\u8bdd\\u63cf\\u8ff0\\uff0c\\u7cfb\\u7edf\\u81ea\\u52a8\\u8bc6\\u522b\\u4f60\\u7684\\u504f\\u597d",
    budget_label: "\\u672c\\u6b21\\u8ba1\\u5212\\u6295\\u5165 (USD)",
    risk_label: "\\u6211\\u80fd\\u627f\\u53d7\\u7684\\u98ce\\u9669",
    risk_conservative: "\\u4e8f\\u4e0d\\u8d77 - \\u6c42\\u7a33\\u4e3a\\u4e3b",
    risk_moderate: "\\u80fd\\u63a5\\u53d7\\u4e00\\u5b9a\\u6ce2\\u52a8",
    risk_aggressive: "\\u9ad8\\u98ce\\u9669\\u9ad8\\u6536\\u76ca\\uff0c\\u4e8f\\u4e86\\u4e5f\\u6297\\u5f97\\u4f4f",
    strategy_label: "\\u6211\\u7684\\u6253\\u6cd5",
    strat_short: "\\u77ed\\u7ebf\\u51b2\\u6d6a - \\u5feb\\u8fdb\\u5feb\\u51fa",
    strat_swing: "\\u6ce2\\u6bb5\\u64cd\\u4f5c - \\u5403\\u4e00\\u6bb5\\u884c\\u60c5",
    strat_long: "\\u957f\\u7ebf\\u6301\\u6709 - \\u62ff\\u4f4f\\u4e0d\\u52a8",
    exp_label: "\\u5165\\u5708\\u65f6\\u95f4",
    exp_beginner: "\\u521a\\u5165\\u5708 (<1\\u5e74)",
    exp_intermediate: "\\u73a9\\u4e86\\u4e00\\u9635 (1-3\\u5e74)",
    exp_expert: "\\u8001\\u97ed\\u83dc (3\\u5e74+)",
    mode_a: "\\u6a21\\u5f0fA: \\u4ee3\\u5e01\\u67e5\\u8be2",
    mode_b: "\\u6a21\\u5f0fB: \\u6587\\u672c\\u5206\\u6790",
    mode_c: "\\u6a21\\u5f0fC: AI Agent",
    chat_title: "AI Agent \\u5bf9\\u8bdd",
    chat_clear: "\\u6e05\\u7a7a",
    chat_welcome: "\\u4f60\\u597d\\uff01\\u6211\\u662f Alpha \\u76ae\\u76ae\\u867e Agent \\ud83e\\udd90\\uff0c\\u4f60\\u7684 AI \\u6295\\u7814\\u52a9\\u624b\\u3002\\n\\n\\u4f60\\u53ef\\u4ee5\\uff1a\\n\\u2022 \\u8f93\\u5165\\u4ee3\\u5e01\\u540d\\u79f0\\u8ba9\\u6211\\u5206\\u6790\\uff0c\\u5982\\u201c\\u5206\\u6790SHELL\\u201d\\n\\u2022 \\u95ee\\u6211\\u201c\\u6700\\u8fd1\\u4ec0\\u4e48\\u5e01\\u6bd4\\u8f83\\u706b\\u201d\\n\\u2022 \\u5bf9\\u6bd4\\u4e24\\u4e2a\\u4ee3\\u5e01\\uff1a\\u201cSHELL\\u548cTST\\u54ea\\u4e2a\\u597d\\u201d\\n\\u2022 \\u67e5\\u770b\\u201c\\u806a\\u660e\\u94b1\\u5728\\u4e70\\u4ec0\\u4e48\\u201d",
    chat_input_ph: "\\u8f93\\u5165\\u4f60\\u7684\\u95ee\\u9898...\\u4f8b\\u5982:\\u5206\\u6790\\u4e00\\u4e0bSHELL",
    chat_send: "\\u53d1\\u9001",
    chat_thinking: "Agent \\u6b63\\u5728\\u601d\\u8003\\u5e76\\u8c03\\u7528\\u5de5\\u5177...",
    query_title: "\\u8f93\\u5165\\u4ee3\\u5e01\\u540d\\u79f0\\u3001\\u7b26\\u53f7\\u6216\\u5408\\u7ea6\\u5730\\u5740",
    query_ph: "\\u4f8b: SHELL / BNB / 0x...",
    chain_auto: "\\u81ea\\u52a8\\u68c0\\u6d4b",
    btn_analyze: "\\u5f00\\u59cb\\u5206\\u6790",
    text_title: "\\u63cf\\u8ff0\\u4f60\\u60f3\\u4e70\\u7684\\u4ee3\\u5e01\\u548c\\u7406\\u7531",
    text_ph: "\\u4f8b: \\u6211\\u60f3\\u4e70\\u9f99\\u867e\\u4ee3\\u5e01 (Lobster)\\uff0c\\u56e0\\u4e3a:\\n1. \\u5b83\\u662f\\u6700\\u8fd1\\u5f88\\u706b\\u7684\\u70ed\\u95e8\\u4ee3\\u5e01\\n2. CZ\\u5bf9\\u5b83\\u6709\\u8fc7\\u4e92\\u52a8\\n3. \\u793e\\u533a\\u70ed\\u5ea6\\u5f88\\u9ad8\\n4. \\u8ba1\\u5212\\u4e701000U\\uff0c\\u7ffb\\u500d\\u51fa\\u672c\\u91d1\\uff0c\\u8dcc30%\\u6b62\\u635f",
    btn_text_analyze: "AI \\u5206\\u6790",
    loading_text: "\\u6b63\\u5728\\u4ece\\u591a\\u4e2a\\u6570\\u636e\\u6e90\\u91c7\\u96c6\\u6570\\u636e\\u5e76\\u5206\\u6790...",
    wallet_connect: "\\u8fde\\u63a5\\u94b1\\u5305",
    wallet_desc: "\\u8fde\\u63a5\\u5e01\\u5b89Web3\\u94b1\\u5305\\uff0c\\u5728\\u5206\\u6790\\u7ed3\\u679c\\u65c1\\u76f4\\u63a5\\u4ea4\\u6613\\u3002\\u652f\\u6301\\u4e70\\u5165/\\u5356\\u51fa\\u3001\\u5b89\\u5168\\u68c0\\u6d4b\\u3001\\u5b9e\\u65f6\\u4ef7\\u683c\\u3002",
    wallet_connected_label: "\\u5df2\\u8fde\\u63a5",
    w_price: "\\u4ef7\\u683c", w_mcap: "\\u5e02\\u503c", w_liq: "\\u6d41\\u52a8\\u6027", w_score: "\\u4fa6\\u5bdf\\u5175\\u8bc4\\u5206",
    w_security: "\\u5b89\\u5168\\u68c0\\u6d4b",
    w_balance_label: "\\u94b1\\u5305\\u4f59\\u989d",
    w_refresh: "\\u5237\\u65b0",
    trade_buy: "\\u4e70\\u5165", trade_sell: "\\u5356\\u51fa",
    trade_exec_buy_ready: "\\u4e70\\u5165 \\u2192 \\u5e01\\u5b89\\u94b1\\u5305",
    trade_exec_sell_ready: "\\u5356\\u51fa \\u2192 \\u5e01\\u5b89\\u94b1\\u5305",
    w_no_token: "\\u5148\\u641c\\u7d22\\u4ee3\\u5e01\\uff0c\\u518d\\u8fdb\\u884c\\u4ea4\\u6613",
    // Result labels
    r_token_info: "\\u4ee3\\u5e01\\u4fe1\\u606f", r_market: "\\u5e02\\u573a\\u6570\\u636e",
    r_project: "\\u9879\\u76ee\\u80cc\\u666f (RootData)", r_analysis: "\\u667a\\u80fd\\u5206\\u6790",
    r_positioning: "\\u4ee3\\u5e01\\u5b9a\\u4f4d", r_market_assessment: "\\u5e02\\u573a\\u89e3\\u8bfb",
    r_onchain: "\\u94fe\\u4e0a\\u6d1e\\u5bdf", r_funding: "\\u878d\\u8d44\\u80cc\\u666f",
    r_breakdown: "\\u8bc4\\u5206\\u660e\\u7ec6", r_opps: "\\u6f5c\\u5728\\u5229\\u597d",
    r_risks: "\\u6f5c\\u5728\\u5229\\u7a7a", r_advice: "\\u6295\\u8d44\\u5efa\\u8bae",
    r_reasoning: "\\u4f60\\u7684\\u4e70\\u5165\\u903b\\u8f91\\u8bc4\\u4f30",
    r_macro: "\\u5b8f\\u89c2\\u73af\\u5883", r_price: "\\u4ef7\\u683c", r_mcap: "\\u5e02\\u503c",
    r_vol: "24h \\u4ea4\\u6613\\u91cf", r_fdv: "FDV", r_liq: "\\u6d41\\u52a8\\u6027",
    r_holders: "\\u6301\\u6709\\u4eba", r_chg1h: "1h \\u6da8\\u8dcc", r_chg24h: "24h \\u6da8\\u8dcc",
    r_chg7d: "7d \\u6da8\\u8dcc", r_chg30d: "30d \\u6da8\\u8dcc",
    r_top10: "Top10 \\u6301\\u4ed3", r_pairs: "\\u4ea4\\u6613\\u5bf9\\u6570",
    r_funding_total: "\\u878d\\u8d44\\u603b\\u989d", r_established: "\\u6210\\u7acb\\u65f6\\u95f4",
    r_rt_score: "RootData \\u8bc4\\u5206", r_tags: "\\u6807\\u7b7e",
    r_base_score: "\\u57fa\\u7840\\u5206", r_macro_score: "\\u5b8f\\u89c2\\u73af\\u5883",
    r_market_score: "\\u5e02\\u573a\\u6570\\u636e", r_fund_score: "\\u57fa\\u672c\\u9762",
    r_penalty: "\\u98ce\\u9669\\u6263\\u5206",
    r_btc_price: "BTC \\u4ef7\\u683c", r_fng: "\\u6050\\u614c\\u8d2a\\u5a6a\\u6307\\u6570",
    r_report_time: "\\u62a5\\u544a\\u65f6\\u95f4", r_disclaimer: "\\u514d\\u8d23\\u58f0\\u660e: \\u672c\\u62a5\\u544a\\u4ec5\\u4f9b\\u53c2\\u8003\\uff0c\\u4e0d\\u6784\\u6210\\u6295\\u8d44\\u5efa\\u8bae\\u3002",
    r_data_from: "\\u6570\\u636e\\u6765\\u6e90",
    view_on_w3w: "\\u5728\\u5e01\\u5b89Web3\\u94b1\\u5305\\u4e2d\\u67e5\\u770b \\u2192",
  },
  en: {
    profile_title: "My Trading Style",
    toggle: "[Show/Hide]",
    autofill_ph: "e.g. I plan to invest 2000U swing trading, moderate risk, 3 years experience",
    autofill_hint: "Describe in your own words, we'll auto-detect your preferences",
    budget_label: "Budget (USD)",
    risk_label: "Risk Tolerance",
    risk_conservative: "Can't afford to lose - play safe",
    risk_moderate: "OK with some volatility",
    risk_aggressive: "High risk high reward, can handle losses",
    strategy_label: "My Strategy",
    strat_short: "Scalping - quick in/out",
    strat_swing: "Swing Trade - ride the wave",
    strat_long: "HODL - long term hold",
    exp_label: "Experience",
    exp_beginner: "Newbie (<1yr)",
    exp_intermediate: "Some experience (1-3yr)",
    exp_expert: "Veteran (3yr+)",
    mode_a: "Mode A: Token Lookup",
    mode_b: "Mode B: Text Analysis",
    mode_c: "Mode C: AI Agent",
    chat_title: "AI Agent Dialogue",
    chat_clear: "Clear",
    chat_welcome: "Hi! I'm Alpha PiPiXia Agent \\ud83e\\udd90, your AI research assistant.\\n\\nYou can:\\n\\u2022 Ask me to analyze any token: \\"Analyze SHELL\\"\\n\\u2022 Ask \\"What's trending today?\\"\\n\\u2022 Compare tokens: \\"SHELL vs TST\\"\\n\\u2022 Check \\"What is Smart Money buying?\\"",
    chat_input_ph: "Ask anything... e.g. Analyze SHELL",
    chat_send: "Send",
    chat_thinking: "Agent is thinking and calling tools...",
    query_title: "Enter token name, symbol, or contract address",
    query_ph: "e.g. SHELL / BNB / 0x...",
    chain_auto: "Auto Detect",
    btn_analyze: "Start Analysis",
    text_title: "Describe the token you want to buy and why",
    text_ph: "e.g. I want to buy Lobster token because:\\n1. It's a hot trending token\\n2. CZ interacted with it\\n3. Community hype is high\\n4. Plan to buy 1000U, take profit at 2x, stop loss at -30%",
    btn_text_analyze: "AI Analysis",
    loading_text: "Fetching data from multiple sources...",
    wallet_connect: "Connect Wallet",
    wallet_desc: "Connect your Binance Web3 Wallet to trade directly from analysis results. Supports buy/sell, security checks, and real-time prices.",
    wallet_connected_label: "Connected",
    w_price: "Price", w_mcap: "Market Cap", w_liq: "Liquidity", w_score: "Scout Score",
    w_security: "Security Check",
    w_balance_label: "Wallet Balance",
    w_refresh: "Refresh",
    trade_buy: "Buy", trade_sell: "Sell",
    trade_exec_buy_ready: "Buy \\u2192 Binance Wallet",
    trade_exec_sell_ready: "Sell \\u2192 Binance Wallet",
    w_no_token: "Search a token first, then trade here",
    r_token_info: "Token Info", r_market: "Market Data",
    r_project: "Project Background (RootData)", r_analysis: "Smart Analysis",
    r_positioning: "Token Positioning", r_market_assessment: "Market Assessment",
    r_onchain: "On-chain Insight", r_funding: "Funding Background",
    r_breakdown: "Score Breakdown", r_opps: "Potential Upside",
    r_risks: "Potential Risks", r_advice: "Investment Advice",
    r_reasoning: "Your Buy Logic Assessment",
    r_macro: "Macro Environment", r_price: "Price", r_mcap: "Market Cap",
    r_vol: "24h Volume", r_fdv: "FDV", r_liq: "Liquidity",
    r_holders: "Holders", r_chg1h: "1h Change", r_chg24h: "24h Change",
    r_chg7d: "7d Change", r_chg30d: "30d Change",
    r_top10: "Top10 Holdings", r_pairs: "Trading Pairs",
    r_funding_total: "Total Funding", r_established: "Established",
    r_rt_score: "RootData Score", r_tags: "Tags",
    r_base_score: "Base Score", r_macro_score: "Macro",
    r_market_score: "Market Data", r_fund_score: "Fundamentals",
    r_penalty: "Risk Penalty",
    r_btc_price: "BTC Price", r_fng: "Fear & Greed Index",
    r_report_time: "Report Time", r_disclaimer: "Disclaimer: This report is for reference only, not investment advice.",
    r_data_from: "Data Sources",
    view_on_w3w: "View on Binance Web3 Wallet \\u2192",
  }
};

function t(key) { return (I18N[LANG] || I18N.cn)[key] || key; }

function setLang(lang) {
  LANG = lang;
  document.getElementById('langCn').classList.toggle('active', lang==='cn');
  document.getElementById('langEn').classList.toggle('active', lang==='en');
  // Update all [data-i] elements
  document.querySelectorAll('[data-i]').forEach(function(el) {
    var key = el.getAttribute('data-i');
    if (I18N[lang][key]) el.textContent = I18N[lang][key];
  });
  // Update placeholders
  document.querySelectorAll('[data-i-ph]').forEach(function(el) {
    var key = el.getAttribute('data-i-ph');
    if (I18N[lang][key]) el.placeholder = I18N[lang][key];
  });
  // Update select options
  document.querySelectorAll('[data-i-opt]').forEach(function(el) {
    var key = el.getAttribute('data-i-opt');
    if (I18N[lang][key]) el.textContent = I18N[lang][key];
  });
  localStorage.setItem('scout_lang', lang);
}

// Init language
(function() {
  var saved = localStorage.getItem('scout_lang');
  if (saved) setLang(saved); else setLang('cn');
})();

// ═══════════════════════════════════════════════════════════════════════════
//  Auto-fill from Natural Text
// ═══════════════════════════════════════════════════════════════════════════
var _afTimer = null;
function autoFillDebounce() {
  if (_afTimer) clearTimeout(_afTimer);
  _afTimer = setTimeout(autoFillParse, 600);
}

function autoFillParse() {
  var text = document.getElementById('autofillInput').value.trim();
  if (!text || text.length < 4) { document.getElementById('autofillResult').innerHTML = ''; return; }

  var tags = [];

  // Detect budget
  var budgetMatch = text.match(/(\\d+)\\s*[uU美刀]/) || text.match(/\\$(\\d+)/) ||
                    text.match(/(\\d+)\\s*(?:usdt|USDT)/) || text.match(/(\\d{3,})/) ||
                    text.match(/(\\d+)\\s*(?:dollar|USD|usd)/i);
  if (budgetMatch) {
    var b = parseInt(budgetMatch[1]);
    if (b >= 10 && b <= 10000000) {
      document.getElementById('budget').value = b;
      tags.push((LANG==='cn'?'\\u6295\\u5165: ':'Budget: ') + '$' + b);
    }
  }

  // Detect risk preference
  var riskSel = document.getElementById('riskPref');
  if (/\\u4e8f\\u4e0d\\u8d77|\\u4fdd\\u5b88|\\u7a33|\\u5b89\\u5168|\\u4f4e\\u98ce\\u9669|safe|conservat|low.?risk|stable/i.test(text)) {
    riskSel.value = 'conservative';
    tags.push(LANG==='cn'?'\\u98ce\\u9669: \\u4fdd\\u5b88':'Risk: Conservative');
  } else if (/\\u6fc0\\u8fdb|\\u68ad|\\u9ad8\\u98ce\\u9669|\\u6562\\u4e8f|\\u8d4c|aggress|high.?risk|yolo|degen/i.test(text)) {
    riskSel.value = 'aggressive';
    tags.push(LANG==='cn'?'\\u98ce\\u9669: \\u6fc0\\u8fdb':'Risk: Aggressive');
  } else if (/\\u6ce2\\u52a8|\\u4e2d\\u7b49|\\u9002\\u5ea6|\\u4e00\\u5b9a\\u98ce\\u9669|\\u80fd\\u63a5\\u53d7|moder|some.?risk|medium/i.test(text)) {
    riskSel.value = 'moderate';
    tags.push(LANG==='cn'?'\\u98ce\\u9669: \\u7a33\\u5065':'Risk: Moderate');
  }

  // Detect strategy
  var stratSel = document.getElementById('strategy');
  if (/\\u77ed\\u7ebf|\\u5feb\\u8fdb\\u5feb\\u51fa|\\u65e5\\u5185|\\u51b2\\u6d6a|scalp|day.?trad|quick/i.test(text)) {
    stratSel.value = 'short';
    tags.push(LANG==='cn'?'\\u6253\\u6cd5: \\u77ed\\u7ebf':'Strategy: Scalp');
  } else if (/\\u957f\\u7ebf|\\u957f\\u671f|HODL|hodl|\\u62ff\\u4f4f|\\u4e0d\\u52a8|long.?term|hold/i.test(text)) {
    stratSel.value = 'long';
    tags.push(LANG==='cn'?'\\u6253\\u6cd5: \\u957f\\u7ebf':'Strategy: HODL');
  } else if (/\\u6ce2\\u6bb5|\\u4e2d\\u7ebf|swing|wave|\\u4e00\\u6bb5\\u884c\\u60c5/i.test(text)) {
    stratSel.value = 'swing';
    tags.push(LANG==='cn'?'\\u6253\\u6cd5: \\u6ce2\\u6bb5':'Strategy: Swing');
  }

  // Detect experience
  var expSel = document.getElementById('experience');
  if (/\\u65b0\\u624b|\\u521a\\u5165|\\u5c0f\\u767d|newbie|beginner|new.?to/i.test(text)) {
    expSel.value = 'beginner';
    tags.push(LANG==='cn'?'\\u7ecf\\u9a8c: \\u65b0\\u624b':'Exp: Newbie');
  } else if (/\\u8001\\u97ed\\u83dc|\\u591a\\u5e74|3\\u5e74|5\\u5e74|\\u4e94\\u5e74|\\u4e09\\u5e74|veteran|expert|years/i.test(text)) {
    expSel.value = 'expert';
    tags.push(LANG==='cn'?'\\u7ecf\\u9a8c: \\u8001\\u97ed\\u83dc':'Exp: Veteran');
  } else if (/\\u4e00\\u4e24\\u5e74|\\u4e00\\u5e74|\\u4e24\\u5e74|1\\u5e74|2\\u5e74|some.?exp|intermedi/i.test(text)) {
    expSel.value = 'intermediate';
    tags.push(LANG==='cn'?'\\u7ecf\\u9a8c: \\u6709\\u4e00\\u5b9a\\u7ecf\\u9a8c':'Exp: Intermediate');
  }

  var resultEl = document.getElementById('autofillResult');
  if (tags.length > 0) {
    resultEl.innerHTML = tags.map(function(t) { return '<span class="autofill-tag">' + t + '</span>'; }).join('');
  } else {
    resultEl.innerHTML = '';
  }
}

// ═══════════════════════════════════════════════════════════════════════════
//  Wallet Integration (Binance Web3 Wallet)
// ═══════════════════════════════════════════════════════════════════════════
var walletState = { connected: false, address: '', provider: null, chainId: null, bnbBalance: 0, bnbPrice: 0 };
var currentAnalysis = null;
// Trade mode handled directly via executeTrade('buy'/'sell')

// Detect if running inside Binance App browser
function isInBinance() {
  return !!(window.binancew3w && window.binancew3w.ethereum) || !!(window.ethereum && window.ethereum.isBinance);
}

// Get Binance Web3 Wallet provider (priority: binancew3w > ethereum.isBinance)
function getBinanceProvider() {
  if (window.binancew3w && window.binancew3w.ethereum) return window.binancew3w.ethereum;
  if (window.ethereum && window.ethereum.isBinance) return window.ethereum;
  return null;
}

// Generate Binance deeplink to open this page in Binance App browser
function getBinanceDeeplink() {
  var url = encodeURIComponent(window.location.href);
  return 'bnc://app.binance.com/cefi/web3/browser?url=' + url;
}

// Open token in Binance Web3 Wallet main site
function openInBinanceW3W(chainSlug, address) {
  chainSlug = chainSlug || 'bsc';
  if (!address) return;
  var url = 'https://web3.binance.com/zh-CN/token/' + chainSlug + '/' + address;
  window.open(url, '_blank');
}

async function connectWallet() {
  var btn = document.getElementById('walletConnectBtn');

  // Step 1: Try Binance Web3 Wallet provider specifically
  var provider = getBinanceProvider();

  if (!provider) {
    // No Binance provider found - show instructions with deeplink
    var deeplink = getBinanceDeeplink();
    if (LANG === 'cn') {
      var msg = '\\u672a\\u68c0\\u6d4b\\u5230\\u5e01\\u5b89Web3\\u94b1\\u5305\\u3002\\n\\n';
      msg += '\\u8bf7\\u9009\\u62e9\\u4ee5\\u4e0b\\u65b9\\u5f0f\\u8fde\\u63a5:\\n';
      msg += '1. \\u5728\\u5e01\\u5b89App\\u5185\\u7f6e\\u6d4f\\u89c8\\u5668\\u4e2d\\u6253\\u5f00\\u6b64\\u9875\\u9762\\n';
      msg += '2. \\u5b89\\u88c5\\u5e01\\u5b89Web3\\u94b1\\u5305Chrome\\u63d2\\u4ef6\\n\\n';
      msg += '\\u4e0b\\u8f7d: https://www.binance.com/zh-CN/web3wallet';
    } else {
      var msg = 'Binance Web3 Wallet not detected.\\n\\n';
      msg += 'Please connect via:\\n';
      msg += '1. Open this page in Binance App browser\\n';
      msg += '2. Install Binance Web3 Wallet Chrome extension\\n\\n';
      msg += 'Download: https://www.binance.com/en/web3wallet';
    }
    alert(msg);
    return;
  }

  try {
    btn.textContent = LANG==='cn' ? '\\u8fde\\u63a5\\u4e2d...' : 'Connecting...';

    // Request accounts via Binance W3W provider
    var accounts = await provider.request({ method: 'eth_requestAccounts' });
    if (accounts && accounts.length > 0) {
      walletState.connected = true;
      walletState.address = accounts[0];
      walletState.provider = provider;

      var chainId = await provider.request({ method: 'eth_chainId' });
      walletState.chainId = chainId;

      // Listen for account/chain changes
      provider.on('accountsChanged', function(accs) {
        if (accs.length === 0) { disconnectWallet(); }
        else { walletState.address = accs[0]; showWalletConnected(); }
      });
      provider.on('chainChanged', function(cid) {
        walletState.chainId = cid;
        document.getElementById('walletChainInfo').textContent = getChainName(cid);
      });

      showWalletConnected();
    }
  } catch (err) {
    console.error('Wallet connect error:', err);
    btn.textContent = LANG==='cn' ? '\\u8fde\\u63a5\\u94b1\\u5305' : 'Connect Wallet';
    alert((LANG==='cn'?'\\u8fde\\u63a5\\u5931\\u8d25: ':'Connection failed: ') + (err.message || err));
  }
}

function getChainName(chainId) {
  var map = { '0x38': 'BSC', '0x1': 'Ethereum', '0x2105': 'Base', '0x61': 'BSC Testnet' };
  return map[chainId] || ('Chain ' + chainId);
}

var _balanceTimer = null;

function showWalletConnected() {
  var addr = walletState.address;
  document.getElementById('walletConnectBtn').textContent = addr.slice(0,6) + '...' + addr.slice(-4);
  document.getElementById('walletConnectBtn').classList.add('connected');
  document.getElementById('walletDisconnected').style.display = 'none';
  document.getElementById('walletConnected').style.display = 'block';
  document.getElementById('walletAddr').textContent = addr;

  // Fetch BNB balance immediately
  refreshBalance();

  // Auto-refresh balance every 30s
  if (_balanceTimer) clearInterval(_balanceTimer);
  _balanceTimer = setInterval(refreshBalance, 30000);

  // If we already have analysis, sync it
  if (currentAnalysis) syncWalletToken(currentAnalysis);
}

function disconnectWallet() {
  walletState = { connected:false, address:'', provider:null, chainId:null, bnbBalance:0, bnbPrice:0 };
  if (_balanceTimer) { clearInterval(_balanceTimer); _balanceTimer = null; }
  document.getElementById('walletConnectBtn').textContent = t('wallet_connect');
  document.getElementById('walletConnectBtn').classList.remove('connected');
  document.getElementById('walletDisconnected').style.display = 'block';
  document.getElementById('walletConnected').style.display = 'none';
}

async function refreshBalance() {
  if (!walletState.connected || !walletState.provider) return;
  var debugEl = document.getElementById('balanceDebug');
  try {
    var balHex = await walletState.provider.request({
      method: 'eth_getBalance',
      params: [walletState.address, 'latest']
    });
    console.log('[Wallet] Raw balance hex:', balHex);
    if (debugEl) { debugEl.style.display='block'; debugEl.textContent='hex: '+balHex; }

    // Handle edge cases
    if (!balHex || balHex === '0x' || balHex === '0x0') {
      walletState.bnbBalance = 0;
      document.getElementById('walletBnbBalance').textContent = '0.0000 BNB';
    } else {
      // Use BigInt for precise wei-to-BNB conversion
      var weiBig = BigInt(balHex);
      var divisor = BigInt('1000000000000000000');
      var wholePart = weiBig / divisor;
      var fracPart = weiBig % divisor;
      var fracStr = fracPart.toString().padStart(18, '0').substring(0, 8);
      var bnb = parseFloat(wholePart.toString() + '.' + fracStr);
      walletState.bnbBalance = bnb;
      document.getElementById('walletBnbBalance').textContent = bnb.toFixed(4) + ' BNB';
      console.log('[Wallet] Parsed BNB balance:', bnb);
      if (debugEl) debugEl.textContent = 'hex:' + balHex + ' = ' + bnb.toFixed(6) + ' BNB';
    }

    // Fetch BNB/USDT price
    try {
      var priceResp = await fetch('https://api.binance.com/api/v3/ticker/price?symbol=BNBUSDT')
        .then(function(r){return r.json()});
      var bnbPrice = parseFloat(priceResp.price || 0);
      walletState.bnbPrice = bnbPrice;
      var usd = walletState.bnbBalance * bnbPrice;
      document.getElementById('walletBnbUsd').textContent = '\\u2248 $' + usd.toFixed(2);
    } catch(e) {
      console.error('[Wallet] Price fetch error:', e);
    }
  } catch (err) {
    console.error('[Wallet] Balance fetch error:', err);
    if (debugEl) { debugEl.style.display='block'; debugEl.textContent='Error: '+err.message; }
    // Fallback: try BSC RPC directly
    try {
      var rpcResp = await fetch('https://bsc-dataseed1.binance.org/', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({jsonrpc:'2.0',method:'eth_getBalance',params:[walletState.address,'latest'],id:1})
      }).then(function(r){return r.json()});
      if (rpcResp && rpcResp.result) {
        var weiBig = BigInt(rpcResp.result);
        var divisor = BigInt('1000000000000000000');
        var wholePart = weiBig / divisor;
        var fracPart = weiBig % divisor;
        var fracStr = fracPart.toString().padStart(18, '0').substring(0, 8);
        var bnb = parseFloat(wholePart.toString() + '.' + fracStr);
        walletState.bnbBalance = bnb;
        document.getElementById('walletBnbBalance').textContent = bnb.toFixed(4) + ' BNB';
        if (debugEl) debugEl.textContent = 'via RPC: ' + bnb.toFixed(6) + ' BNB';
        console.log('[Wallet] Fallback RPC balance:', bnb);
      }
    } catch(e2) {
      console.error('[Wallet] Fallback RPC error:', e2);
      document.getElementById('walletBnbBalance').textContent = '-- BNB';
    }
  }
}

function syncWalletToken(data) {
  currentAnalysis = data;
  var agg = data.aggregated || {};
  var r = data.result || {};
  var token = agg.token || {};
  var market = agg.market || {};

  document.getElementById('walletTokenInfo').style.display = 'block';
  var noTokenEl = document.getElementById('walletNoToken');
  if (noTokenEl) noTokenEl.style.display = 'none';
  document.getElementById('walletTokenName').textContent = '$' + (token.symbol||'?') + ' (' + (token.name||'') + ')';
  document.getElementById('wPrice').textContent = fmtPrice(market.price||0);
  document.getElementById('wMcap').textContent = fmtUsd(market.market_cap||0);
  document.getElementById('wLiq').textContent = fmtUsd(market.liquidity||0);
  document.getElementById('wScore').textContent = (r.rating||'?') + ' (' + (r.score||0) + '/100)';
  document.getElementById('wScore').style.color = r.rating === 'A' ? 'var(--green)' : r.rating === 'D' ? 'var(--red)' : 'var(--yellow)';

  // Security checks
  var secEl = document.getElementById('wSecurity');
  var secHtml = '<div style="font-size:11px;color:var(--yellow);font-weight:bold;margin-bottom:4px">' + t('w_security') + '</div>';
  var exchange = agg.exchange || {};
  if (exchange.on_binance_spot) {
    secHtml += '<div class="wallet-security-item safe">\\u2705 ' + (LANG==='cn'?'\\u5df2\\u4e0a\\u5e01\\u5b89\\u73b0\\u8d27':'Listed on Binance Spot') + '</div>';
  } else if (exchange.is_alpha) {
    secHtml += '<div class="wallet-security-item safe">\\u2705 ' + (LANG==='cn'?'\\u5df2\\u4e0a\\u5e01\\u5b89Alpha':'Listed on Binance Alpha') + '</div>';
  } else {
    secHtml += '<div class="wallet-security-item warn">\\u26a0\\ufe0f ' + (LANG==='cn'?'\\u672a\\u4e0a\\u5e01\\u5b89\\uff0c\\u8bf7\\u6ce8\\u610f\\u98ce\\u9669':'Not on Binance, use caution') + '</div>';
  }
  if (market.liquidity > 100000) {
    secHtml += '<div class="wallet-security-item safe">\\u2705 ' + (LANG==='cn'?'\\u6d41\\u52a8\\u6027\\u5145\\u8db3':'Sufficient Liquidity') + ' (' + fmtUsd(market.liquidity) + ')</div>';
  } else if (market.liquidity > 0) {
    secHtml += '<div class="wallet-security-item warn">\\u26a0\\ufe0f ' + (LANG==='cn'?'\\u6d41\\u52a8\\u6027\\u504f\\u4f4e':'Low Liquidity') + ' (' + fmtUsd(market.liquidity) + ')</div>';
  }
  if ((r.risks||[]).length > 3) {
    secHtml += '<div class="wallet-security-item warn">\\u26a0\\ufe0f ' + (LANG==='cn'?'\\u68c0\\u6d4b\\u5230'+r.risks.length+'\\u4e2a\\u98ce\\u9669\\u70b9':'Detected '+r.risks.length+' risk factors') + '</div>';
  }
  if (r.rating === 'D') {
    secHtml += '<div class="wallet-security-item warn">\\u274c ' + (LANG==='cn'?'\\u8bc4\\u5206D\\u7ea7\\uff0c\\u5efa\\u8bae\\u56de\\u907f':'Rated D, strongly avoid') + '</div>';
  }
  secEl.innerHTML = secHtml;
}

function openTokenInW3W() {
  if (!currentAnalysis) return;
  var agg = currentAnalysis.aggregated || {};
  var token = agg.token || {};
  var address = token.address || '';
  var chainId = token.chain_id || '56';
  var slugMap = { '56': 'bsc', '1': 'eth', '8453': 'base', 'CT_501': 'sol' };
  var slug = slugMap[chainId] || 'bsc';
  if (address) {
    var url = 'https://web3.binance.com/' + (LANG==='cn'?'zh-CN':'en') + '/token/' + slug + '/' + address;
    window.open(url, '_blank');
  }
}

function executeTrade(mode) {
  if (!currentAnalysis) {
    alert(LANG==='cn'?'\\u8bf7\\u5148\\u641c\\u7d22\\u4e00\\u4e2a\\u4ee3\\u5e01':'Please analyze a token first');
    return;
  }
  var agg = currentAnalysis.aggregated || {};
  var token = agg.token || {};
  var r = currentAnalysis.result || {};
  var address = token.address || '';
  var chainId = (token.chain_id || '56').toString();

  // Safety warning for D-rated tokens
  if (r.rating === 'D') {
    if (!confirm(LANG==='cn'?'\\u8be5\\u4ee3\\u5e01\\u8bc4\\u7ea7\\u4e3aD\\uff08\\u9ad8\\u98ce\\u9669\\uff09\\uff0c\\u786e\\u5b9a\\u7ee7\\u7eed\\uff1f':'This token is rated D (high risk). Continue?')) return;
  }

  var langSeg = LANG==='cn' ? 'zh-CN' : 'en';
  var slugMap = { '56': 'bsc', '1': 'eth', '8453': 'base', 'CT_501': 'sol' };
  var slug = slugMap[chainId] || 'bsc';

  if (!address) {
    // No contract address — open W3W homepage
    window.open('https://web3.binance.com/' + langSeg, '_blank');
    return;
  }

  // ── Redirect to Binance Web3 Wallet token detail page ──
  // Format: https://web3.binance.com/{lang}/token/{chain}/{address}
  // The token detail page has its own Buy/Swap buttons inside W3W
  var tokenUrl = 'https://web3.binance.com/' + langSeg + '/token/' + slug + '/' + address;

  // Append amount hint if user filled in the trade input
  var amountInput = document.getElementById('tradeAmount');
  var amount = amountInput ? parseFloat(amountInput.value) || 0 : 0;
  if (amount > 0) {
    tokenUrl += '?amount=' + amount;
  }

  window.open(tokenUrl, '_blank');
}

// ═══════════════════════════════════════════════════════════════════════════
//  Core Functions
// ═══════════════════════════════════════════════════════════════════════════
function toggleProfile() {
  document.getElementById('profileSection').classList.toggle('show');
}

function switchMode(mode) {
  document.getElementById('modeQuery').style.display = mode === 'query' ? 'block' : 'none';
  document.getElementById('modeText').style.display = mode === 'text' ? 'block' : 'none';
  document.getElementById('modeChat').style.display = mode === 'chat' ? 'block' : 'none';
  document.getElementById('tabQuery').classList.toggle('active', mode === 'query');
  document.getElementById('tabText').classList.toggle('active', mode === 'text');
  document.getElementById('tabChat').classList.toggle('active', mode === 'chat');
  // Hide result panel in chat mode
  document.getElementById('result').style.display = mode === 'chat' ? 'none' : 'block';
  document.getElementById('loading').style.display = 'none';
  if (mode === 'chat') {
    setTimeout(function(){ document.getElementById('chatInput').focus(); }, 100);
  }
}

// ═══════════════════════════════════════════════════════════════════════════
//  Mode C: AI Agent Chat
// ═══════════════════════════════════════════════════════════════════════════
var chatSessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2,6);
var chatBusy = false;

function appendChatMsg(role, content, toolInfo) {
  var container = document.getElementById('chatMessages');
  var div = document.createElement('div');
  div.className = 'chat-msg ' + role;

  var avatar = document.createElement('div');
  avatar.className = 'chat-avatar';
  avatar.textContent = role === 'agent' ? '\\ud83e\\udd90' : '\\ud83d\\udc64';

  var bubble = document.createElement('div');
  bubble.className = 'chat-bubble ' + role;

  // Format content: convert markdown-style bold and newlines
  var formatted = content
    .replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>')
    .replace(/\\n/g, '<br>');

  if (toolInfo && toolInfo.length > 0) {
    var toolHtml = '<div class="tool-indicator">';
    toolInfo.forEach(function(tc) {
      toolHtml += '<span class="tool-pill">\\ud83d\\udd27 ' + tc.tool + '</span>';
    });
    toolHtml += '</div>';
    formatted = toolHtml + formatted;
  }

  bubble.innerHTML = formatted;
  div.appendChild(avatar);
  div.appendChild(bubble);
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return div;
}

function showTypingIndicator() {
  var container = document.getElementById('chatMessages');
  var div = document.createElement('div');
  div.className = 'chat-msg agent';
  div.id = 'typingIndicator';
  div.innerHTML = '<div class="chat-avatar">\\ud83e\\udd90</div><div class="chat-bubble agent"><div class="chat-typing"><span></span><span></span><span></span></div><div style="font-size:11px;color:var(--yellow);margin-top:4px">' + t('chat_thinking') + '</div></div>';
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function hideTypingIndicator() {
  var el = document.getElementById('typingIndicator');
  if (el) el.remove();
}

function quickChat(text) {
  document.getElementById('chatInput').value = text.replace(/^[\\ud83d\\ud83e].\\s*/u, '');
  sendChat();
}

async function sendChat() {
  if (chatBusy) return;
  var input = document.getElementById('chatInput');
  var msg = input.value.trim();
  if (!msg) return;

  input.value = '';
  chatBusy = true;
  document.getElementById('chatSendBtn').disabled = true;

  // Show user message
  appendChatMsg('user', msg);

  // Show typing indicator
  showTypingIndicator();

  // Hide suggestions after first message
  document.getElementById('chatSuggestions').style.display = 'none';

  try {
    var profile = getUserProfile();
    var resp = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        message: msg,
        session_id: chatSessionId,
        profile: profile,
      }),
    });
    var data = await resp.json();

    hideTypingIndicator();

    if (data.error && !data.response) {
      appendChatMsg('agent', '\\u274c Error: ' + data.error);
    } else {
      appendChatMsg('agent', data.response || 'No response', data.tool_calls || []);

      // If tokens were analyzed, sync to wallet panel
      if (data.tokens_analyzed && data.tokens_analyzed.length > 0 && data.aggregated) {
        syncWalletToken({result: data.result, aggregated: data.aggregated});
      }
    }
  } catch(err) {
    hideTypingIndicator();
    appendChatMsg('agent', '\\u274c ' + (LANG==='cn'?'\\u7f51\\u7edc\\u9519\\u8bef\\uff0c\\u8bf7\\u91cd\\u8bd5':'Network error, please retry') + ': ' + err.message);
  }

  chatBusy = false;
  document.getElementById('chatSendBtn').disabled = false;
  input.focus();
}

function clearChat() {
  document.getElementById('chatMessages').innerHTML = '';
  chatSessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2,6);
  document.getElementById('chatSuggestions').style.display = 'flex';

  // Show welcome message again
  appendChatMsg('agent', t('chat_welcome'));

  // Notify server to clear session
  fetch('/api/chat/clear', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({session_id: chatSessionId}),
  }).catch(function(){});
}

function getUserProfile() {
  return {
    budget: parseFloat(document.getElementById('budget').value) || 0,
    risk_preference: document.getElementById('riskPref').value,
    strategy: document.getElementById('strategy').value,
    experience: document.getElementById('experience').value,
  };
}

// ── Query History (LocalStorage) ──
function saveQuery(token, result) {
  try {
    var history = JSON.parse(localStorage.getItem('r8pp_history') || '[]');
    history.unshift({
      token: token,
      symbol: (result.aggregated||{}).token ? result.aggregated.token.symbol : token,
      name: (result.aggregated||{}).token ? result.aggregated.token.name : '',
      score: (result.result||{}).score || 0,
      rating: (result.result||{}).rating || '?',
      tier: (result.result||{}).tier || '?',
      time: new Date().toISOString(),
    });
    if (history.length > 50) history = history.slice(0, 50);
    localStorage.setItem('r8pp_history', JSON.stringify(history));
  } catch(e) {}
}

function doAnalyze() {
  var token = document.getElementById('tokenInput').value.trim();
  if (!token) return;
  var chain = document.getElementById('chainSelect').value;
  var profile = getUserProfile();

  document.getElementById('loading').style.display = 'block';
  document.getElementById('result').style.display = 'none';
  document.getElementById('btnAnalyze').disabled = true;

  var params = 'token=' + encodeURIComponent(token)
    + '&chain=' + encodeURIComponent(chain)
    + '&profile=' + encodeURIComponent(JSON.stringify(profile));

  fetch('/api/analyze?' + params)
    .then(function(r) { return r.json(); })
    .then(function(data) {
      document.getElementById('loading').style.display = 'none';
      document.getElementById('btnAnalyze').disabled = false;
      renderResult(data);
      syncWalletToken(data);
      saveQuery(token, data);
    })
    .catch(function(err) {
      document.getElementById('loading').style.display = 'none';
      document.getElementById('btnAnalyze').disabled = false;
      document.getElementById('result').style.display = 'block';
      document.getElementById('result').innerHTML = '<div class="card" style="color:var(--red)">Error: ' + err + '</div>';
    });
}

function doTextAnalyze() {
  var text = document.getElementById('textInput').value.trim();
  if (!text) return;
  var profile = getUserProfile();

  document.getElementById('loading').style.display = 'block';
  document.getElementById('result').style.display = 'none';
  document.getElementById('btnTextAnalyze').disabled = true;

  fetch('/api/analyze-text', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({text: text, profile: profile})
  })
    .then(function(r) { return r.json(); })
    .then(function(data) {
      document.getElementById('loading').style.display = 'none';
      document.getElementById('btnTextAnalyze').disabled = false;
      renderResult(data);
      syncWalletToken(data);
    })
    .catch(function(err) {
      document.getElementById('loading').style.display = 'none';
      document.getElementById('btnTextAnalyze').disabled = false;
      document.getElementById('result').style.display = 'block';
      document.getElementById('result').innerHTML = '<div class="card" style="color:var(--red)">Error: ' + err + '</div>';
    });
}

function fmtUsd(v) {
  if (!v || v === 0) return '$0';
  if (v >= 1e9) return '$' + (v/1e9).toFixed(2) + 'B';
  if (v >= 1e6) return '$' + (v/1e6).toFixed(2) + 'M';
  if (v >= 1e3) return '$' + (v/1e3).toFixed(0) + 'K';
  return '$' + v.toFixed(2);
}

function fmtPrice(v) {
  if (!v || v === 0) return '$0';
  if (v >= 1) return '$' + v.toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2});
  return '$' + v.toFixed(8).replace(/0+$/, '');
}

function chgClass(v) { return v >= 0 ? 'up' : 'down'; }
function chgStr(v) { return (v >= 0 ? '+' : '') + v.toFixed(2) + '%'; }

function renderResult(data) {
  var el = document.getElementById('result');
  el.style.display = 'block';

  if (data.error) {
    el.innerHTML = '<div class="card" style="color:var(--red)">Error: ' + data.error + '</div>';
    return;
  }

  var r = data.result || {};
  var agg = data.aggregated || {};
  var token = agg.token || {};
  var market = agg.market || {};
  var project = agg.project || {};
  var onChain = agg.on_chain || {};
  var exchange = agg.exchange || {};
  var sm = agg.smart_money || {};
  var macro = agg.macro || {};
  var sources = agg.data_sources || {};

  var score = r.score || 0;
  var rating = r.rating || 'C';
  var tier = r.tier || 'T3';
  var ratingClass = rating.toLowerCase();
  var tierClass = tier.toLowerCase();

  var html = '';

  // Score Hero
  html += '<div class="score-hero">';
  html += '<div class="score-big ' + ratingClass + '">' + rating + '</div>';
  html += '<div class="score-num">' + score + ' / 100</div>';
  html += '<div class="tier-badge ' + tierClass + '">' + tier + ' ' + (r.tier_label||'') + '</div>';
  html += '<div class="summary-text">' + (r.summary||'') + '</div>';
  html += '<div class="sources">';
  html += '<span class="source-badge ' + (sources.coinmarketcap ? 'on' : 'off') + '">CMC</span>';
  html += '<span class="source-badge ' + (sources.rootdata ? 'on' : 'off') + '">RootData</span>';
  html += '<span class="source-badge ' + (sources.binance_spot ? 'on' : 'off') + '">Binance Spot</span>';
  html += '<span class="source-badge ' + (sources.binance_alpha ? 'on' : 'off') + '">Binance Alpha</span>';
  html += '<span class="source-badge ' + (sources.binance_skills ? 'on' : 'off') + '">Binance Skills</span>';
  html += '<span class="source-badge ' + (r.llm_powered ? 'on' : 'off') + '">AI</span>';
  html += '</div></div>';

  // Token Info
  html += '<div class="card">';
  html += '<div class="card-title"><span>&#x1F4CA;</span> ' + (token.symbol||'') + ' (' + (token.name||'') + ')</div>';
  html += '<div style="font-size:13px;color:var(--text2);margin-bottom:8px">' + (token.chain||'') + ' | ' + (token.address ? token.address.substring(0,20) + '...' : 'N/A') + '</div>';
  if (token.description) {
    html += '<p style="font-size:13px;color:var(--text2);line-height:1.5;margin-bottom:8px">' + token.description.substring(0, 300) + '</p>';
  }
  if (token.links) {
    html += '<div class="link-row">';
    if (token.links.website) html += '<a href="' + token.links.website + '" target="_blank">&#x1F310; Website</a>';
    if (token.links.twitter) html += '<a href="' + token.links.twitter + '" target="_blank">&#x1D54F; Twitter</a>';
    if (token.links.github) html += '<a href="' + token.links.github + '" target="_blank">&#x1F419; GitHub</a>';
    html += '</div>';
  }
  html += '</div>';

  // Market Data
  html += '<div class="card">';
  html += '<div class="card-title"><span>&#x1F4B0;</span> ' + t('r_market') + '</div>';
  html += '<div class="data-grid">';
  html += '<div class="data-item"><div class="label">' + t('r_price') + '</div><div class="value">' + fmtPrice(market.price||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_mcap') + ' (CMC #' + (market.cmc_rank||'N/A') + ')</div><div class="value">' + fmtUsd(market.market_cap||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_vol') + '</div><div class="value">' + fmtUsd(market.volume_24h||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_fdv') + '</div><div class="value">' + fmtUsd(market.fdv||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_liq') + '</div><div class="value">' + fmtUsd(market.liquidity||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_holders') + '</div><div class="value">' + (market.holders||0).toLocaleString() + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_chg1h') + '</div><div class="value ' + chgClass(market.change_1h||0) + '">' + chgStr(market.change_1h||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_chg24h') + '</div><div class="value ' + chgClass(market.change_24h||0) + '">' + chgStr(market.change_24h||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_chg7d') + '</div><div class="value ' + chgClass(market.change_7d||0) + '">' + chgStr(market.change_7d||0) + '</div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_chg30d') + '</div><div class="value ' + chgClass(market.change_30d||0) + '">' + chgStr(market.change_30d||0) + '</div></div>';
  if (market.top10_pct > 0) {
    html += '<div class="data-item"><div class="label">' + t('r_top10') + '</div><div class="value ' + (market.top10_pct > 80 ? 'down' : '') + '">' + (market.top10_pct).toFixed(1) + '%</div></div>';
  }
  if (market.num_market_pairs > 0) {
    html += '<div class="data-item"><div class="label">' + t('r_pairs') + '</div><div class="value">' + market.num_market_pairs + '</div></div>';
  }
  html += '</div></div>';

  // Holder Categories (Binance W3W data)
  var hc = agg.holder_categories || {};
  if (hc.smart_money > 0 || hc.kol > 0 || hc.binance_unique_holders > 0) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x1F465;</span> ' + (LANG==='cn'?'\\u6301\\u4ed3\\u5206\\u5e03 (Binance W3W)':'Holder Distribution (Binance W3W)') + '</div>';
    html += '<div class="data-grid">';
    if (hc.smart_money > 0) html += '<div class="data-item"><div class="label">Smart Money</div><div class="value up">' + hc.smart_money + ' (' + (hc.smart_money_pct||0).toFixed(1) + '%)</div></div>';
    if (hc.kol > 0) html += '<div class="data-item"><div class="label">KOL</div><div class="value up">' + hc.kol + ' (' + (hc.kol_pct||0).toFixed(1) + '%)</div></div>';
    if (hc.pro > 0) html += '<div class="data-item"><div class="label">' + (LANG==='cn'?'\\u4e13\\u4e1a\\u4ea4\\u6613\\u8005':'Pro Traders') + '</div><div class="value">' + hc.pro + ' (' + (hc.pro_pct||0).toFixed(1) + '%)</div></div>';
    if (hc.binance_unique_holders > 0) html += '<div class="data-item"><div class="label">' + (LANG==='cn'?'\\u5e01\\u5b89\\u7528\\u6237':'Binance Users') + '</div><div class="value">' + (hc.binance_unique_holders||0).toLocaleString() + '</div></div>';
    if (hc.kyc_holders > 0) html += '<div class="data-item"><div class="label">KYC ' + (LANG==='cn'?'\\u7528\\u6237':'Users') + '</div><div class="value">' + (hc.kyc_holders||0).toLocaleString() + '</div></div>';
    if (hc.bundler_pct > 0) html += '<div class="data-item"><div class="label">Bundler</div><div class="value ' + (hc.bundler_pct > 20 ? 'down' : '') + '">' + (hc.bundler_pct||0).toFixed(1) + '%</div></div>';
    if (hc.new_wallet_pct > 0) html += '<div class="data-item"><div class="label">' + (LANG==='cn'?'\\u65b0\\u94b1\\u5305':'New Wallets') + '</div><div class="value ' + (hc.new_wallet_pct > 15 ? 'down' : '') + '">' + (hc.new_wallet_pct||0).toFixed(1) + '%</div></div>';
    html += '</div>';

    // Buy/Sell volume bar
    var vd = agg.volume_detail || {};
    if (vd.buy_24h > 0 && vd.sell_24h > 0) {
      var buyPct = (vd.buy_24h / (vd.buy_24h + vd.sell_24h) * 100).toFixed(0);
      var sellPct = 100 - buyPct;
      html += '<div style="margin-top:12px">';
      html += '<div style="font-size:11px;color:var(--text2);margin-bottom:4px">' + (LANG==='cn'?'24h \\u4e70\\u5356\\u6bd4\\u4f8b':'24h Buy/Sell Ratio') + '</div>';
      html += '<div style="display:flex;height:12px;border-radius:6px;overflow:hidden">';
      html += '<div style="width:' + buyPct + '%;background:var(--green)"></div>';
      html += '<div style="width:' + sellPct + '%;background:var(--red)"></div>';
      html += '</div>';
      html += '<div style="display:flex;justify-content:space-between;font-size:11px;margin-top:2px">';
      html += '<span style="color:var(--green)">' + (LANG==='cn'?'\\u4e70':'Buy') + ' ' + fmtUsd(vd.buy_24h) + ' (' + buyPct + '%)</span>';
      html += '<span style="color:var(--red)">' + (LANG==='cn'?'\\u5356':'Sell') + ' ' + fmtUsd(vd.sell_24h) + ' (' + sellPct + '%)</span>';
      html += '</div>';
      if (vd.binance_net_24h) {
        var netColor = vd.binance_net_24h > 0 ? 'var(--green)' : 'var(--red)';
        html += '<div style="font-size:11px;color:' + netColor + ';margin-top:4px">' + (LANG==='cn'?'\\u5e01\\u5b89\\u7528\\u6237\\u51c0\\u4e70\\u5165':'Binance Users Net') + ': ' + (vd.binance_net_24h > 0 ? '+' : '') + fmtUsd(vd.binance_net_24h) + '</div>';
      }
      html += '</div>';
    }
    html += '</div>';
  }

  // Project Background
  if (project && project.total_funding > 0) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x1F3D7;&#xFE0F;</span> ' + t('r_project') + '</div>';
    html += '<div class="data-grid">';
    html += '<div class="data-item"><div class="label">' + t('r_funding_total') + '</div><div class="value up">' + fmtUsd(project.total_funding||0) + '</div></div>';
    html += '<div class="data-item"><div class="label">' + t('r_established') + '</div><div class="value">' + (project.established||'N/A') + '</div></div>';
    html += '<div class="data-item"><div class="label">' + t('r_rt_score') + '</div><div class="value">' + (project.rt_score||0).toFixed(1) + '</div></div>';
    html += '<div class="data-item"><div class="label">' + t('r_tags') + '</div><div class="value" style="font-size:12px">' + (project.tags||[]).join(', ') + '</div></div>';
    html += '</div>';
    if (project.one_liner) html += '<p style="font-size:13px;color:var(--text2);margin-top:8px">' + project.one_liner + '</p>';
    html += '</div>';
  }

  // Analysis
  var analysis = r.analysis || {};
  if (Object.keys(analysis).length > 0) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x1F9E0;</span> ' + t('r_analysis') + '</div>';
    if (analysis.positioning) {
      html += '<div class="analysis-section"><h4>' + t('r_positioning') + '</h4><p>' + analysis.positioning + '</p></div>';
    }
    if (analysis.market_assessment) {
      html += '<div class="analysis-section"><h4>' + t('r_market_assessment') + '</h4><p>' + analysis.market_assessment + '</p></div>';
    }
    if (analysis.on_chain_insight) {
      html += '<div class="analysis-section"><h4>' + t('r_onchain') + '</h4><p>' + analysis.on_chain_insight + '</p></div>';
    }
    if (analysis.funding_background) {
      html += '<div class="analysis-section"><h4>' + t('r_funding') + '</h4><p>' + analysis.funding_background + '</p></div>';
    }
    if (analysis.raw) {
      html += '<div class="analysis-section"><p style="white-space:pre-wrap">' + analysis.raw + '</p></div>';
    }
    html += '</div>';
  }

  // Score Breakdown
  var bd = r.score_breakdown || {};
  html += '<div class="card">';
  html += '<div class="card-title"><span>&#x1F4C8;</span> ' + t('r_breakdown') + '</div>';
  html += '<div class="score-bar-row"><div class="score-bar-label">' + t('r_base_score') + ' [' + tier + ']</div><div class="score-bar-track"><div class="score-bar-fill macro" style="width:' + (bd.base||0) + '%"></div></div><div class="score-bar-val">' + (bd.base||0) + '</div></div>';
  html += '<div class="score-bar-row"><div class="score-bar-label">' + t('r_macro_score') + '</div><div class="score-bar-track"><div class="score-bar-fill macro" style="width:' + ((bd.macro||0)/15*100) + '%"></div></div><div class="score-bar-val">' + (bd.macro||0) + '/15</div></div>';
  var mktMax = bd.market_max || 20;
  html += '<div class="score-bar-row"><div class="score-bar-label">' + t('r_market_score') + '</div><div class="score-bar-track"><div class="score-bar-fill market" style="width:' + ((bd.market||0)/mktMax*100) + '%"></div></div><div class="score-bar-val">' + (bd.market||0) + '/' + mktMax + '</div></div>';
  var fundMax = bd.fund_max || 15;
  html += '<div class="score-bar-row"><div class="score-bar-label">' + t('r_fund_score') + '</div><div class="score-bar-track"><div class="score-bar-fill fund" style="width:' + ((bd.fundamentals||0)/fundMax*100) + '%"></div></div><div class="score-bar-val">' + (bd.fundamentals||0) + '/' + fundMax + '</div></div>';
  if (bd.penalty > 0) {
    html += '<div class="score-bar-row"><div class="score-bar-label" style="color:var(--red)">' + t('r_penalty') + '</div><div class="score-bar-track"><div class="score-bar-fill" style="background:var(--red);width:' + (bd.penalty/20*100) + '%"></div></div><div class="score-bar-val" style="color:var(--red)">-' + bd.penalty + '</div></div>';
  }
  html += '</div>';

  // Opportunities
  if ((r.opportunities||[]).length > 0) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x1F4C8;</span> ' + t('r_opps') + '</div>';
    html += '<div class="tag-list">';
    (r.opportunities||[]).forEach(function(o) { html += '<div class="tag opp">&#x2705; ' + o + '</div>'; });
    html += '</div></div>';
  }

  // Risks
  if ((r.risks||[]).length > 0) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x26A0;&#xFE0F;</span> ' + t('r_risks') + '</div>';
    html += '<div class="tag-list">';
    (r.risks||[]).forEach(function(r2) { html += '<div class="tag risk">&#x26A0;&#xFE0F; ' + r2 + '</div>'; });
    html += '</div></div>';
  }

  // Reasoning Evaluation (Mode B)
  var re = r.reasoning_evaluation;
  if (re) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x1F914;</span> ' + t('r_reasoning') + ': <span style="color:' + (re.overall === '\\u5408\\u7406' ? 'var(--green)' : 'var(--red)') + '">' + re.overall + '</span></div>';
    html += '<div class="eval-box">';
    (re.valid_points||[]).forEach(function(p) { html += '<div class="eval-point">\\u2705 ' + p + '</div>'; });
    (re.warnings||[]).forEach(function(w) { html += '<div class="eval-warning">\\u26a0\\ufe0f ' + w + '</div>'; });
    html += '</div></div>';
  }

  // Advice
  if ((r.advice||[]).length > 0) {
    html += '<div class="card">';
    html += '<div class="card-title"><span>&#x1F4A1;</span> ' + t('r_advice') + '</div>';
    html += '<div class="advice-box">';
    (r.advice||[]).forEach(function(a) {
      var cls = a.startsWith('!!') ? ' warning' : '';
      html += '<div class="advice-item' + cls + '">' + a + '</div>';
    });
    html += '</div></div>';
  }

  // Macro
  var btc = macro.btc || {};
  var fng = macro.fear_greed || {};
  html += '<div class="card">';
  html += '<div class="card-title"><span>&#x1F30D;</span> ' + t('r_macro') + '</div>';
  html += '<div class="data-grid">';
  html += '<div class="data-item"><div class="label">' + t('r_btc_price') + '</div><div class="value">$' + (btc.price||0).toLocaleString(undefined,{maximumFractionDigits:0}) + ' <span class="' + chgClass(btc.change_24h||0) + '" style="font-size:12px">' + chgStr(btc.change_24h||0) + '</span></div></div>';
  html += '<div class="data-item"><div class="label">' + t('r_fng') + ' (' + (fng.source||'') + ')</div><div class="value">' + (fng.value||50) + ' (' + (fng.classification||'N/A') + ')</div></div>';
  html += '</div></div>';

  // Timestamp
  html += '<div style="text-align:center;padding:16px;color:var(--text2);font-size:12px">';
  html += t('r_report_time') + ': ' + (agg.generated_at||'') + ' | ' + t('r_data_from') + ': CoinMarketCap, RootData, Binance<br>';
  html += t('r_disclaimer');
  html += '</div>';

  el.innerHTML = html;
}
</script>
</body>
</html>"""


# ═══════════════════════════════════════════════════════════════════════════════
#  HTTP Handler
# ═══════════════════════════════════════════════════════════════════════════════

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        now = datetime.now(UTC8).strftime("%H:%M:%S")
        print(f"  [{now}] {args[0]}")

    def _json_response(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/" or parsed.path == "/index.html":
            body = HTML_PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        elif parsed.path == "/api/analyze":
            qs = urllib.parse.parse_qs(parsed.query)
            token = qs.get("token", [""])[0]
            chain = qs.get("chain", [""])[0]
            profile_str = qs.get("profile", ["{}"])[0]

            if not token:
                self._json_response({"error": "Missing token parameter"}, 400)
                return

            try:
                profile = json.loads(profile_str)
            except:
                profile = {}

            try:
                aggregated = aggregate_token_data(token, chain_id=chain)
                result = analyze_with_llm(aggregated, user_profile=profile)
                self._json_response({"result": result, "aggregated": aggregated})
            except Exception as e:
                import traceback
                traceback.print_exc()
                self._json_response({"error": str(e)}, 500)

        elif parsed.path == "/api/health":
            self._json_response({
                "status": "ok",
                "version": "3.0",
                "llm_enabled": bool(CLAUDE_API_KEY),
            })

        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/analyze-text":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode() if length > 0 else "{}"
            try:
                payload = json.loads(body)
            except:
                self._json_response({"error": "Invalid JSON"}, 400)
                return

            text = payload.get("text", "")
            profile = payload.get("profile", {})

            if not text:
                self._json_response({"error": "Missing text"}, 400)
                return

            try:
                token_keyword, chain_hint = extract_token_from_text(text)
                if not token_keyword:
                    self._json_response({"error": "Cannot identify token from text. Please include token name, symbol, or contract address."}, 400)
                    return

                print(f"  [Text Mode] Extracted token: {token_keyword}")

                aggregated = aggregate_token_data(token_keyword, chain_id=chain_hint)
                result = analyze_with_llm(aggregated, user_profile=profile, user_reasoning=text)
                self._json_response({"result": result, "aggregated": aggregated})
            except Exception as e:
                import traceback
                traceback.print_exc()
                self._json_response({"error": str(e)}, 500)

        elif parsed.path == "/api/chat":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode() if length > 0 else "{}"
            try:
                payload = json.loads(body)
            except:
                self._json_response({"error": "Invalid JSON"}, 400)
                return

            message = payload.get("message", "")
            session_id = payload.get("session_id", "default")
            profile = payload.get("profile", {})

            if not message:
                self._json_response({"error": "Missing message"}, 400)
                return

            try:
                print(f"  [CHAT] Session={session_id[:20]} Msg={message[:50]}")
                memory = get_or_create_session(session_id)
                result = agent_chat(message, memory, user_profile=profile)
                self._json_response(result)
            except Exception as e:
                import traceback
                traceback.print_exc()
                self._json_response({"error": str(e), "response": f"Agent error: {str(e)}"}, 500)

        elif parsed.path == "/api/chat/clear":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode() if length > 0 else "{}"
            try:
                payload = json.loads(body)
                session_id = payload.get("session_id", "")
                if session_id:
                    clear_session(session_id)
                self._json_response({"status": "cleared"})
            except:
                self._json_response({"status": "ok"})

        else:
            self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


# ═══════════════════════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    try:
        from config import CLAUDE_API_BASE, CLAUDE_MODEL
    except ImportError:
        CLAUDE_API_BASE = ""
        CLAUDE_MODEL = ""
    model_info = f"{CLAUDE_MODEL} via {CLAUDE_API_BASE.split('//')[1].split('/')[0]}" if CLAUDE_API_KEY and CLAUDE_API_BASE else "Rule Engine"
    print(f"\n  \U0001F990 Alpha \u76ae\u76ae\u867e-3.0  |  AI Agent \u667a\u80fd\u6295\u7814\u7cfb\u7edf")
    print(f"  {'─' * 48}")
    print(f"  Server:  http://localhost:{WEB_PORT}")
    print(f"  Model:   {model_info}")
    print(f"  Modes:   A=Token Lookup | B=Text Analysis | C=AI Chat")
    print(f"  Data:    CMC + RootData + Binance (Skills/Spot/Alpha)")
    print(f"  Wallet:  Binance Web3 Wallet \u2192 Swap Redirect")
    print(f"  i18n:    CN / EN")
    print(f"  {'─' * 48}\n")

    server = HTTPServer(("0.0.0.0", WEB_PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        server.server_close()
