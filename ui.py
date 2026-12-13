"""Presentation layer for the LogCluster dashboard: CSS plus HTML/SVG views."""

from __future__ import annotations

import html
import math
from typing import Sequence
from urllib.parse import quote

from dashboard import (
    BUCKETS,
    CATEGORY_COLORS,
    CATEGORY_ORDER,
    LogAnalysis,
    PatternView,
    TrendBucket,
    fmt_compact,
    trend_pct,
)

NAV = (
    ("overview", "Overview", "home_solid", "space_dashboard"),
    ("upload", "Log Upload", "upload_solid", "upload_file"),
    ("explorer", "Log Explorer", "search", "search"),
    ("clusters", "Clusters", "hub_solid", "hub"),
    ("rare", "Rare Patterns", "alert_solid", "warning"),
    ("analytics", "Analytics", "chart_solid", "bar_chart"),
    ("evaluation", "Model Evaluation", "science", "my_location"),
    ("settings", "Settings", "gear_solid", "settings"),
)

# Solid nav glyphs (filled like the reference) vs. the outline set used in cards.
_NAV_ICON_WIDTH = {"explorer": 2.4, "clusters": 2.6, "rare": 2.2, "settings": 2.6}

_PATHS = {
    "home": "<path d='M3 10.4 12 3l9 7.4'/><path d='M5.6 9.4V21h12.8V9.4'/><path d='M9.6 21v-6h4.8v6'/>",
    "upload": "<path d='M7.4 17.5a4.3 4.3 0 0 1-.5-8.6 6 6 0 0 1 11.4-1.6 3.9 3.9 0 0 1-.7 7.7'/><path d='M12 21v-8.4'/><path d='m8.8 15.6 3.2-3.2 3.2 3.2'/>",
    "search": "<circle cx='11' cy='11' r='7'/><path d='m20 20-4.3-4.3'/>",
    "layers": "<circle cx='6.2' cy='6.2' r='2.7'/><circle cx='17.8' cy='6.2' r='2.7'/><circle cx='12' cy='18' r='2.7'/><path d='M8.6 7.4 10.4 15.4'/><path d='M15.4 7.4 13.6 15.4'/><path d='M8.9 6.2h6.2'/>",
    "alert": "<path d='M12 3.5 2.8 20h18.4L12 3.5Z'/><path d='M12 9.5v4.2'/><circle cx='12' cy='16.8' r='.9' fill='currentColor' stroke='none'/>",
    "chart": "<path d='M5.5 20v-5.4'/><path d='M12 20V7.6'/><path d='M18.5 20v-9.2'/>",
    "target": "<path d='M9.5 3h5'/><path d='M10.4 3v5.1L5.2 17.7A2.5 2.5 0 0 0 7.4 21.5h9.2a2.5 2.5 0 0 0 2.2-3.8L13.6 8.1V3'/><path d='M7.6 14.2h8.8'/>",
    "gear": "<path d='M12.2 2.6h-.4A1.9 1.9 0 0 0 9.9 4.5v.2a1.5 1.5 0 0 1-.7 1.3 1.5 1.5 0 0 1-1.5 0l-.2-.1a1.9 1.9 0 0 0-2.6.7l-.2.4a1.9 1.9 0 0 0 .7 2.6l.2.1a1.5 1.5 0 0 1 .7 1.3 1.5 1.5 0 0 1-.7 1.3l-.2.1a1.9 1.9 0 0 0-.7 2.6l.2.4a1.9 1.9 0 0 0 2.6.7l.2-.1a1.5 1.5 0 0 1 1.5 0 1.5 1.5 0 0 1 .7 1.3v.2a1.9 1.9 0 0 0 1.9 1.9h.4a1.9 1.9 0 0 0 1.9-1.9v-.2a1.5 1.5 0 0 1 .7-1.3 1.5 1.5 0 0 1 1.5 0l.2.1a1.9 1.9 0 0 0 2.6-.7l.2-.4a1.9 1.9 0 0 0-.7-2.6l-.2-.1a1.5 1.5 0 0 1-.7-1.3 1.5 1.5 0 0 1 .7-1.3l.2-.1a1.9 1.9 0 0 0 .7-2.6l-.2-.4a1.9 1.9 0 0 0-2.6-.7l-.2.1a1.5 1.5 0 0 1-1.5 0 1.5 1.5 0 0 1-.7-1.3v-.2a1.9 1.9 0 0 0-1.9-1.9Z'/><circle cx='12' cy='12' r='3'/>",
    "bell": "<path d='M18 8.6a6 6 0 1 0-12 0c0 5.2-2.2 6.6-2.2 6.6h16.4S18 13.8 18 8.6Z'/><path d='M10.3 19a2 2 0 0 0 3.4 0'/>",
    "sun": "<circle cx='12' cy='12' r='4'/><path d='M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.2 5.2l1.4 1.4M17.4 17.4l1.4 1.4M18.8 5.2l-1.4 1.4M6.6 17.4l-1.4 1.4'/>",
    "moon": "<path d='M20.6 14.1A8.6 8.6 0 0 1 9.9 3.4 8.6 8.6 0 1 0 20.6 14.1Z'/>",
    "check": "<path d='m5 12.8 4.2 4.2L19 7.2'/>",
    "shield": "<path d='M12 3 5 6v5.5c0 4.3 2.9 7.6 7 9.5 4.1-1.9 7-5.2 7-9.5V6l-7-3Z'/><path d='m9 12 2.2 2.2L15.4 10'/>",
    "file": "<path d='M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z'/><path d='M14 3v5h5'/><path d='M9 13h6M9 17h4'/>",
    "spark": "<path d='m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z'/>",
    "chevron": "<path d='m6 9 6 6 6-6'/>",
    "arrow": "<path d='M4 12h15'/><path d='m13.5 6.5 5.5 5.5-5.5 5.5'/>",
    "home_solid": "<path d='M11.3 2.6a1.2 1.2 0 0 1 1.4 0l8.4 6.5c.3.2.4.5.4.9V20a1.8 1.8 0 0 1-1.8 1.8h-4.5v-5.6h-6.4v5.6H4.3A1.8 1.8 0 0 1 2.5 20v-10c0-.4.2-.7.4-.9l8.4-6.5Z' fill='#fff' stroke='none'/>",
    "upload_solid": "<path fill-rule='evenodd' d='M6.6 19.4h10.8a4.6 4.6 0 0 0 .5-9.2 6.9 6.9 0 0 0-13-1.5 4.1 4.1 0 0 0 1.7 10.7Zm5.4-11.4a4.7 4.7 0 1 0 0 9.4 4.7 4.7 0 0 0 0-9.4Zm0 1.4 3.2 3.2h-1.9v3.9h-2.6v-3.9H8.8L12 9.4Z' fill='#fff' stroke='none'/>",
    "hub_solid": "<circle cx='12' cy='4.6' r='3.7' fill='#fff' stroke='none'/><circle cx='4.4' cy='18.2' r='3.7' fill='#fff' stroke='none'/><circle cx='19.6' cy='18.2' r='3.7' fill='#fff' stroke='none'/><path d='M10.5 7.8 5.9 15' stroke-width='2.5'/><path d='M13.5 7.8 18.1 15' stroke-width='2.5'/><path d='M7.9 18.2h8.2' stroke-width='2.5'/>",
    "alert_solid": "<path fill-rule='evenodd' d='M10.3 3.1a1.8 1.8 0 0 1 3.4 0l8.1 14.8a1.8 1.8 0 0 1-1.6 2.7H3.8a1.8 1.8 0 0 1-1.6-2.7L10.3 3.1ZM11.05 8.3h1.9v5.5h-1.9V8.3Zm0 7.1h1.9v2h-1.9v-2Z' fill='#fff' stroke='none'/>",
    "chart_solid": "<rect x='3.8' y='12.4' width='3.7' height='8.4' rx='1.4' fill='#fff' stroke='none'/><rect x='10.2' y='3.6' width='3.7' height='17.2' rx='1.4' fill='#fff' stroke='none'/><rect x='16.6' y='8.4' width='3.7' height='12.4' rx='1.4' fill='#fff' stroke='none'/>",
    "science": "<path fill-rule='evenodd' d='M9.1 2.4h5.8v1.9h-.9v4.5l5 8.2a2.9 2.9 0 0 1-2.5 4.3H7.5a2.9 2.9 0 0 1-2.5-4.3l5-8.2V4.3h-.9V2.4Zm.9 10.3-1.4 2.3h6.8l-1.4-2.3H10Z' fill='#fff' stroke='none'/>",
    "gear_solid": "<path fill-rule='nonzero' d='M12 5.4a6.6 6.6 0 1 0 0 13.2 6.6 6.6 0 0 0 0-13.2Zm0 3.7a2.9 2.9 0 1 1 0 5.8 2.9 2.9 0 0 1 0-5.8Z' fill='#fff' stroke='none'/><circle cx='12' cy='2.9' r='1.9' fill='#fff' stroke='none'/><circle cx='12' cy='21.1' r='1.9' fill='#fff' stroke='none'/><circle cx='2.9' cy='12' r='1.9' fill='#fff' stroke='none'/><circle cx='21.1' cy='12' r='1.9' fill='#fff' stroke='none'/><circle cx='5.6' cy='5.6' r='1.9' fill='#fff' stroke='none'/><circle cx='18.4' cy='5.6' r='1.9' fill='#fff' stroke='none'/><circle cx='5.6' cy='18.4' r='1.9' fill='#fff' stroke='none'/><circle cx='18.4' cy='18.4' r='1.9' fill='#fff' stroke='none'/>",
    "table": "<rect x='3' y='4' width='18' height='16' rx='2'/><path d='M3 10h18M9 10v10'/>",
    "clock": "<circle cx='12' cy='12' r='8.5'/><path d='M12 7.5V12l3 2'/>",
}


def _css_icon(paths: str, width: float = 1.8) -> str:
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
        f"stroke='#ffffff' stroke-width='{width}' stroke-linecap='round' stroke-linejoin='round'>{paths}</svg>"
    )
    return 'url("data:image/svg+xml,' + quote(svg, safe="") + '")'

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

:root{
  --ink:#11162a; --body:#39405a; --muted:#7d859c; --line:#eceef7; --purple:#6d5efc;
  --shadow:0 12px 28px rgba(24,34,74,.06); --navicon:none;
}

