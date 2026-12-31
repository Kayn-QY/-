#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""网页排班表渲染：极氪日播间排班 · 多直播间版
支持 7X / 8X / 9X / 猎装 四个直播间（后续可增加），左下角 Excel 式 Sheet 标签切换。
设计风格：毛玻璃 3D 版（Frosted Glass + 3D Depth）
数据层：schedule.json = {room: {date: {slot: {role: value}}}}
注意：CSS_TEMPLATE 与 editor.html 中 CSS_VIEW、PAGE_JS 需保持一致。
"""
from html import escape
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
SCHEDULE_PATH = os.path.join(BASE_DIR, "schedule.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
ROLES = [
    ("time", "直播时间"),
    ("car", "直播车型"),
    ("anchor", "主播"),
]
SLOT_ORDER = ["第1场", "第2场", "第3场", "第4场", "第5场", "第6场"]
MARQUEE_ITEMS = ["Bilibili", "GitHub", "Vercel", "Figma", "Notion", "Slack"]
SITE_TITLE = "极氪日播间排班"
DEFAULT_ROOMS = ["7X", "8X", "9X", "猎装", "售后"]

CSS_TEMPLATE = """
:root{
  --ink-deep: #0a1b33;
  --ink-2: #1e3a5f;
  --clay: #905831;
  --clay-2: #c07a4a;
  --peach: #ffd9b8;
  --text-main: #1f2c44;
  --text-muted: #4a5a72;
  --font-sans: "Inter", -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
  --font-display: "Outfit", "PingFang SC", sans-serif;
}
*{margin:0;padding:0;box-sizing:border-box}
html{color-scheme:light}
body{
  font-family:var(--font-sans);color:var(--text-main);overflow-x:hidden;
  -webkit-font-smoothing:antialiased;min-height:100vh;
  background:
    radial-gradient(1200px 700px at 15% -10%, rgba(144,88,49,.28), transparent 55%),
    radial-gradient(1000px 600px at 110% 30%, rgba(10,27,51,.35), transparent 55%),
    linear-gradient(160deg, #c9d3e2 0%, #aebbd0 40%, #d8dee8 100%);
  background-attachment:fixed;
}
/* 内容区 */
.content{position:relative;z-index:2;max-width:1320px;margin:0 auto;padding:120px 32px 64px}
/* Hero 毛玻璃 3D */
.hero{
  position:relative;border-radius:36px;overflow:hidden;min-height:320px;display:flex;align-items:center;
  border:1px solid rgba(255,255,255,.6);
  box-shadow:0 44px 90px rgba(20,30,50,.28), inset 0 1px 0 rgba(255,255,255,.8);
  background:linear-gradient(150deg, rgba(255,255,255,.5), rgba(255,255,255,.2));
  backdrop-filter:blur(20px) saturate(1.4);-webkit-backdrop-filter:blur(20px) saturate(1.4);
}
.hero::before{
  content:"";position:absolute;inset:0;
  background:linear-gradient(120deg, rgba(10,27,51,.9), rgba(10,27,51,.55) 50%, rgba(144,88,49,.55));
  mix-blend-mode:multiply;
}
.hero-body{position:relative;width:100%;display:flex;align-items:center;gap:32px;padding:44px 48px}
.hero-inner{flex:0 0 auto;font-family:var(--font-display);color:#fff;min-width:0}
.hero-eyebrow{font-size:13px;color:var(--peach);font-weight:600;letter-spacing:.08em;text-transform:uppercase;margin-bottom:12px;text-shadow:0 1px 8px rgba(0,0,0,.2)}
.hero h1{font-size:clamp(30px,4.6vw,46px);font-weight:700;line-height:1.1;max-width:560px;text-shadow:0 2px 20px rgba(0,0,0,.25)}
.hero-actions{margin-top:23px;display:flex;gap:12px;flex-wrap:wrap;font-family:var(--font-sans)}
.hero-actions>a{font-weight:600;white-space:nowrap}
.app-downloads{display:grid;grid-template-columns:max-content max-content;gap:0 22px;width:fit-content;max-width:100%;margin-top:19px;border-top:1px solid rgba(255,255,255,.2);padding-top:10px;font:600 14px/1.5 var(--font-sans)}
.app-downloads .app-download{display:inline-flex;align-items:center;justify-self:start;gap:6px;min-height:36px;color:var(--peach);text-decoration:none;white-space:nowrap;text-underline-offset:4px}
.app-downloads .app-download:hover{color:#fff;text-decoration:underline}
.app-downloads .app-download:focus-visible,.hero-actions>a:focus-visible{outline:2px solid var(--peach);outline-offset:3px}
@media(min-width:1025px){.hero-inner{width:349px}}
@media(max-width:440px){
  .hero .hero-remind{min-width:0}
  .hero-eyebrow{font-size:clamp(10px,2.8vw,12px)}
  .hero-actions{margin-top:18px;gap:10px}
  .hero-actions>a{padding-inline:18px}
  .app-downloads{margin-top:15px;column-gap:14px;font-size:13px;padding-top:8px}
  .app-downloads .app-download{gap:4px;min-height:38px}
}
@media(max-width:359px){.app-downloads{font-size:12px;column-gap:8px}}
@media(max-width:329px){.app-downloads{grid-template-columns:1fr}}
/* 紧凑提醒卡片 - 全直播间 */
.hero-remind{
  flex:1 1 440px;min-width:320px;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.4);
  border-radius:24px;padding:16px 18px;backdrop-filter:blur(16px) saturate(1.3);-webkit-backdrop-filter:blur(16px) saturate(1.3);
  box-shadow:0 20px 50px rgba(10,27,51,.25), inset 0 1px 0 rgba(255,255,255,.5);
}
.hero-remind-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px}
.hero-remind-title{font-size:13px;font-weight:700;color:#fff;letter-spacing:.02em}
.hero-remind-badge{font-size:10.5px;color:var(--peach);border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:2px 9px;background:rgba(255,255,255,.12)}
.hero-remind-list{display:flex;flex-direction:column;gap:5px}
.hero-remind-item{
  display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.9);border-radius:10px;padding:6px 10px;
  box-shadow:inset 0 1px 0 #fff, 0 2px 8px rgba(10,27,51,.08);
}
.hero-remind-room{font-weight:700;color:#fff;background:linear-gradient(135deg,#0a1b33,#1e3a5f);border-radius:7px;padding:2px 8px;font-size:11px;flex-shrink:0}
.hero-remind-info{flex:1;min-width:0;display:flex;align-items:center;gap:8px}
.hero-remind-slot{font-size:12px;font-weight:600;color:#0a1b33;white-space:nowrap}
.hero-remind-name{font-size:11.5px;color:var(--clay);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hero-remind-name.off{color:var(--text-muted);font-weight:500}
/* 静态标题和徽标确定行高，绝对定位的单条提示仅占用两者之间的空白。 */
.hero-remind-head > .hero-remind-title,.hero-remind-head > .hero-remind-badge{flex:none;white-space:nowrap}
.room-alerts{flex:1 1 0;min-width:0;align-self:stretch;position:relative;margin-inline:6px;overflow:hidden}
.room-alert{
  display:none;position:absolute;inset:0;white-space:nowrap;overflow-x:auto;overflow-y:hidden;
  scrollbar-width:none;text-align:center;align-content:center;font:700 12px/1.2 var(--font-sans);
  color:#ffbaba;text-shadow:0 1px 3px #51000c,0 0 1px #51000c
}
.room-alert::-webkit-scrollbar{display:none}
.room-alert.is-current{display:block}
.room-alert[data-alert-status="recovered"]{color:#c1ffe1;text-shadow:0 1px 3px #073e28}
.room-alert[data-alert-status="stopped"],.room-alert[data-alert-status="offline"]{color:#ffe1ac;text-shadow:0 1px 3px #53310a}
@media(max-width:480px){.room-alert{font-size:11px}.room-alerts{margin-inline:4px}}
#reminder.has-alert{
  border-color:#ff8187;outline:2px solid #ff5b60;
  animation:monitor-pulse 1s ease-in-out infinite
}
@keyframes monitor-pulse{
  0%,100%{outline-color:rgba(255,74,81,.5);box-shadow:0 0 0 2px rgba(237,33,53,.12)}
  50%{outline-color:#ff4852;box-shadow:0 0 0 5px rgba(234,31,51,.24),0 0 22px rgba(232,41,54,.38)}
}
.hero-remind-time{font-size:11px;color:var(--text-muted);white-space:nowrap;margin-left:auto}
.remind-empty{
  margin-top:12px;background:rgba(255,255,255,.4);border:1px dashed rgba(255,255,255,.7);border-radius:16px;
  padding:18px;font-size:13px;color:var(--text-muted);text-align:center;
}
.btn-primary{
  display:inline-flex;align-items:center;background:linear-gradient(135deg, #fff, rgba(255,255,255,.85));
  color:#0a1b33;border-radius:999px;padding:12px 24px;font-size:13px;font-weight:600;text-decoration:none;
  box-shadow:0 14px 30px rgba(10,27,51,.35), inset 0 1px 0 #fff;transition:transform .15s;
}
.btn-primary:hover{transform:translateY(-2px)}
.btn-glass{
  display:inline-flex;align-items:center;border:1px solid rgba(255,255,255,.5);border-radius:999px;
  padding:12px 24px;font-size:13px;color:#fff;background:rgba(255,255,255,.16);
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);text-decoration:none;transition:background .2s;
}
.btn-glass:hover{background:rgba(255,255,255,.28)}
/* 跑马灯 */
.marquee{
  margin-top:24px;overflow:hidden;position:relative;border-radius:18px;padding:14px 0;
  border:1px solid rgba(255,255,255,.5);
  background:linear-gradient(135deg, rgba(255,255,255,.5), rgba(255,255,255,.28));
  backdrop-filter:blur(18px) saturate(1.4);-webkit-backdrop-filter:blur(18px) saturate(1.4);
  box-shadow:0 20px 44px rgba(20,30,50,.16);
  -webkit-mask-image:linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent);
  mask-image:linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent);
}
.marquee-track{display:flex;gap:12px;white-space:nowrap;animation:slide 22s linear infinite;width:max-content}
.marquee-track span{
  border:1px solid rgba(255,255,255,.65);border-radius:999px;padding:9px 20px;background:rgba(255,255,255,.55);
  box-shadow:0 6px 16px rgba(20,30,50,.08), inset 0 1px 0 #fff;font-family:var(--font-sans);
  font-size:12px;color:#334155;white-space:nowrap;
}
@keyframes slide{from{transform:translateX(0)}to{transform:translateX(-50%)}}
/* 卡片网格：排班表 + 提醒 */
.cards-grid{display:grid;grid-template-columns:1fr;gap:18px;margin-top:24px;align-items:start}
.glass-card{
  border-radius:28px;border:1px solid rgba(255,255,255,.6);
  background:linear-gradient(150deg, rgba(255,255,255,.56), rgba(255,255,255,.3));
  backdrop-filter:blur(22px) saturate(1.5);-webkit-backdrop-filter:blur(22px) saturate(1.5);
  box-shadow:0 30px 60px rgba(20,30,50,.2), inset 0 1px 0 rgba(255,255,255,.8);
  padding:24px;animation:rise .6s cubic-bezier(.16,1,.3,1) both;
}
.card-head{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:16px}
.card-head h2{font-family:var(--font-display);font-size:18px;font-weight:600;color:#0f1e3d}
.card-head .sub{margin-top:6px;font-size:12px;color:var(--text-muted)}
.card-head .sub time{color:#0f1e3d;font-weight:500}
.head-right{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:flex-end}
/* 统计 chips */
.stats{display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end}
.chip{
  font-size:12px;color:#3d4c66;background:rgba(255,255,255,.55);border:1px solid rgba(255,255,255,.7);
  border-radius:999px;padding:6px 12px;box-shadow:inset 0 1px 0 #fff;transition:transform .2s;
}
.chip b{color:var(--clay);font-weight:600}
.chip:hover{transform:translateY(-1px)}
/* 表格：左右双容器方案A —— 左面板固定承载场次/角色，右侧独立横向滚动日期表 */
.room-table{overflow:hidden;border-radius:16px}
.schedule-wrap{
  display:flex;align-items:flex-start;gap:10px;
  border-radius:16px;background:rgba(240,246,255,.45);
}
/* 左面板：场次+角色固定，不随横向滚动移动，纵向与右侧一起滚动 */
.left-panel{
  flex:0 0 auto;width:194px;position:sticky;left:0;z-index:5;align-self:stretch;
  background:rgba(255,255,255,.35);
  backdrop-filter:blur(20px) saturate(1.4);-webkit-backdrop-filter:blur(20px) saturate(1.4);
  border-radius:16px;border:1px solid rgba(255,255,255,.65);
  box-shadow:0 4px 14px rgba(15,30,61,.06), inset 0 1px 0 rgba(255,255,255,.6);
}
.left-panel .left-table{width:100%;border-collapse:separate;border-spacing:6px;font-size:12.5px;table-layout:fixed}
/* 右侧：日期表横向滚动容器 */
.right-scroll{
  flex:1 1 auto;min-width:0;overflow-x:auto;
  border-radius:16px;background:rgba(255,255,255,.32);
}
.right-scroll .right-table{
  width:100%;margin:0 auto;
  border-collapse:separate;border-spacing:6px;font-size:12.5px;table-layout:fixed;
}
/* 表头：左右统一固定高度，保证左侧场次/角色面板与右侧日期表逐行对齐 */
thead th{
  background:rgba(255,255,255,.55);border:1px solid rgba(255,255,255,.7);border-radius:12px;
  box-shadow:inset 0 1px 0 #fff;color:#1f2c44;font-weight:600;padding:10px 8px;white-space:nowrap;text-align:center;
  height:56px;vertical-align:middle;
}
.left-panel thead th{background:rgba(255,255,255,.55)}
.date-col{width:96px;font-weight:600}
.date-col .wd{display:block;font-size:10px;color:var(--text-muted);font-weight:400;margin-top:2px}
.date-col.today{background:linear-gradient(135deg, #0a1b33, #1e3a5f);color:#fff;border-color:transparent}
.date-col.today .wd{color:rgba(255,255,255,.92)}
/* 周导航 */
.week-nav{display:flex;align-items:center;gap:8px;flex:0 0 auto}
.week-btn{
  border:1px solid rgba(255,255,255,.7);background:rgba(255,255,255,.5);color:#334155;
  border-radius:999px;padding:7px 14px;font-size:12.5px;font-weight:600;cursor:pointer;font-family:var(--font-sans);
  box-shadow:inset 0 1px 0 #fff;transition:all .2s;white-space:nowrap;
}
.week-btn:hover{background:rgba(255,255,255,.78)}
.week-label{font-size:12.5px;font-weight:600;color:var(--text-main);white-space:nowrap;letter-spacing:.02em}
.slot-col{width:92px;color:#334155;font-weight:500}
.role-col{width:96px;color:var(--text-muted);font-size:11.5px;font-weight:500}
td{
  border:1px solid rgba(255,255,255,.7);border-radius:12px;padding:9px 6px;text-align:center;
  color:#334155;vertical-align:middle;background:rgba(255,255,255,.55);box-shadow:inset 0 1px 0 #fff;
  transition:background .15s,transform .15s;
  height:44px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
tbody tr:hover td{background:rgba(255,255,255,.72)}
.slot-badge{
  display:inline-flex;align-items:center;justify-content:center;min-width:46px;padding:4px 8px;border-radius:999px;
  background:linear-gradient(135deg, #0a1b33, #1e3a5f);color:#fff;font-weight:600;font-size:11px;
  box-shadow:0 6px 14px rgba(10,27,51,.3);
}
.cell{min-height:26px}
.cell.anchor{color:#334155;font-weight:500}
.cell.car{color:#334155;font-weight:500}
.cell.time{background:#eaf3ff;color:#0f1e3d;font-weight:500}
.cell.empty{background:rgba(255,255,255,.32);color:rgba(31,44,68,.25);border-color:rgba(255,255,255,.4)}
/* 提醒卡片（hero 区紧凑版，样式见 .hero-remind*） */
.remind-empty{
  margin-top:12px;background:rgba(255,255,255,.4);border:1px dashed rgba(255,255,255,.7);border-radius:16px;
  padding:18px;font-size:13px;color:var(--text-muted);text-align:center;
}
/* 底部说明 */
.note{margin-top:20px;font-size:12px;color:var(--text-muted);display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:0 4px}
.note .tag{letter-spacing:.06em;text-transform:uppercase;font-size:10.5px;color:rgba(74,90,114,.75)}
/* 排班表标题栏内嵌 Excel 式 Sheet 标签栏 */
.sheet-bar{
  display:flex;align-items:center;gap:6px;
  padding:6px 8px;border-radius:16px;max-width:100%;overflow-x:auto;
  background:linear-gradient(135deg, rgba(255,255,255,.66), rgba(255,255,255,.42));
  backdrop-filter:blur(24px) saturate(1.6);-webkit-backdrop-filter:blur(24px) saturate(1.6);
  border:1px solid rgba(255,255,255,.75);
  box-shadow:0 18px 40px rgba(20,30,50,.24), inset 0 1px 0 rgba(255,255,255,.9);
  font-family:var(--font-sans);
}
.sheet-tab{
  border:1px solid rgba(255,255,255,.7);background:rgba(255,255,255,.5);color:#334155;
  border-radius:12px;padding:8px 16px;font-size:13px;font-weight:600;cursor:pointer;white-space:nowrap;
  box-shadow:inset 0 1px 0 #fff;transition:all .2s ease;font-family:var(--font-sans);
}
.sheet-tab:hover{background:rgba(255,255,255,.75)}
.sheet-tab.active{
  background:linear-gradient(135deg, #0a1b33, #1e3a5f);color:#fff;border-color:transparent;
  box-shadow:0 8px 18px rgba(10,27,51,.35);
}
/* 直播间独立表格 */
.room-table{display:none}
.room-table.active{display:block;animation:rise .4s cubic-bezier(.16,1,.3,1) both}
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media (max-width:1024px){
  .cards-grid{grid-template-columns:minmax(0,1fr)}
  .content{padding:72px 18px 48px}
  .hero-body{flex-direction:column;align-items:stretch}
  .hero-remind{width:100%;flex:0 0 auto}
}
@media (max-width:640px){
  .hero-body{padding:28px 14px}
  .hero-inner{padding:0;width:100%}
  .hero h1{font-size:clamp(28px,10.5vw,46px)}
  .hero-remind{padding:14px 14px}
  .hero-remind-item{padding:5px 8px}
  .glass-card{padding:18px 14px;border-radius:20px;width:100%}
  .head-right{flex-direction:column;align-items:stretch;justify-content:flex-start;width:100%;gap:10px}
  .week-nav{display:none}
  .sheet-bar{max-width:100%;flex-wrap:wrap}
  .schedule-wrap{display:flex;gap:10px}
  .left-panel{flex:0 0 calc(50% - 5px);width:calc(50% - 5px);min-width:0}
  .right-scroll{flex:0 0 calc(50% - 5px);width:calc(50% - 5px);min-width:0}
  .left-panel th.col-slot,.slot-col{width:58px!important}
  .left-panel th.col-role,.role-col{width:84px!important;font-size:11.5px;padding:4px 2px;white-space:nowrap;overflow:hidden}
  .date-col{width:100%!important}
  .date-col .d-top{font-size:11px;white-space:nowrap}
  .date-col .d-sub{font-size:9px;white-space:nowrap}
  .right-scroll .right-table{min-width:0;width:100%}
  .right-scroll td.time-cell{font-size:10px;padding:2px 1px;white-space:nowrap;overflow:hidden}
  .hidden-d{display:none!important}
}
"""

# 页面内嵌 JS：切换直播间 + 新增直播间 + 重新渲染（与 editor.html 中 PAGE_JS 保持一致，禁止使用反引号/模板字符串）
PAGE_JS = r"""
"use strict";
var WEEKDAYS_JS = ["周日","周一","周二","周三","周四","周五","周六"];
var ROLES_JS = [["time","直播时间"],["car","直播车型"],["anchor","主播"]];
var SLOT_ORDER_JS = ["第1场","第2场","第3场","第4场","第5场","第6场"];
var MARQUEE_JS = ["Bilibili","GitHub","Vercel","Figma","Notion","Slack"];

var SCHEDULE = __SCHEDULE_JSON__;
var CFG = __CFG_JSON__;
var ROOMS = (CFG.rooms && CFG.rooms.length) ? CFG.rooms.slice() : Object.keys(SCHEDULE);
var CSS_TEMPLATE_JS = __CSS_TEMPLATE_JSON__;
var PAGE_JS_SRC = __PAGE_JS_JSON__;

function esc(s){ return String(s == null ? "" : s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
function fmtD(d){ return d.slice(5).replace("-", "/"); }
function parseD(s){ var m = s.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/); if (m) return new Date(+m[1], +m[2]-1, +m[3]); return null; }
function weekOf(d){ var dt = parseD(d); return dt ? WEEKDAYS_JS[dt.getDay()] : ""; }

function displayDatesFor(){
  return weekDates();
}
/* ---- 7天周窗口：默认本周（周一~周日），上周/下周翻页 ---- */
function toISO(d){ return d.getFullYear() + "-" + pad2(d.getMonth()+1) + "-" + pad2(d.getDate()); }
function mondayOf(d){ var x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); var day = (x.getDay() + 6) % 7; x.setDate(x.getDate() - day); return x; }
var weekStart = mondayOf(bjNow());
function weekDates(){
  var out = [];
  for (var i = 0; i < 7; i++){ var x = new Date(weekStart.getFullYear(), weekStart.getMonth(), weekStart.getDate() + i); out.push(toISO(x)); }
  return out;
}
function todayISO(){ return toISO(bjNow()); }
function fmtShort(d){ return d.slice(5).replace("-", "/"); }
function weekLabel(){ var ws = weekDates(); return fmtShort(ws[0]) + " ~ " + fmtShort(ws[6]); }
function shiftWeek(n){ weekStart.setDate(weekStart.getDate() + n * 7); renderAllTables(); }
function renderAllTables(){
  var active = "";
  document.querySelectorAll(".sheet-tab").forEach(function(t){ if (t.classList.contains("active")) active = t.dataset.room; });
  var wrap = document.querySelector(".room-tables");
  if (wrap) wrap.innerHTML = ROOMS.map(buildRoomTable).join("");
  if (active) switchRoom(active);
  var lbl = document.getElementById("week-label");
  if (lbl) lbl.textContent = weekLabel();
  applyMobileView();
}

function buildRoomTable(room){
  var dates = displayDatesFor();
  var data = SCHEDULE[room] || {};
  var today = todayISO();
  var dateHeader = dates.map(function(d){ return '<th class="date-col' + (d === today ? " today" : "") + '" data-d="' + d + '">' + fmtD(d) + '<span class="wd">' + weekOf(d) + '</span></th>'; }).join("");
  var leftRows = [];
  var rightRows = [];
  SLOT_ORDER_JS.forEach(function(slot){
    ROLES_JS.forEach(function(pair){
      var rk = pair[0], rn = pair[1];
      var cells = "";
      dates.forEach(function(d){
        var val = "";
        if (data[d] && data[d][slot] && data[d][slot][rk] !== undefined) val = data[d][slot][rk];
        if (val){
          var cls = "cell";
          if (rk === "anchor") cls = "cell anchor";
          else if (rk === "car") cls = "cell car";
          else if (rk === "time") cls = "cell time";
          cells += '<td class="' + cls + '" data-d="' + d + '">' + esc(val) + '</td>';
        } else {
          cells += '<td class="cell empty" data-d="' + d + '">·</td>';
        }
      });
      var rowLabel = rk === "time" ? '<span class="slot-badge">' + slot + '</span>' : "";
      var trCls = rk === "time" ? ' class="row-slot"' : "";
      leftRows.push('<tr' + trCls + '><td class="slot-col">' + rowLabel + '</td><td class="role-col">' + rn + '</td></tr>');
      rightRows.push('<tr' + trCls + '>' + cells + '</tr>');
    });
  });
  return '<div class="room-table" data-room="' + esc(room) + '"><div class="schedule-wrap"><div class="left-panel"><table class="left-table"><thead><tr><th class="col-slot">场次</th><th class="col-role">角色</th></tr></thead><tbody>' + leftRows.join("") + '</tbody></table></div><div class="right-scroll"><table class="right-table"><thead><tr>' + dateHeader + '</tr></thead><tbody>' + rightRows.join("") + '</tbody></table></div></div></div>';
}

function buildTabs(){
  return ROOMS.map(function(r, i){
    return '<button class="sheet-tab' + (i === 0 ? " active" : "") + '" data-room="' + esc(r) + '">' + esc(r) + '</button>';
  }).join("");
}

function buildStats(room){
  var data = SCHEDULE[room] || {};
  var counter = {};
  var today = todayISO();
  var day = data[today];
  if (day && typeof day === "object") {
    Object.keys(day).forEach(function(s){
      var n = (day[s].anchor || "").trim();
      if (n) counter[n] = (counter[n] || 0) + 1;
    });
  }
  var arr = Object.keys(counter).map(function(n){ return '<span class="chip">主播 <b>' + esc(n) + '</b> × ' + counter[n] + ' 场</span>'; });
  if (arr.length) return arr.join("");
  return room === "问我我"
    ? '<a class="chip chip-edit" href="https://kayn-qy.github.io/-/editor.html" target="_blank" rel="noopener noreferrer">编辑排班表</a>'
    : '<span class="chip">今日暂无</span>';
}

function pad2(n){ return n < 10 ? "0" + n : String(n); }
function bjNow(){
  var n = new Date();
  return new Date(n.getTime() + (n.getTimezoneOffset() + 480) * 60000);
}
function clockMin(t){
  var m = String(t).match(/^(\d{1,2}):(\d{2})/);
  return m ? (+m[1]) * 60 + (+m[2]) : -1;
}
function clockEndMin(t){
  var m = String(t).match(/-(\d{1,2}):(\d{2})/);
  return m ? (+m[1]) * 60 + (+m[2]) : -1;
}
/* 正在直播的场次；返回 null 表示当前无正在直播场次。off=true 表示其下一场 slot 无排班 */
function currentLive(room){
  var data = SCHEDULE[room] || {};
  var now = bjNow();
  var day = data[todayISO()];
  if (!day || typeof day !== "object") return null;
  for (var j = 0; j < SLOT_ORDER_JS.length; j++){
    var slot = SLOT_ORDER_JS[j];
    var info = day[slot] || {};
    var start = clockMin(info.time);
    var end = clockEndMin(info.time);
    if (start < 0 || end < 0) continue;
    var s = new Date(now.getFullYear(), now.getMonth(), now.getDate(), Math.floor(start / 60), start % 60);
    var e = new Date(now.getFullYear(), now.getMonth(), now.getDate(), Math.floor(end / 60), end % 60);
    if (now >= s && now < e){
      var off = true;
      if (j + 1 < SLOT_ORDER_JS.length){
        var nx = day[SLOT_ORDER_JS[j + 1]] || {};
        if (clockMin(nx.time) >= 0) off = false;
      }
      return { slot: slot, time: info.time, anchor: (info.anchor || "").trim(), end: e, off: off };
    }
  }
  return null;
}
/* 未来最近一场：当天无剩余场次自动取之后最近一天首场 */
function nextRemind(room){
  var data = SCHEDULE[room] || {};
  var now = bjNow();
  var best = null;
  var dates = Object.keys(data).sort();
  for (var i = 0; i < dates.length; i++){
    var d = dates[i];
    var day = data[d];
    if (!day || typeof day !== "object") continue;
    for (var j = 0; j < SLOT_ORDER_JS.length; j++){
      var slot = SLOT_ORDER_JS[j];
      var info = day[slot] || {};
      var mm = clockMin(info.time);
      if (mm < 0) continue;
      var start = new Date(+d.slice(0,4), +d.slice(5,7) - 1, +d.slice(8,10), Math.floor(mm / 60), mm % 60);
      if (start <= now) continue;
      if (!best || start < best.start) best = { start: start, slot: slot, anchor: (info.anchor || "").trim() };
    }
  }
  return best;
}
function countdownText(start){
  var diffMin = Math.round((start - bjNow()) / 60000);
  if (diffMin < 1) return "即将开播";
  if (diffMin < 60) return diffMin + "分钟后";
  var h = diffMin / 60;
  if (h < 24) return (Math.round(h * 10) / 10) + "小时后";
  var d = Math.floor(h / 24);
  return d + "天后";
}
// 巡查与排班独立刷新。公开端只读，任何请求都不携带登录凭据。
var ALERT_URL = "https://zeekr-alerts-production.up.railway.app/api/alerts";
var monitorState = {online:null, events:[]};
var alertFailures = 0;
var loadingAlerts = false;

function readAlerts(data){
  if (!data || typeof data.online !== "boolean" || !Number.isSafeInteger(data.now) ||
      !Array.isArray(data.events)) throw Error("alerts");
  if (!data.online) return {online:false, events:[]};
  var events = data.events.filter(function(ev){
    if (!ev || typeof ev.id !== "string" || !/^[0-9a-f]{32}$/.test(ev.id) ||
        !Number.isSafeInteger(ev.startedAt) || typeof ev.room !== "string" || !ev.room.trim() || Array.from(ev.room).length > 40 ||
        typeof ev.label !== "string" || !ev.label.trim() || Array.from(ev.label).length > 64 ||
        !["active", "recovered", "stopped"].includes(ev.status) ||
        (ev.status === "active" ? ev.endedAt != null : !Number.isSafeInteger(ev.endedAt) || ev.endedAt < ev.startedAt)) throw Error("event");
    return ev.status === "active" || data.now - ev.endedAt < 60000;
  });
  events.sort(function(a,b){
    return Number(b.status === "active") - Number(a.status === "active") ||
      (b.endedAt || b.startedAt) - (a.endedAt || a.startedAt) ||
      b.startedAt - a.startedAt || Number(b.status === "stopped") - Number(a.status === "stopped");
  });
  var slots = Array.isArray(data.sources) && data.sources.length === 2 && data.sources.every(function(s){return s && s.configured === true;}) ? data.sources.filter(function(s){return s.online === false;}).map(function(s){return s.slot;}) : []; return {online:true, events:events, offlineSlots:slots};
}

// 同一房间、同一状态并为一行。再次异常时，不再显示该项上一次的恢复。
function alertGroups(events){
  var groups = new Map(), seen = new Set();
  events.forEach(function(ev){
    var key = JSON.stringify([ev.room, ev.code || ev.label]);
    if (seen.has(key)) return;
    seen.add(key);
    var id = JSON.stringify([ev.room, ev.status]);
    if (!groups.has(id)) groups.set(id, {room:ev.room, status:ev.status, labels:[]});
    groups.get(id).labels.push(ev.label);
  });
  return Array.from(groups.values());
}

var alertCycle = [];
var currentAlert = null;
var rotationTimer = null;

function makeAlert(group){
  var el = document.createElement("span");
  el.className = "room-alert";
  el.dataset.alertRoom = group.room;
  el.dataset.alertStatus = group.status;
  var reasons = group.labels.join("、");
  var room = group.room.includes("直播间") ? group.room : group.room + " 直播间";
  var suffix = {active:"出现" + reasons + "异常", recovered:reasons + "已恢复",
                stopped:reasons + "巡查已停止，未确认恢复"}[group.status];
  var brief = {active:reasons + "异常", recovered:reasons + "已恢复", stopped:"停巡，未确认恢复"}[group.status];
  if (group.status === "offline"){
    el.title = "监看未连接，暂时无法确认直播状态";
    if (group.room) el.title = "监看 " + group.room + " 未连接"; el.dataset.brief = el.textContent = group.room ? el.title : "监看未连接";
  } else {
    el.title = el.textContent = room + suffix;
    el.dataset.brief = group.room + " " + brief;
  }
  el.setAttribute("aria-label", el.title);
  return el;
}

function fitAlert(){
  var el = currentAlert;
  if (!el) return;
  el.textContent = el.title;
  if (el.dataset.alertStatus === "offline" || el.scrollWidth > el.clientWidth){
    el.textContent = el.dataset.brief;
  }
  el.scrollLeft = 0;
}

function showAlert(el){
  if (currentAlert) currentAlert.classList.remove("is-current");
  currentAlert = el || null;
  if (currentAlert){
    currentAlert.classList.add("is-current");
    fitAlert();
  }
}

function rotateAlert(){
  if (document.hidden || alertCycle.length < 2) return;
  showAlert(alertCycle[(alertCycle.indexOf(currentAlert) + 1) % alertCycle.length]);
}

function renderMonitor(previous){
  var card = document.getElementById("reminder");
  if (!card) return;
  var messages = card.querySelector(".room-alerts");
  messages.dataset.monitor = monitorState.online === null ? "loading" : monitorState.online ? "online" : "offline";
  var groups = alertGroups(monitorState.events);
  if (monitorState.online === false) groups.push({status:"offline",room:"",labels:[]}); else if (!groups.length && monitorState.offlineSlots && monitorState.offlineSlots.length === 1) groups.push({status:"offline",room:String(monitorState.offlineSlots[0]),labels:[]});
  var nodes = groups.map(makeAlert);
  var active = nodes.filter(function(el){ return el.dataset.alertStatus === "active"; });
  card.classList.toggle("has-alert", active.length > 0);
  messages.replaceChildren.apply(messages, nodes);
  // 所有房间都留在 DOM。出现新异常立即显示，持续异常轮播时不穿插恢复状态。
  alertCycle = active.length ? active : nodes;
  var known = new Set((previous || []).filter(function(ev){return ev.status === "active";})
                                      .map(function(ev){return ev.id;}));
  var newest = monitorState.events.find(function(ev){return ev.status === "active" && !known.has(ev.id);});
  var preferred = newest ? newest.room : currentAlert && currentAlert.dataset.alertRoom;
  var next = alertCycle.find(function(el){return el.dataset.alertRoom === preferred;});
  if (rotationTimer !== null && (newest || alertCycle.length < 2)){
    clearInterval(rotationTimer);
    rotationTimer = null;
  }
  showAlert(next || alertCycle[0]);
  if (rotationTimer === null && alertCycle.length > 1){
    rotationTimer = setInterval(rotateAlert, 2400);
  }
}

async function refreshAlerts(){
  if (document.hidden || loadingAlerts || !/^https?:$/.test(location.protocol)) return;
  loadingAlerts = true;
  var controller = new AbortController();
  var timeout = setTimeout(function(){ controller.abort(); }, 4500);
  var next;
  try {
    var response = await fetch(ALERT_URL, {method:"GET", cache:"no-store", credentials:"omit",
      redirect:"error", mode:"cors", referrerPolicy:"no-referrer", signal:controller.signal});
    if (!response.ok) throw Error("alerts");
    next = readAlerts(await response.json());
    alertFailures = 0;
  } catch (error) {
    if (++alertFailures < 2) return;
    next = {online:false,events:[]};
  } finally {
    clearTimeout(timeout);
    loadingAlerts = false;
  }
  // 心跳变化不重建排班列表，告警只在发生、解除或连接状态变化时重绘。
  if (JSON.stringify(next) !== JSON.stringify(monitorState)){
    var previous = monitorState.events;
    monitorState = next;
    renderMonitor(previous);
  }
}

function buildRemind(){
  var items = [];
  ROOMS.forEach(function(room){
    var live = currentLive(room);
    if (live){
      // 直播中：提醒指向「下一场」；下一场有人→换播，否则→下播（主播位显示"无场次"）
      var day = SCHEDULE[room][todayISO()] || {};
      var _li = SLOT_ORDER_JS.indexOf(live.slot);
      var nslot = (_li >= 0 && _li + 1 < SLOT_ORDER_JS.length) ? SLOT_ORDER_JS[_li + 1] : null;
      var ninfo = nslot ? (day[nslot] || {}) : null;
      var nstartMin = ninfo ? clockMin(ninfo.time) : -1;
      var nAnchor = ninfo ? (ninfo.anchor || "").trim() : "";
      var _now = bjNow();
      var st, cd, an;
      if (nstartMin >= 0 && nAnchor){
        var nxStart = new Date(_now.getFullYear(), _now.getMonth(), _now.getDate(), Math.floor(nstartMin / 60), nstartMin % 60);
        var d2 = Math.round((nxStart - _now) / 60000);
        cd = d2 < 1 ? "即将换播" : d2 + "分钟后换播";
        st = nslot + " " + ninfo.time;
        an = nAnchor;
      } else {
        var d2b = Math.round((live.end - _now) / 60000);
        cd = d2b < 1 ? "即将下播" : d2b + "分钟后下播";
        st = nslot || live.slot;
        an = "无场次";
      }
      items.push('<div class="hero-remind-item"><span class="hero-remind-room">' + esc(room) + '</span><div class="hero-remind-info"><span class="hero-remind-slot">' + st + '</span><span class="hero-remind-name' + (an === "无场次" ? " off" : "") + '">' + esc(an) + '</span></div><span class="hero-remind-time">' + cd + '</span></div>');
      return;
    }
    var b = nextRemind(room);
    if (!b){
      items.push('<div class="hero-remind-item"><span class="hero-remind-room">' + esc(room) + '</span><div class="hero-remind-info"><span class="hero-remind-slot">暂无排班</span><span class="hero-remind-name off">暂无数据</span></div><span class="hero-remind-time">—</span></div>');
      return;
    }
    var st = b.slot + " " + pad2(b.start.getHours()) + ":" + pad2(b.start.getMinutes());
    var cd = countdownText(b.start);
    if (b.anchor){
      items.push('<div class="hero-remind-item"><span class="hero-remind-room">' + esc(room) + '</span><div class="hero-remind-info"><span class="hero-remind-slot">' + st + '</span><span class="hero-remind-name">' + esc(b.anchor) + '</span></div><span class="hero-remind-time">' + cd + '</span></div>');
    } else {
      items.push('<div class="hero-remind-item"><span class="hero-remind-room">' + esc(room) + '</span><div class="hero-remind-info"><span class="hero-remind-slot">' + st + '</span><span class="hero-remind-name off">无人播</span></div><span class="hero-remind-time">' + cd + '</span></div>');
    }
  });
  if (!items.length) return '<div class="remind-empty">各直播间暂无排班数据，添加后自动生成提醒</div>';
  return '<div class="hero-remind-list">' + items.join("") + '</div>';
}
function updateRemind(){
  var el = document.getElementById("reminder");
  if (!el) return;
  var list = el.querySelector(".hero-remind-list");
  var html = buildRemind();
  if (list) list.outerHTML = html;
  else el.insertAdjacentHTML("beforeend", html);
}

function renderHtml(updatedAt){
  var roomTables = ROOMS.map(buildRoomTable).join("");
  var tabs = buildTabs();
  var statsAll = ROOMS.map(function(r, i){
    return '<div class="stats" data-stats-for="' + esc(r) + '"' + (i === 0 ? "" : ' style="display:none"') + '>' + buildStats(r) + '</div>';
  }).join("");
  var marqueeItems = MARQUEE_JS.map(function(it){ return '<span>' + it + '</span>'; }).join("");
  var marquee = '<div class="marquee"><div class="marquee-track">' + marqueeItems + marqueeItems + '</div></div>';
  var remindList = buildRemind();
  var h = "";
  h += '<!DOCTYPE html>\n';
  h += '<html lang="zh-CN">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">\n';
  h += '<title>极氪日播间排班 · 多直播间</title>\n';
  h += '<link rel="preconnect" href="https://fonts.googleapis.com">\n';
  h += '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n';
  h += '<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">\n';
  h += '<style>__CSS_TEMPLATE__</style>\n</head>\n<body>\n';
  h += '<main class="content">\n';
  h += '  <section class="hero" id="top">\n    <div class="hero-body">\n      <div class="hero-inner">\n';
  h += '      <div class="hero-eyebrow">Schedule Reminder · ZEEKR Daily Live</div>\n';
  h += '      <h1>极氪日播间排班</h1>\n';
  h += '      <div class="hero-actions">\n        <a class="btn-primary" href="https://kayn-qy.github.io/-/editor.html" target="_blank" rel="noopener noreferrer">编辑排班表</a>\n        <a class="btn-glass monitor-auth" href="https://zeekr-alerts-production.up.railway.app/authorize" target="_blank" rel="noopener noreferrer">监看授权</a>\n      </div>\n      <div class="app-downloads" role="group" aria-label="下载应用">\n        <a class="app-download" href="https://github.com/Kayn-QY/-/releases/download/v1.3.1/Zeekr-Schedule-1.3.1-Windows-x64-Setup.exe" aria-label="下载排班卡 Windows 版"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>排班卡 Windows 版</a>\n        <a class="app-download" href="https://github.com/Kayn-QY/-/releases/download/v1.3.1/Zeekr-Schedule-1.3.1-arm64.dmg" aria-label="下载排班卡 Mac 版"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>排班卡 Mac 版</a>\n        <a class="app-download" href="https://github.com/Kayn-QY/-/releases/download/monitor-v1.5.3/Zeekr-Monitor-1.5.3-arm64.dmg" aria-label="下载极氪监看 Mac 版"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>极氪监看 Mac 版</a>\n      </div>\n      </div>\n';
  h += '      <aside class="hero-remind" id="reminder">\n        <div class="hero-remind-head">\n          <span class="hero-remind-title">最近排班提醒</span>\n          <div class="room-alerts" aria-live="polite" aria-atomic="true"></div>\n          <span class="hero-remind-badge">全部直播间</span>\n        </div>\n        ' + remindList + '\n      </aside>\n    </div>\n  </section>\n';
  h += '  ' + marquee + '\n';
  h += '  <div class="cards-grid">\n';
  h += '    <section class="glass-card" id="schedule">\n      <header class="card-head">\n';
  h += '        <div>\n          <h2>排班表</h2>\n          <p class="sub">数据更新 <time>' + esc(updatedAt) + '</time></p>\n        </div>\n';
  h += '        <div class="head-right">\n          <div class="week-nav">\n            <button class="week-btn" id="btn-prev-week">‹ 上周</button>\n            <span class="week-label" id="week-label">' + weekLabel() + '</span>\n            <button class="week-btn" id="btn-next-week">下周 ›</button>\n          </div>\n          <div class="sheet-bar" id="sheet-bar">' + tabs + '</div>\n          <div class="stats-wrap">' + statsAll + '</div>\n        </div>\n      </header>\n';
  h += '      <div class="room-tables">' + roomTables + '</div>\n    </section>\n  </div>\n';
  h += '  <div class="note" id="help">\n';
  h += '    <span>深蓝为主播 · 赤陶为车型 · 圆点为未排班（周末/节假日/未填写）</span>\n';
  h += '    <span class="tag">Frosted 3D Style · Marvis Schedule</span>\n  </div>\n';
  h += '</main>\n';
  h += '<script>__PAGE_JS__</' + 'script>\n';
  h += '</body>\n</html>';
  return h;
}

function switchRoom(room){
  document.querySelectorAll(".sheet-tab").forEach(function(t){ t.classList.toggle("active", t.dataset.room === room); });
  document.querySelectorAll(".room-table").forEach(function(t){ t.classList.toggle("active", t.dataset.room === room); });
  document.querySelectorAll("[data-stats-for]").forEach(function(s){ s.style.display = (s.dataset.statsFor === room) ? "" : "none"; });
}

function applyMobileView(){
  var mobile = window.matchMedia && window.matchMedia("(max-width:640px)").matches;
  document.querySelectorAll(".room-table").forEach(function(rt){
    var todayIdx = -1;
    rt.querySelectorAll(".right-table thead th.date-col").forEach(function(t, i){
      if (t.classList.contains("today")) todayIdx = i;
    });
    rt.querySelectorAll(".right-table thead th.date-col").forEach(function(t, i){
      t.classList.toggle("hidden-d", mobile && i !== todayIdx);
    });
    rt.querySelectorAll(".right-table tbody tr").forEach(function(tr){
      Array.prototype.forEach.call(tr.children, function(td, i){
        td.classList.toggle("hidden-d", mobile && i !== todayIdx);
      });
    });
  });
}

// The public board and desktop cards use the same feed. Never refresh the editor in place.
var loadingBoard = false;
var lastBoardDay = todayISO();
async function refreshBoard(){
  if (loadingBoard || document.hidden || location.protocol === "file:") return;
  loadingBoard = true;
  var status = document.getElementById("board-status");
  var controller = new AbortController();
  var timeout = setTimeout(function(){ controller.abort(); }, 15000);
  try {
    var url = location.hostname === "kayn-qy.github.io"
      ? "https://raw.githubusercontent.com/Kayn-QY/-/main/schedule.json"
      : "schedule.json";
    var response = await fetch(url, {cache:"no-store", signal:controller.signal});
    if (!response.ok) throw Error("feed");
    var data = await response.json();
    var keys = Object.keys(data);
    if (!keys.length || Array.isArray(data) || keys.some(function(k){
      return !data[k] || typeof data[k] !== "object" || Array.isArray(data[k]) ||
             Object.prototype.hasOwnProperty.call(Object.prototype,k);
    })) throw Error("format");
    if (lastBoardDay !== todayISO() || JSON.stringify(data) !== JSON.stringify(SCHEDULE) ||
        JSON.stringify(keys) !== JSON.stringify(ROOMS)){
      var current = document.querySelector(".sheet-tab.active");
      var room = current && current.dataset.room;
      if (lastBoardDay !== todayISO() && toISO(weekStart) === toISO(mondayOf(parseD(lastBoardDay)))) {
        weekStart = mondayOf(bjNow());
      }
      lastBoardDay = todayISO();
      SCHEDULE = data;
      ROOMS = keys;
      document.getElementById("sheet-bar").innerHTML = buildTabs();
      document.querySelector(".stats-wrap").innerHTML = keys.map(function(k){
        return '<div class="stats" data-stats-for="' + esc(k) + '">' + buildStats(k) + '</div>';
      }).join("");
      renderAllTables();
      switchRoom(keys.indexOf(room) >= 0 ? room : keys[0]);
      updateRemind();
    }
    if (status) status.textContent = "上次检查 " + new Date().toLocaleTimeString("zh-CN",{hour12:false});
  } catch (error) {
    if (status) status.textContent = "同步暂不可用，保留上次排班";
  } finally {
    clearTimeout(timeout);
    loadingBoard = false;
  }
}

function initRoomPage(){
  // 打开/刷新页面时强制回到"本周"并重绘，避免停留在静态 HTML 生成的旧周
  weekStart = mondayOf(bjNow());
  renderAllTables();
  document.addEventListener("click", function(e){
    var tab = e.target.closest(".sheet-tab");
    if (tab) { switchRoom(tab.dataset.room); return; }
  });
  var pw = document.getElementById("btn-prev-week");
  if (pw) pw.addEventListener("click", function(){ shiftWeek(-1); });
  var nw = document.getElementById("btn-next-week");
  if (nw) nw.addEventListener("click", function(){ shiftWeek(1); });
  applyMobileView();
  if (!window.__mvBound) { window.__mvBound = true; window.addEventListener("resize", applyMobileView); }
  updateRemind();
  setInterval(updateRemind, 30000);
  refreshBoard();
  setInterval(refreshBoard, 60000);
  document.addEventListener("visibilitychange", refreshBoard);
  window.addEventListener("online",refreshBoard);
  if (/^https?:$/.test(location.protocol)){
    renderMonitor();
    window.addEventListener("resize", fitAlert);
    refreshAlerts();
    setInterval(refreshAlerts, 2000);
    document.addEventListener("visibilitychange", refreshAlerts);
    window.addEventListener("online", refreshAlerts);
  }
}
initRoomPage();
"""


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_schedule():
    if not os.path.exists(SCHEDULE_PATH):
        return {}
    with open(SCHEDULE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def migrate_schedule(schedule):
    if not isinstance(schedule, dict):
        raise ValueError("排班数据格式错误")
    if schedule and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", k) for k in schedule):
        return {"7X": schedule}
    return dict(schedule)


def rooms_of(cfg, schedule):
    return cfg.get("rooms") or list(schedule) or DEFAULT_ROOMS


def current_week_dates():
    """本周（周一~周日）7 天，按北京时间。展示/编辑均按自然周窗口显示。"""
    now_bj = datetime.utcnow() + timedelta(hours=8)
    monday = now_bj - timedelta(days=now_bj.weekday())
    return [(monday + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]


def build_room_table_html(room, data, dates, active=False):
    today = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d")
    date_header = "".join(
        f'<th class="date-col{" today" if d == today else ""}">{d[5:].replace("-", "/")}<span class="wd">{WEEKDAYS[datetime.strptime(d, "%Y-%m-%d").weekday()]}</span></th>'
        for d in dates
    )
    left_rows = []
    right_rows = []
    for slot in SLOT_ORDER:
        for role_key, role_name in ROLES:
            cells = []
            for d in dates:
                info = data.get(d, {}).get(slot, {})
                val = info.get(role_key, "")
                if val:
                    cls = "cell"
                    if role_key == "anchor":
                        cls = "cell anchor"
                    elif role_key == "car":
                        cls = "cell car"
                    elif role_key == "time":
                        cls = "cell time"
                    cells.append(f'<td class="{cls}">{escape(val)}</td>')
                else:
                    cells.append('<td class="cell empty">·</td>')
            row_label = f'<span class="slot-badge">{slot}</span>' if role_key == "time" else ""
            tr_cls = ' class="row-slot"' if role_key == "time" else ""
            left_rows.append(
                f'<tr{tr_cls}><td class="slot-col">{row_label}</td><td class="role-col">{role_name}</td></tr>'
            )
            right_rows.append(
                f'<tr{tr_cls}>{"".join(cells)}</tr>'
            )
    return (
        f'<div class="room-table{" active" if active else ""}" data-room="{room}">'
        f'<div class="schedule-wrap">'
        f'<div class="left-panel"><table class="left-table">'
        f'<thead><tr><th class="col-slot">场次</th><th class="col-role">角色</th></tr></thead>'
        f'<tbody>{"".join(left_rows)}</tbody></table></div>'
        f'<div class="right-scroll"><table class="right-table">'
        f'<thead><tr>{date_header}</tr></thead>'
        f'<tbody>{"".join(right_rows)}</tbody></table></div>'
        f'</div></div>'
    )


def build_stats_html(data, room):
    counter = Counter()
    today = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d")
    day = data.get(today)
    if isinstance(day, dict):
        for slot, info in day.items():
            name = (info.get("anchor", "") or "").strip()
            if name:
                counter[name] += 1
    if counter:
        return "".join(
            f'<span class="chip">主播 <b>{escape(name)}</b> × {cnt} 场</span>' for name, cnt in counter.most_common()
        )
    if room == "问我我":
        return '<a class="chip chip-edit" href="https://kayn-qy.github.io/-/editor.html" target="_blank" rel="noopener noreferrer">编辑排班表</a>'
    return '<span class="chip">今日暂无</span>'


def build_remind_html(schedule, rooms):
    """服务端预渲染：逐直播间输出未来最近一场（北京时间），与 PAGE_JS buildRemind 语义一致"""
    now_bj = datetime.utcnow() + timedelta(hours=8)

    def clock_min(t):
        m = re.match(r"^(\d{1,2}):(\d{2})", str(t or "").strip())
        return int(m.group(1)) * 60 + int(m.group(2)) if m else -1

    def clock_end_min(t):
        m = re.search(r"-(\d{1,2}):(\d{2})", str(t or "").strip())
        return int(m.group(1)) * 60 + int(m.group(2)) if m else -1

    def current_live(room):
        """正在直播的场次；返回 None 表示当前无正在直播场次。off=True 表示其下一场 slot 无排班"""
        data = schedule.get(room, {})
        day = data.get(now_bj.strftime("%Y-%m-%d"))
        if not isinstance(day, dict):
            return None
        for j, slot in enumerate(SLOT_ORDER):
            info = day.get(slot) or {}
            start = clock_min(info.get("time", ""))
            end = clock_end_min(info.get("time", ""))
            if start < 0 or end < 0:
                continue
            s = now_bj.replace(hour=start // 60, minute=start % 60, second=0, microsecond=0)
            e = now_bj.replace(hour=end // 60, minute=end % 60, second=0, microsecond=0)
            if s <= now_bj < e:
                off = True
                if j + 1 < len(SLOT_ORDER):
                    nx = day.get(SLOT_ORDER[j + 1]) or {}
                    if clock_min(nx.get("time", "")) >= 0:
                        off = False
                return {"slot": slot, "time": info.get("time", ""), "anchor": (info.get("anchor") or "").strip(), "end": e, "off": off}
        return None

    def countdown_text(start):
        diff_min = int(round((start - now_bj).total_seconds() / 60))
        if diff_min < 1:
            return "即将开播"
        if diff_min < 60:
            return f"{diff_min}分钟后"
        h = diff_min / 60
        if h < 24:
            h = round(h * 10) / 10
            return f"{h:g}小时后"
        d = int(h // 24)
        return f"{d}天后"

    items = []
    for room in rooms:
        live = current_live(room)
        if live:
            # 直播中：提醒指向「下一场」；下一场有人→换播，否则→下播（主播位显示"无场次"）
            room_data = schedule.get(room, {})
            day = room_data.get(now_bj.strftime("%Y-%m-%d")) or {}
            _li = SLOT_ORDER.index(live["slot"]) if live["slot"] in SLOT_ORDER else -1
            nslot = SLOT_ORDER[_li + 1] if (_li >= 0 and _li + 1 < len(SLOT_ORDER)) else None
            ninfo = (day.get(nslot) or {}) if nslot else {}
            nstart_min = clock_min(ninfo.get("time", ""))
            n_anchor = (ninfo.get("anchor") or "").strip()
            if nstart_min >= 0 and n_anchor:
                nx_start = now_bj.replace(hour=nstart_min // 60, minute=nstart_min % 60, second=0, microsecond=0)
                diff_min = int(round((nx_start - now_bj).total_seconds() / 60))
                cd = "即将换播" if diff_min < 1 else f"{diff_min}分钟后换播"
                st = nslot + " " + ninfo.get("time", "")
                an = n_anchor
                cls = ""
            else:
                diff_min = int(round((live["end"] - now_bj).total_seconds() / 60))
                cd = "即将下播" if diff_min < 1 else f"{diff_min}分钟后下播"
                st = nslot or live["slot"]
                an = "无场次"
                cls = " off"
            items.append(
                f'<div class="hero-remind-item"><span class="hero-remind-room">{room}</span>'
                f'<div class="hero-remind-info"><span class="hero-remind-slot">{escape(st)}</span>'
                f'<span class="hero-remind-name{cls}">{escape(an)}</span></div>'
                f'<span class="hero-remind-time">{cd}</span></div>'
            )
            continue
        data = schedule.get(room, {})
        best = None
        for d in sorted(data.keys()):
            day = data.get(d)
            if not isinstance(day, dict):
                continue
            try:
                day0 = datetime.strptime(d, "%Y-%m-%d")
            except ValueError:
                continue
            for slot in SLOT_ORDER:
                info = day.get(slot) or {}
                mm = clock_min(info.get("time", ""))
                if mm < 0:
                    continue
                start = day0.replace(hour=mm // 60, minute=mm % 60)
                if start <= now_bj:
                    continue
                if best is None or start < best["start"]:
                    best = {"start": start, "slot": slot, "anchor": (info.get("anchor") or "").strip()}
        if best is None:
            items.append(
                f'<div class="hero-remind-item"><span class="hero-remind-room">{room}</span>'
                f'<div class="hero-remind-info"><span class="hero-remind-slot">暂无排班</span>'
                f'<span class="hero-remind-name off">暂无数据</span></div>'
                f'<span class="hero-remind-time">—</span></div>'
            )
            continue
        st = best["slot"] + " " + best["start"].strftime("%H:%M")
        cd = countdown_text(best["start"])
        if best["anchor"]:
            items.append(
                f'<div class="hero-remind-item"><span class="hero-remind-room">{room}</span>'
                f'<div class="hero-remind-info"><span class="hero-remind-slot">{escape(st)}</span>'
                f'<span class="hero-remind-name">{escape(best["anchor"])}</span></div>'
                f'<span class="hero-remind-time">{cd}</span></div>'
            )
        else:
            items.append(
                f'<div class="hero-remind-item"><span class="hero-remind-room">{room}</span>'
                f'<div class="hero-remind-info"><span class="hero-remind-slot">{escape(st)}</span>'
                f'<span class="hero-remind-name off">无场次</span></div>'
                f'<span class="hero-remind-time">{cd}</span></div>'
            )
    if not items:
        return '<div class="remind-empty">各直播间暂无排班数据，添加后自动生成提醒</div>'
    return '<div class="hero-remind-list">' + "".join(items) + "</div>"


def render_html(schedule, cfg):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    schedule = migrate_schedule(schedule)
    rooms = rooms_of(cfg, schedule)
    schedule = {r: schedule.get(r, {}) for r in rooms}
    dates = current_week_dates()
    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    room_tables = "".join(
        build_room_table_html(room, schedule.get(room, {}), dates, active=(i == 0)) for i, room in enumerate(rooms)
    )
    tabs = "".join(
        f'<button class="sheet-tab{" active" if i == 0 else ""}" data-room="{room}">{room}</button>'
        for i, room in enumerate(rooms)
    )
    _stats_parts = []
    for _i, room in enumerate(rooms):
        _hide = " style=\"display:none\"" if _i != 0 else ""
        _stats_parts.append(f'<div class="stats" data-stats-for="{room}"{_hide}>{build_stats_html(schedule.get(room, {}), room)}</div>')
    stats_all = "".join(_stats_parts)
    remind_list = build_remind_html(schedule, rooms)

    marquee_items_html = "".join(f"<span>{item}</span>" for item in MARQUEE_ITEMS)
    marquee_html = (
        f'<div class="marquee"><div class="marquee-track">{marquee_items_html}{marquee_items_html}</div></div>'
    )

    def _js_json(obj):
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

    week_start_short = dates[0][5:].replace("-", "/")
    week_end_short = dates[6][5:].replace("-", "/")

    page_js = PAGE_JS.replace("__SCHEDULE_JSON__", _js_json(schedule))
    page_js = page_js.replace("__CFG_JSON__", _js_json(cfg))
    page_js = page_js.replace("__CSS_TEMPLATE_JSON__", _js_json(CSS_TEMPLATE))
    page_js = page_js.replace("__PAGE_JS_JSON__", _js_json(PAGE_JS))

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>极氪日播间排班 · 多直播间</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{CSS_TEMPLATE}</style>
</head>
<body>

<main class="content">
  <!-- Hero -->
  <section class="hero" id="top">
    <div class="hero-body">
      <div class="hero-inner">
        <div class="hero-eyebrow">Schedule Reminder · ZEEKR Daily Live</div>
        <h1>极氪日播间排班</h1>
        <div class="hero-actions">
          <a class="btn-primary" href="https://kayn-qy.github.io/-/editor.html" target="_blank" rel="noopener noreferrer">编辑排班表</a>
          <a class="btn-glass monitor-auth" href="https://zeekr-alerts-production.up.railway.app/authorize" target="_blank" rel="noopener noreferrer">监看授权</a>
        </div>
        <div class="app-downloads" role="group" aria-label="下载应用">
          <a class="app-download" href="https://github.com/Kayn-QY/-/releases/download/v1.3.1/Zeekr-Schedule-1.3.1-Windows-x64-Setup.exe" aria-label="下载排班卡 Windows 版"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>排班卡 Windows 版</a>
          <a class="app-download" href="https://github.com/Kayn-QY/-/releases/download/v1.3.1/Zeekr-Schedule-1.3.1-arm64.dmg" aria-label="下载排班卡 Mac 版"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>排班卡 Mac 版</a>
          <a class="app-download" href="https://github.com/Kayn-QY/-/releases/download/monitor-v1.5.3/Zeekr-Monitor-1.5.3-arm64.dmg" aria-label="下载极氪监看 Mac 版"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>极氪监看 Mac 版</a>
        </div>
      </div>
      <aside class="hero-remind" id="reminder">
        <div class="hero-remind-head">
          <span class="hero-remind-title">最近排班提醒</span>
          <div class="room-alerts" aria-live="polite" aria-atomic="true"></div>
          <span class="hero-remind-badge">全部直播间</span>
        </div>
        {remind_list}
      </aside>
    </div>
  </section>

  <!-- 跑马灯 -->
  {marquee_html}

  <!-- 排班表 + 提醒 -->
  <div class="cards-grid">
    <section class="glass-card" id="schedule">
      <header class="card-head">
        <div>
          <h2>排班表</h2>
          <p class="sub" id="board-status">页面生成 <time>{updated_at}</time></p>
        </div>
        <div class="head-right">
          <div class="week-nav">
            <button class="week-btn" id="btn-prev-week">‹ 上周</button>
            <span class="week-label" id="week-label">{week_start_short} ~ {week_end_short}</span>
            <button class="week-btn" id="btn-next-week">下周 ›</button>
          </div>
          <div class="sheet-bar" id="sheet-bar">{tabs}</div>
          <div class="stats-wrap">{stats_all}</div>
        </div>
      </header>
      <div class="room-tables">{room_tables}</div>
    </section>
  </div>

  <div class="note" id="help">
    <span>深蓝为主播 · 赤陶为车型 · 圆点为未排班（周末/节假日/未填写）</span>
    <span class="tag">Frosted 3D Style · Marvis Schedule</span>
  </div>
</main>

<script>
{page_js}
</script>
</body>
</html>"""
    html_path = os.path.join(OUTPUT_DIR, "schedule.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"已生成: {html_path}")
    return html_path


if __name__ == "__main__":
    cfg = load_config()
    schedule = load_schedule()
    render_html(schedule, cfg)