.stApp, .stApp p, .stApp div, .stApp span, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp th, .stApp td{
  font-family:'Manrope','Segoe UI',system-ui,sans-serif;
}
.stApp{
  color:var(--ink);
  background:
    url("/app/static/dashboard-background.svg?v=2") center top / cover no-repeat fixed,
    linear-gradient(180deg,#e6e8fd 0%,#eef0fe 14%,#e6e9fd 34%,#d3d6fc 52%,#e5e8fd 68%,#f0f2fe 82%,#f4f5fe 92%,#f2f3fe 100%) fixed;
  background-color:#f2f3fe;
}
[data-testid="stHeader"]{
  display:block!important; position:fixed; inset:0 0 auto; height:40px!important;
  min-height:40px!important; background:transparent!important; z-index:20; pointer-events:none;
}
[data-testid="stExpandSidebarButton"]{
  display:flex!important; position:fixed!important; left:6px!important; top:4px!important;
  width:30px!important; height:30px!important; z-index:21; pointer-events:auto;
  border-radius:9px!important;
  background:#fff!important; color:#46506d!important; box-shadow:0 4px 12px rgba(24,34,74,.12);
}
[data-testid="stToolbar"]{display:flex!important;}
[data-testid="stAppDeployButton"]{display:none!important;}
#MainMenu, footer{display:none;}
[data-testid="stMainBlockContainer"], .block-container{padding:1rem 1.9rem 2.6rem!important; max-width:1600px;}
[data-testid="stHorizontalBlock"]{gap:1rem;}
[data-testid="stHtml"]{margin:0;}

/* ---------------- sidebar ---------------- */
[data-testid="stSidebar"]{
  width:246px!important; min-width:246px!important;
  border-right:1px solid rgba(255,255,255,.06);
  background:
    radial-gradient(470px 560px at -10% 50%, rgba(34,52,92,.30), rgba(34,52,92,0) 72%),
    radial-gradient(340px 250px at 50% 106%, rgba(38,74,140,.14), rgba(38,74,140,0) 74%),
    linear-gradient(180deg,#0b1022 0%,#0b1022 14%,#0b0f1f 30%,#0b0f20 45%,#0c1022 62%,#080c18 78%,#0d1428 90%,#0e1529 100%);
}
[data-testid="stSidebar"] > div, [data-testid="stSidebarContent"], [data-testid="stSidebarUserContent"]{
  background:transparent!important;
}
[data-testid="stSidebarHeader"]{position:relative; height:0; min-height:0; padding:0; overflow:visible; z-index:6;}
[data-testid="stSidebarHeader"] img{display:none;}
[data-testid="stSidebarCollapseButton"]{position:absolute; top:6px; right:2px;}
[data-testid="stSidebarCollapseButton"] button{color:#8b93b5;}
[data-testid="stSidebarContent"]{padding:0!important;}
[data-testid="stSidebarUserContent"]{
  display:flex; flex-direction:column; width:100%!important; margin:0!important;
  min-height:100vh!important; padding:0!important;
}
[data-testid="stSidebarUserContent"] > div{
  display:flex; flex-direction:column; min-height:calc(100vh - 16px); gap:0!important;
  padding:0 11.6px 38px!important; width:100%!important;
}
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.side-foot){margin-top:auto;}
[data-testid="stSidebarUserContent"] > div > div:last-child{margin-top:auto;}

.brand-wrap{position:relative; padding:2px 0 0;}
.brand-arcs{
  position:absolute; top:-24px; right:-24px; width:150px; height:150px;
  pointer-events:none; opacity:.55;
}
.brand{position:relative; display:flex; flex-direction:column; align-items:center;
  gap:2px; padding:15px 0 35px; text-align:center;}
.brand-logo{width:88px; height:80px; filter:drop-shadow(0 18px 30px rgba(109,94,252,.55));}
.brand-name{color:#fff; font-size:26px; font-weight:800; letter-spacing:-.8px; line-height:1.15; margin-top:4px;}
.brand-sub{color:#9ba4c5; font-size:12.8px; line-height:1.55; margin-top:7px; font-weight:500; letter-spacing:.1px;}

.st-key-nav{display:flex; flex-direction:column; gap:2px;}
.st-key-nav [data-testid="stButton"]{margin:0;}
.st-key-nav button{
  display:flex; align-items:center; justify-content:flex-start!important; gap:19px;
  width:100%; padding:0 15px!important; border-radius:12px!important; text-align:left;
  border:1px solid transparent!important; background:transparent!important;
  color:#bcc2dd!important; box-shadow:none!important; min-height:46px; line-height:1.2;
  white-space:nowrap; transition:background .15s ease, color .15s ease;
}
.st-key-nav button > div{
  margin:0!important; padding:0!important; min-width:0;
  justify-content:flex-start!important; flex:0 1 auto!important;
}
.st-key-nav button::before{
  content:""; flex:0 0 27px; width:27px; height:27px;
  -webkit-mask:var(--navicon) center/27px 27px no-repeat;
  mask:var(--navicon) center/27px 27px no-repeat;
  background-color:currentColor; opacity:.98;
}
.st-key-nav button[data-testid="stBaseButton-primary"]::before{opacity:1;}
.st-key-nav button p{font-size:14.5px!important; font-weight:600!important; letter-spacing:.1px; white-space:nowrap;}
.st-key-nav button:hover{background:rgba(255,255,255,.06)!important; color:#f1f3ff!important;}
.st-key-nav button[data-testid="stBaseButton-primary"],
.st-key-nav button[kind="primary"]{
  min-height:54px; margin-bottom:6px;
  background:linear-gradient(94deg,#6f4ceb 0%,#5c43d0 52%,#3b3390 100%)!important;
  border-color:rgba(255,255,255,.13)!important; color:#fff!important;
  box-shadow:0 16px 32px rgba(96,68,240,.42), 0 0 24px rgba(112,82,238,.32), inset 0 1px 0 rgba(255,255,255,.2)!important;
}
.st-key-nav button[data-testid="stBaseButton-primary"] p{color:#fff!important; font-weight:600!important;}

.side-foot{position:relative; display:flex; flex-direction:column; gap:0;}
.side-waves{position:absolute; top:-44px; left:-6px; width:calc(100% + 12px); height:52px; opacity:.6;}
.side-divider{height:2px; width:46px; margin:13px 0 15px; border-radius:2px;
  background:linear-gradient(90deg,#8b5cf6,rgba(139,92,246,.15));}
.promo{
  position:relative; overflow:hidden; display:flex; flex-direction:column;
  border-radius:16px; padding:26px 16px 16px; min-height:158px;
  background:linear-gradient(158deg,#2b3c69 0%,#1f2b55 46%,#141c3a 100%);
  border:1px solid rgba(122,146,255,.42);
  box-shadow:0 20px 40px rgba(3,7,24,.55), inset 0 1px 0 rgba(255,255,255,.10);
}
.promo::before{
  content:""; position:absolute; width:150px; height:150px; right:-32px; top:-56px; border-radius:50%;
  background:radial-gradient(circle,rgba(167,139,250,.5),transparent 64%);
}
.promo::after{
  content:""; position:absolute; width:150px; height:150px; left:-56px; bottom:-76px; border-radius:50%;
  background:radial-gradient(circle,rgba(56,189,248,.32),transparent 66%);
}
.promo-art{position:absolute; right:2px; top:4px; width:64px; height:64px;}
.promo-title{position:relative; z-index:1; color:#fff; font-size:13.5px; font-weight:800; line-height:1.5; letter-spacing:.1px;}
.promo-btn{
  position:relative; z-index:1; display:inline-flex; align-items:center; gap:7px; align-self:flex-start;
  margin-top:auto; padding:11px 20px; border-radius:10px; color:#fff;
  font-size:11.5px; font-weight:700; letter-spacing:.1px;
  background:linear-gradient(100deg,#8b5cf6 0%,#6366f1 100%);
  box-shadow:0 9px 18px rgba(99,91,240,.48), inset 0 1px 0 rgba(255,255,255,.22);
}
.promo-btn svg{display:block;}
.side-user{display:flex; align-items:center; gap:12px; padding:0 2px 0 4px;}
.side-user .avatar{
  width:45px; height:45px; flex:0 0 45px; font-size:13.5px; border:0;
  background:linear-gradient(150deg,#a78bfa,#6d4aff);
  box-shadow:0 8px 18px rgba(109,74,255,.5), 0 0 0 1px rgba(196,181,253,.25);
}
.side-user-name{color:#fff; font-size:13.5px; font-weight:700;}
.side-user-role{color:#7f88a9; font-size:11px; margin-top:2px;}
.side-chevron{margin-left:auto; color:#939cbb; display:grid; place-items:center;}

/* ---------------- top bar ---------------- */
.st-key-topbar [data-testid="stTextInput"] div[data-baseweb="input"]{
  position:relative; height:44px; border-radius:12px; border:1px solid #e8eaf4; background:#fff;
  box-shadow:0 8px 20px rgba(24,34,74,.05);
}
.st-key-topbar [data-testid="stTextInput"] div[data-baseweb="input"]:focus-within{
  border-color:#cfc6fb; box-shadow:0 8px 22px rgba(109,94,252,.16);
}
.st-key-topbar [data-testid="stTextInput"] input{
  height:44px; padding-left:44px; font-size:12.5px; color:var(--body); background:transparent;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%238a90a6' stroke-width='2' stroke-linecap='round'%3E%3Ccircle cx='11' cy='11' r='7'/%3E%3Cpath d='m20 20-4.3-4.3'/%3E%3C/svg%3E");
  background-repeat:no-repeat; background-position:16px center; background-size:16px 16px;
}
.st-key-topbar [data-testid="stTextInput"] input::placeholder{color:#9aa1b6;}
/* top-right actions: real Streamlit widgets styled as the reference icons */
.st-key-topactions{
  gap:12px!important; align-items:center; height:44px!important; min-height:44px!important;
}
[data-testid="stHorizontalBlock"]:has(.st-key-topbar) .st-key-topactions{transform:translateY(8px);}
.st-key-topactions > [data-testid="stLayoutWrapper"]{
  display:flex; width:42px!important; flex:0 0 42px!important;
  align-items:center!important; justify-content:center!important;
}
.st-key-topactions [data-testid="stLayoutWrapper"],
.st-key-topactions [data-testid="stVerticalBlock"]{
  width:100%!important; align-items:center!important; justify-content:center!important;
}
.st-key-topactions .stButton, .st-key-topactions [data-testid="stPopover"]{width:auto;}
.st-key-topactions button{
  position:relative; display:grid!important; place-items:center; width:42px; height:42px;
  min-height:42px!important; padding:0!important; border-radius:50%!important;
  border:1px solid transparent!important; background:transparent!important; color:#fff!important;
  box-shadow:none!important; overflow:visible!important;
}
.st-key-topactions button:hover{
  border-color:rgba(255,255,255,.24)!important; background:rgba(255,255,255,.1)!important;
  color:#fff!important;
}
.st-key-notify button{border-color:transparent!important; background:transparent!important;}
.st-key-theme button{
  width:42px!important; height:42px!important; min-height:42px!important;
  border-color:rgba(255,255,255,.14)!important; background:#17234a!important;
  box-shadow:0 8px 20px rgba(9,16,45,.22)!important;
}
.st-key-topactions button > div{gap:0!important;}
.st-key-topactions button [data-testid="stIconMaterial"]{display:none!important;}
.st-key-topactions button [data-testid="stMarkdownContainer"]{display:none;}
.st-key-topactions button > div > div[aria-hidden="true"]{display:none!important;}
.st-key-topactions button p{margin:0;}
.st-key-account button{
  width:44px; height:44px; min-height:44px!important;
  border-radius:50%!important; border:2px solid #fff!important;
  background:linear-gradient(150deg,#a78bfa,#6366f1)!important;
  box-shadow:0 6px 16px rgba(109,94,252,.35)!important;
}
.st-key-account button [data-testid="stMarkdownContainer"]{
  position:absolute; inset:0; display:grid!important; place-items:center; pointer-events:none;
}
.st-key-account button p{
  color:#fff!important; font-size:13.5px!important; line-height:1!important;
  font-weight:800!important; letter-spacing:.3px;
}
.st-key-notify button::after{
  position:absolute; top:-3px; right:-3px; min-width:16px; height:16px; padding:0 3px;
  border-radius:8px; background:#ef4444; color:#fff; font-size:8px; font-weight:800;
  display:grid; place-items:center; border:2px solid #111b41; line-height:1;
}
[data-testid="stPopoverBody"]{
  min-width:322px!important; max-width:366px!important; padding:16px 16px 14px!important;
  border-radius:16px!important; border:1px solid #eceef7!important; background:#fff!important;
  box-shadow:0 26px 54px rgba(17,22,42,.18)!important; color:var(--ink);
}
[data-testid="stPopoverBody"] [data-testid="stVerticalBlock"]{gap:10px!important;}
.np-head{display:flex; align-items:center; justify-content:space-between; margin-bottom:4px;}
.np-title{color:#11162a; font-size:13px; font-weight:800; letter-spacing:-.2px;}
.np-count{padding:3px 8px; border-radius:999px; background:#f1eeff; color:#6d5efc; font-size:8.5px; font-weight:800;}
.np-item{display:flex; gap:10px; padding:10px 0; border-top:1px solid #f1f3fa;}
.np-item:first-of-type{border-top:0; padding-top:2px;}
.np-ic{display:grid; place-items:center; width:26px; height:26px; flex:0 0 26px; border-radius:9px;}
.np-t{color:#232b45; font-size:10.5px; font-weight:700; line-height:1.35;}
.np-s{margin-top:2px; color:#8a92a8; font-size:9.5px; line-height:1.5; overflow-wrap:anywhere;}
.np-empty{padding:12px 2px 14px; color:#8a92a8; font-size:10.5px;}
.pf-head{display:flex; align-items:center; gap:12px; padding:4px 0 12px;}
.pf-head .avatar{width:46px; height:46px; flex:0 0 46px; font-size:14px; border:0;}
.pf-name{color:#11162a; font-size:14px; font-weight:800; letter-spacing:-.2px;}
.pf-role{color:#8a92a8; font-size:10.5px; margin-top:2px;}
.pf-note{color:#8a92a8; font-size:9.5px; line-height:1.55; padding:0 0 12px; border-bottom:1px solid #f1f3fa; margin-bottom:2px;}
[data-testid="stPopoverBody"] [data-testid="stBaseButton-secondary"]{
  min-height:36px; border-radius:9px; border-color:#e6e9f4; color:#4a5372;
  background:#fbfbff; font-size:10.5px; font-weight:700; justify-content:flex-start;
}
.avatar{
  display:grid; place-items:center; width:38px; height:38px; border-radius:50%; color:#fff;
  font-size:10.5px; font-weight:800; letter-spacing:.3px;
  background:linear-gradient(150deg,#a78bfa,#6366f1); border:2px solid #fff;
  box-shadow:0 6px 16px rgba(109,94,252,.35);
}

/* ---------------- hero ---------------- */
.hero{
  position:relative; overflow:hidden; border-radius:18px; border:1px solid #e6e3f6;
  min-height:174px; padding:20px 28px 18px;
  background:
    radial-gradient(700px 300px at 74% -10%, #cbb9ff 0, rgba(203,185,255,0) 62%),
    radial-gradient(540px 300px at 97% 8%, #a5b4fc 0, rgba(165,180,252,0) 60%),
    radial-gradient(420px 220px at 56% 118%, #fbcfe8 0, rgba(251,207,232,0) 62%),
    linear-gradient(102deg,#ffffff 0%,#fbf9ff 32%,#f1efff 56%,#e9ecff 100%);
  box-shadow:0 18px 40px rgba(53,41,110,.10);
}
.hero-content{position:relative; z-index:2; max-width:min(560px,58%);}
.hero-title{
  margin:2px 0 0; color:#101528; font-size:clamp(34px,4vw,58px); font-weight:800;
  letter-spacing:-2px; line-height:1;
}
.hero-title span{
  background:linear-gradient(100deg,#8b5cf6,#6d5efc 52%,#4f7bf7);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.hero-tag{margin-top:13px; color:#181d33; font-size:15px; font-weight:800; letter-spacing:-.2px;}
.hero-sub{margin-top:6px; color:#6e7690; font-size:11px; line-height:1.6; max-width:370px;}
.hero-art{position:absolute; z-index:1; top:0; right:0; width:56%; height:100%; pointer-events:none;}
.live-card{
  position:absolute; z-index:3; right:18px; top:16px; display:flex; gap:9px; align-items:flex-start;
  min-width:176px; padding:10px 12px; border-radius:12px; color:#fff;
  background:rgba(15,23,48,.72); border:1px solid rgba(255,255,255,.22);
  backdrop-filter:blur(10px); box-shadow:0 12px 26px rgba(11,17,40,.3);
}
.live-dot{width:7px; height:7px; margin-top:4px; border-radius:50%; background:#4ade80; box-shadow:0 0 0 4px rgba(74,222,128,.18);}
.live-label{font-size:7.5px; font-weight:800; letter-spacing:.75px; text-transform:uppercase; color:#b9c2dc;}
.live-value{margin-top:2px; font-size:14px; font-weight:800; letter-spacing:-.2px;}
.live-bars{display:flex; align-items:flex-end; gap:2px; height:22px; margin-left:auto;}
.live-bars span{width:3px; border-radius:2px; background:linear-gradient(180deg,#a5b4fc,#6366f1);}

/* ---------------- page head / cards ---------------- */
.page-head{margin:2px 0 14px;}
.page-title{color:#11162a; font-size:24px; font-weight:800; letter-spacing:-.9px; line-height:1.15;}
.page-sub{margin-top:4px; color:var(--muted); font-size:11px;}
.card{
  padding:15px 16px; border-radius:16px; border:1px solid var(--line); background:#fff;
  box-shadow:var(--shadow); min-width:0;
}
.card-head{display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:10px;}
.card-title{display:flex; align-items:center; gap:8px; color:#1b2137; font-size:12.5px; font-weight:700; letter-spacing:-.2px;}
.ct-icon{display:grid; place-items:center; width:24px; height:24px; border-radius:8px; background:#f3f1ff; color:#7c5cf7; flex:0 0 24px;}
.card-sub{color:#9aa1b6; font-size:9.5px; margin-top:3px;}
.pill{
  padding:4px 8px; border-radius:8px; background:#f5f6fb; border:1px solid #eceef7;
  color:#7d859c; font-size:8.5px; font-weight:700; white-space:nowrap;
}
.card-heading{margin-bottom:11px;}
.card-heading .card-title{font-size:13px;}
.legend{display:flex; align-items:center; gap:10px;}
.lg{display:flex; align-items:center; gap:5px; color:#7d859c; font-size:9px; font-weight:600;}
.lg i{width:6px; height:6px; border-radius:50%;}
.hint{color:#8a92a8; font-size:9.5px; line-height:1.55;}
.hint.center{text-align:center; margin-top:6px;}
.alert{
  padding:10px 12px; border-radius:10px; border:1px solid #fde2c8;
  background:#fff8ef; color:#9a6320; font-size:10.5px;
}
.ready{
  display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-top:10px;
  color:#7d859c; font-size:10px;
}
.ready b{color:#188a5f; font-weight:700;}
.ready-dot{width:6px; height:6px; border-radius:50%; background:#22c55e;}
.ready.muted .ready-dot{background:#c3c9da;}
.empty{
  padding:34px 24px; text-align:center; border-radius:16px; border:1px dashed #dde2f0;
  background:linear-gradient(150deg,#fff,#fafbff); box-shadow:var(--shadow);
}
.empty-ic{
  display:grid; place-items:center; width:44px; height:44px; margin:0 auto 12px; border-radius:13px;
  background:#f1eeff; color:#7c5cf7;
}
.empty-title{color:#1b2137; font-size:14px; font-weight:800;}
.empty-body{margin-top:5px; color:#8a92a8; font-size:10.5px; line-height:1.6;}

/* ---------------- KPI cards ---------------- */
.kpis{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; margin:14px 0;}
.kpi{
  position:relative; display:flex; align-items:center; gap:12px; min-height:84px;
  padding:14px 15px; border-radius:16px; border:1px solid var(--line);
  background:linear-gradient(140deg,#ffffff 0%,var(--tint) 190%);
  box-shadow:var(--shadow); overflow:hidden;
}
.kpi-icon{
  display:grid; place-items:center; width:42px; height:42px; flex:0 0 42px;
  border-radius:12px; background:var(--tint); color:var(--accent);
}
.kpi-body{min-width:0;}
.kpi-label{color:#7d859c; font-size:10px; font-weight:600; white-space:nowrap;}
.kpi-row{display:flex; align-items:baseline; gap:7px; margin-top:3px;}
.kpi-value{color:#11162a; font-size:22px; font-weight:800; letter-spacing:-.9px; line-height:1;}
.kpi-delta{padding:2px 5px; border-radius:5px; font-size:8.5px; font-weight:800; white-space:nowrap;}
.kpi-delta.up{color:#15803d; background:#dcfce7;}
.kpi-delta.down{color:#c2410c; background:#ffedd5;}
.kpi-delta.flat{color:#8a92a8; background:#f1f3fa;}
.spark{margin-left:auto; width:62px; height:30px; flex:0 0 62px;}

/* ---------------- charts ---------------- */
.grid-charts{display:grid; grid-template-columns:minmax(0,1.75fr) minmax(0,1.15fr) minmax(0,.95fr); gap:14px; margin-bottom:14px;}
.grid-tables{display:grid; grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) minmax(0,.85fr); gap:14px;}
.grid-2{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px;}
.chart-wrap svg{display:block; width:100%; height:auto;}
.ax{font:600 8px 'Manrope',sans-serif; fill:#9aa1b6;}
.cal{font:700 8.5px 'Manrope',sans-serif; fill:#11162a;}
.cal2{font:500 8px 'Manrope',sans-serif; fill:#9aa1b6;}
.donut-wrap{display:flex; align-items:center; gap:10px; padding-top:2px;}
.donut{width:150px; flex:0 0 150px; height:auto;}
.donut-value{font:800 19px 'Manrope',sans-serif; fill:#11162a;}
.donut-label{font:600 8px 'Manrope',sans-serif; fill:#9aa1b6; letter-spacing:.5px;}
.donut-legend{display:flex; flex-direction:column; gap:10px; font-size:9.5px; color:#5b6379;}
.dl{display:flex; align-items:center; gap:7px;}
.dl i{width:7px; height:7px; border-radius:50%; flex:0 0 7px;}
.dl b{margin-left:auto; color:#11162a; font-weight:800; font-size:9.5px;}
.barval{font:800 8.5px 'Manrope',sans-serif; fill:#39405a;}
.barlabel{font:600 8px 'Manrope',sans-serif; fill:#8a92a8;}

/* ---------------- insights ---------------- */
.card.insights{
  position:relative; overflow:hidden; color:#fff; border-color:#252c4a;
  background:
    radial-gradient(440px 240px at 92% -10%, rgba(124,58,237,.55), rgba(124,58,237,0) 66%),
    radial-gradient(320px 220px at 40% 120%, rgba(56,189,248,.18), rgba(56,189,248,0) 70%),
    linear-gradient(158deg,#161d36,#101528 62%,#131a30);
}
.card.insights .card-title{color:#eef1fb;}
.insight{display:flex; gap:9px; padding:9px 0; border-top:1px solid rgba(255,255,255,.08);}
.insight:first-of-type{border-top:0; padding-top:2px;}
.insight-ic{display:grid; place-items:center; width:24px; height:24px; flex:0 0 24px; border-radius:8px;}
.insight-t{color:#e6eaf8; font-size:9.5px; font-weight:700; line-height:1.35;}
.insight-s{margin-top:3px; color:#96a0bd; font-size:8.5px; line-height:1.5; overflow-wrap:anywhere;}
.clamp{display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;}
.insight-tag{
  display:inline-block; margin-top:10px; padding:4px 8px; border-radius:7px;
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.12);
  color:#c3cbe4; font-size:7.5px; font-weight:800; letter-spacing:.7px;
}

/* ---------------- tables ---------------- */
.tbl{width:100%; border-collapse:collapse;}
.tbl th{
  padding:6px 6px; border-bottom:1px solid #f0f2f9; color:#9aa1b6;
  font-size:8px; font-weight:800; letter-spacing:.4px; text-align:left; text-transform:uppercase;
}
.tbl td{padding:8px 6px; border-bottom:1px solid #f5f6fb; color:#39405a; font-size:9.5px; vertical-align:middle;}
.tbl tr:last-child td{border-bottom:0;}
.tbl .rank{color:#a8aec1; font-size:8px; font-weight:800; width:18px;}
.tpl{
  max-width:230px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
  color:#39405a; font:500 9px 'JetBrains Mono',Consolas,monospace!important;
}
.mono{font-family:'JetBrains Mono',Consolas,monospace!important;}
.num{text-align:right; color:#39405a; font-variant-numeric:tabular-nums; white-space:nowrap;}
.pctcell{display:flex; align-items:center; gap:7px; justify-content:flex-end; white-space:nowrap;}
.pctn{color:#7d859c; font-size:8.5px; font-variant-numeric:tabular-nums;}
.pbar{height:5px; border-radius:4px; background:#eef1f8; overflow:hidden; width:64px; flex:0 0 64px;}
.pbar span{display:block; height:100%; border-radius:4px; background:linear-gradient(90deg,#8b5cf6,#6d5efc);}
.tbl-empty{padding:20px 6px; color:#9aa1b6; font-size:9.5px; text-align:center;}

/* ---------------- activity ---------------- */
.act{position:relative; display:flex; gap:9px; padding:8px 0 8px 0;}
.act:not(:last-child)::before{
  content:""; position:absolute; left:10.5px; top:32px; bottom:-2px; width:1px; background:#eceef7;
}
.act-icon{display:grid; place-items:center; width:22px; height:22px; flex:0 0 22px; border-radius:50%; border:1px solid;}
.act-t{color:#39405a; font-size:9.5px; font-weight:700; line-height:1.35;}
.act-s{margin-top:2px; color:#9aa1b6; font-size:8.5px; line-height:1.5; overflow-wrap:anywhere;}
.act-tag{margin-left:auto; color:#b3b9c9; font-size:8px; white-space:nowrap;}

/* ---------------- pattern cards ---------------- */
.pgrid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px;}
.pcard{
  padding:13px 14px; border-radius:14px; border:1px solid var(--line); background:#fff;
  box-shadow:var(--shadow); min-width:0;
}
.pcard-top{display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;}
.ptype{padding:3px 7px; border-radius:6px; font-size:7.5px; font-weight:800; letter-spacing:.4px; text-transform:uppercase;}
.pid{color:#b3b9c9; font-size:7.5px; font-weight:800; letter-spacing:.5px;}
.ptpl{
  color:#232b45; font:500 9.5px/1.5 'JetBrains Mono',Consolas,monospace!important;
  overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow-wrap:anywhere;
}
.pex{
  margin-top:6px; color:#9aa1b6; font:400 8.5px/1.5 'JetBrains Mono',Consolas,monospace!important;
  overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow-wrap:anywhere;
}
.pfoot{display:flex; align-items:center; justify-content:space-between; margin:10px 0 6px; color:#7d859c; font-size:8.5px;}
.pfoot b{color:#11162a; font-weight:800;}
.pbar.wide{width:100%; flex:1 1 auto;}

.rare-item{display:flex; gap:11px; align-items:flex-start; padding:12px 0; border-bottom:1px solid #f5f6fb;}
.rare-item:last-child{border-bottom:0;}
.rare-marker{
  display:grid; place-items:center; width:28px; height:28px; flex:0 0 28px; border-radius:9px;
  background:#fff3e2; color:#c2802a; border:1px solid #f7e3c8;
}
.rare-body{min-width:0; flex:1;}
.rare-tag{padding:3px 7px; border-radius:6px; background:#fff3e2; color:#a8681c; font-size:7.5px; font-weight:800; white-space:nowrap;}

/* ---------------- severity / misc ---------------- */
.sev-row{display:flex; align-items:center; gap:9px; padding:7px 0;}
.sev-label{width:52px; color:#5b6379; font-size:8.5px; font-weight:800; letter-spacing:.3px;}
.sev-track{flex:1; height:6px; border-radius:4px; background:#f1f3fa; overflow:hidden;}
.sev-track span{display:block; height:100%; border-radius:4px;}
.sev-count{width:38px; text-align:right; color:#5b6379; font-size:8.5px; font-variant-numeric:tabular-nums;}
.statlist{width:100%; border-collapse:collapse;}
.statlist td{padding:7px 0; border-bottom:1px solid #f5f6fb; font-size:10px; color:#7d859c;}
.statlist td:last-child{text-align:right; color:#11162a; font-weight:700;}
.statlist tr:last-child td{border-bottom:0;}
.steps{margin:0; padding:0; list-style:none; counter-reset:step;}
.steps li{position:relative; padding:7px 0 7px 26px; color:#5b6379; font-size:9.5px; line-height:1.55;}
.steps li::before{
  counter-increment:step; content:counter(step);
  position:absolute; left:0; top:7px; display:grid; place-items:center;
  width:18px; height:18px; border-radius:6px; background:#f1eeff; color:#6d5efc;
  font-size:8px; font-weight:800;
}
.steps b{color:#232b45;}

/* ---------------- native widgets ---------------- */
[data-testid="stVerticalBlockBorderWrapper"]{
  border-radius:16px!important; border-color:var(--line)!important;
  background:#fff!important; box-shadow:var(--shadow);
}
[data-testid="stTextInput"] div[data-baseweb="input"]{border-radius:10px; border-color:#e6e9f4; background:#fbfbff;}
[data-testid="stTextArea"] textarea{
  min-height:250px; padding:12px; border-radius:11px; border-color:#e6e9f4; background:#fbfbff;
  color:#232b45; font:400 10.5px/1.65 'JetBrains Mono',Consolas,monospace!important;
}
[data-testid="stTextArea"] textarea::placeholder{color:#aeb5c7;}
[data-testid="stFileUploaderDropzone"]{
  padding:16px!important; border:1px dashed #cfd5ea!important; border-radius:12px!important; background:#fbfbff!important;
}
[data-testid="stFileUploaderDropzone"] button{border-radius:9px; border-color:#e3e6f2; color:#5b54d6; font-size:10.5px; font-weight:700;}
[data-testid="stWidgetLabel"] p{color:#5b6379; font-size:10.5px; font-weight:700;}
[data-testid="stSlider"] [role="slider"]{box-shadow:0 4px 10px rgba(109,94,252,.4);}
[data-testid="stSlider"] div[data-baseweb="slider"] div{background-color:#7c5cf7;}
[data-testid="stExpander"] details{border-radius:11px; border-color:#eceef7; background:#fbfbff;}
[data-testid="stExpander"] summary p{color:#7d859c; font-size:10px; font-weight:600;}
[data-testid="stCode"] pre{
  border-radius:10px; border:1px solid #eceef7; background:#f8f9fe;
  font-size:9.5px!important; color:#4a5470;
}
[data-testid="stRadio"] label p{font-size:10.5px; font-weight:600;}
[data-testid="stRadio"] [role="radiogroup"]{gap:6px;}
[data-testid="stDownloadButton"] button{
  width:100%; min-height:38px; border-radius:10px; border:1px solid #e3e6f2;
  background:#fff; color:#5b54d6; font-size:10.5px; font-weight:700;
}
[data-testid="stDownloadButton"] button:hover{border-color:#c9c2fb; background:#faf9ff; color:#4f46e5;}
[data-testid="stBaseButton-primary"]{
  min-height:42px; border:0!important; border-radius:10px!important;
  background:linear-gradient(100deg,#7c5cf7,#5b5bf0)!important;
  box-shadow:0 10px 20px rgba(93,79,240,.28)!important;
  font-weight:700!important; font-size:11px!important;
}
[data-testid="stBaseButton-secondary"]{
  min-height:38px; border-radius:10px; border-color:#e3e6f2; color:#5b54d6;
  background:#fff; font-size:10.5px; font-weight:700;
}
[data-testid="stDataFrame"]{border:1px solid var(--line); border-radius:13px; overflow:hidden; box-shadow:var(--shadow);}
[data-testid="stDataFrame"] [role="columnheader"]{background:#fafbff;}
[data-testid="stDataFrame"] [role="columnheader"] div{color:#7d859c!important; font-size:9px!important; font-weight:800!important;}
[data-testid="stDataFrame"] [role="gridcell"]{font-size:10px!important; color:#39405a!important;}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div{border-radius:10px; border-color:#e6e9f4; background:#fbfbff; font-size:10.5px;}
[data-testid="stAlert"]{border-radius:11px; font-size:10.5px;}

/* nav icons */
__NAV_ICON_RULES__

/* action icons */
__ACTION_ICON_RULES__

/* ---------------- responsive ---------------- */
@media (max-width:1280px){
  .grid-charts{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);}
  .grid-charts .insights{grid-column:1/-1;}
  .grid-tables{grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);}
  .grid-tables .activity{grid-column:1/-1;}
  .pgrid{grid-template-columns:repeat(2,minmax(0,1fr));}
}
@media (max-width:1060px){
  .kpis{grid-template-columns:repeat(2,minmax(0,1fr));}
  .grid-charts, .grid-tables, .grid-2{grid-template-columns:1fr;}
  .hero-content{max-width:72%;}
  .hero-art{opacity:.75;}
  [data-testid="stMainBlockContainer"], .block-container{padding:1rem 1.1rem 2.2rem!important;}
}
@media (max-width:760px){
  .kpis{grid-template-columns:1fr;}
  .pgrid{grid-template-columns:1fr;}
  .hero{padding:18px; min-height:0;}
  .hero-content{max-width:100%;}
  .hero-art, .live-card{display:none;}
  .hero-sub{max-width:none;}
  .block-container{padding:.9rem .8rem 2rem!important;}
  .kpi-label{white-space:normal;}
}
@media (min-width:1500px){
  .grid-tables{width:calc(100% - 235px);}
}
"""

_NAV_ICON_RULES = "\n".join(
    f".st-key-nav_{key} button{{--navicon:{_css_icon(_PATHS[icon_name], _NAV_ICON_WIDTH.get(key, 2.0))}}}"
    for key, _label, icon_name, _material in NAV
)

_ACTION_ICON_RULES = (
    ":root{"
    f"--ic-bell:{_css_icon(_PATHS['bell'], 1.9)};"
    f"--ic-sun:{_css_icon(_PATHS['sun'], 1.9)};"
    f"--ic-moon:{_css_icon(_PATHS['moon'], 1.9)};"
    "}\n"
    ".st-key-topactions button::before{content:\"\"; position:absolute; left:50%; top:50%;"
    " transform:translate(-50%,-50%); width:19px; height:19px;"
    " background-color:currentColor; -webkit-mask:var(--ic-bell) center/19px 19px no-repeat;"
    " mask:var(--ic-bell) center/19px 19px no-repeat;}\n"
    ".st-key-theme button::before{-webkit-mask:var(--ic-moon) center/19px 19px no-repeat;"
    " mask:var(--ic-moon) center/19px 19px no-repeat;}\n"
    ".st-key-account button::before{display:none;}\n"
)

CSS = _CSS.replace("__NAV_ICON_RULES__", _NAV_ICON_RULES).replace(
    "__ACTION_ICON_RULES__", _ACTION_ICON_RULES
)

# Dark theme: layered on top of the light sheet when the toggle is active.
_DARK_CSS = """
:root{
  --ink:#e9ecf8; --body:#c3c9de; --muted:#8b94b0; --line:#232a42;
  --shadow:0 14px 30px rgba(3,6,16,.4);
}
.stApp{
  color-scheme:dark; color:#e9ecf8;
  background:
    url("/app/static/dashboard-background.svg?v=2") center top / cover no-repeat fixed,
    radial-gradient(900px 520px at 88% 8%, rgba(59,130,246,.23) 0, rgba(59,130,246,0) 64%),
    radial-gradient(720px 440px at 94% 88%, rgba(34,211,238,.12) 0, rgba(34,211,238,0) 66%),
    linear-gradient(105deg,#080d1b 0%,#101934 61%,#08122e 100%) fixed;
  background-color:#080d1b;
}
.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li,
.stApp [data-testid="stWidgetLabel"] p{color:#d7dcf0;}
.page-title{color:#f0f3fd;}
.card{background:#121829; border-color:var(--line);}
.card-title{color:#e7ebf7;}
.ct-icon{background:rgba(124,92,247,.18); color:#a78bfa;}
.card-sub{color:#8b94b0;}
.pill{background:#1a2135; border-color:#28304a; color:#98a1bd;}
.lg{color:#8b94b0;}
.hint{color:#8b94b0;}
.alert{padding:10px 12px; border-radius:10px; border:1px solid #4b3520; background:#241a10; color:#e2ab68; font-size:10.5px;}
.ready{color:#8b94b0;}
.ready b{color:#4ade80;}
.ready.muted .ready-dot{background:#39415c;}
.empty{background:linear-gradient(150deg,#121829,#0f1524); border-color:#2a3350;}
.empty-ic{background:rgba(124,92,247,.18); color:#a78bfa;}
.empty-title{color:#e7ebf7;}
.empty-body{color:#8b94b0;}
.hero{
  border-color:#2a3150;
  background:
    radial-gradient(700px 300px at 74% -10%, rgba(124,92,247,.34) 0, rgba(124,92,247,0) 62%),
    radial-gradient(540px 300px at 97% 8%, rgba(79,70,229,.30) 0, rgba(79,70,229,0) 60%),
    radial-gradient(420px 220px at 56% 118%, rgba(219,39,119,.16) 0, rgba(219,39,119,0) 62%),
    linear-gradient(102deg,#121829 0%,#141a2e 34%,#171c33 62%,#151a2c 100%);
  box-shadow:0 18px 40px rgba(3,6,16,.45);
}
.hero-title{color:#f2f5ff;}
.hero-tag{color:#e7ebf7;}
.hero-sub{color:#98a1bd;}
.hero-art{opacity:.42;}
.live-card{background:rgba(8,12,24,.78);}
.kpi{background:linear-gradient(140deg,#151c30,#101525); border-color:var(--line);}
.kpi-icon{background:rgba(255,255,255,.07);}
.kpi-label{color:#8b94b0;}
.kpi-value{color:#f0f3fd;}
.kpi-delta.up{color:#5eead4; background:rgba(34,197,94,.16);}
.kpi-delta.down{color:#fdba74; background:rgba(245,158,11,.16);}
.kpi-delta.flat{color:#9aa3bf; background:rgba(255,255,255,.07);}
.ax, .cal2, .barlabel{fill:#8b94b0;}
.cal{fill:#dfe4f5;}
.donut-value{fill:#eef1fb;}
.donut-label{fill:#8b94b0;}
.donut-legend{color:#a9b2cc;}
.dl b{color:#eef1fb;}
.barval{fill:#c3cade;}
.chart-wrap svg line[stroke="#eef1f8"]{stroke:#242c46;}
.chart-wrap svg circle[stroke="#f3f5fb"]{stroke:#242c46;}
.chart-wrap svg rect[fill="#fff"][stroke="#e8eaf4"]{fill:#171e31; stroke:#2c3550;}
.tbl th{border-bottom-color:#28304a; color:#8b94b0;}
.tbl td{border-bottom-color:#1d2437; color:#c3cade;}
.tbl .rank{color:#6d7794;}
.tpl, .num{color:#c3cade;}
.pctn{color:#8b94b0;}
.pbar{background:#242c46;}
.tbl-empty{color:#8b94b0;}
.act::before{background:#28304a;}
.act-t{color:#c3cade;}
.act-s{color:#8b94b0;}
.act-tag{color:#6d7794;}
.act-icon{border-color:#2c3550;}
.pcard{background:#121829; border-color:var(--line);}
.ptpl{color:#d7dcf0;}
.pex{color:#8b94b0;}
.pfoot{color:#8b94b0;}
.pfoot b{color:#f0f3fd;}
.pid{color:#6d7794;}
.rare-item{border-bottom-color:#1d2437;}
.rare-marker{background:rgba(245,158,11,.16); color:#f0b45f; border-color:#4b3520;}
.rare-tag{background:rgba(245,158,11,.16); color:#f0b45f;}
.sev-label, .sev-count{color:#a9b2cc;}
.sev-track{background:#242c46;}
.statlist td{border-bottom-color:#1d2437; color:#8b94b0;}
.statlist td:last-child{color:#e7ebf7;}
.steps li{color:#a9b2cc;}
.steps b{color:#e7ebf7;}
.steps li::before{background:rgba(124,92,247,.2); color:#a78bfa;}
.legend .lg{color:#8b94b0;}
.hero .pill{background:#1a2135; border-color:#28304a; color:#98a1bd;}
[data-testid="stVerticalBlockBorderWrapper"]{background:#121829!important; border-color:var(--line)!important;}
.st-key-topbar [data-testid="stTextInput"] div[data-baseweb="input"]{
  background:#121829; border-color:#28304a; box-shadow:0 8px 20px rgba(3,6,16,.35);
}
.st-key-topbar [data-testid="stTextInput"] input{color:#dfe4f5;}
.st-key-topbar [data-testid="stTextInput"] input::placeholder{color:#77819f;}
[data-testid="stTextInput"] div[data-baseweb="input"]{border-color:#2a3350; background:#0f1526;}
[data-testid="stTextInput"] input{color:#dfe4f5;}
[data-testid="stTextArea"] textarea{border-color:#2a3350; background:#0f1526; color:#dfe4f5;}
[data-testid="stTextArea"] textarea::placeholder{color:#66708c;}
[data-testid="stFileUploaderDropzone"]{border-color:#33405f!important; background:#0f1526!important;}
[data-testid="stFileUploaderDropzone"] button{border-color:#2a3350; color:#a5b4fc; background:#141b2e;}
[data-testid="stExpander"] details{border-color:#28304a; background:#0f1526;}
[data-testid="stExpander"] summary p{color:#8b94b0;}
[data-testid="stCode"] pre{border-color:#28304a; background:#0d1322; color:#c3cade;}
[data-testid="stRadio"] label p{color:#d7dcf0;}
[data-testid="stDownloadButton"] button{border-color:#2a3350; background:#141b2e; color:#a5b4fc;}
[data-testid="stDownloadButton"] button:hover{background:#18213a; border-color:#3b4770; color:#c7d2fe;}
[data-testid="stBaseButton-secondary"]{border-color:#2a3350; background:#141b2e; color:#c7cff0;}
[data-testid="stDataFrame"]{border-color:var(--line);}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div{border-color:#2a3350; background:#0f1526; color:#dfe4f5;}
[data-testid="stSlider"] [data-testid="stThumbValue"]{color:#c3cade;}
.st-key-topactions button{background:#121829!important; border-color:#28304a!important; color:#a9b2cc!important;}
.st-key-topactions button:hover{background:#18213a!important; border-color:#3b4770!important; color:#c7d2fe!important;}
.st-key-notify button{background:transparent!important; border-color:transparent!important; color:#f8fafc!important;}
.st-key-theme button{background:#1b2850!important; border-color:rgba(255,255,255,.12)!important; color:#f8fafc!important;}
.st-key-account button{background:linear-gradient(150deg,#a78bfa,#6366f1)!important; border-color:#0a1022!important;}
.st-key-notify button::after{border-color:#0a1022;}
.st-key-theme button::before{-webkit-mask:var(--ic-sun) center/19px 19px no-repeat; mask:var(--ic-sun) center/19px 19px no-repeat;}
[data-testid="stPopoverBody"]{background:#121829!important; border-color:#28304a!important; color:#e9ecf8;}
.np-title{color:#f0f3fd;}
.np-count{background:rgba(124,92,247,.18); color:#b9a8ff;}
.np-item{border-top-color:#1d2437;}
.np-t{color:#e7ebf7;}
.np-s{color:#8b94b0;}
.np-empty{color:#8b94b0;}
.pf-name{color:#f0f3fd;}
.pf-role{color:#8b94b0;}
.pf-note{color:#8b94b0; border-bottom-color:#1d2437;}
[data-testid="stPopoverBody"] [data-testid="stBaseButton-secondary"]{
  border-color:#2a3350; background:#141b2e; color:#c7cff0;
}
"""


def styles(theme: str = "light") -> str:
    """Return the stylesheet for the active appearance."""
    return CSS + (_DARK_CSS if theme == "dark" else "")


# ---------------------------------------------------------------- helpers
def _e(text: object) -> str:
    return html.escape(str(text), quote=True).replace("$", "&#36;")


def icon(name: str, size: int = 16, color: str = "currentColor", width: float = 1.8) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f"{_PATHS[name]}</svg>"
    )


def _series(values: Sequence[float], minimum: int = 2) -> list[float]:
    series = [float(value) for value in values]
    if not series:
        return [0.0] * minimum
    while len(series) < minimum:
        series.append(series[-1])
    return series


def sparkline(values: Sequence[float], color: str, uid: str) -> str:
    series = _series(values, 3)
    peak = max(series) or 1.0
    width, height = 62.0, 30.0
    points = [
        (3 + index * (width - 6) / (len(series) - 1), height - 4 - value / peak * (height - 8))
        for index, value in enumerate(series)
    ]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
    area = f"{line} L{points[-1][0]:.1f},{height} L{points[0][0]:.1f},{height} Z"
    return (
        f'<svg class="spark" viewBox="0 0 {width:.0f} {height:.0f}" aria-hidden="true">'
        f'<defs><linearGradient id="sg-{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{color}" stop-opacity=".30"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/>'
        f"</linearGradient></defs>"
        f'<path d="{area}" fill="url(#sg-{uid})"/>'
        f'<path d="{line}" fill="none" stroke="{color}" stroke-width="1.7" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f"</svg>"
    )


def _nice_max(value: float) -> float:
    if value <= 4:
        return max(1.0, float(value))
    magnitude = 10 ** math.floor(math.log10(value))
    for step in (1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10):
        if value <= magnitude * step:
            return float(magnitude * step)
    return magnitude * 10


def _smooth_path(points: Sequence[tuple[float, float]]) -> str:
    if not points:
        return ""
    path = f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        middle = (x0 + x1) / 2
        path += f" C{middle:.1f},{y0:.1f} {middle:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
    return path


# ---------------------------------------------------------------- charts
def trend_chart(buckets: Sequence[TrendBucket], uid: str = "trend") -> str:
    buckets = list(buckets) or [TrendBucket(f"B{index + 1}", 0, 0, 0, 0) for index in range(BUCKETS)]
    width, height = 660.0, 232.0
    left, right, top, bottom = 46.0, 14.0, 16.0, 26.0
    plot_w, plot_h = width - left - right, height - top - bottom
    count = max(len(buckets), 2)
    top_value = _nice_max(max(bucket.total for bucket in buckets) or 1)

    def x(index: int) -> float:
        return left + plot_w * index / (count - 1)

    def y(value: float) -> float:
        return top + plot_h * (1 - value / top_value)

    grid = ""
    for step in range(4, -1, -1):
        value = top_value * step / 4
        grid_y = y(value)
        grid += (
            f'<line x1="{left}" y1="{grid_y:.1f}" x2="{width - right}" y2="{grid_y:.1f}" '
            f'stroke="#eef1f8" stroke-width="1"/>'
            f'<text x="{left - 9}" y="{grid_y + 3:.1f}" text-anchor="end" class="ax">{fmt_compact(value)}</text>'
        )

    xs = [x(index) for index in range(len(buckets))]
    normal_points = [(xs[index], y(bucket.normal)) for index, bucket in enumerate(buckets)]
    anomaly_points = [(xs[index], y(bucket.anomalies)) for index, bucket in enumerate(buckets)]
    rare_points = [(xs[index], y(bucket.rare)) for index, bucket in enumerate(buckets)]
    normal_line = _smooth_path(normal_points)
    normal_area = (
        f"{normal_line} L{normal_points[-1][0]:.1f},{y(0):.1f} "
        f"L{normal_points[0][0]:.1f},{y(0):.1f} Z"
    )
    anomaly_line = _smooth_path(anomaly_points)
    rare_line = _smooth_path(rare_points)

    labels = ""
    for index, bucket in enumerate(buckets):
        labels += f'<text x="{xs[index]:.1f}" y="{height - 8}" text-anchor="middle" class="ax">{_e(bucket.label)}</text>'

    dots = ""
    for index, bucket in enumerate(buckets):
        if bucket.anomalies:
            dots += f'<circle cx="{xs[index]:.1f}" cy="{anomaly_points[index][1]:.1f}" r="2.1" fill="#f59e0b" stroke="#fff" stroke-width="1"/>'
        if bucket.rare:
            dots += f'<circle cx="{xs[index]:.1f}" cy="{rare_points[index][1]:.1f}" r="2" fill="#a855f7" stroke="#fff" stroke-width="1"/>'

    peak_index = max(range(len(buckets)), key=lambda index: buckets[index].total)
    peak_x = xs[peak_index]
    peak_y = normal_points[peak_index][1]
    callout_w, callout_h = 96.0, 34.0
    callout_x = min(max(peak_x - callout_w / 2, left), width - right - callout_w)
    callout_y = max(top - 1, peak_y - callout_h - 11)
    marker = (
        f'<line x1="{peak_x:.1f}" y1="{peak_y:.1f}" x2="{peak_x:.1f}" y2="{y(0):.1f}" '
        f'stroke="#c4b5fd" stroke-width="1" stroke-dasharray="3 3"/>'
        f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="4.4" fill="#fff" stroke="#7c5cf7" stroke-width="2.4"/>'
        f'<g><rect x="{callout_x:.1f}" y="{callout_y:.1f}" width="{callout_w}" height="{callout_h}" '
        f'rx="8" fill="#fff" stroke="#e8eaf4"/>'
        f'<text x="{callout_x + 10:.1f}" y="{callout_y + 14:.1f}" class="cal">{fmt_compact(buckets[peak_index].total)} logs</text>'
        f'<text x="{callout_x + 10:.1f}" y="{callout_y + 25:.1f}" class="cal2">peak window</text></g>'
    )

    return (
        f'<div class="chart-wrap"><svg viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="Log volume trend">'
        f'<defs><linearGradient id="ng-{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#93b4fd" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="#bfdbfe" stop-opacity=".06"/>'
        f"</linearGradient></defs>"
        f"{grid}"
        f'<path d="{normal_area}" fill="url(#ng-{uid})"/>'
        f'<path d="{normal_line}" fill="none" stroke="#3b82f6" stroke-width="2.1" stroke-linejoin="round"/>'
        f'<path d="{anomaly_line}" fill="none" stroke="#f59e0b" stroke-width="1.9" stroke-linejoin="round"/>'
        f'<path d="{rare_line}" fill="none" stroke="#a855f7" stroke-width="1.6" stroke-dasharray="4 3" stroke-linejoin="round"/>'
        f"{dots}{marker}{labels}</svg></div>"
    )


def donut_chart(segments: Sequence[tuple[str, float, str]], center_value: str, center_label: str) -> str:
    size = 150.0
    center = size / 2
    radius, stroke = 55.0, 21.0
    circumference = 2 * math.pi * radius
    total = sum(value for _, value, _ in segments) or 1
    offset = 0.0
    arcs = ""
    for _, value, color in segments:
        length = circumference * value / total
        if length <= 0:
            continue
        arcs += (
            f'<circle cx="{center}" cy="{center}" r="{radius}" fill="none" stroke="{color}" stroke-width="{stroke}" '
            f'stroke-dasharray="{max(length - 2.5, 0.4):.2f} {circumference:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {center} {center})"/>'
        )
        offset += length
    return (
        f'<svg class="donut" viewBox="0 0 {size:.0f} {size:.0f}" role="img" aria-label="Cluster distribution">'
        f'<circle cx="{center}" cy="{center}" r="{radius}" fill="none" stroke="#f3f5fb" stroke-width="{stroke}"/>'
        f"{arcs}"
        f'<text x="{center}" y="{center - 1}" text-anchor="middle" class="donut-value">{_e(center_value)}</text>'
        f'<text x="{center}" y="{center + 13}" text-anchor="middle" class="donut-label">{_e(center_label)}</text>'
        f"</svg>"
    )


def bar_chart(items: Sequence[tuple[str, float, str, str]], uid: str = "bars", height: int = 196) -> str:
    if not items:
        items = [("—", 0, "#e5e7eb", "0")]
    width = 360.0
    left, right, top, bottom = 10.0, 10.0, 26.0, 28.0
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = max((value for _, value, _, _ in items), default=0) or 1
    slot = plot_w / len(items)
    bar_w = min(46.0, slot * 0.56)
    defs = ""
    bars = ""
    for index, (label, value, color, display) in enumerate(items):
        center_x = left + slot * (index + 0.5)
        bar_h = max(3.0, plot_h * value / peak)
        bar_y = top + plot_h - bar_h
        defs += (
            f'<linearGradient id="{uid}{index}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity=".62"/>'
            f"</linearGradient>"
        )
        bars += (
            f'<rect x="{center_x - bar_w / 2:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
            f'rx="7" fill="url(#{uid}{index})"/>'
            f'<text x="{center_x:.1f}" y="{bar_y - 8:.1f}" text-anchor="middle" class="barval">{_e(display)}</text>'
            f'<text x="{center_x:.1f}" y="{height - 9}" text-anchor="middle" class="barlabel">{_e(label)}</text>'
        )
    return (
        f'<svg viewBox="0 0 {width:.0f} {height}" role="img" aria-label="Cluster distribution" '
        f'style="display:block;width:100%;height:auto"><defs>{defs}</defs>{bars}</svg>'
    )


def percent_bar(share: float, width: float = 64) -> str:
    return f'<div class="pbar" style="width:{width:.0f}px"><span style="width:{max(2.0, min(100.0, share)):.1f}%"></span></div>'


# ---------------------------------------------------------------- shell
def _logo_svg() -> str:
    """Stacked-plate brand mark: purple top layer fading to blue at the base."""
    layers = (
        ("#c4b5fd", "#8b5cf6", "#7c3aed", "#6d28d9"),
        ("#a78bfa", "#6366f1", "#6d4aff", "#4c35cc"),
        ("#93c5fd", "#3b82f6", "#2563eb", "#1d4ed8"),
    )
    defs, plates = [], []
    for index in reversed(range(len(layers))):
        top_a, top_b, side_l, side_r = layers[index]
        y = 4 + index * 17
        defs.append(
            f"<linearGradient id='lcg{index}' x1='0' y1='0' x2='1' y2='1'>"
            f"<stop offset='0' stop-color='{top_a}'/><stop offset='1' stop-color='{top_b}'/></linearGradient>"
        )
        plates.append(
            f"<path d='M36 {y} 63 {y + 14.5} 36 {y + 29} 9 {y + 14.5}Z' fill='url(#lcg{index})' "
            f"stroke='url(#lcg{index})' stroke-width='2.6' stroke-linejoin='round'/>"
            f"<path d='M9 {y + 14.5} 36 {y + 29} 36 {y + 38} 9 {y + 23.5}Z' fill='{side_l}' "
            f"stroke='{side_l}' stroke-width='2' stroke-linejoin='round'/>"
            f"<path d='M63 {y + 14.5} 36 {y + 29} 36 {y + 38} 63 {y + 23.5}Z' fill='{side_r}' "
            f"stroke='{side_r}' stroke-width='2' stroke-linejoin='round'/>"
        )
    return (
        "<svg class='brand-logo' viewBox='0 0 72 76' fill='none' xmlns='http://www.w3.org/2000/svg'>"
        f"<defs>{''.join(defs)}</defs>{''.join(plates)}</svg>"
    )


def _brand_arcs() -> str:
    rings = "".join(
        f"<circle cx='150' cy='4' r='{radius}' stroke='rgba(129,140,248,{alpha:.2f})'/>"
        for radius, alpha in ((30, .55), (45, .48), (60, .4), (75, .33), (90, .26), (105, .2), (120, .15))
    )
    return (
        "<svg class='brand-arcs' viewBox='0 0 150 150' fill='none' stroke-width='1' "
        f"xmlns='http://www.w3.org/2000/svg'>{rings}</svg>"
    )


def _rocket_svg() -> str:
    return (
        "<svg class='promo-art' viewBox='0 0 48 48' fill='none' xmlns='http://www.w3.org/2000/svg'>"
        "<defs>"
        "<linearGradient id='rkB' x1='0' y1='0' x2='1' y2='1'>"
        "<stop offset='0' stop-color='#ede9fe'/><stop offset='1' stop-color='#7c5cf7'/></linearGradient>"
        "<linearGradient id='rkF' x1='0' y1='1' x2='0' y2='0'>"
        "<stop offset='0' stop-color='#fbbf24'/><stop offset='1' stop-color='#f472b6'/></linearGradient>"
        "</defs>"
        "<g transform='rotate(42 24 24)'>"
        "<path d='M24 38.4c-2.9 0-5-2.5-5-5.6 0-3.6 5-8.4 5-8.4s5 4.8 5 8.4c0 3.1-2.1 5.6-5 5.6Z' fill='url(#rkF)'/>"
        "<path d='M17.9 19.6c-3.3 1.1-5.1 4.3-5.2 9.2l5.2-2.5Z' fill='#8b5cf6'/>"
        "<path d='M30.1 19.6c3.3 1.1 5.1 4.3 5.2 9.2l-5.2-2.5Z' fill='#6366f1'/>"
        "<path d='M24 4.2c4.9 4.5 7.5 10.3 7.5 16.6 0 4.5-1.1 8.2-2.4 10.9H18.9c-1.3-2.7-2.4-6.4-2.4-10.9 0-6.3 2.6-12.1 7.5-16.6Z' "
        "fill='url(#rkB)'/>"
        "<circle cx='24' cy='17.4' r='4.3' fill='#0b1030' fill-opacity='.82'/>"
        "<circle cx='24' cy='17.4' r='2.4' fill='#38bdf8'/>"
        "</g></svg>"
    )


def _side_waves() -> str:
    return (
        "<svg class='side-waves' viewBox='0 0 220 44' fill='none' preserveAspectRatio='none' "
        "stroke-width='1' xmlns='http://www.w3.org/2000/svg'>"
        "<path d='M-8 26C26 10 58 40 96 26s58-24 132-6' stroke='rgba(129,140,248,.55)'/>"
        "<path d='M-8 35C30 19 62 47 100 33s56-22 126-4' stroke='rgba(56,189,248,.30)'/>"
        "<path d='M-8 17C24 1 56 31 94 17s60-22 134-4' stroke='rgba(167,139,250,.35)'/>"
        "</svg>"
    )


def brand_html() -> str:
    return (
        '<div class="brand-wrap">'
        f"{_brand_arcs()}"
        '<div class="brand">'
        f"{_logo_svg()}"
        '<div class="brand-name">LogCluster</div>'
        '<div class="brand-sub">Universal Log<br/>Pattern Grouping</div>'
        "</div></div>"
    )


def sidebar_footer_html() -> str:
    return (
        '<div class="side-foot">'
        f"{_side_waves()}"
        '<div class="promo">'
        f"{_rocket_svg()}"
        '<div class="promo-title">Smarter Logs.<br/>Clearer Insights.</div>'
        '<span class="promo-btn">Learn More'
        f'{icon("arrow", 13, "#ffffff", 2.2)}</span>'
        '</div>'
        '<div class="side-divider"></div>'
        '<div class="side-user">'
        '<div class="avatar">BM</div>'
        '<div><div class="side-user-name">Benni Madukuri</div>'
        '<div class="side-user-role">Administrator</div></div>'
        f'<span class="side-chevron">{icon("chevron", 15, "#939cbb", 2)}</span>'
        "</div></div>"
    )


def notification_items(analysis: LogAnalysis) -> list[dict[str, str]]:
    """Notification rows derived from the current analysis."""
    largest = max(analysis.patterns, key=lambda pattern: pattern.count, default=None)
    rarest = analysis.rare_patterns[0] if analysis.rare_patterns else None
    items = [
        {
            "tone": "green",
            "icon": "check",
            "title": "Analysis complete",
            "detail": f"{analysis.line_count:,} lines processed · {len(analysis.patterns):,} patterns discovered",
            "tag": "now",
        },
        {
            "tone": "violet",
            "icon": "layers",
            "title": "Largest cluster identified",
            "detail": (f"{largest.count} events share one pattern · {largest.share:.1f}% of input"
                       if largest else "Load logs to discover clusters"),
            "tag": "now",
        },
        {
            "tone": "orange",
            "icon": "alert",
            "title": "Rare pattern detected",
            "detail": rarest.example if rarest else "No rare patterns in this analysis",
            "tag": "now",
        },
        {
            "tone": "blue",
            "icon": "shield",
            "title": "Coverage updated",
            "detail": f"{analysis.coverage:.1f}% of lines matched a repeated pattern",
            "tag": "now",
        },
    ]
    return items


_TONES_ICON = {
    "green": ("rgba(34,197,94,.14)", "#22c55e"),
    "violet": ("rgba(124,92,247,.14)", "#7c5cf7"),
    "orange": ("rgba(245,158,11,.16)", "#f59e0b"),
    "blue": ("rgba(59,130,246,.14)", "#3b82f6"),
}


def notifications_html(items: Sequence[dict[str, str]], read: bool = False) -> str:
    """Inbox markup for the notification popover."""
    unread = 0 if read else len(items)
    if unread:
        count = f'<span class="np-count">{unread} new</span>'
    else:
        count = '<span class="np-count">All read</span>'
    rows = ""
    for item in items:
        tint, accent = _TONES_ICON[item["tone"]]
        rows += (
            '<div class="np-item">'
            f'<div class="np-ic" style="background:{tint};color:{accent}">{icon(item["icon"], 15, accent, 2)}</div>'
            f'<div><div class="np-t">{_e(item["title"])}</div>'
            f'<div class="np-s">{_e(item["detail"])}</div></div></div>'
        )
    return f'<div class="np"><div class="np-head"><div class="np-title">Notifications</div>{count}</div>{rows}</div>'


def profile_html() -> str:
    """Account card shown inside the profile popover."""
    return (
        '<div class="pf">'
        '<div class="pf-head"><div class="avatar">BM</div>'
        '<div><div class="pf-name">Benni Madukuri</div>'
        '<div class="pf-role">Administrator · Session owner</div></div></div>'
        '<div class="pf-note">Signed in to this local session. Logs and patterns stay in the browser.</div>'
        "</div>"
    )


def page_head(title: str, subtitle: str) -> str:
    return f'<div class="page-head"><div class="page-title">{_e(title)}</div><div class="page-sub">{_e(subtitle)}</div></div>'


def card_heading(title: str, subtitle: str = "") -> str:
    sub = f'<div class="card-sub">{_e(subtitle)}</div>' if subtitle else ""
    return f'<div class="card-heading"><div class="card-title">{_e(title)}</div>{sub}</div>'


def hint(text: str) -> str:
    return f'<div class="hint">{_e(text)}</div>'


def alert(text: str) -> str:
    return f'<div class="alert">{_e(text)}</div>'


def ready_note(count: int) -> str:
    if count:
        return (
            f'<div class="ready"><span class="ready-dot"></span><b>{count:,} events ready</b>'
            "<span>· timestamps, IPs and IDs are generalized automatically</span></div>"
        )
    return '<div class="ready muted"><span class="ready-dot"></span>Add logs above to enable pattern discovery.</div>'


def file_note(name: str, rows: int) -> str:
    label = "row" if rows == 1 else "rows"
    return f'<div class="hint">{_e(name)} · {rows:,} {label} loaded</div>'


def empty_state(title: str, body: str, hint_text: str = "") -> str:
    extra = f'<div class="hint" style="margin-top:8px">{_e(hint_text)}</div>' if hint_text else ""
    return (
        '<div class="empty">'
        f'<div class="empty-ic">{icon("layers", 21)}</div>'
        f'<div class="empty-title">{_e(title)}</div>'
        f'<div class="empty-body">{_e(body)}</div>{extra}'
        "</div>"
    )


# ---------------------------------------------------------------- KPI
_TONES = {
    "blue": ("#3b82f6", "#eaf1ff"),
    "violet": ("#7c5cf7", "#f1eeff"),
    "orange": ("#f59e0b", "#fff5e6"),
    "green": ("#22c55e", "#e8f9ef"),
}


def kpi_card(
    label: str,
    value: str,
    series: Sequence[float],
    tone: str,
    icon_name: str,
    uid: str,
    delta: float | None = None,
    note: str = "",
) -> str:
    accent, tint = _TONES[tone]
    if delta is None:
        delta_html = '<span class="kpi-delta flat">—</span>'
    else:
        direction = "up" if delta > 0.05 else ("down" if delta < -0.05 else "flat")
        arrow = {"up": "↑", "down": "↓", "flat": "→"}[direction]
        delta_html = f'<span class="kpi-delta {direction}">{arrow} {abs(delta):.1f}%</span>'
    caption = f'<div class="hint" style="margin-top:4px">{_e(note)}</div>' if note else ""
    return (
        f'<div class="kpi" style="--tint:{tint};--accent:{accent}">'
        f'<div class="kpi-icon">{icon(icon_name, 19, accent)}</div>'
        f'<div class="kpi-body"><div class="kpi-label">{_e(label)}</div>'
        f'<div class="kpi-row"><span class="kpi-value">{_e(value)}</span>{delta_html}</div>{caption}</div>'
        f"{sparkline(series, accent, uid)}</div>"
    )


def kpi_grid(analysis: LogAnalysis) -> str:
    totals = [bucket.total for bucket in analysis.buckets]
    rare = [bucket.rare for bucket in analysis.buckets]
    cards = [
        kpi_card("Total Logs Processed", fmt_compact(analysis.line_count), totals, "blue", "file", "k1", trend_pct(totals)),
        kpi_card("Total Clusters", f"{len(analysis.patterns):,}", analysis.cluster_series, "violet", "layers", "k2", trend_pct(analysis.cluster_series)),
        kpi_card("Rare Patterns", f"{analysis.rare_count:,}", rare, "orange", "alert", "k3", trend_pct(rare)),
        kpi_card(
            "Repeat coverage",
            f"{analysis.coverage:.1f}%",
            analysis.coverage_series,
            "green",
            "shield",
            "k4",
            trend_pct(analysis.coverage_series),
        ),
    ]
    return '<div class="kpis">' + "".join(cards) + "</div>"


# ---------------------------------------------------------------- hero
def _hero_art() -> str:
    racks = ""
    for rack, x in enumerate((505, 592, 679)):
        rows = ""
        for row in range(7):
            opacity = 0.18 + 0.09 * ((rack + row) % 4)
            rows += (
                f'<rect x="9" y="{14 + row * 17}" width="44" height="6" rx="2" fill="#dbeafe" opacity="{opacity:.2f}"/>'
                f'<circle cx="58" cy="{17 + row * 17}" r="1.4" fill="#4ade80" opacity=".85"/>'
            )
        racks += (
            f'<g transform="translate({x},46)">'
            '<rect width="70" height="140" rx="8" fill="url(#rack)" stroke="#c7d2fe" stroke-opacity=".32"/>'
            f"{rows}</g>"
        )
    return (
        '<svg class="hero-art" viewBox="0 0 760 220" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">'
        "<defs>"
        '<linearGradient id="rack" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#5566b8"/><stop offset="1" stop-color="#222d5e"/></linearGradient>'
        '<linearGradient id="aura" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#8b5cf6" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#38bdf8" stop-opacity=".12"/></linearGradient>'
        '<filter id="soft"><feGaussianBlur stdDeviation="10"/></filter>'
        "</defs>"
        '<g fill="none" stroke="url(#aura)" stroke-width="1.2" opacity=".75">'
        '<path d="M110 196C250 34 392 214 566 74S726 148 792 44"/>'
        '<path d="M150 220C286 66 420 236 596 96S740 170 806 76"/>'
        '<path d="M250 214C356 108 470 208 640 120S764 184 820 120"/>'
        "</g>"
        '<ellipse cx="622" cy="202" rx="190" ry="42" fill="#7c5cf7" opacity=".18" filter="url(#soft)"/>'
        '<ellipse cx="612" cy="188" rx="120" ry="24" fill="#38bdf8" opacity=".16" filter="url(#soft)"/>'
        f"{racks}"
        "</svg>"
    )


def hero_html(analysis: LogAnalysis) -> str:
    rate = analysis.rate_per_min
    if rate is None:
        live_value = f"{fmt_compact(analysis.line_count)} logs loaded"
    elif rate >= 1:
        live_value = f"{rate:,.0f} logs/min"
    elif rate * 60 >= 1:
        live_value = f"{rate * 60:,.0f} logs/hour"
    else:
        live_value = f"{fmt_compact(analysis.line_count)} logs loaded"
    totals = [bucket.total for bucket in analysis.buckets] or [0]
    peak = max(totals) or 1
    bars = "".join(f'<span style="height:{max(12, value / peak * 100):.0f}%"></span>' for value in totals)
    return (
        '<div class="hero">'
        '<div class="hero-content">'
        '<div class="hero-title">Log<span>Cluster</span></div>'
        '<div class="hero-tag">Detect. Group. Analyze.</div>'
        '<div class="hero-sub">Turn massive logs into meaningful insights with AI-powered pattern grouping.</div>'
        "</div>"
        '<div class="live-card"><span class="live-dot"></span>'
        '<div><div class="live-label">Live Processing</div>'
        f'<div class="live-value">{_e(live_value)}</div></div>'
        f'<div class="live-bars">{bars}</div></div>'
        f"{_hero_art()}"
        "</div>"
    )


# ---------------------------------------------------------------- overview
def _insight_row(tone: str, icon_name: str, title: str, body: str) -> str:
    accent, tint = _TONES[tone]
    if tone == "violet":
        tint, accent = "rgba(167,139,250,.18)", "#c4b5fd"
    elif tone == "orange":
        tint, accent = "rgba(251,146,60,.16)", "#fdba74"
    elif tone == "green":
        tint, accent = "rgba(34,197,94,.16)", "#86efac"
    else:
        tint, accent = "rgba(96,165,250,.16)", "#93c5fd"
    return (
        '<div class="insight">'
        f'<div class="insight-ic" style="background:{tint};color:{accent}">{icon(icon_name, 13, accent)}</div>'
        f'<div><div class="insight-t">{_e(title)}</div>'
        f'<div class="insight-s clamp">{_e(body)}</div></div></div>'
    )


def _insights_card(analysis: LogAnalysis) -> str:
    rows = ""
    if analysis.patterns:
        top = analysis.patterns[0]
        rows += _insight_row(
            "green", "check", "Log volume concentrated",
            f"{top.count:,} events share one pattern ({top.share:.1f}% of input).",
        )
        rows += _insight_row(
            "violet", "layers", f"{len(analysis.patterns)} patterns discovered",
            f"{len(analysis.repeated_patterns)} recurring · {analysis.rare_count} below the minimum size.",
        )
    rare = analysis.rare_patterns[0] if analysis.rare_patterns else None
    if rare:
        rows += _insight_row("orange", "alert", "Unusual activity detected", rare.example)
    elif analysis.patterns:
        rows += _insight_row(
            "blue", "shield", "No rare patterns",
            "Every group met the configured minimum size.",
        )
    return (
        '<div class="card insights">'
        '<div class="card-head"><div class="card-title">'
        f'<span class="ct-icon" style="background:rgba(255,255,255,.1);color:#c4b5fd">{icon("spark", 14)}</span>'
        "Key Insights</div></div>"
        f"{rows}"
        '<span class="insight-tag">LIVE ANALYSIS</span>'
        "</div>"
    )


def _trend_card(analysis: LogAnalysis) -> str:
    return (
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("chart", 14)}</span>Log Trends</div>'
        '<div class="legend">'
        '<span class="lg"><i style="background:#3b82f6"></i>Normal</span>'
        '<span class="lg"><i style="background:#f59e0b"></i>Anomalies</span>'
        '<span class="lg"><i style="background:#a855f7"></i>Rare</span>'
        "</div></div>"
        f"{trend_chart(analysis.buckets, 'overview')}"
        "</div>"
    )


def _donut_card(analysis: LogAnalysis) -> str:
    total = sum(analysis.category_counts.values()) or 1
    segments = [
        (category, analysis.category_counts.get(category, 0), CATEGORY_COLORS[category])
        for category in CATEGORY_ORDER
    ]
    legend = "".join(
        f'<div class="dl"><i style="background:{color}"></i><span>{category}</span>'
        f"<b>{value / total * 100:.1f}%</b></div>"
        for category, value, color in segments
    )
    return (
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("layers", 14)}</span>Log Pattern Clusters</div>'
        f'<span class="pill">{len(analysis.patterns)} total</span></div>'
        f'<div class="donut-wrap">{donut_chart(segments, fmt_compact(len(analysis.patterns)), "Clusters")}'
        f'<div class="donut-legend">{legend}</div></div></div>'
    )


def _top_clusters_card(analysis: LogAnalysis, query: str) -> str:
    matches = [
        pattern for pattern in analysis.repeated_patterns
        if (
            not query or query in pattern.template.casefold() or query in pattern.example.casefold()
        )
    ][:5]
    top_share = max((pattern.share for pattern in matches), default=1)
    if matches:
        rows = "".join(
            f'<tr><td class="rank">{rank:02d}</td>'
            f'<td><div class="tpl" title="{_e(pattern.template)}">{_e(pattern.template)}</div></td>'
            f'<td class="num">{pattern.count:,}</td>'
            f'<td><div class="pctcell"><span class="pctn">{pattern.share:.1f}%</span>'
            f"{percent_bar(pattern.share / top_share * 100)}</div></td></tr>"
            for rank, pattern in enumerate(matches, 1)
        )
    else:
        rows = '<tr><td colspan="4" class="tbl-empty">No clusters match this search.</td></tr>'
    return (
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("table" if "table" in _PATHS else "layers", 14)}</span>Top Clusters</div>'
        f'<span class="pill">{len(matches)} shown</span></div>'
        '<table class="tbl"><thead><tr><th>#</th><th>Pattern Template</th><th class="num">Count</th>'
        f'<th style="text-align:right">Percentage</th></tr></thead><tbody>{rows}</tbody></table></div>'
    )


def _distribution_card(analysis: LogAnalysis) -> str:
    total = sum(analysis.category_counts.values()) or 1
    items = [
        (
            category,
            analysis.category_counts.get(category, 0),
            CATEGORY_COLORS[category],
            f"{analysis.category_counts.get(category, 0) / total * 100:.1f}%",
        )
        for category in CATEGORY_ORDER
    ]
    return (
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("chart", 14)}</span>Cluster Distribution</div>'
        '<span class="pill">By Type</span></div>'
        f"{bar_chart(items, 'dist')}</div>"
    )


def _activity_card(analysis: LogAnalysis) -> str:
    items: list[tuple[str, str, str, str]] = []
    if analysis.patterns:
        top = analysis.patterns[0]
        items.append((
            "green", "check", "Analysis complete",
            f"{analysis.line_count:,} lines processed · {len(analysis.patterns)} patterns",
        ))
        items.append((
            "violet", "layers", "Largest cluster identified",
            f"{top.template} · {top.count:,} matches",
        ))
    rare = analysis.rare_patterns[0] if analysis.rare_patterns else None
    if rare:
        items.append(("orange", "alert", "Rare pattern detected", rare.example))
    items.append((
        "blue", "target", "Coverage updated",
        f"{analysis.coverage:.1f}% of lines matched a repeated pattern",
    ))
    tones = {
        "green": ("#dcfce7", "#15803d"),
        "violet": ("#f1eeff", "#6d5efc"),
        "orange": ("#fff3e2", "#c2802a"),
        "blue": ("#eaf1ff", "#3b82f6"),
    }
    rows = ""
    for tone, icon_name, title, body in items[:4]:
        background, accent = tones[tone]
        rows += (
            '<div class="act">'
            f'<div class="act-icon" style="background:{background};border-color:{background};color:{accent}">'
            f"{icon(icon_name, 11, accent)}</div>"
            f'<div><div class="act-t">{_e(title)}</div>'
            f'<div class="act-s clamp">{_e(body)}</div></div>'
            '<span class="act-tag">now</span></div>'
        )
    return (
        '<div class="card activity"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("clock" if "clock" in _PATHS else "target", 14)}</span>Recent Activity</div>'
        '<span class="pill">Session</span></div>'
        f"{rows}</div>"
    )


def overview(analysis: LogAnalysis, query: str = "") -> str:
    parts = [hero_html(analysis), kpi_grid(analysis)]
    if analysis.line_count:
        parts.append(
            '<div class="grid-charts">'
            f"{_trend_card(analysis)}{_donut_card(analysis)}{_insights_card(analysis)}"
            "</div>"
        )
        parts.append(
            '<div class="grid-tables">'
            f"{_top_clusters_card(analysis, query)}{_distribution_card(analysis)}{_activity_card(analysis)}"
            "</div>"
        )
    else:
        parts.append(empty_state(
            "No logs in this session yet",
            "Paste raw log lines or upload a dataset to populate the dashboard with real patterns.",
            "Use Log Upload in the sidebar, or load the built-in sample logs.",
        ))
    return "".join(parts)


# ---------------------------------------------------------------- other pages
def pattern_grid(patterns: Sequence[PatternView], line_count: int) -> str:
    if not patterns:
        return empty_state("No matching clusters", "Try a different search term, or upload more log lines.")
    cards = ""
    for pattern in patterns:
        color = CATEGORY_COLORS.get(pattern.category, "#7c5cf7")
        cards += (
            '<div class="pcard">'
            '<div class="pcard-top">'
            f'<span class="ptype" style="color:{color};background:{color}1f">{_e(pattern.category)}</span>'
            f'<span class="pid">CLUSTER {pattern.pattern_id:02d}</span></div>'
            f'<div class="ptpl">{_e(pattern.template)}</div>'
            f'<div class="pex">{_e(pattern.example)}</div>'
            f'<div class="pfoot"><span><b>{pattern.count:,}</b> events</span><span>{pattern.share:.1f}%</span></div>'
            f'<div class="pbar wide"><span style="width:{max(2.0, min(100.0, pattern.share)):.1f}%"></span></div>'
            "</div>"
        )
    return f'<div class="pgrid">{cards}</div>'


def rare_list(patterns: Sequence[PatternView], min_samples: int = 2) -> str:
    if not patterns:
        return empty_state(
            "No rare patterns found",
            f"No patterns fall below the {min_samples}-event minimum. Lower the minimum size or add more logs to compare.",
        )
    rows = "".join(
        '<div class="rare-item">'
        f'<div class="rare-marker">{icon("alert", 14)}</div>'
        '<div class="rare-body">'
        f'<div class="ptpl">{_e(pattern.template)}</div>'
        f'<div class="pex">{_e(pattern.example)}</div></div>'
        f'<span class="rare-tag">{pattern.count:,} events</span></div>'
        for pattern in patterns
    )
    return f'<div class="card">{rows}</div>'


def _severity_card(analysis: LogAnalysis) -> str:
    order = ["FATAL", "CRITICAL", "ERROR", "WARN", "INFO", "DEBUG", "TRACE", "OTHER"]
    colors = {
        "FATAL": "#dc2626", "CRITICAL": "#dc2626", "ERROR": "#ef4444",
        "WARN": "#f59e0b", "INFO": "#3b82f6", "DEBUG": "#8b5cf6",
        "TRACE": "#a78bfa", "OTHER": "#c3c9da",
    }
    present = [(level, analysis.severity[level]) for level in order if analysis.severity.get(level)]
    peak = max((value for _, value in present), default=0) or 1
    if not present:
        present = [("OTHER", 0)]
    rows = "".join(
        f'<div class="sev-row"><span class="sev-label">{_e(level)}</span>'
        f'<div class="sev-track"><span style="width:{value / peak * 100:.1f}%;background:{colors[level]}"></span></div>'
        f'<span class="sev-count">{value:,}</span></div>'
        for level, value in present[:6]
    )
    return (
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("chart", 14)}</span>Severity Breakdown</div>'
        f'<span class="pill">{analysis.line_count:,} lines</span></div>{rows}</div>'
    )


def _frequent_card(analysis: LogAnalysis) -> str:
    top_share = max((pattern.share for pattern in analysis.patterns[:7]), default=1) or 1
    rows = "".join(
        f'<div style="padding:7px 0;border-bottom:1px solid #f5f6fb">'
        f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:5px">'
        f'<span class="tpl" style="max-width:100%;flex:1">{_e(pattern.template)}</span>'
        f'<span class="pctn">{pattern.count:,}</span></div>'
        f'<div class="pbar wide"><span style="width:{max(2.0, pattern.share / top_share * 100):.1f}%"></span></div></div>'
        for pattern in analysis.repeated_patterns[:7]
    )
    return (
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("layers", 14)}</span>Most Frequent Patterns</div>'
        '<span class="pill">Top 7</span></div>'
        f"{rows or '<div class=\"hint\">Analyze logs to see pattern frequency.</div>'}</div>"
    )


def analytics_body(analysis: LogAnalysis) -> str:
    distribution = [
        (
            category,
            analysis.category_counts.get(category, 0),
            CATEGORY_COLORS[category],
            f"{analysis.category_counts.get(category, 0) / (sum(analysis.category_counts.values()) or 1) * 100:.1f}%",
        )
        for category in CATEGORY_ORDER
    ]
    return (
        f'<div class="card" style="margin-bottom:14px">{_trend_card(analysis)}</div>'
        '<div class="grid-2">'
        f"{_severity_card(analysis)}{_frequent_card(analysis)}"
        "</div>"
        '<div class="grid-2" style="margin-top:14px">'
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("layers", 14)}</span>Cluster Distribution</div>'
        f'<span class="pill">{len(analysis.patterns)} clusters</span></div>'
        f"{bar_chart(distribution, 'an', 190)}</div>"
        f"{_activity_card(analysis)}"
        "</div>"
    )


def evaluation_body(analysis: LogAnalysis) -> str:
    rows = "".join(
        f"<tr><td>{_e(label)}</td><td>{_e(value)}</td></tr>"
        for label, value in analysis.config_summary
    )
    reference = analysis.reference_metrics
    if reference is None:
        reference_rows = (
            '<div class="hint">No reference labels were supplied. Upload a labeled CSV/JSON '
            "and select its template-label column to calculate external clustering scores.</div>"
        )
    else:
        reference_rows = (
            '<table class="statlist">'
            f"<tr><td>Adjusted Rand Index (ARI)</td><td>{reference.adjusted_rand:.3f}</td></tr>"
            f"<tr><td>Normalized Mutual Information (NMI)</td><td>{reference.normalized_mutual_info:.3f}</td></tr>"
            f"<tr><td>Labeled log lines</td><td>{reference.labeled_lines:,}</td></tr>"
            "</table>"
            '<div class="hint" style="margin-top:10px">ARI and NMI compare discovered cluster '
            "assignments with the selected reference labels; they are not accuracy percentages.</div>"
        )
    format_rows = "".join(
        f"<tr><td>{_e(log_format)}</td><td>{count:,}</td></tr>"
        for log_format, count in analysis.format_counts.most_common()
    )
    return (
        '<div class="grid-2">'
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("shield", 14)}</span>How discovery works</div>'
        "</div>"
        '<ol class="steps">'
        "<li><b>Normalize</b> — syslog, Apache/Nginx, JSON, and generic text records are handled; "
        "dynamic timestamps, IPs, UUIDs, hex IDs, and numbers are generalized.</li>"
        "<li><b>Vectorize</b> — character n-grams turn each message shape into a TF-IDF vector.</li>"
        "<li><b>Cluster</b> — DBSCAN groups similar shapes without any labeled examples.</li>"
        "<li><b>Classify</b> — groups below the configured minimum event count are flagged as rare.</li>"
        "</ol>"
        f'<div class="hint" style="margin-top:8px">Repeated-pattern coverage is the share of lines in '
        f"groups of at least {analysis.min_samples} events. It is not a model-accuracy score.</div></div>"
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("target", 14)}</span>Run configuration</div>'
        "</div>"
        f'<table class="statlist">{rows}</table>'
        '<div class="hint" style="margin-top:10px">Similarity is compared on character-level message '
        "shapes after format-aware normalization.</div></div>"
        "</div>"
        '<div class="grid-2" style="margin-top:14px">'
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("target", 14)}</span>Reference-label evaluation</div>'
        "</div>"
        f"{reference_rows}</div>"
        '<div class="card"><div class="card-head">'
        f'<div class="card-title"><span class="ct-icon">{icon("layers", 14)}</span>Detected input formats</div>'
        "</div>"
        f'<table class="statlist">{format_rows or "<tr><td>No input analyzed</td><td>0</td></tr>"}</table></div>'
        "</div>"
    )


def session_summary(analysis: LogAnalysis) -> str:
    rows = "".join(
        f"<tr><td>{_e(label)}</td><td>{_e(value)}</td></tr>"
        for label, value in analysis.config_summary
    )
    return f'<table class="statlist">{rows}</table>'
