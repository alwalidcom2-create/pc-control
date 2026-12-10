#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
جهاز التحكم - برنامج الكمبيوتر (ويندوز)
=======================================

بيشغّل سيرفر صغير على الكمبيوتر. الفون بيفتح صفحة عليه من نفس شبكة الواي فاي،
واللي بتعمله على الفون بيتنفذ على الكمبيوتر: ماوس، كيبورد، فتح برامج.

التشغيل:
    python pc_control.py

أول مرة بس، لو الفون مش عارف يوصل، شغّل ده مرة واحدة ووافق على نافذة الصلاحيات:
    python pc_control.py --fix-firewall

بايثون 3.8 أو أحدث. مفيش أي مكتبات خارجية.
"""

import argparse
import base64
import collections
import ctypes
import hashlib
import difflib
import json
import os
import queue
import random
import re
import socket
import ssl
import struct
import subprocess
import sys
import threading
import tempfile
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

APP_TITLE = "جهاز التحكم"
VERSION = "0.10"

_HERE = os.path.dirname(os.path.abspath(__file__))
CERT_FILE = os.path.join(_HERE, "cert.pem")
KEY_FILE = os.path.join(_HERE, "key.pem")
IS_WIN = sys.platform.startswith("win")

PHONE_UI = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<meta name="theme-color" content="#07070a">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="التحكم">
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<title>جهاز التحكم</title>
<style>
  :root{color-scheme:dark;
    --bg:#07070a;--card:#101016;--card2:#16161e;--line:#232330;
    --txt:#f4f4f8;--muted:#8b8b98;--accent:#2563eb;--accent2:#3b82f6;
    --neon:#38bdf8;--gold:#facc15;--red:#ef4444}
  *{box-sizing:border-box;-webkit-user-select:none;user-select:none;
    -webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}
  html,body{margin:0;padding:0;height:100%;overflow:hidden;
    background:var(--bg);color:var(--txt);
    font-family:system-ui,"Segoe UI",Tahoma,sans-serif;
    overscroll-behavior:none;touch-action:manipulation;
    -webkit-text-size-adjust:100%}
  body{display:flex;flex-direction:column;padding:8px}
  input,textarea{-webkit-user-select:text;user-select:text}
  [hidden]{display:none!important}

  h1{font-size:17px;margin:0;font-weight:700;letter-spacing:-.2px}
  .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);
    white-space:nowrap}
  .bar{display:flex;align-items:center;justify-content:space-between;
    gap:8px;flex:0 0 auto;height:26px}
  .pill{font-size:12px;color:var(--muted);display:flex;align-items:center;
    gap:5px;background:var(--card);border:1px solid var(--line);
    border-radius:999px;padding:2px 9px}
  .dot{width:7px;height:7px;border-radius:50%;background:#b91c1c;display:inline-block}
  .dot.on{background:#22c55e;box-shadow:0 0 8px #22c55e}

  button{appearance:none;-webkit-appearance:none;border:1px solid var(--line);
    background:var(--card2);color:var(--txt);border-radius:11px;
    font-size:14px;font-weight:600;line-height:1.1;width:100%;
    font-family:inherit;padding:0 4px;touch-action:manipulation;
    display:flex;align-items:center;justify-content:center}
  button:active{background:#2b2b38}
  button:focus-visible{outline:3px solid var(--gold);outline-offset:1px}
  .primary{background:var(--accent);border-color:var(--accent2)}
  .danger{background:#7f1d1d;border-color:#991b1b}
  .on{border-color:var(--gold);box-shadow:0 0 0 2px var(--gold) inset}

  .tabs{display:grid;grid-template-columns:repeat(6,1fr);gap:2px;
    background:var(--card);border:1px solid var(--line);border-radius:13px;
    padding:4px;flex:0 0 auto;height:40px}
  .tab{min-height:0;height:100%;font-size:11px;font-weight:700;padding:0 1px;
    background:transparent;border-color:transparent;color:var(--muted);
    border-radius:9px}
  .tab.on{background:var(--accent);border-color:var(--accent2);color:#fff;
    box-shadow:none}

  #app{display:flex;flex-direction:column;flex:1;min-height:0;gap:6px}
  .stage{flex:1;min-height:0;position:relative}
  .page{position:absolute;top:0;right:0;bottom:0;left:0;display:flex;
    flex-direction:column;gap:6px;min-height:0}

  .armring{position:fixed;width:46px;height:46px;margin:-23px 0 0 -23px;
    border:2px solid var(--gold);border-radius:50%;pointer-events:none;
    z-index:9999;box-shadow:0 0 10px rgba(250,204,21,.45);
    animation:armpulse .44s ease-out forwards}
  @keyframes armpulse{from{opacity:.95;transform:scale(.5)}
    to{opacity:0;transform:scale(1.3)}}
  .logview{flex:1;min-height:0;overflow:auto;-webkit-overflow-scrolling:touch;
    margin:0;padding:6px;background:#05080d;border:1px solid #1e3a5f;
    border-radius:10px;color:#a5f3fc;font-family:Consolas,monospace;
    font-size:10px;line-height:1.45;text-align:left;direction:ltr;
    white-space:pre-wrap;word-break:break-word;touch-action:pan-y}
  .loginfo{font-family:Consolas,monospace;font-size:10px;color:#7dd3fc;
    direction:ltr;text-align:left;padding:0 2px}
  .logbtns{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;flex:0 0 auto}
  .logbtns button{width:100%;min-width:0;height:38px;flex:none;font-size:13px;
    padding:0 2px}
  .page[data-panel="log"]{gap:5px}

  /* ---------- mouse page ---------- */
  .mainrow{flex:1;min-height:0;display:flex;gap:6px;direction:ltr}
  .wheel{flex:0 0 40px;background:var(--card);border:1px solid var(--line);
    border-radius:14px;position:relative;overflow:hidden;touch-action:none}
  .wslot{position:absolute;left:50%;top:16%;bottom:16%;width:22px;
    margin-left:-11px;border-radius:11px;background:#05050a;
    border:1px solid #1e1e2a;overflow:hidden}
  .wknurl{position:absolute;left:3px;right:3px;top:-10px;bottom:-10px;
    border-radius:6px;will-change:transform;
    background:repeating-linear-gradient(180deg,#4b4b60 0 2px,#14141c 2px 5px);
    box-shadow:0 0 10px rgba(56,189,248,.35)}
  .wheel.live{border-color:var(--neon);
    box-shadow:0 0 12px rgba(56,189,248,.4)}
  .wslot{transition:box-shadow .1s linear,border-color .1s linear}
  .wheel.notch .wslot{box-shadow:0 0 15px rgba(56,189,248,.85);
    border-color:var(--neon)}
  .warrow.on{color:var(--neon);text-shadow:0 0 8px var(--neon)}
  .warrow{position:absolute;left:0;right:0;text-align:center;font-size:10px;
    color:#4a4a5c}
  .warrow.up{top:3px}
  .warrow.dn{bottom:3px}

  .pad{flex:1;min-width:0;border:1px solid var(--line);border-radius:18px;
    position:relative;touch-action:none;overflow:hidden;
    background:radial-gradient(circle at 50% 45%,#15151d,#0a0a10 72%)}
  .pad:after{content:"";position:absolute;left:50%;top:50%;width:54px;height:54px;
    margin:-27px 0 0 -27px;border-radius:50%;border:1px dashed #2c2c3c}
  #ball{position:absolute;left:50%;top:50%;width:46px;height:46px;
    margin:-23px 0 0 -23px;border-radius:50%;
    background:radial-gradient(circle at 35% 30%,#4da3ff,#1d4ed8 62%,#0b1f45);
    box-shadow:0 0 18px rgba(77,163,255,.45);pointer-events:none}
  #ball.drag{background:radial-gradient(circle at 35% 30%,#9fd0ff,#3b82f6 62%,#12305e);
    box-shadow:0 0 26px rgba(120,190,255,.7)}

  .volcol{flex:0 0 56px;display:flex;flex-direction:column;gap:5px;min-height:0}
  .vbtn{flex:0 0 34px;font-size:20px;font-weight:700;min-height:0}
  .vol{flex:1;min-height:0;position:relative;border-radius:12px;
    background:#0b0b11;border:1px solid var(--line);overflow:hidden;
    touch-action:none}
  #volfill{position:absolute;left:0;right:0;bottom:0;height:0%;
    background:linear-gradient(180deg,#2563eb,#3b82f6);
    box-shadow:0 0 14px rgba(59,130,246,.55)}
  #volthumb{position:absolute;left:2px;right:2px;height:3px;bottom:0;
    border-radius:3px;background:#eaf2ff;box-shadow:0 0 8px #4da3ff}
  #volnum{position:absolute;left:1px;right:1px;top:50%;margin-top:-10px;
    text-align:center;font-size:11px;font-weight:800;color:#fff;
    background:rgba(0,0,0,.55);border-radius:7px;padding:2px 0;
    text-shadow:0 1px 3px #000}
  .mutebtn{flex:0 0 34px;font-size:16px;min-height:0;position:relative}
  .mutebtn.muted{border-color:#7f1d1d;background:#2a0f12;color:#ff8b8b}
  .mutebtn.muted:before,.mutebtn.muted:after{content:"";position:absolute;
    left:50%;top:50%;width:24px;height:2px;margin:-1px 0 0 -12px;
    background:var(--red);border-radius:1px;box-shadow:0 0 8px #000}
  .mutebtn.muted:before{transform:rotate(45deg)}
  .mutebtn.muted:after{transform:rotate(-45deg)}

  .speeds{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;flex:0 0 34px}
  .speeds button{font-size:12px}
  .openrow{display:flex;gap:6px;flex:0 0 38px}
  .openrow input{flex:1;min-width:0;background:#0a0a10;color:var(--txt);
    border:1px solid var(--line);border-radius:11px;padding:0 10px;font-size:15px;
    font-family:inherit}
  .openrow button{flex:0 0 78px;background:var(--accent);border-color:var(--accent2)}
  .quick{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;flex:0 0 32px}
  .quick button{font-size:11px;color:#c8c8d4;background:#12121a}

  /* ---------- keyboard page ---------- */
  .kbdbar{flex:0 0 34px;display:flex;gap:6px}
  .lang{flex:0 0 62px;font-size:12px}
  .lang.on{background:var(--accent);border-color:var(--accent2);color:#fff;
    box-shadow:none}
  .kbdhint{flex:1;display:flex;align-items:center;justify-content:center;
    font-size:11px;color:var(--muted)}
  .kbd{flex:1;min-height:0;display:flex;flex-direction:column;gap:5px;direction:ltr;
    background:#08080d;border:1px solid #1a1a26;border-radius:14px;padding:5px;
    font-size:21px}
  .krow{flex:1;min-height:0;display:flex;gap:5px}
  .key{touch-action:none;-webkit-user-select:none;user-select:none;
    -webkit-touch-callout:none;flex:1;min-width:0;height:100%;display:flex;align-items:center;
    justify-content:center;background:linear-gradient(180deg,#1b1b26,#101018);
    border:1px solid #2a2a38;border-radius:9px;color:#e8e8f0;
    font-size:1em;font-weight:600;line-height:1;white-space:nowrap;
    overflow:hidden;padding:0 2px}
  .key.sp{font-size:.58em;color:#b9b9cc;letter-spacing:-.2px}
  .key.wide{font-size:.68em}
  .key.pressed{background:linear-gradient(180deg,#123a5e,#0b2340);
    border-color:var(--neon);
    color:#e2f6ff;box-shadow:0 0 0 1px var(--neon),0 0 14px rgba(56,189,248,.85),
    inset 0 0 10px rgba(56,189,248,.35)}
  .key.mod.on{background:#0f3350;border-color:var(--neon);color:#dff3ff;
    box-shadow:0 0 10px rgba(56,189,248,.6)}
  .bubble{position:absolute;left:50%;top:2px;transform:translate(-50%,-4px);
    min-width:56px;text-align:center;padding:0 16px;border-radius:14px;
    background:rgba(8,20,34,.94);border:1px solid var(--neon);
    color:#e6f6ff;font-size:40px;font-weight:800;line-height:1.15;
    opacity:0;pointer-events:none;transition:opacity .1s,transform .1s;
    box-shadow:0 0 26px rgba(56,189,248,.5);z-index:9}
  .bubble.show{opacity:1;transform:translate(-50%,0)}

  .kbdrot{position:absolute;top:0;right:0;bottom:0;left:0;display:flex;
    flex-direction:row;gap:5px;min-height:0;min-width:0}
  .kbdmain{flex:1 1 auto;min-width:0;min-height:0;position:relative;
    display:flex;flex-direction:column;gap:5px}
  body.rot #app{position:fixed;top:0;left:0;
    width:720px;height:340px;
    transform-origin:0 0;transform:rotate(90deg);padding:5px}
  body.rot.flip #app{top:0;left:0;transform:rotate(-90deg)}
  body.rot .kbdrot{flex-direction:column}
  body.rot.flip .kbdrot{flex-direction:column-reverse}
  body.rot .kbar{flex:0 0 40px;flex-direction:row;width:auto;padding:0 1px}
  body.short .brand{display:none}
  body.fs .brand{display:none}
  body.fs .kbdrot{flex-direction:column}
  body.fs .kbar{flex:0 0 40px;width:auto;flex-direction:row;padding:0 1px;
    overflow:visible}
  .scwrap{flex:1;min-height:0;background:#000;border:1px solid #1a1a26;
    border-radius:12px;overflow:hidden;position:relative;touch-action:none}
  #scimg{width:100%;height:100%;object-fit:contain;display:block;
    transform-origin:0 0;touch-action:none;-webkit-user-select:none;user-select:none}
  .sctop{display:flex;gap:6px;flex:0 0 34px;align-items:stretch}
  .page[data-panel="screen"]{position:absolute;overflow:hidden}
  .page[data-panel="screen"] .sctop{position:absolute;top:0;right:0;left:auto;
    z-index:6;flex:0 0 auto;background:rgba(6,10,18,.62);border-radius:0 0 0 10px;
    padding:3px 4px;gap:4px}
  .page[data-panel="screen"] .sctop button{flex:0 0 auto;width:auto;
    min-width:0;padding:5px 9px;font-size:12px}
  .page[data-panel="screen"] .sctop .scfps{flex:0 0 auto;width:auto;
    padding:0 6px;font-size:11px}
  .page[data-panel="screen"] .scnote{display:none}
  .page[data-panel="screen"] .scwrap{border-radius:10px}
  body.scpage .brand{display:none}
  body.scpage .tabs{display:none}
  body.scpage, body.scpage #app, body.scpage .stage, body.scpage .page,
  body.scpage .scwrap, body.scpage #scimg{touch-action:none}
  .airdiag{font-family:Consolas,monospace;font-size:11px;line-height:1.4;
    color:#7dd3fc;background:#070d16;border:1px solid #1e3a5f;border-radius:9px;
    padding:5px 7px;text-align:left;direction:ltr;white-space:pre-wrap;
    word-break:break-word}
  #scExit{position:absolute;top:4px;left:4px;z-index:7;width:auto;min-width:0;
    padding:5px 10px;font-size:12px;background:rgba(6,10,18,.75);
    border-color:#38bdf8;color:#bfe9ff}
  .sctop button{flex:1 1 0;font-size:12px}
  .scfps{flex:0 0 96px;display:flex;align-items:center;justify-content:center;
    font-size:11px;color:#7dd3fc;background:#0b1220;border:1px solid #1e3a5f;
    border-radius:9px}
  .scnote{flex:0 0 auto;font-size:10px;color:#71717a;text-align:center;
    white-space:normal;overflow:hidden}
  body.rot .scnote{display:none}
  body.rot .page[data-panel="screen"]{width:100%;height:100%;overflow:hidden}
  body.rot .scwrap{min-width:0;min-height:0}
  .vsecure{flex:0 0 auto;background:#2a1a05;border:1px solid #f59e0b;
    border-radius:11px;padding:7px 9px;font-size:12px;color:#ffe9c2;
    display:flex;flex-direction:column;gap:5px}
  .vsecure button{background:#b45309;border-color:#f59e0b;color:#fff;
    font-size:12px;height:30px}
  .airrow{display:flex;gap:6px;flex:0 0 34px;align-items:stretch}
  .airrow button{flex:0 0 78px;font-size:12px}
  .airrow input[type=range]{flex:1;min-width:0}
  #stripBtn{flex:0 0 22px;font-size:12px;padding:0;background:#111827;
    border-color:#243044;color:#9fb6d4}
  #fsBtn{flex:0 0 50px;font-size:20px;font-weight:700;color:#eaf9ff;
    background:#0e2a44;border-color:#38bdf8;
    box-shadow:0 0 10px rgba(56,189,248,.55)}
  body.short .kbdbar{flex:0 0 26px;height:26px}
  body.rot .bar{display:none}
  body.kbpage .bar,body.kbpage .tabs{display:none}
  body.scpage .bar,body.scpage .tabs{display:none}
  body.rot .scwrap{flex:1}
  body.scpage .stage{flex:1}
  body.kbpage .stage{flex:1}

  /* fallback للمتصفحات القديمة اللي مش بتعرف gap في flex (كروم أقل من 84) */
  @supports not (gap: 1px){
    .kbar button,.krow .key,.quick button,.prow button,.vlist button,
    .brand button,.tabs .tab{margin:2px}
  }

  /* ---------- branding row (every page) ---------- */
  .brand{flex:0 0 30px;display:flex;align-items:center;gap:6px;padding:0 4px}
  .bb{flex:1 1 auto;min-width:0;display:flex;align-items:center;
    justify-content:center;gap:7px;height:26px;padding:0 9px;
    border:1px solid #7dd3fc;border-radius:9px;
    background:rgba(6,16,28,.85);
    box-shadow:0 0 6px rgba(56,189,248,.9),0 0 15px rgba(56,189,248,.55),
      inset 0 0 11px rgba(56,189,248,.22);
    white-space:nowrap;overflow:hidden}
  .bb .bs{font-size:11px;color:#eaf9ff;
    text-shadow:0 0 3px #8fdcff,0 0 7px #38bdf8,0 0 14px rgba(56,189,248,.9)}
  .bb .bl{font-size:15px;font-weight:800;color:#fff;
    text-shadow:0 0 4px #cfeeff,0 0 9px #38bdf8,0 0 18px #38bdf8,
      0 0 30px rgba(56,189,248,.85)}
  .bwa{flex:0 0 28px;width:28px;height:28px;display:flex;align-items:center;
    justify-content:center;border-radius:9px;border:1px solid #25d366;
    background:#0c2618;color:#2ee06f;text-decoration:none;
    box-shadow:0 0 7px rgba(37,211,102,.35)}
  .bwa svg{width:17px;height:17px;display:block}

  /* ---------- keyboard top row (media / power) ---------- */
  .kbar{flex:0 0 46px;width:46px;min-height:0;display:flex;
    flex-direction:column;gap:5px;padding:1px 0}
  .kbar button{touch-action:none;-webkit-user-select:none;user-select:none;
    -webkit-touch-callout:none;flex:1 1 0;min-width:0;min-height:0;display:flex;
    align-items:center;justify-content:center;padding:0;border-radius:11px;
    background:linear-gradient(#2b3240,#191e27);border:1px solid #3d4658;
    color:#cfd9e8;transition:transform .07s}
  .kbar button.k-sleep{background:linear-gradient(#c2740b,#7c3f08);
    border-color:#f0a531;color:#ffeccd}
  .kbar button.k-restart{background:linear-gradient(#17954a,#0b5a2b);
    border-color:#22c55e;color:#dcffe9}
  .kbar button.k-shutdown{background:linear-gradient(#c02626,#6d1414);
    border-color:#ef4444;color:#ffdede}
  .kbar button svg{width:23px;height:23px;display:block}
  .kbar button.pressed{transform:scale(.93)}
  .kbar button.warn{background:linear-gradient(#c02626,#6d1414);
    border-color:#ef4444;color:#ffdede}
  .kbar button.on{background:linear-gradient(#facc15,#d97706);
    border-color:#fff;color:#1b1204;
    box-shadow:0 0 0 3px rgba(250,204,21,.4)}

  /* ---------- voice page ---------- */
  .vwrap{flex:1;min-height:0;display:flex;flex-direction:column;
    align-items:center;gap:8px}
  .micbtn{flex:0 0 92px;width:92px;align-self:center;border-radius:50%;
    font-size:38px;line-height:1;border:2px solid #3b82f6;
    background:radial-gradient(circle at 50% 32%,#1d4ed8,#0a1a38)}
  .micbtn.live{border-color:var(--neon);
    box-shadow:0 0 0 4px rgba(56,189,248,.25),0 0 26px var(--neon)}
  .vheard{flex:0 0 auto;min-height:30px;font-size:19px;font-weight:700;
    text-align:center;color:#e6f6ff;line-height:1.3}
  .vinput{flex:0 0 46px;width:100%;background:#0a0a10;color:var(--txt);
    border:1px solid var(--line);border-radius:12px;font-size:17px;
    text-align:center;font-family:inherit}
  .vact{flex:0 0 auto;min-height:22px;font-size:13px;color:var(--muted);
    text-align:center}
  .vlist{flex:1;min-height:0;width:100%;display:grid;
    grid-template-columns:1fr 1fr;grid-auto-rows:1fr;gap:7px;
    font-size:16px;color:#cfe9ff;text-align:center}
  .vlist button{display:flex;align-items:center;justify-content:center;
    background:#101016;border:1px solid #1c1c26;border-radius:14px;padding:6px;
    color:#cfe9ff;font-size:15px;font-family:inherit;text-align:center}
  .vlist button:active{background:#1b2b3a;border-color:var(--neon)}
  .vmic{flex:0 0 auto;width:100%;font-size:12px;line-height:1.5;
    text-align:center;color:#ffd08a;background:#1d1508;border:1px solid #6b4a10;
    border-radius:10px;padding:6px 8px}
  .vmic.ok{color:#9ff0c0;background:#08221a;border-color:#1c6b4a}
  .vchoices{flex:0 0 auto;width:100%;display:flex;flex-direction:column;gap:5px;
    max-height:30%;overflow:auto}
  .vchoices button{width:100%;padding:9px 8px;border-radius:11px;font-size:13px;
    background:#0f2233;border:1px solid #2b6f96;color:#dff3ff;
    font-family:inherit;text-align:right;word-break:break-all;
    white-space:pre-line;line-height:1.45}
  .vhist{flex:0 0 auto;width:100%;display:flex;flex-wrap:wrap;gap:5px;
    justify-content:center;min-height:0}
  .vhist button{padding:5px 10px;border-radius:9px;font-size:12px;
    background:#141420;border:1px solid #26263a;color:#a9bccd;
    font-family:inherit;max-width:46%;overflow:hidden;text-overflow:ellipsis;
    white-space:nowrap}

  /* ---------- more page ---------- */
  .pwrap{flex:1;min-height:0;display:flex;flex-direction:column;gap:8px}
  .prow{display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;flex:0 0 74px}
  .prow button{flex-direction:column;gap:4px;font-size:12px;height:100%}
  .prow .ico{font-size:20px;line-height:1}
  .note{font-size:11px;color:var(--muted);text-align:center;line-height:1.5}

  /* ---------- gate ---------- */
  #gate{flex:1;display:flex;flex-direction:column;justify-content:center;
    gap:12px;padding:0 6px}
  #gate p{font-size:13px;color:var(--muted);margin:0;line-height:1.6}
  #pin{width:100%;background:#0a0a10;color:var(--txt);border:1px solid var(--line);
    border-radius:12px;padding:12px;font-size:22px;text-align:center;
    letter-spacing:8px;font-family:inherit}
  #gateBtn{height:48px;font-size:16px}

  @media (orientation:landscape) and (max-height:560px){
    body{padding:5px}
    body{gap:4px}
    .bar{display:none}
    .tabs{height:30px}
    .tab{font-size:11px}
    .stage{gap:0}
    .key{font-size:18px}
    .key.sp{font-size:11px}
    .key.wide{font-size:12px}
    .bubble{font-size:28px;min-width:44px}
  }
  .warrow svg{width:20px;height:20px;display:block;margin:0 auto;fill:currentColor}
  .vbtn svg{width:18px;height:18px;display:block;margin:0 auto}
  .mutebtn svg{width:20px;height:20px;display:block;margin:0 auto}
  .lang svg{width:17px;height:17px;display:block;margin:0 auto}
  .prow .ico svg{width:24px;height:24px;display:block;margin:0 auto}
  #scExit svg{width:13px;height:13px;vertical-align:-2px;margin-inline-end:5px}
  .key svg{width:20px;height:20px;display:block;pointer-events:none}
  .kico svg{pointer-events:none}
  .cabtn{display:flex;align-items:center;justify-content:center;flex:0 0 42px;
    border-radius:12px;background:linear-gradient(180deg,#1b1b26,#101018);
    border:1px solid #2a2a38;color:#cfd6e4;font-size:15px;font-weight:700;
    text-decoration:none}
</style>
</head>
<body>
<div id="live" class="sr" role="status" aria-live="polite" aria-atomic="true"></div>

<div id="gate" hidden>
  <h1>جهاز التحكم</h1>
  <p>اكتب الرقم اللي بيظهر في نافذة البرنامج على الكمبيوتر.</p>
  <input id="pin" inputmode="numeric" autocomplete="one-time-code" maxlength="8" placeholder="----">
  <button type="button" class="primary" id="gateBtn">دخول</button>
</div>

  <div id="saprobe" aria-hidden="true" style="position:fixed;top:0;left:0;
    width:0;height:0;visibility:hidden;pointer-events:none;
    padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom);
    padding-left:env(safe-area-inset-left);padding-right:env(safe-area-inset-right)"></div>

  <div id="app" hidden>
  <div class="bar">
    <h1>الكمبيوتر</h1>
    <span class="pill"><span id="dot" class="dot"></span><span id="status">جاري التوصيل</span></span>
    <button type="button" id="wakeBtn" hidden style="flex:0 0 62px;font-size:11px;
      background:#14532d;border-color:#22c55e;color:#dcffe9">صحّي</button>
  </div>

  <div class="brand" id="brand">
    <div class="bb">
      <span class="bs">تصميم</span>
      <span class="bl">وليد فتحي</span>
      <span class="bs">&quot;أبو نور&quot;</span>
    </div>
    <a class="bwa" href="https://wa.me/201008048491" target="_blank" rel="noopener" aria-label="واتساب"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2 22l5.25-1.38a9.9 9.9 0 0 0 4.79 1.22c5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2m0 18.15a8.2 8.2 0 0 1-4.2-1.15l-.3-.18-3.12.82.83-3.04-.2-.31a8.2 8.2 0 0 1-1.26-4.38c0-4.54 3.7-8.23 8.24-8.23 2.2 0 4.27.86 5.83 2.41a8.2 8.2 0 0 1 2.41 5.83c0 4.54-3.7 8.23-8.23 8.23m4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.12-.16.25-.64.81-.79.97-.14.17-.29.19-.54.06-.25-.12-1.05-.39-2-1.23-.74-.66-1.24-1.47-1.38-1.72-.14-.25-.02-.38.11-.51.11-.11.25-.29.37-.43.12-.14.16-.25.25-.41.08-.17.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.4-.42-.56-.43h-.48c-.16 0-.43.06-.65.31-.23.25-.85.83-.85 2.02s.87 2.35.99 2.51c.12.17 1.71 2.61 4.14 3.66.58.25 1.03.4 1.38.51.58.19 1.11.16 1.53.1.46-.07 1.42-.58 1.62-1.14.2-.56.2-1.04.14-1.14-.06-.1-.23-.16-.48-.28"/></svg></a>
  </div>

  <nav class="tabs" role="tablist">
    <button type="button" class="tab on" data-tab="mouse" role="tab" aria-selected="true">الماوس</button>
    <button type="button" class="tab" data-tab="keys" role="tab" aria-selected="false">الكيبورد</button>
    <button type="button" class="tab" data-tab="screen" role="tab" aria-selected="false">الشاشة</button>
    <button type="button" class="tab" data-tab="voice" role="tab" aria-selected="false">الصوت</button>
    <button type="button" class="tab" data-tab="log" role="tab" aria-selected="false">السجل</button>
    <button type="button" class="tab" data-tab="more" role="tab" aria-selected="false">المزيد</button>
  </nav>

  <div class="stage">

    <section class="page" data-panel="mouse">
      <div class="mainrow">
        <div id="wheel" class="wheel" aria-label="عجلة التمرير">
          <div class="warrow up"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6.5 19 17H5z" fill="currentColor"/></svg></div>
          <div class="wslot"><div class="wknurl"></div></div>
          <div class="warrow dn"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 17.5 5 7h14z" fill="currentColor"/></svg></div>
        </div>
        <div id="pad" class="pad" aria-label="لوحة الماوس">
          <div id="ball"></div>
        </div>
        <div class="volcol">
          <button type="button" class="vbtn" id="volUp" aria-label="صوت أعلى">+</button>
          <div id="vol" class="vol" aria-label="مستوى الصوت">
            <div id="volfill"></div>
            <div id="volthumb"></div>
            <span id="volnum">--</span>
          </div>
          <button type="button" class="vbtn" id="volDn" aria-label="صوت أقل"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="2" rx="1" fill="currentColor"/></svg></button>
          <button type="button" class="mutebtn" id="muteBtn" aria-label="كتم الصوت"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5v5h3.6L13 19V5L7.6 9.5z" fill="currentColor" stroke="none"/><path d="M16.5 9.2a4 4 0 0 1 0 5.6"/><path d="M19.2 6.6a7.6 7.6 0 0 1 0 10.8"/></svg></button>
        </div>
      </div>

      <div class="speeds">
        <button type="button" id="speedSlow">أبطأ</button>
        <button type="button" id="speedMid">متوسطة</button>
        <button type="button" id="speedFast" class="on">أسرع</button>
      </div>

      <div class="airrow">
        <button type="button" id="airBtn">هواء</button>
        <input type="range" id="airSens" min="1" max="10" step="1" value="6">
        <button type="button" id="airZero">تصفير</button>
      </div>

      <div class="airrow">
        <button type="button" id="tpBtn" style="white-space:nowrap;font-size:12px;flex:1">تراك باد</button>
        <button type="button" id="airInvY" style="white-space:nowrap;font-size:12px;flex:1">فوق/تحت</button>
        <button type="button" id="airInvX" style="white-space:nowrap;font-size:12px;flex:1">يمين/شمال</button>
      </div>

      <div class="airdiag" id="airDiag">sensor: waiting...</div>

      <div class="openrow">
        <input id="openIn" placeholder="اسم برنامج أو لينك" enterkeyhint="go">
        <button type="button" id="openBtn">افتح</button>
      </div>

      <div class="quick">
        <button type="button" data-act="combo" data-combo="alt+f4">قفل نافذة</button>
        <button type="button" data-act="combo" data-combo="alt+tab">تبديل النافذة</button>
        <button type="button" data-act="open" data-target="shell:MyComputerFolder">فتح الملفات</button>
      </div>
      <div class="quick">
        <button type="button" data-act="open" data-target="notepad">المفكرة</button>
        <button type="button" data-act="open" data-target="calc">الحاسبة</button>
        <button type="button" data-act="open" data-target="https://www.google.com">جوجل</button>
      </div>
    </section>

    <section class="page" data-panel="keys" hidden>
      <div class="kbdrot" id="kbdrot">
        <div class="kbar" id="kbar">
          <button type="button" class="kico" data-kb="browser" aria-label="المتصفح"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.6 2.4 4 5.6 4 9s-1.4 6.6-4 9c-2.6-2.4-4-5.6-4-9s1.4-6.6 4-9z"/></svg></button>
          <button type="button" class="kico" data-kb="home" aria-label="الملفات"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.2 12 4l8 7.2"/><path d="M6.5 10.4V20h11v-9.6"/></svg></button>
          <button type="button" class="kico" id="playBtn" aria-label="تشغيل"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5 19 12 8 18.5z" fill="currentColor"/></svg></button>
          <button type="button" class="kico" data-kb="player" aria-label="مشغل الميديا"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M10 9.3l5.2 2.7-5.2 2.7z" fill="currentColor" stroke="none"/></svg></button>
          <button type="button" class="kico" data-kb="rew" aria-label="لورا"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M11.5 6.5 4.5 12l7 5.5z" fill="currentColor" stroke="none"/><path d="M20.5 6.5 13.5 12l7 5.5z" fill="currentColor" stroke="none"/></svg></button>
          <button type="button" class="kico" data-kb="prev" aria-label="اللي قبله"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 5v14"/><path d="M19.5 5.6 8.6 12l10.9 6.4z" fill="currentColor" stroke="none"/></svg></button>
          <button type="button" class="kico" data-kb="next" aria-label="اللي بعده"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 5v14"/><path d="M4.5 5.6 15.4 12 4.5 18.4z" fill="currentColor" stroke="none"/></svg></button>
          <button type="button" class="kico" data-kb="ff" aria-label="لقدام"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 6.5 10.5 12l-7 5.5z" fill="currentColor" stroke="none"/><path d="M12.5 6.5 19.5 12l-7 5.5z" fill="currentColor" stroke="none"/></svg></button>
          <button type="button" class="kico" data-kb="volup" aria-label="الصوت أعلى"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5v5h3.6L13 19V5L7.6 9.5z" fill="currentColor" stroke="none"/><path d="M16.5 9.2a4 4 0 0 1 0 5.6"/><path d="M19.2 6.6a7.6 7.6 0 0 1 0 10.8"/></svg></button>
          <button type="button" class="kico" data-kb="voldown" aria-label="الصوت أوطى"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5v5h3.6L13 19V5L7.6 9.5z" fill="currentColor" stroke="none"/><path d="M16.5 9.2a4 4 0 0 1 0 5.6"/></svg></button>
          <button type="button" class="kico k-sleep" data-screen="off" aria-label="طفي الشاشة"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 14.6A8.6 8.6 0 0 1 9.4 3.5a8.6 8.6 0 1 0 11.1 11.1z"/></svg></button>
          <button type="button" class="kico k-restart" data-power="restart" data-base="kico k-restart" aria-label="إعادة تشغيل"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a8 8 0 1 1-2.4-5.7"/><path d="M20 3.5V9h-5.5"/></svg></button>
          <button type="button" class="kico k-shutdown" data-power="shutdown" data-base="kico k-shutdown" aria-label="إيقاف"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5v8.5"/><path d="M7.2 6.6a8 8 0 1 0 9.6 0"/></svg></button>
        </div>
        <div class="kbdmain">
        <div class="kbdbar">
          <button type="button" class="lang on" id="langAR">عربي</button>
          <button type="button" class="lang" id="langEN">EN</button>
          <div class="kbdhint" id="kbdhint"></div>
          <button type="button" class="lang" id="stripBtn" aria-label="الشريط" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M3.5 10h17"/><path d="M3.5 14.5h17"/></svg></button>
          <button type="button" class="lang" id="fsBtn" aria-label="ملء الشاشة"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 9V4h5"/><path d="M15 4h5v5"/><path d="M20 15v5h-5"/><path d="M9 20H4v-5"/></svg></button>
          <button type="button" class="lang" id="flipBtn">اقلب</button>
          <button type="button" class="lang" id="backBtn">رجوع</button>
        </div>
        <div id="kbd" class="kbd"></div>
        <div id="bubble" class="bubble"></div>
        </div>
      </div>
    </section>

    <section class="page" data-panel="screen" hidden>
      <div class="sctop">
        <button type="button" id="scLow">خفيف</button>
        <button type="button" id="scMid" class="on">متوسط</button>
        <button type="button" id="scHigh">سريع</button>
        <button type="button" id="scFit">ملء</button>
        <div class="scfps" id="scfps">-- fps</div>
      </div>
      <button type="button" id="scExit"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12"/><path d="M18 6L6 18"/></svg> الماوس</button>
      <div class="scwrap"><img id="scimg" alt=""></div>
      <div class="scnote">دوس = كليك، اسحب = حرّك الماوس، إصبعين = تكبير وتصغير.</div>
    </section>

    <section class="page" data-panel="voice" hidden>
      <div class="vwrap">
        <div class="vsecure" id="vsecure" hidden>
          <span>الميك مش بيشتغل على اللينك ده لأنه مش آمن. افتح النسخة الآمنة.</span>
          <button type="button" id="vsecureBtn">افتح النسخة اللي فيها المايك</button>
        </div>
        <button type="button" class="micbtn" id="micBtn" aria-label="اتكلم">
          <svg viewBox="0 0 24 24" width="42" height="42" fill="none" stroke="#dbeafe" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <rect x="9" y="2.5" width="6" height="11" rx="3"></rect>
            <path d="M5 11a7 7 0 0 0 14 0"></path>
            <path d="M12 18v3.5"></path>
          </svg>
        </button>
        <div class="vheard" id="vheard">دوس على الزرار واتكلم</div>
        <input id="voiceIn" class="vinput" placeholder="أو اكتب الأمر هنا" autocomplete="off" enterkeyhint="go">
        <div class="vact" id="vact"></div>
        <div class="vmic" id="vmic"></div>
        <div class="vchoices" id="vchoices"></div>
        <div class="vlist" id="vlist">
          <button type="button" data-say="افتح ماي كمبيوتر">افتح ماي كمبيوتر</button>
          <button type="button" data-say="افتح فولدر أفلام">افتح فولدر أفلام</button>
          <button type="button" data-say="افتح المتصفح">افتح المتصفح</button>
          <button type="button" data-say="افتح جوجل">افتح جوجل</button>
          <button type="button" data-say="علي الصوت">علي الصوت</button>
          <button type="button" data-say="وطي الصوت">وطي الصوت</button>
        </div>
        <div class="vhist" id="vhist"></div>
      </div>
    </section>

    <section class="page" data-panel="log" hidden>
      <div class="logbtns">
        <button type="button" id="logReload">تحديث</button>
        <button type="button" id="logCopy">نسخ</button>
        <button type="button" id="logShare">مشاركة</button>
      </div>
      <div class="loginfo" id="logInfo">--</div>
      <pre class="logview" id="logView">بستنى السجل...</pre>
    </section>

    <section class="page" data-panel="more" hidden>
      <div class="pwrap">
        <div class="prow">
          <button type="button" data-power="restart"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a8 8 0 1 1-2.4-5.7"/><path d="M20 3.5V9h-5.5"/></svg></span><span class="lbl">إعادة تشغيل</span></button>
          <button type="button" data-power="shutdown" class="danger"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5v8.5"/><path d="M7.2 6.6a8 8 0 1 0 9.6 0"/></svg></span><span class="lbl">إيقاف</span></button>
        </div>
        <button type="button" id="testBtn" style="flex:0 0 42px">جرب الاتصال</button>
        <a class="cabtn" href="/ca.html">تحميل الشهادة</a>
        <button type="button" id="shareBtn" style="flex:0 0 42px">فون تاني</button>
        <div class="note">إعادة التشغيل والإيقاف محتاجين دوسة تانية للتأكيد.</div>
      </div>
    </section>

  </div>
</div>
<script>
(function(){
  "use strict";
  var PIN = "";
  var STEP_SLOW = 30, STEP_MID = 70, STEP_FAST = 140;
  var GAIN_SLOW = 1.0, GAIN_MID = 1.8, GAIN_FAST = 3.2;
  var STEP = STEP_FAST, GAIN = GAIN_FAST;
  var padBoost = 1;
  var MAX_SEND = 400, TAP_SLOP = 12;
  var VOL_STEP = 2;
  var TOUCH = ("ontouchstart" in window);

  var live = document.getElementById("live");
  var gate = document.getElementById("gate");
  var app = document.getElementById("app");
  var statusEl = document.getElementById("status");
  var openIn = document.getElementById("openIn");
  var padEl = document.getElementById("pad");
  var ballEl = document.getElementById("ball");
  var tabBtns = document.querySelectorAll("[data-tab]");
  var panels = document.querySelectorAll("[data-panel]");
  var TABS = ["mouse", "keys", "screen", "voice", "log", "more"];
  var current = "mouse";

  function say(msg){
    live.textContent = "";
    window.setTimeout(function(){ live.textContent = msg; }, 60);
  }

  function setOnline(on){
    document.getElementById("dot").className = on ? "dot on" : "dot";
    statusEl.textContent = on ? "متصل" : "الكمبيوتر نايم أو مش على الشبكة";
    var wb = document.getElementById("wakeBtn");
    if(wb){ wb.hidden = !!on; }
  }

  /* الحالة الحقيقية: أي رد من الكمبيوتر معناه إنه شغال. الأحمر بس بعد 3 محاولات فاشلة ورا بعض. */
  var pingFails = 0;

  function noteAnswer(){
    pingFails = 0;
    setOnline(true);
  }

  function netFail(){
    pingFails++;
    if(pingFails >= 3){ setOnline(false); }
  }

  function wakePC(){
    var wb = document.getElementById("wakeBtn");
    if(wb){ wb.disabled = true; }
    say("ببعت أمر تنشيط للكمبيوتر");
    fetch("/api/do", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({cmd: "wake", pin: PIN}),
      cache: "no-store"
    }).then(function(r){ return r.json(); }).then(function(j){
      if(wb){ wb.disabled = false; }
      if(j && j.ok){ say(j.say || "بعتت أمر التنشيط"); }
      else { say("الكمبيوتر نايم. على الواي فاي التنشيط مش بينفع. شغّل KEEP-AWAKE.bat على الكمبيوتر: بيطفي الشاشة بس وبيسيبه متصل."); }
      window.setTimeout(ping, 4000);
    }).catch(function(){
      if(wb){ wb.disabled = false; }
      say("الكمبيوتر نايم. على الواي فاي التنشيط مش بينفع. شغّل KEEP-AWAKE.bat على الكمبيوتر: بيطفي الشاشة بس وبيسيبه متصل.");
    });
  }

  (function(){
    var wb = document.getElementById("wakeBtn");
    if(wb){ wb.addEventListener("click", wakePC); }
  })();

  function showGate(msg){
    try { localStorage.removeItem("pcctl_pin"); } catch(e){}
    PIN = "";
    stopVolPoll();
    app.hidden = true;
    gate.hidden = false;
    if(msg){ say(msg); }
    var el = document.getElementById("pin");
    if(el){ el.value = ""; }
  }

  function showApp(){
    gate.hidden = true;
    app.hidden = false;
    noteAnswer();
    ping();
    if(current === "mouse"){ startVolPoll(); }
  }


  var logTick = 0, logText = "";
  function logPaint(j){
    var v = document.getElementById("logView");
    var i = document.getElementById("logInfo");
    if(!v){ return; }
    if(!j || !j.ok){
      v.textContent = "مش قادر أقرا السجل. اتأكد إن الرقم صح والاتصال شغال.";
      return;
    }
    logText = (j.lines || []).join(String.fromCharCode(10));
    v.textContent = logText || "(السجل فاضي)";
    if(i){
      i.textContent = "lines " + j.lines.length + "  buf " + j.buffered +
        "  dropped " + j.dropped + "  file " + Math.round((j.size || 0) / 1024) +
        "KB  up " + Math.round((j.uptime || 0) / 60) + "m";
    }
    v.scrollTop = v.scrollHeight;
  }
  function logFetch(){
    if(!PIN){ return; }
    fetch("/api/log?n=300&pin=" + encodeURIComponent(PIN), {cache: "no-store"})
      .then(function(r){ return r.json(); })
      .then(logPaint)
      .catch(function(){
        var v = document.getElementById("logView");
        if(v){ v.textContent = "الاتصال اتقطع. بجرب تاني..."; }
      });
  }
  function logPollStart(){
    logFetch();
    if(!logTick){ logTick = window.setInterval(logFetch, 2500); }
  }
  function logPollStop(){
    if(logTick){ window.clearInterval(logTick); logTick = 0; }
  }
  function logCopy(){
    var txt = logText || "";
    if(!txt){ say("السجل فاضي"); return; }
    function done(){ say("اتنسخ"); }
    if(navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(done, function(){ logShare(); });
      return;
    }
    logShare();
  }
  function logShare(){
    var txt = logText || "";
    if(!txt){ say("السجل فاضي"); return; }
    if(navigator.share){
      navigator.share({title: "سجل التحكم", text: txt}).catch(function(){});
      return;
    }
    var v = document.getElementById("logView");
    if(v && window.getSelection){
      var r = document.createRange();
      r.selectNodeContents(v);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(r);
      say("السجل متحدد. اضغط مطولة واختار نسخ");
    }
  }
  (function(){
    var a = document.getElementById("logReload");
    var b = document.getElementById("logCopy");
    var c = document.getElementById("logShare");
    if(a){ a.addEventListener("click", function(){ logFetch(); say("بيحدث"); }); }
    if(b){ b.addEventListener("click", logCopy); }
    if(c){ c.addEventListener("click", logShare); }
  })();

  function showTab(name){
    if(TABS.indexOf(name) < 0){ name = "mouse"; }
    current = name;
    var i;
    for(i = 0; i < tabBtns.length; i++){
      var on = tabBtns[i].getAttribute("data-tab") === name;
      tabBtns[i].className = on ? "tab on" : "tab";
      tabBtns[i].setAttribute("aria-selected", on ? "true" : "false");
    }
    for(i = 0; i < panels.length; i++){
      panels[i].hidden = panels[i].getAttribute("data-panel") !== name;
    }
    try { localStorage.setItem("pcctl_tab", name); } catch(e){}
    if(name === "mouse"){ startVolPoll(); } else { stopVolPoll(); }
    updateRot();
    if(name === "screen"){ screenStart(); } else { screenStop(); }
    if(name === "log"){ logPollStart(); } else { logPollStop(); }
    if(name !== "mouse"){ airStop(); }
    if(name === "keys"){
      var seen = null;
      try { seen = localStorage.getItem("pcctl_fshint"); } catch(e){}
      var hintEl = document.getElementById("kbdhint");
      if(hintEl && !seen){
        hintEl.textContent = "دوس على زر المربع ده يبقى ملء الشاشة ويقلب لوحده";
        try { localStorage.setItem("pcctl_fshint", "1"); } catch(e){}
      }
    }
    lockOrientation(name === "keys");
    window.setTimeout(syncVP, 200);
    window.setTimeout(syncVP, 600);
  }

  function lockOrientation(on){
    try {
      if(!screen.orientation){ return; }
      if(on && screen.orientation.lock){
        var p = screen.orientation.lock("landscape");
        if(p && p.catch){ p.catch(function(){}); }
      } else if(!on && screen.orientation.unlock){
        screen.orientation.unlock();
      }
    } catch(e){}
  }

  function post(payload, okMsg, quiet, onOk){
    if(!allowReq()){ return; }
    payload.pin = PIN;
    fetch("/api/do", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload),
      cache: "no-store"
    }).then(function(r){ return r.json(); }).then(function(j){
      if(!j || !j.ok){
        if(j && j.auth){ showGate("الرقم مش مظبوط. اكتب الرقم اللي بيقوله الكمبيوتر."); return; }
        noteAnswer();
        if(!quiet){ say((j && j.error) || "حصل خطأ"); }
        return;
      }
      noteAnswer();
      if(!quiet){
        say(okMsg || j.say || "تم");
      }
      if(onOk){ onOk(); }
    }).catch(function(){
      netFail();
      if(!quiet){ say("مش قادر اوصل للكمبيوتر. اتأكد إن البرنامج شغال والفون على نفس الواي فاي."); }
    });
  }

  /* ping: بنستخدم XHR مش fetch، ومفيش أي حاجة هنا تقدر تحوّل الحالة للأحمر
     غير 3 محاولات فاشلة ورا بعض. */
  function ping(){
    if(!PIN){ return; }
    var done = false;
    function finish(ok, j){
      if(done){ return; }
      done = true;
      if(!ok){ netFail(); return; }
      if(j && j.auth === false){
        showGate("الرقم القديم مش شغال. اكتب الرقم الجديد اللي بيقوله الكمبيوتر.");
        return;
      }
      try { if(j && j.sw > 0){ applyScreenSize(j); } } catch(e){}
      try { if(j && j.lang && !langHold){ followLang(j.lang); } } catch(e){}
      noteAnswer();
    }
    var xhr = null;
    try { xhr = new XMLHttpRequest(); } catch(e){ xhr = null; }
    if(!xhr){ finish(false); return; }
    try {
      xhr.open("GET", "/api/ping?pin=" + encodeURIComponent(PIN) +
                      "&t=" + Date.now(), true);
      xhr.timeout = 6000;
      xhr.onreadystatechange = function(){
        if(xhr.readyState !== 4){ return; }
        if(xhr.status !== 200){ finish(false); return; }
        var j = null;
        try { j = JSON.parse(xhr.responseText); } catch(e){ j = null; }
        finish(!!j, j);
      };
      xhr.ontimeout = function(){ finish(false); };
      xhr.onerror = function(){ finish(false); };
      xhr.send();
    } catch(e){ finish(false); }
  }

  function pointOf(ev){
    var t = ev.touches;
    if(t && t.length){
      var sx = 0, sy = 0, i;
      for(i = 0; i < t.length; i++){ sx += t[i].clientX; sy += t[i].clientY; }
      return {x: sx / t.length, y: sy / t.length};
    }
    return {x: ev.clientX, y: ev.clientY};
  }

  /* لو الشاشة ملفوفة بأي حال (كيبورد أو شاشة) بنفك اللف عن حركة اللوحة،
     عشان السحب يفضل في اتجاه اللي هو شايفه. في صفحة الماوس بترجع صفر. */
  function stageRot(){
    var a = document.getElementById("app");
    if(a && a.style && a.style.transform){
      if(a.style.transform.indexOf("rotate(90deg)") >= 0){ return 90; }
      if(a.style.transform.indexOf("rotate(-90deg)") >= 0){ return -90; }
    }
    if(document.body.className.indexOf("rot") >= 0){ return flipped ? -90 : 90; }
    return 0;
  }

  /* ميل الفون: بنقرا الحساس على طول (قراءة بس، مفيش أي إرسال)
     عشان اللوحة تعرف إزاي الفون متمسك وتلف الحركة زي ماوس الهواء. */
  var tiltB = null, tiltG = null;
  var padPhiVal = 0, padPhiSet = false;

  function padPhi(b, g){
    var br = b * Math.PI / 180, gr = g * Math.PI / 180;
    var gx = -Math.cos(br) * Math.sin(gr);
    var gy = -Math.sin(br);
    if(Math.sqrt(gx * gx + gy * gy) < 0.35){ return padPhiVal; }
    var p = Math.atan2(gx, -gy);
    if(!padPhiSet){ padPhiVal = p; padPhiSet = true; return padPhiVal; }
    var d = p - padPhiVal;
    while(d > Math.PI){ d -= 2 * Math.PI; }
    while(d < -Math.PI){ d += 2 * Math.PI; }
    padPhiVal += d * 0.35;
    return padPhiVal;
  }

  function tiltTrack(ev){
    if(ev.beta === null || ev.beta === undefined){ return; }
    if(ev.gamma === null || ev.gamma === undefined){ return; }
    tiltB = ev.beta; tiltG = ev.gamma;
    padPhi(tiltB, tiltG);
  }

  if(window.DeviceOrientationEvent){
    try { window.addEventListener("deviceorientation", tiltTrack); } catch(e){}
  }

  /* ---------------- trackball ---------------- */

  var padActive = false, padCX = 0, padCY = 0, padR = 0;
  var lastX = 0, lastY = 0, accX = 0, accY = 0, lastFlush = 0;
  var padFromX = 0, padFromY = 0, padMoved = false;

  var padHoldTimer = null, padDragging = false, padLong = false;

  /* تأكيد بصري مكان اللمس لما الضغطة الطويلة تتسلح - من غير اهتزاز */
  function armFlash(x, y){
    try {
      var d = document.createElement("div");
      d.className = "armring";
      d.style.left = x + "px";
      d.style.top = y + "px";
      document.body.appendChild(d);
      window.setTimeout(function(){
        if(d.parentNode){ d.parentNode.removeChild(d); }
      }, 460);
    } catch(e){}
  }

  function padDragStart(){
    if(padDragging){ return; }
    padDragging = true;
    var ax = vPos && sw > 0 ? vx / sw : 0.5;
    var ay = vPos && sh > 0 ? vy / sh : 0.5;
    if(wsSendBin(4, ax, ay)){ return; }
    post({cmd: "drag_start", ax: ax, ay: ay}, "", true);
  }

  function padDragEnd(){
    if(!padDragging){ return; }
    padDragging = false;
    var ax = vPos && sw > 0 ? vx / sw : 0.5;
    var ay = vPos && sh > 0 ? vy / sh : 0.5;
    if(wsSendBin(5, ax, ay)){ return; }
    post({cmd: "drag_end", ax: ax, ay: ay}, "", true);
  }

  function padStart(ev){
    if(ev.cancelable){ ev.preventDefault(); }
    var r = padEl.getBoundingClientRect();
    padCX = r.left + r.width / 2;
    padCY = r.top + r.height / 2;
    padR = Math.min(r.width, r.height) / 2;
    var p = pointOf(ev);
    lastX = p.x; lastY = p.y;
    padFromX = p.x; padFromY = p.y;
    padMoved = false;
    padActive = true; accX = 0; accY = 0; lastFlush = 0;
    ballEl.className = "drag";
    padLong = false;
    if(padHoldTimer){ window.clearTimeout(padHoldTimer); }
    padHoldTimer = window.setTimeout(function(){
      padHoldTimer = null;
      if(!padActive || padMoved){ return; }
      padLong = true;
      armFlash(padFromX, padFromY);
      try {
        if(localStorage.getItem("pcctl_ghint") !== "1"){
          localStorage.setItem("pcctl_ghint", "1");
          say("ضغطة طويلة = كليك يمين، واسحب بعديها = سحب");
        }
      } catch(e){}
    }, 600);
  }

  function padMove(ev){
    if(!padActive){ return; }
    if(ev.cancelable){ ev.preventDefault(); }
    var p = pointOf(ev);
    if(Math.abs(p.x - padFromX) > TAP_SLOP || Math.abs(p.y - padFromY) > TAP_SLOP){
      if(!padMoved){
        if(padLong){ padDragStart(); }
        else if(padHoldTimer){
          /* اتحرك قبل الضغطة الطويلة: حركة عادية مش سحب */
          window.clearTimeout(padHoldTimer);
          padHoldTimer = null;
        }
      }
      padMoved = true;
    }
    /* حركة اللوحة في محاور الشاشة اللي هو شايفها: مفيش أي دوران ولا ميل الفون بيدخل هنا */
    var pdx = p.x - lastX, pdy = p.y - lastY;
    var sa = stageRot();
    if(sa === 90){ var tx = pdx; pdx = pdy; pdy = -tx; }
    else if(sa === -90){ var ty = pdx; pdx = -pdy; pdy = ty; }
    else if(sa === 180){ pdx = -pdx; pdy = -pdy; }
    /* نفس قاعدة ماوس الهواء: الجاذبية بتقول الفون متمسك إزاي، فبنلف الحركة
       بنفس الزاوية. فوق يفضل فوق مهما كان الميل. */
    if(padPhiSet){
      var cp = Math.cos(padPhiVal), sp = Math.sin(padPhiVal);
      var rx = pdx * cp + pdy * sp;
      var ry = -pdx * sp + pdy * cp;
      pdx = rx; pdy = ry;
    }
    accX += pdx * GAIN * padBoost;
    accY += pdy * GAIN * padBoost;
    lastX = p.x; lastY = p.y;

    var lim = Math.max(8, padR - 30);
    var ox = p.x - padCX, oy = p.y - padCY;
    if(ox > lim){ ox = lim; } else if(ox < -lim){ ox = -lim; }
    if(oy > lim){ oy = lim; } else if(oy < -lim){ oy = -lim; }
    ballEl.style.transform = "translate(" + ox + "px," + oy + "px)";

    var now = Date.now();
    if(wsReady){ flushPad(); }
    else if(now - lastFlush >= 16){ lastFlush = now; flushPad(); }
  }

  /* مكان الماوس على الكمبيوتر بنسبة 0..1، وطلب واحد بس في الطريق */
  var sw = 0, sh = 0, vx = 0, vy = 0, vPos = false;
  var moveBusy = false, moveDirty = false;

  function applyScreenSize(j){
    if(!j){ return; }
    if(j.sw > 0 && j.sh > 0){
      sw = j.sw; sh = j.sh;
      if(!vPos){ vx = sw / 2; vy = sh / 2; vPos = true; }
    }
  }

  /* ---------------- WebSocket (ماوس + شاشة) ---------------- */
  var ws = null, wsReady = false, wsTries = 0;

  function wsUrl(){
    var proto = (location.protocol === "https:") ? "wss:" : "ws:";
    var port = parseInt(location.port || "8765", 10) + 2;
    return proto + "//" + location.hostname + ":" + port + "/ws?pin=" +
           encodeURIComponent(PIN);
  }

  function wsConnect(){
    if(ws || !PIN){ return; }
    try { ws = new WebSocket(wsUrl()); } catch(e){ ws = null; return; }
    ws.binaryType = "arraybuffer";
    ws.onopen = function(){
      wsReady = true;
      wsTries = 0;
      if(current === "screen"){ screenStart(); }
    };
    ws.onclose = function(){
      wsReady = false;
      ws = null;
      if(wsTries++ < 20){ window.setTimeout(wsConnect, 3000); }
    };
    ws.onerror = function(){ wsReady = false; };
    ws.onmessage = function(ev){ onWsMessage(ev); };
  }

  function wsSendBin(kind, x, y){
    if(!wsReady || !ws){ return false; }
    try {
      var buf = new ArrayBuffer(5);
      var dv = new DataView(buf);
      dv.setUint8(0, kind);
      dv.setUint16(1, Math.round(x * 65535));
      dv.setUint16(3, Math.round(y * 65535));
      ws.send(buf);
      return true;
    } catch(e){ return false; }
  }

  function wsSendText(obj){
    if(!wsReady || !ws){ return false; }
    try { ws.send(JSON.stringify(obj)); return true; } catch(e){ return false; }
  }

  /* ---------------- الشاشة ---------------- */
  var scW = 1080, scFps = 20, scCount = 0, scTick = 0, scUrl = null, scOn = false;
  var scImg = document.getElementById("scimg");
  var scFpsEl = document.getElementById("scfps");
  try {
    var _sq = localStorage.getItem("pcctl_screenq");
    if(_sq === "low"){ scW = 720; scFps = 10; }
    else if(_sq === "high"){ scW = 1280; scFps = 28; }
  } catch(e){}

  var scLastFrame = 0, scRestartAt = 0;

  function onWsMessage(ev){
    if(typeof ev.data === "string"){ return; }
    var buf = ev.data;
    var bytes = new Uint8Array(buf);
    if(!bytes.length){ return; }
    if(bytes[0] === 0x11){
      var body = bytes.subarray(1);
      var mime = (body[0] === 0x89) ? "image/png" : "image/jpeg";
      var blob = new Blob([body], {type: mime});
      var url = URL.createObjectURL(blob);
      var old = scUrl;
      scUrl = url;
      if(scImg){
        scImg.onload = function(){ if(old){ URL.revokeObjectURL(old); } };
        scImg.src = url;
      }
      scCount++;
      scLastFrame = Date.now();
    }
  }

  var wsFrames = null, wsFramesReady = false;

  function framesConnect(){
    if(wsFrames || !PIN){ return; }
    try { wsFrames = new WebSocket(wsUrl()); } catch(e){ wsFrames = null; return; }
    wsFrames.binaryType = "arraybuffer";
    wsFrames.onopen = function(){
      wsFramesReady = true;
      if(scOn){ wsFrames.send(JSON.stringify({t: "screen", on: true, w: scW, fps: scFps})); }
    };
    wsFrames.onmessage = onWsMessage;
    wsFrames.onclose = function(){
      wsFramesReady = false;
      wsFrames = null;
      /* لو سوكت الصور قفل، بنكمل على سوكت التحكم عشان الصورة متقفش */
      if(scOn && wsReady){ wsSendText({t: "screen", on: true, w: scW, fps: scFps}); }
    };
    wsFrames.onerror = function(){ wsFramesReady = false; };
  }

  function framesClose(){
    if(wsFrames){
      try { wsFrames.send(JSON.stringify({t: "screen", on: false})); } catch(e){}
      try { wsFrames.close(); } catch(e){}
    }
    wsFrames = null;
    wsFramesReady = false;
  }


  /* الصورة بتقف لو الاتصال مات والسوكت فضل مفتوح، أو لو كروم قطع
     الاتصالات لما الفون خرج من الصفحة. بنعيد التشغيل لوحدنا. */
  function scRestart(){
    scRestartAt = Date.now();
    scLastFrame = Date.now();
    try { framesClose(); } catch(e){}
    framesConnect();
    if(wsReady){ wsSendText({t: "screen", on: true, w: scW, fps: scFps}); }
    else { try { wsConnect(); } catch(e){} }
  }

  function scWatchdog(){
    if(!scOn || !PIN){ return; }
    var now = Date.now();
    if(!scLastFrame){ scLastFrame = now; return; }
    if(now - scLastFrame < 3000){ return; }
    if(now - scRestartAt < 4000){ return; }
    scRestart();
    if(scFpsEl){ scFpsEl.textContent = "بعيد التشغيل"; }
  }
  window.setInterval(scWatchdog, 1500);

  document.addEventListener("visibilitychange", function(){
    if(document.hidden){ return; }
    if(!wsReady){ try { wsConnect(); } catch(e){} }
    if(scOn){ scRestart(); }
  });
  window.addEventListener("pageshow", function(){
    if(!wsReady){ try { wsConnect(); } catch(e){} }
    if(scOn){ scRestart(); }
  });
  window.addEventListener("online", function(){
    if(!wsReady){ try { wsConnect(); } catch(e){} }
    if(scOn){ scRestart(); }
  });

  function screenStart(){
    if(!PIN){ return; }
    if(!wsReady){ wsConnect(); }
    scOn = true;
    scLastFrame = Date.now();
    scRestartAt = 0;
    framesConnect();
    if(wsFramesReady){
      wsFrames.send(JSON.stringify({t: "screen", on: true, w: scW, fps: scFps}));
    }
    if(!scTick){
      scTick = window.setInterval(function(){
        if(scFpsEl){ scFpsEl.textContent = scCount + " fps"; }
        scCount = 0;
      }, 2000);
    }
  }

  function screenStop(){
    scOn = false;
    framesClose();
    if(scTick){ window.clearInterval(scTick); scTick = 0; }
    if(scFpsEl){ scFpsEl.textContent = "-- fps"; }
  }

  /* تكبير بإصبعين + سحب + كليك - على أحداث اللمس نفسها */
  var scZoom = 1, scTx = 0, scTy = 0;
  var scPinch = null, scTap = null, scLast = null, scMoved = false, scLastMove = 0;

  function scApply(){
    if(!scImg){ return; }
    scImg.style.transform = "translate(" + scTx + "px," + scTy + "px) scale(" + scZoom + ")";
  }

  /* ---------- الحساب مع دوران الشاشة ----------
     الصفحة كلها بتتدوّر 90 درجة على الفون الطولي، فإحداثيات اللمس على
     الشاشة مش هي إحداثيات الصفحة. بنشيل الدوران الأول، وبعد كده نحسب. */

  function offsetIn(el, root){
    var x = 0, y = 0, n = el;
    while(n && n !== root){
      x += n.offsetLeft || 0;
      y += n.offsetTop || 0;
      n = n.offsetParent;
    }
    return {x: x, y: y};
  }

  function appMatrix(){
    var app = document.getElementById("app");
    if(!app){ return {a: 1, b: 0, c: 0, d: 1, e: 0, f: 0}; }
    var tr = "";
    try { tr = window.getComputedStyle(app).transform || ""; } catch(err){}
    var at = tr.indexOf("matrix(");
    if(at < 0 || tr.charAt(tr.length - 1) !== ")"){ return {a: 1, b: 0, c: 0, d: 1, e: 0, f: 0}; }
    var v = tr.slice(at + 7, tr.length - 1).split(",");
    var o = {a: parseFloat(v[0]), b: parseFloat(v[1]), c: parseFloat(v[2]),
             d: parseFloat(v[3]), e: parseFloat(v[4] || 0),
             f: parseFloat(v[5] || 0)};
    if(isNaN(o.a) || isNaN(o.b) || isNaN(o.c) || isNaN(o.d)){
      return {a: 1, b: 0, c: 0, d: 1, e: 0, f: 0};
    }
    return o;
  }

  /* نقطة على شاشة الفون -> إحداثيات جوّه الصفحة بعد ما نشيل الدوران */
  function scLocal(cx, cy){
    var m = appMatrix();
    var det = m.a * m.d - m.b * m.c;
    if(!det){ return {x: cx, y: cy}; }
    var px = cx - m.e, py = cy - m.f;
    return {x: (m.d * px - m.c * py) / det,
            y: (-m.b * px + m.a * py) / det};
  }

  /* حركة الإصبع على الشاشة -> حركة في اتجاه الصورة نفسها */
  function scDelta(dx, dy){
    var m = appMatrix();
    var det = m.a * m.d - m.b * m.c;
    if(!det){ return {x: dx, y: dy}; }
    return {x: (m.d * dx - m.c * dy) / det,
            y: (-m.b * dx + m.a * dy) / det};
  }

  function scBox(){
    if(!scImg){ return {left: 0, top: 0, w: 1, h: 1}; }
    var o = offsetIn(scImg, document.getElementById("app"));
    var w = scImg.offsetWidth || 1, h = scImg.offsetHeight || 1;
    return {left: o.x + scTx, top: o.y + scTy, w: w * scZoom, h: h * scZoom};
  }

  function scClampPan(){
    if(!scImg){ return; }
    var w = scImg.offsetWidth || 1, h = scImg.offsetHeight || 1;
    var minX = w - w * scZoom, minY = h - h * scZoom;
    if(scTx > 0){ scTx = 0; } else if(scTx < minX){ scTx = minX; }
    if(scTy > 0){ scTy = 0; } else if(scTy < minY){ scTy = minY; }
  }

  /* نقطة اللمس -> إحداثيات الصورة 0..1 (بتشتغل مع التكبير والدوران) */
  function scPoint(cx, cy){
    if(!scImg){ return null; }
    var b = scBox();
    var p = scLocal(cx, cy);
    var nw = scImg.naturalWidth || b.w, nh = scImg.naturalHeight || b.h;
    if(!b.w || !b.h || !nw || !nh){ return null; }
    var k = Math.min(b.w / nw, b.h / nh);
    var dw = nw * k, dh = nh * k;
    var offX = b.left + (b.w - dw) / 2;
    var offY = b.top + (b.h - dh) / 2;
    var x = (p.x - offX) / dw, y = (p.y - offY) / dh;
    if(x < 0){ x = 0; } else if(x > 1){ x = 1; }
    if(y < 0){ y = 0; } else if(y > 1){ y = 1; }
    return {x: x, y: y};
  }

  /* ضغط زرار الماوس من غير حركة: بيتقفل بـ scUp */
  function scDown(x, y){
    if(!wsSendBin(4, x, y)){
      post({cmd: "drag_start", ax: x, ay: y}, "", true);
    }
  }

  function scUp(x, y){
    if(!wsSendBin(5, x, y)){
      post({cmd: "drag_end", ax: x, ay: y}, "", true);
    }
  }

  function scClick(x, y){
    if(!wsSendBin(2, x, y)){
      post({cmd: "move", ax: x, ay: y}, "", true, function(){
        post({cmd: "click", button: "left", count: 1}, "دوس", true);
      });
    }
  }

  function scRight(x, y){
    if(!wsSendBin(3, x, y)){
      post({cmd: "move", ax: x, ay: y}, "", true, function(){
        post({cmd: "click", button: "right", count: 1}, "كليك يمين", true);
      });
    }
  }

  function scMoveTo(x, y){
    if(sw > 0 && sh > 0){ vx = x * sw; vy = y * sh; }
    if(!wsSendBin(1, x, y)){ queueMove(); }
  }

  function scDist(a, b){
    var dx = a.clientX - b.clientX, dy = a.clientY - b.clientY;
    return Math.sqrt(dx * dx + dy * dy) || 1;
  }

  function scPinchStart(ev){
    if(!ev.touches || ev.touches.length < 2){ return; }
    var a = ev.touches[0], b = ev.touches[1];
    var mp = scLocal((a.clientX + b.clientX) / 2, (a.clientY + b.clientY) / 2);
    scPinch = {d: scDist(a, b), z: scZoom, tx: scTx, ty: scTy,
               mx: mp.x, my: mp.y,
               left: scBox().left, top: scBox().top};
    scTap = null; scMoved = true;
  }

  function scPinchMove(ev){
    if(!scPinch){ scPinchStart(ev); }
    if(!scPinch){ return; }
    var a = ev.touches[0], b = ev.touches[1];
    var d = scDist(a, b);
    var mp = scLocal((a.clientX + b.clientX) / 2, (a.clientY + b.clientY) / 2);
    var mx = mp.x, my = mp.y;
    var z = scPinch.z * (d / scPinch.d);
    if(z < 1){ z = 1; } else if(z > 6){ z = 6; }
    /* النقطة اللي بين الصوابع تفضل ثابتة */
    var cx = (scPinch.mx - scPinch.left - scPinch.tx) / scPinch.z;
    var cy = (scPinch.my - scPinch.top - scPinch.ty) / scPinch.z;
    scZoom = z;
    scTx = (mx - scPinch.left) - cx * z;
    scTy = (my - scPinch.top) - cy * z;
    scClampPan();
    scApply();
  }

  if(scImg){
    var wrap = scImg.parentNode;

    var scTwo = null, scDrag = false, scLong = false, scStartPt = null;
    var scHoldTimer = null, scHinted = false;

    function scCancelHold(){
      if(scHoldTimer){ window.clearTimeout(scHoldTimer); scHoldTimer = null; }
    }

    function scHint(){
      if(scHinted){ return; }
      scHinted = true;
      try {
        if(localStorage.getItem("pcctl_ghint") === "1"){ return; }
        localStorage.setItem("pcctl_ghint", "1");
      } catch(e){}
      say("ضغطة طويلة = كليك يمين، واسحب بعديها = سحب");
    }

    function scArm(){
      scLong = true;
      if(scTap){ armFlash(scTap.x, scTap.y); }
      scHint();
    }

    function scDragStart(){
      if(scDrag || !scStartPt){ return; }
      scDrag = true;
      scDown(scStartPt.x, scStartPt.y);
    }

    function scDragStop(){
      if(!scDrag){ return; }
      scDrag = false;
      var p = scLast ? scPoint(scLast.x, scLast.y) : null;
      if(p){ scUp(p.x, p.y); }
    }

    function tStart(ev){
      if(ev.touches && ev.touches.length >= 2){
        scCancelHold();
        if(scDrag){ scDragStop(); }
        scLong = false;
        scTwo = {x1: ev.touches[0].clientX, y1: ev.touches[0].clientY,
                 x2: ev.touches[1].clientX, y2: ev.touches[1].clientY,
                 t: Date.now(), moved: false};
        scPinchStart(ev);
      } else if(ev.touches && ev.touches.length === 1){
        var t = ev.touches[0];
        scTap = {x: t.clientX, y: t.clientY, t: Date.now()};
        scLast = {x: t.clientX, y: t.clientY};
        scMoved = false;
        scLong = false;
        scPinch = null;
        scStartPt = scPoint(t.clientX, t.clientY);
        scCancelHold();
        scHoldTimer = window.setTimeout(function(){
          scHoldTimer = null;
          if(!scMoved){ scArm(); }
        }, 600);
      }
      if(ev.cancelable){ ev.preventDefault(); }
    }

    function tMove(ev){
      if(ev.touches && ev.touches.length >= 2){
        if(ev.cancelable){ ev.preventDefault(); }
        if(scTwo && !scTwo.moved){
          var a2 = ev.touches[0], b2 = ev.touches[1];
          if(Math.abs(a2.clientX - scTwo.x1) > 14 ||
             Math.abs(a2.clientY - scTwo.y1) > 14 ||
             Math.abs(b2.clientX - scTwo.x2) > 14 ||
             Math.abs(b2.clientY - scTwo.y2) > 14){
            scTwo.moved = true;
          } else {
            return;
          }
        }
        scPinchMove(ev);
        return;
      }
      if(!ev.touches || ev.touches.length !== 1){ return; }
      var t = ev.touches[0];
      if(!scMoved && scTap &&
         (Math.abs(t.clientX - scTap.x) > 6 ||
          Math.abs(t.clientY - scTap.y) > 6)){
        scMoved = true;
        if(scLong){ scDragStart(); } else { scCancelHold(); }
      }
      if(scDrag){
        var nowT = Date.now();
        if(nowT - scLastMove > 35){
          scLastMove = nowT;
          var ptT = scPoint(t.clientX, t.clientY);
          if(ptT){ scMoveTo(ptT.x, ptT.y); }
        }
        scLast = {x: t.clientX, y: t.clientY};
        if(ev.cancelable){ ev.preventDefault(); }
        return;
      }
      if(scMoved){
        var now2 = Date.now();
        if(now2 - scLastMove > 45){
          scLastMove = now2;
          var pt = scPoint(t.clientX, t.clientY);
          if(pt){ scMoveTo(pt.x, pt.y); }
        }
      }
      scLast = {x: t.clientX, y: t.clientY};
      if(ev.cancelable){ ev.preventDefault(); }
    }

    function tEnd(ev){
      var left = ev.touches ? ev.touches.length : 0;
      if(left < 2){ scPinch = null; }
      if(left === 0){
        scCancelHold();
        if(scDrag){
          scDragStop();
          scTap = null; scLast = null; scMoved = false; scLong = false;
          return;
        }
        if(scTwo){
          var two = scTwo;
          scTwo = null;
          if(!two.moved && Date.now() - two.t < 450){
            var mp = scPoint((two.x1 + two.x2) / 2, (two.y1 + two.y2) / 2);
            if(mp){ scRight(mp.x, mp.y); }
          }
        } else if(scLong && !scMoved && scTap){
          var ptL = scPoint(scTap.x, scTap.y);
          if(ptL){ scRight(ptL.x, ptL.y); }
        } else if(scTap && !scMoved && Date.now() - scTap.t < 600){
          var pt = scPoint(scTap.x, scTap.y);
          if(pt){ scClick(pt.x, pt.y); }
        }
        scTap = null; scLast = null; scMoved = false; scLong = false;
      }
    }

    wrap.addEventListener("touchstart", tStart, {passive:false});
    wrap.addEventListener("touchmove", tMove, {passive:false});
    wrap.addEventListener("touchend", tEnd);
    wrap.addEventListener("touchcancel", tEnd);

    /* ماوس الكمبيوتر للتجربة بس */
    var mDown = false;
    wrap.addEventListener("pointerdown", function(ev){
      if(ev.pointerType !== "mouse" || ev.button !== 0){ return; }
      mDown = true;
      scTap = {x: ev.clientX, y: ev.clientY, t: Date.now()};
      scMoved = false;
    });
    wrap.addEventListener("pointermove", function(ev){
      if(ev.pointerType !== "mouse" || !mDown){ return; }
      if(scTap && (Math.abs(ev.clientX - scTap.x) > 8 ||
                   Math.abs(ev.clientY - scTap.y) > 8)){ scMoved = true; }
      if(scMoved){
        var pt = scPoint(ev.clientX, ev.clientY);
        if(pt){ scMoveTo(pt.x, pt.y); }
      }
    });
    wrap.addEventListener("pointerup", function(ev){
      if(ev.pointerType !== "mouse" || !mDown){ return; }
      mDown = false;
      if(scTap && !scMoved){
        var pt = scPoint(ev.clientX, ev.clientY);
        if(pt){ scClick(pt.x, pt.y); }
      }
      scTap = null; scMoved = false;
    });
  }

  (function(){
    var low = document.getElementById("scLow");
    var mid = document.getElementById("scMid");
    var high = document.getElementById("scHigh");
    var fit = document.getElementById("scFit");
    var exit = document.getElementById("scExit");
    function pick(which){
      if(which === "low"){ scW = 720; scFps = 10; }
      else if(which === "high"){ scW = 1280; scFps = 28; }
      else { scW = 1080; scFps = 20; }
      if(low){ low.className = (which === "low") ? "on" : ""; }
      if(mid){ mid.className = (which === "mid") ? "on" : ""; }
      if(high){ high.className = (which === "high") ? "on" : ""; }
      try { localStorage.setItem("pcctl_screenq", which); } catch(e){}
      if(scOn){ screenStop(); screenStart(); }
      say(which === "low" ? "خفيف" : (which === "high" ? "سريع" : "متوسط"));
    }
    if(low){ low.addEventListener("click", function(){ pick("low"); }); }
    if(mid){ mid.addEventListener("click", function(){ pick("mid"); }); }
    if(high){ high.addEventListener("click", function(){ pick("high"); }); }
    try {
      var _q = localStorage.getItem("pcctl_screenq");
      if(_q === "low" || _q === "high"){ pick(_q); }
    } catch(e){}

    /* ملء الشاشة: الصورة تغطي الشاشة كلها (بتقص الحواف شوية) */
    var scFill = false;
    try { scFill = (localStorage.getItem("pcctl_scfit") === "fill"); } catch(e){}
    function paintFit(){
      if(!scImg){ return; }
      scImg.style.objectFit = scFill ? "cover" : "contain";
      if(fit){ fit.className = scFill ? "on" : ""; }
    }
    if(fit){ fit.addEventListener("click", function(){
      scFill = !scFill;
      try { localStorage.setItem("pcctl_scfit", scFill ? "fill" : "fit"); } catch(e){}
      scZoom = 1; scTx = 0; scTy = 0; scApply();
      paintFit();
      say(scFill ? "الصورة بتغطي الشاشة كلها" : "الصورة كاملة بالحواف");
    }); }
    paintFit();

    if(exit){ exit.addEventListener("click", function(){
      showTab("mouse");
    }); }
  })();

  /* ---------------- 4) ماوس الهواء ----------------
     الفون نايم على الطرابيزة والشاشة لفوق:
       ترفع الناحية البعيدة (فوق)  -> المؤشر يطلع
       تنزلها                     -> المؤشر ينزل
       ترفع الناحية اليمين        -> المؤشر يمين
       ترفع الناحية الشمال        -> المؤشر شمال
     مفيش عكس في أي اتجاه.
     beta  بيزيد لما الناحية البعيدة تترفع  -> vy يقل (فوق)
     gamma بيقل  لما الناحية اليمين تترفع   -> vx يزيد (يمين) */
  var airOn = false, airLast = null, airSensEl = document.getElementById("airSens");
  var airDiagEl = document.getElementById("airDiag");
  var airStat = {n: 0, b: 0, g: 0, dx: 0, dy: 0, last: 0, err: ""};

  /* مستقبل دائم للقراءة بس - بيشتغل حتى لو ماوس الهواء مقفول،
     عشان نعرف الحساس بيوصل قراءات ولا لأ. */
  function airDiagPaint(){
    if(!airDiagEl){ return; }
    var now = Date.now();
    var alive = airStat.last && (now - airStat.last < 1200);
    var lines = [];
    lines.push("sensor events: " + airStat.n +
               (alive ? "  (arriving)" : "  (none in last 1.2s)"));
    lines.push("beta " + airStat.b.toFixed(1) + "   gamma " + airStat.g.toFixed(1));
    lines.push("dx " + airStat.dx.toFixed(2) + "   dy " + airStat.dy.toFixed(2));
    lines.push("air " + (airOn ? "ON" : "off") +
               "   inv " + (airInv.x ? "X" : "-") + (airInv.y ? "Y" : "-"));
    if(airStat.err){ lines.push("err: " + airStat.err); }
    airDiagEl.textContent = lines.join(String.fromCharCode(10));
  }
  try {
    window.addEventListener("deviceorientation", function(ev){
      airStat.n++;
      airStat.b = (ev.beta === null || ev.beta === undefined) ? 0 : ev.beta;
      airStat.g = (ev.gamma === null || ev.gamma === undefined) ? 0 : ev.gamma;
      airStat.last = Date.now();
      var now2 = Date.now();
      if(current === "mouse" && PIN && (now2 - (airStat.sent || 0)) > 250){
        airStat.sent = now2;
        post({cmd: "sensor", b: Math.round(airStat.b * 10) / 10,
              g: Math.round(airStat.g * 10) / 10}, "", true);
      }
    }, true);
  } catch(e){
    airStat.err = "no deviceorientation support";
  }
  window.setInterval(airDiagPaint, 400);
  /* زي الماوس الحقيقي: تدفع الفون لقدام -> المؤشر فوق، ترفع ناحية اليمين -> يمين.
     airInv بيعكس محور لوحده لو حس إنه مقلوب. */
  var airInv = {x: false, y: false};
  try {
    var _ai = localStorage.getItem("pcctl_airinv");
    if(_ai === "x"){ airInv.x = true; }
    else if(_ai === "y"){ airInv.y = true; }
    else if(_ai === "xy"){ airInv.x = true; airInv.y = true; }
  } catch(e){}
  function airSaveInv(){
    try { localStorage.setItem("pcctl_airinv",
      (airInv.x ? "x" : "") + (airInv.y ? "y" : "")); } catch(e){}
  }

  /* حساسية الماوس: رقم السلايدر × 11 بكسل لكل درجة لف. */
  function airSens(){
    var v = airSensEl ? (parseInt(airSensEl.value, 10) || 6) : 6;
    if(v < 1){ v = 1; } else if(v > 10){ v = 10; }
    return v * 2.2;
  }

  function airZero(){ airLast = null; airPhiSet = false; }

  /* الاتجاه لازم يتبع اللي هو شايفه مهما كان ميل الفون.
     بنحسب زاوية الدوران في مستوى الشاشة من اتجاه الجاذبية نفسها،
     فبتشتغل على 30 و 90 و 180 و 360 درجة. */
  var airPhiVal = 0, airPhiSet = false;

  function airPhi(b, g){
    var br = b * Math.PI / 180, gr = g * Math.PI / 180;
    var gx = -Math.cos(br) * Math.sin(gr);
    var gy = -Math.sin(br);
    if(Math.sqrt(gx * gx + gy * gy) < 0.35){ return airPhiVal; }
    var p = Math.atan2(gx, -gy);
    if(!airPhiSet){ airPhiVal = p; airPhiSet = true; return airPhiVal; }
    var d = p - airPhiVal;
    while(d > Math.PI){ d -= 2 * Math.PI; }
    while(d < -Math.PI){ d += 2 * Math.PI; }
    airPhiVal += d * 0.3;
    return airPhiVal;
  }

  function airHandler(ev){
    if(!airOn){ return; }
    /* إيده على اللوحة = اللوحة هي اللي بتحرك، مفيش ماوس هواء بيزحزح المؤشر في نفس الوقت */
    if(padActive || padDragging){ return; }
    if(ev.gamma === null || ev.beta === null){ return; }
    var b = ev.beta, g = ev.gamma;
    /* قريب من الوضع الرأسي الأرقام بتتلخبط، بنسيبها ونبدأ من جديد */
    if(Math.abs(b) > 80){ airLast = null; return; }
    if(!airLast){ airLast = {g: g, b: b}; return; }
    var db = b - airLast.b;
    var dg = g - airLast.g;
    airLast = {g: g, b: b};
    /* نقلة كبيرة = لف الفون بسرعة، مش تحكم */
    if(Math.abs(db) > 20 || Math.abs(dg) > 20){ return; }
    if(Math.abs(db) < 0.04 && Math.abs(dg) < 0.04){ return; }
    var k = airSens();
    var sx = airInv.x ? -1 : 1, sy = airInv.y ? -1 : 1;
    /* cos(beta) عشان الميل الشديد ما يبطّأش الحركة الأفقية ولا يخلط المحاور */
    var flat = Math.cos(b * Math.PI / 180);
    if(flat < 0.25){ flat = 0.25; }
    var phi = airPhi(b, g);
    var cs = Math.cos(phi), sn = Math.sin(phi);
    var dgs = dg / flat, dbs = db / flat;
    var mv = {x: dgs * cs + dbs * sn, y: -dgs * sn + dbs * cs};
    vx += sx * mv.x * k * 5;
    vy += sy * mv.y * k * 5;
    airStat.dx = sx * mv.x;
    airStat.dy = sy * mv.y;
    if(sw > 0 && sh > 0){
      if(vx < 0){ vx = 0; } else if(vx > sw){ vx = sw; }
      if(vy < 0){ vy = 0; } else if(vy > sh){ vy = sh; }
      if(!wsSendBin(1, vx / sw, vy / sh)){ queueMove(); }
    }
  }

  function airListen(){
    airOn = true;
    airLast = null;
    window.addEventListener("deviceorientation", airHandler);
    airDiagPaint();
    say("ماوس الهواء شغال. ارفع الناحية اللي عايز المؤشر يروح ناحيتها.");
    window.setTimeout(function(){
      if(airOn && !airStat.last){
        say("مفيش قراءات من حساس الفون. لازم لينك https وتسمح للحساس.");
      }
    }, 1800);
  }

  function airStart(){
    if(airOn){ return; }
    if(typeof DeviceOrientationEvent === "undefined"){
      airStat.err = "DeviceOrientationEvent undefined";
      airDiagPaint();
      say("الفون ده مش بيدعم الحساس. جرّب من لينك https.");
      return;
    }
    /* كروم على أندرويد مش محتاج إذن، لكن بعض المتصفحات بتحتاجه
       ولازم يتطلب من دوسة إصبع حقيقية. */
    if(typeof DeviceOrientationEvent.requestPermission === "function"){
      try {
        DeviceOrientationEvent.requestPermission().then(function(r){
          if(r === "granted"){ airListen(); }
          else { airStat.err = "permission " + r; airDiagPaint();
                 say("لازم تسمح للحساس من المتصفح."); }
        }).catch(function(err){
          airStat.err = "permission error: " + (err && err.name);
          airDiagPaint();
          say("مش قادر أطلب إذن الحساس.");
        });
        return;
      } catch(e){
        airStat.err = "permission threw";
        airDiagPaint();
      }
    }
    airListen();
  }

  function airStop(){
    if(!airOn){ return; }
    airOn = false;
    window.removeEventListener("deviceorientation", airHandler);
  }

  (function(){
    var b = document.getElementById("airBtn");
    var z = document.getElementById("airZero");
    if(b){ b.addEventListener("click", function(){
      if(airOn){ airStop(); b.className = ""; say("ماوس الهواء وقف"); }
      else { airStart(); b.className = "on"; }
    }); }
    if(z){ z.addEventListener("click", function(){
      airZero();
      say("اتصفّر");
    }); }
    var tp = document.getElementById("tpBtn");
    try {
      if(localStorage.getItem("pcctl_trackpad") === "1"){ padBoost = 2; }
    } catch(e){}
    function paintTp(){ if(tp){ tp.className = (padBoost > 1) ? "on" : ""; } }
    if(tp){ tp.addEventListener("click", function(){
      padBoost = (padBoost > 1) ? 1 : 2;
      try { localStorage.setItem("pcctl_trackpad", padBoost > 1 ? "1" : "0"); } catch(e){}
      paintTp();
      say(padBoost > 1
          ? "تراك باد شغال: اسحب صباعك على اللوحة، والمؤشر يتحرك معاه، والدوسة كليك"
          : "التراك باد اتقفل، رجعنا للحركة العادية");
    }); }
    paintTp();

    var iy = document.getElementById("airInvY");
    var ix = document.getElementById("airInvX");
    function paintInv(){
      if(iy){ iy.className = airInv.y ? "on" : ""; }
      if(ix){ ix.className = airInv.x ? "on" : ""; }
    }
    if(iy){ iy.addEventListener("click", function(){
      airInv.y = !airInv.y; airSaveInv(); paintInv(); airZero();
      say(airInv.y ? "فوق وتحت اتعكس" : "فوق وتحت رجع طبيعي");
    }); }
    if(ix){ ix.addEventListener("click", function(){
      airInv.x = !airInv.x; airSaveInv(); paintInv(); airZero();
      say(airInv.x ? "يمين وشمال اتعكس" : "يمين وشمال رجع طبيعي");
    }); }
    paintInv();
  })();

  /* سقف صارم: 60 طلب في الثانية بالكتير من الصفحة كلها */
  var reqStamps = [], REQ_MAX = 60;

  function allowReq(){
    var now = Date.now();
    while(reqStamps.length && now - reqStamps[0] > 1000){ reqStamps.shift(); }
    if(reqStamps.length >= REQ_MAX){ return false; }
    reqStamps.push(now);
    return true;
  }

  function queueMove(){
    if(!vPos || sw <= 0 || sh <= 0){ return; }
    if(moveBusy){ moveDirty = true; return; }
    if(!allowReq()){ moveDirty = true; return; }
    moveBusy = true;
    moveDirty = false;
    fetch("/api/do", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({cmd: "move", ax: vx / sw, ay: vy / sh, pin: PIN}),
      cache: "no-store"
    }).then(function(r){ return r.json(); }).then(function(j){
      moveBusy = false;
      if(j && j.ok === false && j.auth){ showGate("الرقم مش مظبوط."); return; }
      if(moveDirty){ queueMove(); }
    }).catch(function(){
      moveBusy = false;
      netFail();
    });
  }

  function flushPad(){
    if(!vPos){ return; }
    vx += accX; vy += accY;
    accX = 0; accY = 0;
    if(vx < 0){ vx = 0; } else if(vx > sw){ vx = sw; }
    if(vy < 0){ vy = 0; } else if(vy > sh){ vy = sh; }
    if(sw > 0 && sh > 0 && wsSendBin(1, vx / sw, vy / sh)){ return; }
    queueMove();
  }

  function padEnd(){
    if(padHoldTimer){ window.clearTimeout(padHoldTimer); padHoldTimer = null; }
    if(!padActive){
      if(padDragging){ padDragEnd(); }
      padLong = false;
      return;
    }
    padActive = false;
    flushPad();
    ballEl.className = "";
    ballEl.style.transform = "";
    if(padDragging){
      padDragEnd();
      padLong = false;
      return;
    }
    if(!padMoved){
      if(padLong){
        post({cmd:"click", button:"right", count:1}, "كليك يمين");
      } else {
        post({cmd:"click", button:"left", count:1}, "دوس");
      }
    }
    padLong = false;
  }


  /* إصبعين دوسة واحدة = كليك يمين. لو اتحركوا يبقى سحب عادي مش كليك. */
  var padTwo = null;

  function padTouchStart(ev){
    if(ev.touches && ev.touches.length >= 2){
      if(ev.cancelable){ ev.preventDefault(); }
      padTwo = {x1: ev.touches[0].clientX, y1: ev.touches[0].clientY,
                x2: ev.touches[1].clientX, y2: ev.touches[1].clientY,
                t: Date.now(), moved: false};
      padActive = false;
      if(padHoldTimer){ window.clearTimeout(padHoldTimer); padHoldTimer = null; }
      if(padDragging){ padDragEnd(); }
      padLong = false;
      ballEl.className = "";
      ballEl.style.transform = "";
      return;
    }
    padStart(ev);
  }

  function padTouchMove(ev){
    if(padTwo){
      if(ev.cancelable){ ev.preventDefault(); }
      if(ev.touches && ev.touches.length >= 2){
        var a = ev.touches[0], b = ev.touches[1];
        if(Math.abs(a.clientX - padTwo.x1) > 14 ||
           Math.abs(a.clientY - padTwo.y1) > 14 ||
           Math.abs(b.clientX - padTwo.x2) > 14 ||
           Math.abs(b.clientY - padTwo.y2) > 14){
          padTwo.moved = true;
        }
      }
      return;
    }
    padMove(ev);
  }

  function padTouchEnd(ev){
    var left = ev.touches ? ev.touches.length : 0;
    if(padTwo){
      if(left === 0){
        var two = padTwo;
        padTwo = null;
        if(!two.moved && Date.now() - two.t < 450){
          post({cmd: "click", button: "right", count: 1}, "كليك يمين");
        }
      }
      return;
    }
    padEnd();
  }

  if(TOUCH){
    padEl.addEventListener("touchstart", padTouchStart, {passive:false});
    padEl.addEventListener("touchmove", padTouchMove, {passive:false});
    padEl.addEventListener("touchend", padTouchEnd);
    padEl.addEventListener("touchcancel", padTouchEnd);
  } else {
    padEl.addEventListener("mousedown", padStart);
    window.addEventListener("mousemove", padMove);
    window.addEventListener("mouseup", padEnd);
  }

  /* ---------------- mouse wheel ---------------- */

  var wheelEl = document.getElementById("wheel");
  var wKnurl = wheelEl.querySelector(".wknurl");
  var wUpEl = wheelEl.querySelector(".warrow.up");
  var wDnEl = wheelEl.querySelector(".warrow.dn");
  var wActive = false, wLastY = 0, wAcc = 0, wFlush = 0;
  var wRot = 0, wGlowT = null;
  var WPER = 5;          /* المسافة بين خطين في العجلة (بكسل) */

  function wPaint(){
    var off = ((wRot % WPER) + WPER) % WPER;
    wKnurl.style.transform = "translateY(" + off.toFixed(1) + "px)";
  }

  function wFlash(dir){
    wheelEl.className = "wheel live notch";
    wUpEl.className = "warrow up" + (dir > 0 ? " on" : "");
    wDnEl.className = "warrow dn" + (dir < 0 ? " on" : "");
    if(wGlowT){ window.clearTimeout(wGlowT); }
    wGlowT = window.setTimeout(function(){
      wheelEl.className = wActive ? "wheel live" : "wheel";
      wUpEl.className = "warrow up";
      wDnEl.className = "warrow dn";
    }, 110);
  }

  function wStart(ev){
    if(ev.cancelable){ ev.preventDefault(); }
    wActive = true; wAcc = 0; wFlush = 0;
    wLastY = pointOf(ev).y;
    wKnurl.style.transition = "none";
    wheelEl.className = "wheel live";
  }

  function wMove(ev){
    if(!wActive){ return; }
    if(ev.cancelable){ ev.preventDefault(); }
    var y = pointOf(ev).y;
    var dy = wLastY - y;
    wLastY = y;
    wAcc += dy;
    wRot += dy * 1.6;
    wPaint();
    var now = Date.now();
    if(now - wFlush >= 55){ wFlush = now; wFlushScroll(); }
  }

  function wFlushScroll(){
    var notches = Math.trunc(wAcc / 22);
    if(!notches){ return; }
    wAcc -= notches * 22;
    if(notches > 6){ notches = 6; }
    if(notches < -6){ notches = -6; }
    wFlash(notches);
    post({cmd:"scroll", amount: notches}, "", true);
  }

  function wEnd(){
    if(!wActive){ return; }
    wActive = false;
    wFlushScroll();
    wheelEl.className = "wheel";
    wKnurl.style.transition = "transform .22s cubic-bezier(.2,.8,.3,1)";
    wKnurl.style.transform = "translateY(0px)";
    wRot = 0;
  }

  if(TOUCH){
    wheelEl.addEventListener("touchstart", wStart, {passive:false});
    wheelEl.addEventListener("touchmove", wMove, {passive:false});
    wheelEl.addEventListener("touchend", wEnd);
    wheelEl.addEventListener("touchcancel", wEnd);
  } else {
    wheelEl.addEventListener("mousedown", wStart);
    window.addEventListener("mousemove", wMove);
    window.addEventListener("mouseup", wEnd);
  }

  /* ---------------- volume ---------------- */

  var volEl = document.getElementById("vol");
  var volFill = document.getElementById("volfill");
  var volThumb = document.getElementById("volthumb");
  var volNum = document.getElementById("volnum");
  var muteBtn = document.getElementById("muteBtn");
  var volLevel = 50, volMuted = false, volKnown = false;
  var volDragging = false, volPending = null, volSendT = null, volPollT = null;

  function paintVol(){
    var lv = Math.max(0, Math.min(100, volLevel));
    volFill.style.height = lv + "%";
    volThumb.style.bottom = lv + "%";
    volNum.textContent = volKnown ? (lv + "%") : "--";
    muteBtn.className = volMuted ? "mutebtn muted" : "mutebtn";
    muteBtn.setAttribute("aria-label", volMuted ? "الصوت مكتوم" : "الصوت شغال");
  }

  function refreshVolume(){
    if(document.hidden){ return; }
    if(!PIN){ return; }
    fetch("/api/volume?pin=" + encodeURIComponent(PIN), {cache:"no-store"})
      .then(function(r){ return r.json(); })
      .then(function(j){
        if(!j || !j.ok){ return; }
        if(!j.known){ volKnown = false; paintVol(); return; }
        volKnown = true;
        volMuted = !!j.muted;
        if(!volDragging){ volLevel = j.level; }
        paintVol();
      })
      .catch(function(){});
  }

  function startVolPoll(){
    stopVolPoll();
    if(!PIN){ return; }
    refreshVolume();
    volPollT = window.setInterval(refreshVolume, 5000);
  }

  function stopVolPoll(){
    if(volPollT){ window.clearInterval(volPollT); volPollT = null; }
  }

  function sendVolNow(){
    volSendT = null;
    if(volPending === null){ return; }
    var lv = volPending;
    volPending = null;
    post({cmd:"volume_set", level: lv}, "", true);
  }

  function setVolume(level, now){
    level = Math.max(0, Math.min(100, Math.round(level)));
    volLevel = level;
    volKnown = true;
    volPending = level;
    paintVol();
    if(now){ sendVolNow(); return; }
    if(!volSendT){ volSendT = window.setTimeout(sendVolNow, 70); }
  }

  function stepVolume(delta){
    if(volKnown){ setVolume(volLevel + delta, true); }
    else { post({cmd:"volume_step", delta: delta}, "", true); }
  }

  function volLevelFromY(y){
    var r = volEl.getBoundingClientRect();
    if(r.height < 10){ return volLevel; }
    var t = 1 - (y - r.top) / r.height;
    return Math.max(0, Math.min(100, Math.round(t * 100)));
  }

  function volStart(ev){
    if(ev.cancelable){ ev.preventDefault(); }
    volDragging = true;
    setVolume(volLevelFromY(pointOf(ev).y), true);
  }

  function volMove(ev){
    if(!volDragging){ return; }
    if(ev.cancelable){ ev.preventDefault(); }
    var lv = volLevelFromY(pointOf(ev).y);
    if(lv !== volLevel){ setVolume(lv); }
  }

  function volEnd(){
    if(!volDragging){ return; }
    volDragging = false;
    sendVolNow();
    window.setTimeout(refreshVolume, 350);
  }

  if(TOUCH){
    volEl.addEventListener("touchstart", volStart, {passive:false});
    volEl.addEventListener("touchmove", volMove, {passive:false});
    volEl.addEventListener("touchend", volEnd);
    volEl.addEventListener("touchcancel", volEnd);
  } else {
    volEl.addEventListener("mousedown", volStart);
    window.addEventListener("mousemove", volMove);
    window.addEventListener("mouseup", volEnd);
  }

  function bindHold(el, fn){
    var wait = null, rep = null;
    function start(ev){
      if(ev.cancelable){ ev.preventDefault(); }
      fn();
      wait = window.setTimeout(function(){
        rep = window.setInterval(fn, 90);
      }, 380);
    }
    function stop(){
      if(wait){ window.clearTimeout(wait); wait = null; }
      if(rep){ window.clearInterval(rep); rep = null; }
    }
    if(TOUCH){
      el.addEventListener("touchstart", start, {passive:false});
      el.addEventListener("touchend", stop);
      el.addEventListener("touchcancel", stop);
    } else {
      el.addEventListener("mousedown", start);
      el.addEventListener("mouseup", stop);
      el.addEventListener("mouseleave", stop);
    }
  }

  bindHold(document.getElementById("volUp"), function(){ stepVolume(VOL_STEP); });
  bindHold(document.getElementById("volDn"), function(){ stepVolume(-VOL_STEP); });

  muteBtn.addEventListener("click", function(){
    volMuted = !volMuted;
    paintVol();
    post({cmd:"mute_set", muted: volMuted}, "", true);
    window.setTimeout(refreshVolume, 350);
  });

  /* ---------------- swipe between tabs ---------------- */

  var swipe = null, swallowClick = false;

  function inDeadZone(el){
    if(!el || !el.closest){ return false; }
    return !!el.closest("#pad, #vol, #wheel, #kbd, input, textarea, #scimg, .scwrap, .sctop, [data-panel=screen]");
  }

  document.addEventListener("touchstart", function(ev){
    if(ev.touches.length !== 1){ swipe = null; return; }
    /* صفحة الشاشة ماسكة إيماءاتها كلها - مفيش تقليب تابات منها */
    if(current === "screen"){ swipe = null; return; }
    if(inDeadZone(ev.target)){ swipe = null; return; }
    var t = ev.touches[0];
    swipe = {x: t.clientX, y: t.clientY, t: Date.now()};
  }, {passive:true});

  document.addEventListener("touchend", function(ev){
    if(!swipe){ return; }
    var s = swipe;
    swipe = null;
    var t = ev.changedTouches[0];
    if(!t){ return; }
    var dx = t.clientX - s.x, dy = t.clientY - s.y;
    if(Math.abs(dx) < 60 || Math.abs(dy) > 60 || Date.now() - s.t > 800){ return; }
    swallowClick = true;
    window.setTimeout(function(){ swallowClick = false; }, 400);
    var i = TABS.indexOf(current);
    var n = (i + (dx > 0 ? 1 : -1) + TABS.length) % TABS.length;
    showTab(TABS[n]);
    say(TABS[n] === "mouse" ? "الماوس" :
        (TABS[n] === "keys" ? "الكيبورد" :
         (TABS[n] === "voice" ? "الصوت" : "المزيد")));
  }, {passive:true});

  document.addEventListener("click", function(ev){
    if(!swallowClick){ return; }
    swallowClick = false;
    ev.preventDefault();
    ev.stopPropagation();
  }, true);

  /* ---------------- no selection, no long-press menu ---------------- */

  function isField(el){
    if(!el || !el.tagName){ return false; }
    var t = el.tagName;
    return t === "INPUT" || t === "TEXTAREA";
  }

  document.addEventListener("contextmenu", function(ev){
    if(isField(ev.target)){ return; }
    ev.preventDefault();
  });

  document.addEventListener("selectstart", function(ev){
    if(isField(ev.target)){ return; }
    ev.preventDefault();
  });

  document.addEventListener("dragstart", function(ev){ ev.preventDefault(); });

  /* ---------------- tabs by click ---------------- */

  document.addEventListener("click", function(ev){
    var t = ev.target.closest ? ev.target.closest("[data-tab]") : null;
    if(!t){ return; }
    showTab(t.getAttribute("data-tab"));
  });

  /* ---------------- keyboard ---------------- */

  var kbdEl = document.getElementById("kbd");
  var bubbleEl = document.getElementById("bubble");
  var langAR = document.getElementById("langAR");
  var langEN = document.getElementById("langEN");
  var LAYER = "ar";
  var mods = {ctrl: false, shift: false, alt: false, win: false};

  var SHIFTED = {
    "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&",
    "8": "*", "9": "(", "0": ")", "-": "_", "=": "+", "[": "{", "]": "}",
    ";": ":", "'": String.fromCharCode(34), ",": "<", ".": ">", "/": "?",
    "`": "~"
  };

  var DIGITS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "="];

  /* Arabic letter -> the latin key in the same physical spot on an Arabic
     keyboard, so Ctrl+<arabic letter> becomes the real Windows shortcut. */
  var AR2LAT = {"ض":"q","ص":"w","ث":"e","ق":"r","ف":"t",
    "غ":"y","ع":"u","ه":"i","خ":"o","ح":"p",
    "ج":"[","د":"]","ش":"a","س":"s","ي":"d",
    "ب":"f","ل":"g","ا":"h","ت":"j","ن":"k",
    "م":"l","ك":";","ط":"'","ئ":"z","ء":"x",
    "ؤ":"c","ر":"v","ى":"n","ة":"m","و":",",
    "ز":".","ظ":"/"};

  var SYMKEYS = "`-=[]" + String.fromCharCode(92) + ";',./";

  var EN_ROWS = [
    ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "[", "]"],
    ["a", "s", "d", "f", "g", "h", "j", "k", "l", ";", "'"],
    ["z", "x", "c", "v", "b", "n", "m", ",", "."]
  ];

  var AR_ROWS = [
    ["ض", "ص", "ث", "ق", "ف", "غ", "ع", "ه", "خ", "ح", "ج", "د"],
    ["ش", "س", "ي", "ب", "ل", "ا", "ت", "ن", "م", "ك", "ط"],
    ["ئ", "ء", "ؤ", "ر", "ى", "ة", "و", "ز", "ظ"]
  ];

  var ICO = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5 19 12 8 18.5z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="5.5" width="3.6" height="13" rx="1" fill="currentColor"/><rect x="13.4" y="5.5" width="3.6" height="13" rx="1" fill="currentColor"/></svg>',
    backspace: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 6H19a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H9.5L3.5 12z"/><path d="M12.5 9.5l5 5"/><path d="M17.5 9.5l-5 5"/></svg>',
    win: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 5.4 10.5 4.4v6.9H3.5z" fill="currentColor"/><path d="M12.2 4.1 20.5 3v8.3h-8.3z" fill="currentColor"/><path d="M3.5 12.8h7v6.9l-7-1z" fill="currentColor"/><path d="M12.2 12.8h8.3V21l-8.3-1.1z" fill="currentColor"/></svg>',
    left: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 5.5 7 12l7.5 6.5z" fill="currentColor"/></svg>',
    right: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.5 5.5 17 12l-7.5 6.5z" fill="currentColor"/></svg>',
    up: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 14.5 12 7l6.5 7.5z" fill="currentColor"/></svg>',
    down: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 9.5 12 17l6.5-7.5z" fill="currentColor"/></svg>'
  };

  function mk(l, o){
    var d = o || {};
    d.l = l;
    return d;
  }

  function letterKey(ch){
    var d = mk(ch, {c: ch});
    if(SHIFTED[ch]){ d.sc = SHIFTED[ch]; }
    if(ch.length === 1 && ch >= "a" && ch <= "z"){ d.uc = ch.toUpperCase(); }
    return d;
  }

  function layerKey(label, to, w){
    return mk(label, {layer: to, w: w || 1.4, cls: "sp wide"});
  }

  var DIGITS_ROW = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "="];

  function mainRows(which){
    var L = (which === "ar") ? AR_ROWS : EN_ROWS;
    var rows = [], r = [], i;

    r = [mk("Esc", {k: "esc", w: 1.6, cls: "sp"})];
    for(i = 1; i <= 12; i++){ r.push(mk("F" + i, {k: "f" + i, w: 1, cls: "sp"})); }
    r.push(mk("PrtSc", {k: "printscreen", w: 1.7, cls: "sp"}));
    rows.push(r);

    r = [mk("`", {c: "`", sc: "~", cls: "sp"})];
    for(i = 0; i < DIGITS_ROW.length; i++){ r.push(letterKey(DIGITS_ROW[i])); }
    r.push(mk("", {k: "backspace", w: 1.9, cls: "sp", hold: true, svg: "backspace"}));
    rows.push(r);

    r = [mk("Tab", {k: "tab", w: 1.7, cls: "sp", hold: true})];
    for(i = 0; i < L[0].length; i++){ r.push(letterKey(L[0][i])); }
    if(which !== "ar"){
      var bs = String.fromCharCode(92);
      r.push(mk(bs, {c: bs, sc: "|"}));
    }
    rows.push(r);

    r = [mk("Caps", {k: "capslock", w: 1.9, cls: "sp"})];
    for(i = 0; i < L[1].length; i++){ r.push(letterKey(L[1][i])); }
    r.push(mk("Enter", {k: "enter", w: 2.3, cls: "sp"}));
    rows.push(r);

    r = [mk("Shift", {m: "shift", w: 2.3, cls: "sp"})];
    for(i = 0; i < L[2].length; i++){ r.push(letterKey(L[2][i])); }
    r.push(mk("Shift", {m: "shift", w: 2.3, cls: "sp"}));
    rows.push(r);

    r = [mk("Ctrl", {m: "ctrl", w: 1.7, cls: "sp"}),
         mk("⊞", {m: "win", w: 1.3, cls: "sp", svg: "win"}),
         mk("Alt", {m: "alt", w: 1.5, cls: "sp"}),
         mk("مسافة", {c: " ", w: 7, cls: "sp", hold: true}),
         mk("Alt", {m: "alt", w: 1.5, cls: "sp"}),
         mk("Ctrl", {m: "ctrl", w: 1.7, cls: "sp"}),
         mk("←", {k: "left", w: 1.2, cls: "sp", hold: true, svg: "left"}),
         mk("↑", {k: "up", w: 1.2, cls: "sp", hold: true, svg: "up"}),
         mk("↓", {k: "down", w: 1.2, cls: "sp", hold: true, svg: "down"}),
         mk("→", {k: "right", w: 1.2, cls: "sp", hold: true, svg: "right"})];
    rows.push(r);

    r = [mk("Ins", {k: "insert", w: 1.3, cls: "sp"}),
         mk("Home", {k: "home", w: 1.5, cls: "sp"}),
         mk("PgUp", {k: "pageup", w: 1.5, cls: "sp", hold: true}),
         mk("PgDn", {k: "pagedown", w: 1.5, cls: "sp", hold: true}),
         mk("End", {k: "end", w: 1.3, cls: "sp"}),
         mk("Del", {k: "delete", w: 1.3, cls: "sp", hold: true}),
         layerKey("123", "sym", 1.8)];
    rows.push(r);

    return rows;
  }

  function symRows(){
    var rows = [], r = [], i;
    var s1 = ["!", "@", "#", "$", "%", "^", "&", "*", "(", ")"];
    var s2 = ["-", "_", "=", "+", "[", "]", "{", "}", ";", ":"];
    var s3 = [",", ".", "/", "?", "<", ">", "'",
              String.fromCharCode(34), "|", "~"];

    r = [];
    for(i = 0; i < s1.length; i++){ r.push(letterKey(s1[i])); }
    rows.push(r);

    r = [];
    for(i = 0; i < s2.length; i++){ r.push(letterKey(s2[i])); }
    rows.push(r);

    r = [mk("Shift", {m: "shift", w: 1.9, cls: "sp"})];
    for(i = 0; i < s3.length; i++){ r.push(letterKey(s3[i])); }
    r.push(mk("", {k: "backspace", w: 1.9, cls: "sp", hold: true, svg: "backspace"}));
    rows.push(r);

    r = [layerKey("حروف", "ar", 2.2),
         mk("مسافة", {c: " ", w: 7, cls: "sp", hold: true}),
         mk("Enter", {k: "enter", w: 2.2, cls: "sp"})];
    rows.push(r);

    return rows;
  }

  function rowsFor(which){
    if(which === "sym"){ return symRows(); }
    return mainRows(which);
  }

  var bubbleT = null;

  function showBubble(txt){
    if(!txt){ return; }
    bubbleEl.textContent = txt;
    bubbleEl.className = "bubble show";
    if(bubbleT){ window.clearTimeout(bubbleT); }
    bubbleT = window.setTimeout(function(){ bubbleEl.className = "bubble"; }, 900);
  }

  function refreshModKeys(){
    var els = kbdEl.querySelectorAll(".key.mod");
    for(var i = 0; i < els.length; i++){
      var el = els[i];
      var t = el.getAttribute("data-l") || el.textContent;
      var on = false;
      if(t === "Ctrl"){ on = mods.ctrl; }
      else if(t === "Shift"){ on = mods.shift; }
      else if(t === "Alt"){ on = mods.alt; }
      else if(t === "⊞"){ on = mods.win; }
      el.className = "key sp mod" + (on ? " on" : "");
      el.setAttribute("aria-pressed", on ? "true" : "false");
    }
    var hint = document.getElementById("kbdhint");
    if(hint){
      var list = [];
      if(mods.ctrl){ list.push("Ctrl"); }
      if(mods.shift){ list.push("Shift"); }
      if(mods.alt){ list.push("Alt"); }
      if(mods.win){ list.push("Win"); }
      hint.textContent = list.length ? ("شغال: " + list.join(" + ")) : "";
    }
  }

  function clearMods(){
    mods.ctrl = false; mods.shift = false; mods.alt = false; mods.win = false;
    refreshModKeys();
  }

  function act(d){
    if(d.layer){ setLayer(d.layer); return; }
    if(d.m){
      mods[d.m] = !mods[d.m];
      refreshModKeys();
      say(d.l + (mods[d.m] ? " شغال" : " مقفول"));
      return;
    }

    var list = [];
    if(mods.ctrl){ list.push("ctrl"); }
    if(mods.shift){ list.push("shift"); }
    if(mods.alt){ list.push("alt"); }
    if(mods.win){ list.push("win"); }

    var shown = d.l;

    if(d.c !== undefined){
      var ch = d.c;
      if(mods.shift){
        if(d.sc){ ch = d.sc; }
        else if(d.uc){ ch = d.uc; }
      }
      shown = ch;
      var onlyShift = (list.length === 1 && list[0] === "shift");
      var sent = false;
      if(list.length && !onlyShift && ch.length === 1){
        var base = AR2LAT[ch] || ch;
        var low = base.toLowerCase();
        if((low >= "a" && low <= "z") || (low >= "0" && low <= "9") ||
           SYMKEYS.indexOf(base) >= 0){
          post({cmd: "combo", combo: list.join("+") + "+" + low}, "", true);
          sent = true;
        }
      }
      if(!sent){
        post({cmd: "type", text: ch}, "", true);
      }
    } else if(d.k){
      if(list.length){
        post({cmd: "combo", combo: list.join("+") + "+" + d.k}, "", true);
      } else {
        post({cmd: "key", key: d.k}, "", true);
      }
    }

    showBubble(shown);
    clearMods();
  }

  var HOLDS = [];

  function stopAllHolds(){
    var i;
    for(i = HOLDS.length - 1; i >= 0; i--){
      try { HOLDS[i](); } catch(e){}
    }
    HOLDS.length = 0;
  }

  window.addEventListener("blur", stopAllHolds);
  document.addEventListener("visibilitychange", function(){
    if(document.hidden){ stopAllHolds(); }
  });

  /* ضغط مطوّل واحد بيخدم كل الأزرار: بنمسك اللمسة بمؤشر ونقطة إمساك،
     فمفيش touchcancel من السكرول بيقطع التكرار في نص الضغطة. */
  function bindHold(el, onPress, opts){
    var wait = null, rep = null, t0 = 0, live = false;
    var o = opts || {};
    var MAX_MS = 20000;

    function stop(){
      live = false;
      if(wait){ window.clearTimeout(wait); wait = null; }
      if(rep){ window.clearInterval(rep); rep = null; }
      el.className = el.className.replace(" pressed", "");
      var i = HOLDS.indexOf(stop);
      if(i >= 0){ HOLDS.splice(i, 1); }
    }

    function start(ev){
      if(ev && ev.cancelable){ ev.preventDefault(); }
      if(live){ return; }
      live = true;
      if(el.className.indexOf("pressed") < 0){ el.className += " pressed"; }
      if(ev && ev.pointerId !== undefined && el.setPointerCapture){
        try { el.setPointerCapture(ev.pointerId); } catch(e){}
      }
      onPress(false, 1);
      if(!o.hold){ live = false; return; }
      t0 = Date.now();
      HOLDS.push(stop);
      wait = window.setTimeout(function(){
        wait = null;
        rep = window.setInterval(function(){
          var held = Date.now() - t0;
          if(held > MAX_MS){ stop(); return; }
          var n = o.burst || 1;
          if(o.scale){
            if(held > 1600){ n = n * 3; }
            else if(held > 700){ n = n * 2; }
          }
          onPress(true, n);
        }, o.rate || 150);
      }, o.start || 260);
    }

    el.style.touchAction = "none";
    if(window.PointerEvent){
      el.addEventListener("pointerdown", start);
      el.addEventListener("pointerup", stop);
      el.addEventListener("pointercancel", stop);
      el.addEventListener("lostpointercapture", stop);
      el.addEventListener("pointerleave", function(ev){
        if(ev.pointerType === "mouse"){ stop(); }
      });
    } else if(TOUCH){
      el.addEventListener("touchstart", start, {passive:false});
      el.addEventListener("touchend", stop);
      el.addEventListener("touchcancel", stop);
    } else {
      el.addEventListener("mousedown", start);
      el.addEventListener("mouseup", stop);
      el.addEventListener("mouseleave", stop);
    }
  }

  function bindKey(el, d){
    bindHold(el, function(){ act(d); },
             {hold: d.hold, start: 400, rate: 85, burst: 1, scale: false});
  }

  function makeKey(d){
    var el = document.createElement("button");
    el.type = "button";
    el.className = "key" + (d.cls ? " " + d.cls : "") + (d.m ? " mod" : "");
    el.setAttribute("data-l", d.l);
    if(d.svg && ICO[d.svg]){ el.innerHTML = ICO[d.svg]; }
    else { el.textContent = d.l; }
    el.style.flexGrow = String(d.w || 1);
    el.style.flexBasis = "0";
    el.style.flexShrink = "1";
    bindKey(el, d);
    return el;
  }

  var KBACTS = {
    browser: {cmd: "open", target: "https://www.google.com", msg: "بفتح المتصفح"},
    home: {cmd: "open", target: "shell:MyComputerFolder", msg: "بفتح الملفات"},
    player: {cmd: "open", target: "player", msg: "بفتح المشغل"},
    volup: {cmd: "volume_step", delta: 4, msg: "الصوت أعلى", hold: true},
    voldown: {cmd: "volume_step", delta: -4, msg: "الصوت أوطى", hold: true},
    prev: {cmd: "media", media: "prev", msg: "اللي قبله"},
    next: {cmd: "media", media: "next", msg: "اللي بعده"},
    rew: {cmd: "key", key: "left", msg: "لورا", hold: true,
          start: 300, rate: 300, burst: 2, scale: false},
    ff: {cmd: "key", key: "right", msg: "لقدام", hold: true,
         start: 300, rate: 300, burst: 2, scale: false}
  };

  var mediaPlaying = false;

  function paintPlay(){
    var b = document.getElementById("playBtn");
    if(!b){ return; }
    b.innerHTML = mediaPlaying ? ICO.pause : ICO.play;
    b.setAttribute("aria-label", mediaPlaying ? "وقف" : "تشغيل");
    b.className = mediaPlaying ? "kico on" : "kico";
  }

  (function(){
    var b = document.getElementById("playBtn");
    if(!b){ return; }
    b.addEventListener("click", function(){
      var want = mediaPlaying ? "paused" : "playing";
      fetch("/api/do", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({cmd: "media_toggle", state: mediaPlaying, pin: PIN}),
        cache: "no-store"
      }).then(function(r){ return r.json(); }).then(function(j){
        if(j && j.ok){
          mediaPlaying = !!j.playing;
          paintPlay();
          say(j.say || "");
        } else {
          say((j && j.error) || "مش قادر");
        }
      }).catch(function(){ say("مش قادر"); });
    });
  })();

  function bindKbar(){
    var bar = document.getElementById("kbar");
    if(!bar){ return; }
    var list = bar.querySelectorAll("[data-kb]");
    for(var i = 0; i < list.length; i++){
      (function(el){
        var d = KBACTS[el.getAttribute("data-kb")];
        if(!d){ return; }
        function fire(quiet, n){
          var p = {cmd: d.cmd};
          if(d.target){ p.target = d.target; }
          if(d.media){ p.media = d.media; }
          if(d.combo){ p.combo = d.combo; }
          if(d.key){ p.key = d.key; }
          if(n && n > 1){ p.repeat = n; }
          post(p, d.msg, quiet);
        }

        bindHold(el, fire, {hold: d.hold, start: d.start, rate: d.rate,
                            burst: d.burst, scale: d.scale});
      })(list[i]);
    }
  }

  function renderKbd(){
    kbdEl.innerHTML = "";
    var rows = rowsFor(LAYER);
    var i, j;
    for(i = 0; i < rows.length; i++){
      var rowEl = document.createElement("div");
      rowEl.className = "krow";
      for(j = 0; j < rows[i].length; j++){
        rowEl.appendChild(makeKey(rows[i][j]));
      }
      kbdEl.appendChild(rowEl);
    }
    refreshModKeys();
  }

  /* لغة الكيبورد: نقراها من الكمبيوتر، ولما نغيّرها هنا نبعتها للكمبيوتر */
  var langHold = 0;

  function followLang(which){
    if(which !== "ar" && which !== "en"){ return; }
    if(Date.now() < langHold){ return; }
    if(which === LAYER){ return; }
    setLayer(which, true);
  }

  function pushLang(which){
    langHold = Date.now() + 2500;
    post({cmd: "lang", to: which}, which === "ar" ? "الكيبورد بقى عربي"
                                                   : "الكيبورد بقى English", true);
  }

  function setLayer(which, quiet){
    LAYER = which;
    if(which === "ar" || which === "en"){
      langAR.className = which === "ar" ? "lang on" : "lang";
      langEN.className = which === "en" ? "lang on" : "lang";
    }
    clearMods();
    renderKbd();
    if(quiet){ return; }
    say(which === "ar" ? "كيبورد عربي" :
        (which === "en" ? "كيبورد انجليزي" : "رموز"));
  }

  function setLang(which){ setLayer(which); pushLang(which); }

  langAR.addEventListener("click", function(){ setLang("ar"); });
  langEN.addEventListener("click", function(){ setLang("en"); });

  /* ---------------- open + power ---------------- */

  function doOpen(){
    var v = openIn.value.trim();
    if(!v){ say("اكتب اسم البرنامج أو اللينك"); return; }
    post({cmd: "open", target: v}, "بيفتح " + v);
  }

  document.getElementById("openBtn").addEventListener("click", doOpen);

  openIn.addEventListener("keydown", function(ev){
    if(ev.key === "Enter"){ ev.preventDefault(); doOpen(); }
  });

  document.addEventListener("click", function(ev){
    var b = ev.target.closest ? ev.target.closest("[data-act]") : null;
    if(!b){ return; }
    var act = b.getAttribute("data-act");
    if(act === "open"){
      post({cmd: "open", target: b.getAttribute("data-target")}, "بيفتح");
    } else if(act === "combo"){
      post({cmd: "combo", combo: b.getAttribute("data-combo")}, "تم");
    } else if(act === "key"){
      post({cmd: "key", key: b.getAttribute("data-key")}, "تم");
    }
  });

  /* ---------------- voice ---------------- */

  var micBtn = document.getElementById("micBtn");
  var vheard = document.getElementById("vheard");
  var vact = document.getElementById("vact");
  var voiceIn = document.getElementById("voiceIn");
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  var rec = null, recOn = false, vTimer = null;

  function vclean(t){
    var src = String(t || ""), out = "", i, c;
    for(i = 0; i < src.length; i++){
      c = src.charCodeAt(i);
      if(c >= 0x064B && c <= 0x0652){ continue; }
      if(c === 0x0640){ continue; }
      if(c === 0x0623 || c === 0x0625 || c === 0x0622){ c = 0x0627; }
      if(c === 0x0649){ c = 0x064A; }
      if(c === 0x0629){ c = 0x0647; }
      if((c >= 0x0600 && c <= 0x06FF) || (c >= 0x30 && c <= 0x39) ||
         (c >= 0x61 && c <= 0x7A) || (c >= 0x41 && c <= 0x5A)){
        out += String.fromCharCode(c).toLowerCase();
      } else {
        out += " ";
      }
    }
    var parts = out.split(" "), keep = [];
    for(i = 0; i < parts.length; i++){ if(parts[i]){ keep.push(parts[i]); } }
    return keep.join(" ");
  }

  var vchoicesEl = document.getElementById("vchoices");
  var vmicEl = document.getElementById("vmic");

  (function(){
    var box = document.getElementById("vsecure");
    var btn = document.getElementById("vsecureBtn");
    if(!box){ return; }
    if(location.protocol !== "https:"){
      box.hidden = false;
      if(btn){
        btn.addEventListener("click", function(){
          var port = parseInt(location.port || "80", 10);
          var secure = Math.max(1, port - 1);
          location.href = "https://" + location.hostname + ":" + secure +
                          "/?pin=" + encodeURIComponent(PIN);
        });
      }
    } else {
      box.hidden = true;
    }
  })();

  function micStatus(){
    if(!vmicEl){ return; }
    var https = (window.location.protocol === "https:");
    var sr = !!(window.SpeechRecognition || window.webkitSpeechRecognition);
    if(!https){
      vmicEl.className = "vmic";
      vmicEl.textContent = "الميك جوه الصفحة مش شغال على اللينك ده (http). افتح لينك " +
        "https اللي على شاشة الكمبيوتر مرة واحدة، أو استخدم ميك كيبورد الفون في الخانة.";
      return;
    }
    if(!sr){
      vmicEl.className = "vmic";
      vmicEl.textContent = "المتصفح ده مش بيدعم التسميع. استخدم ميك كيبورد الفون في خانة الكتابة.";
      return;
    }
    vmicEl.className = "vmic ok";
    vmicEl.textContent = "الميك جاهز. دوس على الزرار الكبير واتكلم بالمصري.";
  }
  micStatus();
  var vhistEl = document.getElementById("vhist");
  var HIST = [];
  try { HIST = JSON.parse(localStorage.getItem("pcctl_hist") || "[]") || []; }
  catch(e){ HIST = []; }

  function histSave(){
    try { localStorage.setItem("pcctl_hist", JSON.stringify(HIST.slice(0, 6))); }
    catch(e){}
  }

  function histPaint(){
    if(!vhistEl){ return; }
    vhistEl.innerHTML = "";
    for(var i = 0; i < HIST.length; i++){
      (function(txt){
        var b = document.createElement("button");
        b.type = "button";
        b.textContent = txt;
        b.addEventListener("click", function(){ voiceIn.value = txt; vsay(txt); });
        vhistEl.appendChild(b);
      })(HIST[i]);
    }
  }

  function pushHist(txt){
    for(var i = HIST.length - 1; i >= 0; i--){
      if(HIST[i] === txt){ HIST.splice(i, 1); }
    }
    HIST.unshift(txt);
    if(HIST.length > 6){ HIST = HIST.slice(0, 6); }
    histSave();
    histPaint();
  }

  function openPath(path){
    fetch("/api/do", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({cmd: "open_path", path: path, pin: PIN}),
      cache: "no-store"
    }).then(function(r){ return r.json(); }).then(function(j){
      vchoicesEl.innerHTML = "";
      vact.textContent = (j && j.ok) ? ("بفتح: " + path)
                                     : ((j && j.error) || "مش قادر أفتحه");
    }).catch(function(){
      netFail();
      vact.textContent = "مش قادر اوصل للكمبيوتر";
    });
  }

  function vsay(text){
    if(vTimer){ window.clearTimeout(vTimer); vTimer = null; }
    var raw = String(text || "").trim();
    if(!raw){ return; }
    vheard.textContent = raw;
    vact.textContent = "بفهم الطلب...";
    vchoicesEl.innerHTML = "";
    fetch("/api/do", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({cmd: "say", text: raw, pin: PIN}),
      cache: "no-store"
    }).then(function(r){ return r.json(); }).then(function(j){
      if(!j){
        vact.textContent = "مش قادر اوصل للكمبيوتر";
        return;
      }
      if(j.auth){ showGate("الرقم مش مظبوط. اكتب الرقم اللي بيقوله الكمبيوتر."); return; }
      noteAnswer();
      if(!j.ok){
        vact.textContent = (j.label ? j.label + " - " : "") + (j.error || "مش فاهم");
        return;
      }
      vact.textContent = (j.label || "تم") + (j.say ? "  ·  " + j.say : "");
      if(j.choices && j.choices.length){
        for(var i = 0; i < j.choices.length; i++){
          (function(c){
            var b = document.createElement("button");
            b.type = "button";
            b.textContent = c.label;
            b.addEventListener("click", function(){ openPath(c.path); });
            vchoicesEl.appendChild(b);
          })(j.choices[i]);
        }
      }
      pushHist(raw);
      voiceIn.value = "";
    }).catch(function(){
      netFail();
      vact.textContent = "مش قادر اوصل للكمبيوتر. اتأكد إن البرنامج شغال والفون على نفس الواي فاي.";
    });
  }

  var vlistEl = document.getElementById("vlist");
  if(vlistEl){
    vlistEl.addEventListener("click", function(ev){
      var b = ev.target.closest ? ev.target.closest("[data-say]") : null;
      if(!b){ return; }
      vsay(b.getAttribute("data-say"));
    });
  }
  histPaint();

  voiceIn.addEventListener("input", function(){
    vheard.textContent = voiceIn.value;
    if(vTimer){ window.clearTimeout(vTimer); }
    vTimer = window.setTimeout(function(){ vsay(voiceIn.value); }, 1000);
  });

  voiceIn.addEventListener("keydown", function(ev){
    if(ev.key === "Enter"){ ev.preventDefault(); vsay(voiceIn.value); }
  });

  function startRec(){
    if(recOn){ try { rec.stop(); } catch(e){} return; }
    try {
      if(!rec){
        rec = new SR();
        rec.lang = "ar-EG";
        rec.interimResults = true;
        rec.continuous = false;
        rec.maxAlternatives = 1;
        rec.onstart = function(){
          recOn = true;
          micBtn.className = "micbtn live";
          vheard.textContent = "بسمع...";
        };
        rec.onresult = function(ev){
          var txt = "", i;
          for(i = ev.resultIndex; i < ev.results.length; i++){
            txt += ev.results[i][0].transcript;
          }
          vheard.textContent = txt;
          if(ev.results[ev.results.length - 1].isFinal){ vsay(txt); }
        };
        rec.onerror = function(ev){
          vact.textContent = "الميك مش شغال (" + ev.error + "). دوس على الخانة واستخدم ميك الكيبورد.";
        };
        rec.onend = function(){ recOn = false; micBtn.className = "micbtn"; };
      }
      rec.start();
    } catch(e){
      vact.textContent = "الميك مش شغال. دوس على الخانة واستخدم ميك الكيبورد.";
    }
  }

  micBtn.addEventListener("click", function(){
    if(SR && window.isSecureContext){ startRec(); return; }
    vact.textContent = "دوس على الخانة اللي تحت، وبعدين على الميك في كيبورد الفون.";
    try { voiceIn.focus(); } catch(e){}
  });

  /* ---------------- keyboard rotate flip ---------------- */

  var flipped = false;

  function vpSize(){
    var vv = window.visualViewport;
    var w = (vv && vv.width) ? vv.width : window.innerWidth;
    var h = (vv && vv.height) ? vv.height : window.innerHeight;
    if(!w || !h){ w = window.innerWidth; h = window.innerHeight; }
    return {w: Math.round(w), h: Math.round(h)};
  }

  function safeInsets(){
    var p = document.getElementById("saprobe");
    if(!p){ return {t:0,b:0,l:0,r:0}; }
    var cs = window.getComputedStyle(p);
    function px(v){ var n = parseFloat(v); return isNaN(n) ? 0 : n; }
    return {t:px(cs.paddingTop), b:px(cs.paddingBottom),
            l:px(cs.paddingLeft), r:px(cs.paddingRight)};
  }

  var LOGW = 720, LOGH = 340;   /* المقاس المنطقي للكيبورد */

  function syncVP(){
    var s = vpSize();
    var si = safeInsets();
    var rs = document.documentElement.style;
    rs.setProperty("--vvw", s.w + "px");
    rs.setProperty("--vvh", s.h + "px");
    /* أصغر مقاس موثوق: الـ visualViewport أو عنصر المستند */
    var de = document.documentElement;
    var cw = (de && de.clientWidth) ? de.clientWidth : s.w;
    var ch = (de && de.clientHeight) ? de.clientHeight : s.h;
    if(cw > 0 && cw < s.w){ s.w = cw; }
    if(ch > 0 && ch < s.h){ s.h = ch; }
    var availW = s.w - si.l - si.r - 8;
    var availH = s.h - si.t - si.b - 8;
    if(availW < 120){ availW = 120; }
    if(availH < 120){ availH = 120; }
    var sc = availW / LOGH;
    var sc2 = availH / LOGW;
    if(sc2 < sc){ sc = sc2; }
    if(sc > 1.6){ sc = 1.6; }
    updateRot();
    fitKeys();
    var app = document.getElementById("app");
    var rotated = document.body.className.indexOf("rot") >= 0;
    if(app && !rotated){
      app.style.transform = "";
    } else if(app){
      var boxW = LOGH * sc, boxH = LOGW * sc;
      var px, py;
      if(flipped){
        px = (availW - boxW) / 2 + 4 + si.l;
        py = (availH + boxH) / 2 + 4 + si.t;
        app.style.transform = "translate(" + px.toFixed(2) + "px," +
          py.toFixed(2) + "px) rotate(-90deg) scale(" + sc.toFixed(4) + ")";
      } else {
        px = (availW + boxW) / 2 + 4 + si.l;
        py = (availH - boxH) / 2 + 4 + si.t;
        app.style.transform = "translate(" + px.toFixed(2) + "px," +
          py.toFixed(2) + "px) rotate(90deg) scale(" + sc.toFixed(4) + ")";
      }
    }
  }

  function fitKeys(){
    var kb = document.getElementById("kbd");
    if(!kb){ return; }
    var rows = kb.getElementsByClassName("krow");
    var n = rows.length;
    if(!n){ return; }
    var pad = 10;
    var gap = 5;
    var avail = kb.clientHeight - pad;
    if(avail <= 0){ return; }
    var rh = Math.floor((avail - gap * (n - 1)) / n);
    var fs = Math.round(rh * 0.5);
    if(fs > 22){ fs = 22; }
    if(fs < 9){ fs = 9; }
    kb.style.fontSize = fs + "px";
  }

  function isFull(){
    var d = document;
    return !!(d.fullscreenElement || d.webkitFullscreenElement ||
              d.mozFullScreenElement || d.msFullscreenElement);
  }

  function goFull(){
    try {
      var el = document.documentElement;
      if(el.requestFullscreen){
        var p = el.requestFullscreen();
        if(p && p.catch){ p.catch(function(){}); }
      } else if(el.webkitRequestFullscreen){
        el.webkitRequestFullscreen();
      }
    } catch(e){}
  }

  function updateRot(){
    var s = vpSize();
    var onKeys = (current === "keys");
    var onScreen = (current === "screen");
    var rotPage = onKeys || onScreen;
    var portrait = s.h > s.w;
    var cls = onKeys ? "kbpage" : (onScreen ? "scpage" : "");
    if(rotPage && portrait){ cls += flipped ? " rot flip" : " rot"; }
    if(onKeys && s.h < 330){ cls += " short"; }
    if(onKeys && isFull()){ cls += " fs"; }
    if(stripOpen){ cls += " strip"; }
    document.body.className = cls;
    fitKeys();
  }

  var stripOpen = false;
  var stripBtn = document.getElementById("stripBtn");
  if(stripBtn){
    stripBtn.addEventListener("click", function(){
      stripOpen = !stripOpen;
      updateRot();
      syncVP();
    });
  }

  function afterFs(){
    var sb = document.getElementById("stripBtn");
    if(sb){ sb.hidden = !isFull(); }
    if(!isFull()){ stripOpen = false; }
    syncVP();
    window.setTimeout(syncVP, 250);
    window.setTimeout(syncVP, 700);
  }

  document.getElementById("backBtn").addEventListener("click", function(){
    showTab("mouse");
  });

  document.getElementById("flipBtn").addEventListener("click", function(){
    flipped = !flipped;
    updateRot();
    say(flipped ? "اتقلب" : "رجع زي ما كان");
  });

  var fsBtn = document.getElementById("fsBtn");
  if(fsBtn){
    fsBtn.addEventListener("click", function(){
      if(isFull()){ try{ document.exitFullscreen(); }catch(e){} }
      else { goFull(); }
      afterFs();
    });
  }

  window.addEventListener("resize", syncVP);
  window.addEventListener("orientationchange", function(){
    window.setTimeout(syncVP, 120);
    window.setTimeout(syncVP, 400);
    window.setTimeout(syncVP, 900);
  });
  if(window.visualViewport){
    window.visualViewport.addEventListener("resize", syncVP);
    window.visualViewport.addEventListener("scroll", syncVP);
  }
  ["fullscreenchange","webkitfullscreenchange"].forEach(function(ev){
    document.addEventListener(ev, function(){
      afterFs();
      lockOrientation(current === "keys" && isFull());
    });
  });
  syncVP();

  function bindScreenBtn(){
    var list = document.querySelectorAll("[data-screen]");
    for(var i = 0; i < list.length; i++){
      (function(el){
        el.addEventListener("click", function(){
          var off = el.getAttribute("data-screen") === "off";
          post({cmd: "screen", on: !off},
               off ? "الشاشة اتطفت" : "الشاشة رجعت", true);
          if(off){ say("الشاشة اتطفت. أي لمسة ترجعها"); }
        });
      })(list[i]);
    }
  }
  bindScreenBtn();

  var armedPower = null, armedT = null;

  function disarm(btn){
    if(!btn){ return; }
    var lbl = btn.querySelector(".lbl");
    if(lbl){ lbl.textContent = btn.getAttribute("data-label"); }
    btn.className = btn.getAttribute("data-base");
  }

  function armReset(){
    var all = document.querySelectorAll("[data-power]");
    for(var i = 0; i < all.length; i++){ disarm(all[i]); }
    armedPower = null;
    if(armedT){ window.clearTimeout(armedT); armedT = null; }
  }

  document.addEventListener("click", function(ev){
    var b = ev.target.closest ? ev.target.closest("[data-power]") : null;
    if(!b){ return; }
    var action = b.getAttribute("data-power");
    if(action === "sleep"){
      post({cmd: "power", action: action}, "سكون");
      return;
    }
    if(armedPower === action){
      armReset();
      post({cmd: "power", action: action}, "بنفذ");
      return;
    }
    armReset();
    armedPower = action;
    var lbl = b.querySelector(".lbl");
    if(lbl){ lbl.textContent = "دوس تاني"; }
    b.className = b.getAttribute("data-base") + " on";
    say("دوس تاني عشان تتأكد");
    armedT = window.setTimeout(armReset, 3500);
  });

  /* فون تاني: بنبعتله اللينك بنفسه، مش بيكتب عنوان */
  (function(){
    var sb = document.getElementById("shareBtn");
    if(!sb){ return; }
    sb.addEventListener("click", function(){
      var u = location.origin + "/?pin=" + encodeURIComponent(PIN);
      if(navigator.share){
        navigator.share({title: "جهاز التحكم", text: "افتح اللينك ده على الفون التاني", url: u})
          .catch(function(){});
        return;
      }
      try {
        if(navigator.clipboard && navigator.clipboard.writeText){
          navigator.clipboard.writeText(u);
          say("اللينك اتنسخ. ابعته لأي فون");
          return;
        }
      } catch(e){}
      say(u);
    });
  })();

  document.getElementById("testBtn").addEventListener("click", function(){
    ping();
    refreshVolume();
    say("بجرب الاتصال");
  });

  /* ---------------- speeds ---------------- */

  var speedBtns = {
    slow: document.getElementById("speedSlow"),
    mid: document.getElementById("speedMid"),
    fast: document.getElementById("speedFast")
  };

  function setSpeed(which, quiet){
    if(which !== "slow" && which !== "mid"){ which = "fast"; }
    if(which === "slow"){ STEP = STEP_SLOW; GAIN = GAIN_SLOW; if(!quiet){ say("حركة أبطأ"); } }
    else if(which === "fast"){ STEP = STEP_FAST; GAIN = GAIN_FAST; if(!quiet){ say("حركة أسرع"); } }
    else { STEP = STEP_MID; GAIN = GAIN_MID; if(!quiet){ say("حركة متوسطة"); } }
    speedBtns.slow.className = which === "slow" ? "on" : "";
    speedBtns.mid.className = which === "mid" ? "on" : "";
    speedBtns.fast.className = which === "fast" ? "on" : "";
    try { localStorage.setItem("pcctl_speed", which); } catch(e){}
  }

  speedBtns.slow.addEventListener("click", function(){ setSpeed("slow"); });
  speedBtns.mid.addEventListener("click", function(){ setSpeed("mid"); });
  speedBtns.fast.addEventListener("click", function(){ setSpeed("fast"); });

  /* ---------------- gate + init ---------------- */

  document.getElementById("gateBtn").addEventListener("click", function(){
    var v = document.getElementById("pin").value.replace(/[^0-9]/g, "");
    if(v.length < 4){ say("اكتب الرقم كامل"); return; }
    PIN = v;
    try { localStorage.setItem("pcctl_pin", v); } catch(e){}
    showApp();
  });

  document.getElementById("pin").addEventListener("keydown", function(ev){
    if(ev.key === "Enter"){ document.getElementById("gateBtn").click(); }
  });

  /* سيرفس وركر للصفحة اللي بتقول الكمبيوتر مش متاح بدل شاشة فاضية.
     على لينك بشهادة مؤقتة المتصفح بيرفضه، وساعتها بنسيبها من غير ضرر. */
  if("serviceWorker" in navigator){
    try {
      navigator.serviceWorker.register("/sw.js").catch(function(){});
    } catch(e){}
  }

  (function init(){
    var pw = document.querySelectorAll("[data-power]");
    for(var i = 0; i < pw.length; i++){
      var lbl = pw[i].querySelector(".lbl");
      pw[i].setAttribute("data-label", lbl ? lbl.textContent : "");
      pw[i].setAttribute("data-base", pw[i].className);
    }

    var savedSpeed = null;
    try { savedSpeed = localStorage.getItem("pcctl_speed"); } catch(e){}
    setSpeed(savedSpeed || "fast", true);

    paintVol();
    renderKbd();
    bindKbar();

    var saved = null;
    try { saved = localStorage.getItem("pcctl_tab"); } catch(e){}
    if(saved && TABS.indexOf(saved) >= 0){ showTab(saved); } else { showTab("mouse"); }

    var q = null;
    try { q = new URLSearchParams(window.location.search); } catch(e){}
    var fromUrl = q ? q.get("pin") : null;
    if(fromUrl && /^[0-9]{4,8}$/.test(fromUrl)){
      PIN = fromUrl;
      try { localStorage.setItem("pcctl_pin", PIN); } catch(e){}
      try { history.replaceState(null, "", window.location.pathname); } catch(e){}
      showApp();
      return;
    }
    var pin = null;
    try { pin = localStorage.getItem("pcctl_pin"); } catch(e){}
    if(pin){ PIN = pin; showApp(); return; }
    showGate("");
  })();

  window.setInterval(function(){
    if(!app.hidden && !document.hidden){ ping(); }
  }, 8000);
})();
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# إعداد الطرفية (عشان العربي يبان صح في cmd، وقارئ الشاشة يقراه)
# ---------------------------------------------------------------------------


def setup_console():
    try:
        if IS_WIN:
            k32 = ctypes.windll.kernel32
            k32.SetConsoleOutputCP(65001)
            k32.SetConsoleCP(65001)
    except Exception:
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


# ---------------------------------------------------------------------------
# الكلام بصوت عالي (Windows SAPI عن طريق PowerShell)
# ---------------------------------------------------------------------------

_speech_lock = threading.Lock()
_speech_proc = [None]
SPEECH_ON = [False]          # مكتوم افتراضياً
SETTINGS = {}


def settings_path():
    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(here, "settings.json")
    try:
        with open(local, "a", encoding="utf-8"):
            pass
        return local
    except OSError:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        folder = os.path.join(base, "PCCapture")
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            return local
        return os.path.join(folder, "settings.json")


def load_settings():
    try:
        with open(settings_path(), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def save_settings():
    try:
        with open(settings_path(), "w", encoding="utf-8") as fh:
            json.dump(SETTINGS, fh)
    except Exception:
        pass


def pin_from_settings():
    value = str(SETTINGS.get("pin") or "").strip()
    if value.isdigit() and 4 <= len(value) <= 8:
        return value
    return None


def remember_pin(pin):
    pin = str(pin)
    SETTINGS["pin"] = pin
    save_settings()
    return pin


def app_dir():
    return os.path.dirname(os.path.abspath(__file__))

class Diag(object):
    """سجل تشخيص: آخر السطور في الذاكرة + ملف بيتكتب في الخلفية.

    مسار الأوامر بيحط سطر في طابور وبس. مفيش كتابة ملف ولا قفل طويل،
    عشان السجل ما يبطّأش الضغط ولا حركة الماوس.
    """

    MAX_LINES = 800
    FILE_MAX = 512 * 1024
    FILE_KEEP = 1500

    def __init__(self, path=None):
        self.path = path or os.path.join(app_dir(), "pc_control.log")
        self.lines = collections.deque(maxlen=self.MAX_LINES)
        self.lock = threading.Lock()
        self.queue = queue.Queue(maxsize=4000)
        self.dropped = 0
        self.started = time.time()
        try:
            threading.Thread(target=self._writer, daemon=True).start()
        except Exception:
            pass

    def add(self, tag, text):
        try:
            line = "%s %-3s %s" % (time.strftime("%H:%M:%S"), tag, text)
            with self.lock:
                self.lines.append(line)
            try:
                self.queue.put_nowait(line)
            except queue.Full:
                self.dropped += 1
        except Exception:
            pass

    def tail(self, n=200):
        try:
            n = int(n)
        except (TypeError, ValueError):
            n = 200
        if n < 1:
            n = 1
        if n > self.MAX_LINES:
            n = self.MAX_LINES
        with self.lock:
            return list(self.lines)[-n:]

    def info(self):
        try:
            size = os.path.getsize(self.path)
        except OSError:
            size = 0
        return {"path": self.path, "size": size,
                "buffered": len(self.lines), "dropped": self.dropped,
                "uptime": int(time.time() - self.started)}

    def _writer(self):
        pending = []
        while True:
            try:
                pending.append(self.queue.get(timeout=1.0))
                while len(pending) < 300:
                    try:
                        pending.append(self.queue.get_nowait())
                    except queue.Empty:
                        break
            except queue.Empty:
                pass
            except Exception:
                pending = []
                continue
            if pending:
                self._flush(pending)
                pending = []

    def _flush(self, lines):
        try:
            if (os.path.exists(self.path)
                    and os.path.getsize(self.path) > self.FILE_MAX):
                keep = []
                with open(self.path, "r", encoding="utf-8",
                          errors="replace") as fh:
                    for line in fh:
                        keep.append(line)
                        if len(keep) > self.FILE_KEEP:
                            del keep[0]
                with open(self.path, "w", encoding="utf-8",
                          errors="replace") as fh:
                    fh.writelines(keep)
            with open(self.path, "a", encoding="utf-8",
                      errors="replace") as fh:
                fh.write("\n".join(lines) + "\n")
        except Exception:
            pass


DIAG = Diag()


def _brief(data):
    """ملخص قصير للأمر عشان سطر السجل ما يطولش."""
    cmd = str(data.get("cmd") or "").strip().lower()
    try:
        if cmd == "move":
            if data.get("ax") is not None and data.get("ay") is not None:
                return "move abs %.3f,%.3f" % (float(data["ax"]), float(data["ay"]))
            return "move rel %s,%s" % (data.get("dx"), data.get("dy"))
        if cmd == "sensor":
            return "sensor b=%s g=%s" % (data.get("b"), data.get("g"))
        keys = {"click": ("button", "count"), "combo": ("combo", "repeat"),
                "mouse_down": ("button",), "mouse_up": ("button",),
                "drag_start": ("ax", "ay"), "drag_end": ("ax", "ay"),
                "key": ("key",), "scroll": ("amount", "horizontal"),
                "type": ("text",), "open": ("target",), "media_toggle": (),
                "volume": ("level", "delta", "mute")}.get(cmd)
        if keys is None:
            return cmd or "?"
        bits = []
        for k in keys:
            v = data.get(k)
            if k == "text" and isinstance(v, str):
                v = "len=%d" % len(v)
            bits.append("%s=%s" % (k, v))
        return ("%s %s" % (cmd, " ".join(bits))).strip()
    except Exception:
        return cmd or "?"



def startup_dir():
    base = os.environ.get("APPDATA") or ""
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return os.path.join(base, "Microsoft", "Windows", "Start Menu",
                        "Programs", "Startup")


def startup_lnk():
    folder = startup_dir()
    return os.path.join(folder, "PC Control.lnk") if folder else ""


def startup_vbs():
    folder = startup_dir()
    return os.path.join(folder, "PC-Control-Autostart.vbs") if folder else ""


def startup_bat():
    """الطريقة القديمة - بنشيلها لو لسه موجودة."""
    folder = startup_dir()
    return os.path.join(folder, "PC-Control-Autostart.bat") if folder else ""


def startup_file():
    return startup_lnk()


def pythonw_exe():
    """بايثون من غير كونسول لو موجود، وإلا اللي شغال بيه البرنامج."""
    exe = sys.executable or "python.exe"
    guess = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(guess):
        return guess
    return exe


def launcher_paths():
    """(المفسّر، مسار السكربت، فولدر الشغل) اللي بدء التشغيل بيعتمد عليهم."""
    script = ""
    try:
        script = os.path.abspath(__file__)
    except Exception:
        script = ""
    if not script or not os.path.exists(script):
        script = os.path.join(app_dir(), "pc_control.py")
    return pythonw_exe(), script, os.path.dirname(script)


def _ps_q(value):
    return "'" + str(value).replace("'", "''") + "'"


def _run_ps(cmd, timeout=25):
    """PowerShell من غير أي نافذة. بيرجع (الكود، الخرج)."""
    exe = "powershell.exe"
    win = os.environ.get("SystemRoot") or "C:\\Windows"
    guess = os.path.join(win, "System32", "WindowsPowerShell", "v1.0",
                         "powershell.exe")
    if os.path.exists(guess):
        exe = guess
    flags = 0
    if os.name == "nt":
        flags = 0x08000000  # CREATE_NO_WINDOW
    try:
        p = subprocess.run([exe, "-NoProfile", "-NonInteractive",
                            "-ExecutionPolicy", "Bypass", "-Command", cmd],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, creationflags=flags)
    except Exception as exc:
        return 1, str(exc)
    enc = "mbcs" if os.name == "nt" else "utf-8"
    try:
        out = (p.stdout or b"").decode(enc, "replace")
    except Exception:
        out = (p.stdout or b"").decode("utf-8", "replace")
    return p.returncode, out


def _rm(path):
    if path and os.path.exists(path):
        try:
            os.remove(path)
            return True
        except Exception:
            return False
    return False


def autostart_on():
    """بيكتب اختصار في Startup بيشغّل pythonw على السكربت، وفولدر الشغل مظبوط.

    لو الاختصار فشل، بيكتب سكربت VBS بيتشغل من غير أي نافذة خالص.
    """
    exe, script, work = launcher_paths()
    lnk, vbs = startup_lnk(), startup_vbs()
    if not lnk or not vbs:
        raise ActionError("مش لاقي فولدر بدء التشغيل")
    if not os.path.exists(script):
        raise ActionError("مش لاقي ملف البرنامج: %s" % script)
    try:
        os.makedirs(os.path.dirname(lnk), exist_ok=True)
    except Exception:
        pass
    _rm(startup_bat())
    made = ""
    detail = ""
    if os.name == "nt":
        ps = ("$ws = New-Object -ComObject WScript.Shell;"
              "$s = $ws.CreateShortcut(" + _ps_q(lnk) + ");"
              "$s.TargetPath = " + _ps_q(exe) + ";"
              "$s.Arguments = " + _ps_q('"' + script + '"') + ";"
              "$s.WorkingDirectory = " + _ps_q(work) + ";"
              "$s.WindowStyle = 1;"
              "$s.IconLocation = " + _ps_q(exe + ",0") + ";"
              "$s.Description = " + _ps_q("PC Control") + ";"
              "$s.Save();"
              "$t = $ws.CreateShortcut(" + _ps_q(lnk) + ");"
              "Write-Output ($t.TargetPath + '|' + $t.Arguments + '|' +"
              " $t.WorkingDirectory)")
        rc, out = _run_ps(ps)
        low = (out or "").lower()
        if (rc == 0 and os.path.exists(lnk) and script.lower() in low
                and work.lower() in low and exe.lower() in low):
            made = lnk
        else:
            detail = (out or "").strip()[-260:]
    if not made:
        try:
            q = '"'
            body = ("Set sh = CreateObject(" + q + "WScript.Shell" + q + ")\r\n"
                    + "sh.CurrentDirectory = " + q + work + q + "\r\n"
                    + "sh.Run " + q * 3 + exe + q * 2 + " " + q * 2 + script
                    + q * 3 + ", 0, False\r\n")
            with open(vbs, "w", encoding="utf-16") as fh:
                fh.write(body)
            if os.path.exists(vbs):
                made = vbs
        except Exception as exc:
            detail = str(exc)
    if not made:
        raise ActionError("مش قادر أكتب بدء التشغيل (%s)"
                          % (detail or "خطأ غير معروف"))
    SETTINGS["autostart"] = True
    SETTINGS["autostart_path"] = made
    save_settings()
    return made


def autostart_off():
    for path in (startup_lnk(), startup_vbs(), startup_bat()):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception as exc:
                raise ActionError("مش قادر ألغي بدء التشغيل (%s)" % exc)
    SETTINGS["autostart"] = False
    SETTINGS.pop("autostart_path", None)
    save_settings()
    return startup_lnk()


def autostart_state():
    for path in (startup_lnk(), startup_vbs()):
        if path and os.path.exists(path):
            return True
    return False


def autostart_repair():
    """التوجل شغال والملف اتشال؟ نكتبه تاني بهدوء عشان الحقيقة والتوجل يتفقوا."""
    try:
        if SETTINGS.get("autostart") and not autostart_state():
            autostart_on()
            DIAG.add("AUTO", "اتكتب بدء التشغيل تاني")
            return True
    except Exception as exc:
        DIAG.add("AUTO", "بدء التشغيل مش مظبوط: %r" % exc)
    return False


def set_speech(on, remember=True):
    SPEECH_ON[0] = bool(on)
    if remember:
        SETTINGS["speech"] = SPEECH_ON[0]
        save_settings()

_SPEAK_PS = (
    "Add-Type -AssemblyName System.Speech;"
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    "$s.Rate = 0;"
    "$ar = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and "
    "$_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq 'ar' } | Select-Object -First 1;"
    "$t = $env:PCCTL_SAY_EN;"
    "if ($ar -and $env:PCCTL_SAY_AR) { $s.SelectVoice($ar.VoiceInfo.Name); $t = $env:PCCTL_SAY_AR };"
    "if ($t) { $s.Speak($t) }"
)


def speak(ar_text, en_text=""):
    """بيتكلم بصوت عالي. لو مفيش صوت عربي مثبت، بينطق النسخة الإنجليزية."""
    if not (SPEECH_ON[0] and IS_WIN):
        return

    def run():
        with _speech_lock:
            old = _speech_proc[0]
            if old is not None and old.poll() is None:
                try:
                    old.terminate()
                except Exception:
                    pass
            env = dict(os.environ)
            env["PCCTL_SAY_AR"] = ar_text or ""
            env["PCCTL_SAY_EN"] = en_text or ""
            try:
                _speech_proc[0] = subprocess.Popen(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                     "-Command", _SPEAK_PS],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=env,
                )
            except Exception:
                pass

    threading.Thread(target=run, daemon=True).start()


def spoken_ip(ip):
    return " dot ".join(" ".join(ch for ch in part) for part in ip.split("."))


# ---------------------------------------------------------------------------
# طبقة إدخال ويندوز (SendInput عن طريق ctypes - من غير أي مكتبة)
# ---------------------------------------------------------------------------

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000

VK = {
    "enter": 0x0D, "return": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
    "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "space": 0x20,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "insert": 0x2D, "capslock": 0x14, "printscreen": 0x2C,
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12,
    "win": 0x5B, "windows": 0x5B, "apps": 0x5D, "menu": 0x5D,
    "volume_mute": 0xAD, "volume_down": 0xAE, "volume_up": 0xAF,
    "media_next": 0xB0, "media_prev": 0xB1, "media_stop": 0xB2,
    "media_play_pause": 0xB3,
}
for _i in range(1, 13):
    VK["f%d" % _i] = 0x6F + _i
for _c in "abcdefghijklmnopqrstuvwxyz":
    VK[_c] = ord(_c.upper())
for _d in "0123456789":
    VK[_d] = ord(_d)
_OEM = {"`": 0xC0, "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD,
        ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF,
        "\\": 0xDC}
VK.update(_OEM)

EXTENDED_KEYS = {0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3, 0x25, 0x26, 0x27, 0x28,
                 0x24, 0x23, 0x21, 0x22, 0x2D, 0x2E}

if ctypes.sizeof(ctypes.c_void_p) == 8:
    _ULONG_PTR = ctypes.c_ulonglong
else:
    _ULONG_PTR = ctypes.c_ulong


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", _ULONG_PTR)]


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", _ULONG_PTR)]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong),
                ("wParamL", ctypes.c_ushort),
                ("wParamH", ctypes.c_ushort)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT), ("hi", _HARDWAREINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", _INPUTUNION)]


_user32 = None
_gdi32 = None
if IS_WIN:
    try:
        _user32 = ctypes.WinDLL("user32", use_last_error=True)
    except Exception:
        _user32 = None
    try:
        _gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    except Exception:
        _gdi32 = None


def _key_in(vk=0, scan=0, flags=0):
    inp = _INPUT()
    inp.type = INPUT_KEYBOARD
    inp.u.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


_SCAN_FALLBACK = {
    0x20: 0x39, 0x0D: 0x1C, 0x09: 0x0F, 0x1B: 0x01, 0x08: 0x0E,
    0x25: 0x4B, 0x26: 0x48, 0x27: 0x4D, 0x28: 0x50, 0x2E: 0x53,
    0x24: 0x47, 0x23: 0x4F, 0x21: 0x49, 0x22: 0x51, 0x2D: 0x52,
    0x10: 0x2A, 0x11: 0x1D, 0x12: 0x38,
}


def _vk_scan(vk):
    """سكان كود للمفتاح، زي الكيبورد الحقيقي."""
    if not vk:
        return 0
    if _user32 is not None:
        try:
            return int(_user32.MapVirtualKeyW(int(vk), 0)) & 0xFF
        except Exception:
            pass
    return _SCAN_FALLBACK.get(int(vk), 0)


def _char_vk(ch):
    """حرف -> (vk, محتاج شيفت؟) و(0, False) لو مفيش مفتاح حقيقي زي العربي."""
    if not ch or len(ch) != 1:
        return 0, False
    o = ord(ch)
    if o < 0x20 or o > 0x7E:
        return 0, False
    if _user32 is not None:
        try:
            r = int(_user32.VkKeyScanW(o))
            if r != -1 and (r & 0xFF) not in (0, 0xFF):
                return (r & 0xFF), bool(r & 0x0100)
        except Exception:
            pass
    low = ch.lower()
    if "a" <= low <= "z":
        return ord(low.upper()), ch.isupper()
    if "0" <= ch <= "9":
        return ord(ch), False
    if ch == " ":
        return 0x20, False
    sym = {"-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, ";": 0xBA, "'": 0xDE,
           ",": 0xBC, ".": 0xBE, "/": 0xBF, "\\": 0xDC, "`": 0xC0}
    if ch in sym:
        return sym[ch], False
    return 0, False


def _mouse_in(dx=0, dy=0, data=0, flags=0):
    inp = _INPUT()
    inp.type = INPUT_MOUSE
    inp.u.mi = _MOUSEINPUT(dx=int(dx), dy=int(dy), mouseData=data & 0xFFFFFFFF,
                           dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


def _send(inputs):
    if not inputs or _user32 is None:
        return
    n = len(inputs)
    arr = (_INPUT * n)(*inputs)
    sent = _user32.SendInput(n, ctypes.byref(arr), ctypes.sizeof(_INPUT))
    if sent != n:
        err = ctypes.get_last_error()
        raise RuntimeError(
            "ويندوز رفض الإدخال (كود %s). لو النافذة اللي قدامك شغالة كمسؤول، "
            "شغّل البرنامج كمسؤول برضه." % err)


def _utf16_units(ch):
    b = ch.encode("utf-16-le")
    return [b[i] | (b[i + 1] << 8) for i in range(0, len(b), 2)]


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]


def _guid(text):
    import uuid
    u = uuid.UUID(text.strip("{}"))
    g = _GUID()
    g.Data1 = u.time_low
    g.Data2 = u.time_mid
    g.Data3 = u.time_hi_version
    for i, b in enumerate(u.bytes[8:]):
        g.Data4[i] = b
    return g


_audio_lock = threading.Lock()
CLSID_MMDEVICE = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
IID_MMDEVICE_ENUM = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
IID_ENDPOINT_VOLUME = "{5CDF2C82-841E-4546-9722-0CF74078229A}"


def _vtbl(ptr, index, argtypes):
    table = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)(table[index])


def _endpoint_volume():
    """مؤشر IAudioEndpointVolume للجهاز الافتراضي، أو None."""
    if not IS_WIN:
        return None
    try:
        ole32 = ctypes.WinDLL("ole32")
        try:
            ole32.CoInitialize(None)
        except Exception:
            pass
        clsid = _guid(CLSID_MMDEVICE)
        iid_enum = _guid(IID_MMDEVICE_ENUM)
        iid_vol = _guid(IID_ENDPOINT_VOLUME)
        p_enum = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(clsid), None, 1,
                                    ctypes.byref(iid_enum), ctypes.byref(p_enum))
        if hr != 0 or not p_enum:
            return None
        get_default = _vtbl(p_enum, 4, [ctypes.c_int, ctypes.c_int,
                                        ctypes.POINTER(ctypes.c_void_p)])
        p_dev = ctypes.c_void_p()
        hr = get_default(p_enum, 0, 0, ctypes.byref(p_dev))
        if hr != 0 or not p_dev:
            return None
        activate = _vtbl(p_dev, 3, [ctypes.POINTER(_GUID), ctypes.c_ulong,
                                    ctypes.c_void_p,
                                    ctypes.POINTER(ctypes.c_void_p)])
        p_vol = ctypes.c_void_p()
        hr = activate(p_dev, ctypes.byref(iid_vol), 1, None, ctypes.byref(p_vol))
        if hr != 0 or not p_vol:
            return None
        return p_vol
    except Exception:
        return None


def _release(ptr):
    try:
        _vtbl(ptr, 2, [])(ptr)
    except Exception:
        pass


def audio_state():
    """{"level": 0-100, "muted": bool} من ويندوز نفسه، أو None لو مش متاح."""
    with _audio_lock:
        p = _endpoint_volume()
        if not p:
            return None
        try:
            get_level = _vtbl(p, 9, [ctypes.POINTER(ctypes.c_float)])
            lvl = ctypes.c_float()
            if get_level(p, ctypes.byref(lvl)) != 0:
                return None
            get_mute = _vtbl(p, 15, [ctypes.POINTER(ctypes.c_int)])
            mut = ctypes.c_int()
            if get_mute(p, ctypes.byref(mut)) != 0:
                return None
            return {"level": int(round(lvl.value * 100)), "muted": bool(mut.value)}
        except Exception:
            return None
        finally:
            _release(p)


def audio_set_level(percent):
    with _audio_lock:
        p = _endpoint_volume()
        if not p:
            return False
        try:
            value = max(0.0, min(1.0, float(percent) / 100.0))
            set_level = _vtbl(p, 7, [ctypes.c_float, ctypes.c_void_p])
            return set_level(p, ctypes.c_float(value), None) == 0
        except Exception:
            return False
        finally:
            _release(p)


def audio_set_mute(muted):
    with _audio_lock:
        p = _endpoint_volume()
        if not p:
            return False
        try:
            set_mute = _vtbl(p, 14, [ctypes.c_int, ctypes.c_void_p])
            return set_mute(p, 1 if muted else 0, None) == 0
        except Exception:
            return False
        finally:
            _release(p)


class ActionError(Exception):
    pass


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32),
                ("biXPelsPerMeter", ctypes.c_int32),
                ("biYPelsPerMeter", ctypes.c_int32),
                ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32)]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER),
                ("bmiColors", ctypes.c_uint32 * 3)]


SRCCOPY = 0x00CC0020
HALFTONE = 4
DIB_RGB_COLORS = 0


def png_encode(width, height, rgb):
    """PNG من بيانات RGB خام (من غير أي مكتبات زيادة)."""
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 1)) + chunk(b"IEND", b""))


_GRAB_PS = r"""$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$src = @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Windows.Forms;
public static class PcGrab {
    public static byte[] Shot(int targetW, long quality) {
        Rectangle r = SystemInformation.VirtualScreen;
        Bitmap full = new Bitmap(r.Width, r.Height, PixelFormat.Format24bppRgb);
        using (Graphics g = Graphics.FromImage(full)) {
            g.CopyFromScreen(r.X, r.Y, 0, 0, r.Size, CopyPixelOperation.SourceCopy);
        }
        int nw = targetW;
        int nh = (int)Math.Round((double)r.Height * (double)nw / (double)r.Width);
        if (nh < 2) nh = 2;
        Bitmap small = new Bitmap(nw, nh, PixelFormat.Format24bppRgb);
        using (Graphics g2 = Graphics.FromImage(small)) {
            g2.InterpolationMode = System.Drawing.Drawing2D.InterpolationMode.Bilinear;
            g2.PixelOffsetMode = System.Drawing.Drawing2D.PixelOffsetMode.Half;
            g2.DrawImage(full, 0, 0, nw, nh);
        }
        full.Dispose();
        ImageCodecInfo jpg = null;
        foreach (ImageCodecInfo c in ImageCodecInfo.GetImageEncoders()) {
            if (c.MimeType == "image/jpeg") { jpg = c; break; }
        }
        EncoderParameters ps = new EncoderParameters(1);
        ps.Param[0] = new EncoderParameter(System.Drawing.Imaging.Encoder.Quality, quality);
        MemoryStream ms = new MemoryStream();
        small.Save(ms, jpg, ps);
        small.Dispose();
        return ms.ToArray();
    }
}
'@
Add-Type -TypeDefinition $src -ReferencedAssemblies System.Drawing,System.Windows.Forms
$out = [Console]::OpenStandardOutput()
while ($true) {
    $line = [Console]::In.ReadLine()
    if ($null -eq $line) { break }
    $line = $line.Trim()
    if ($line -eq "Q") { break }
    $parts = $line.Split(" ")
    if ($parts.Length -lt 2) { continue }
    try {
        $bytes = [PcGrab]::Shot([int]$parts[0], [long]$parts[1])
        $head = [System.Text.Encoding]::ASCII.GetBytes("J$($bytes.Length)`n")
        $out.Write($head, 0, $head.Length)
        $out.Write($bytes, 0, $bytes.Length)
        $out.Flush()
    } catch {
        $head = [System.Text.Encoding]::ASCII.GetBytes("E`n")
        $out.Write($head, 0, $head.Length)
        $out.Flush()
    }
}"""

_grab_lock = threading.Lock()
_grab = [None, 0.0]


def _grab_script():
    path = os.path.join(tempfile.gettempdir(), "pcctl_grab.ps1")
    try:
        if (not os.path.exists(path)) or os.path.getsize(path) < 200:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_GRAB_PS)
    except Exception:
        return ""
    return path


def _grab_start():
    if not IS_WIN:
        return None
    script = _grab_script()
    if not script:
        return None
    try:
        proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, bufsize=0)
        _grab[0] = proc
        _grab[1] = time.time()
        return proc
    except Exception:
        _grab[0] = None
        return None


def jpeg_frame(width, quality=55):
    """صورة JPEG من الشاشة عن طريق مساعد PowerShell دائم (اسرع من PNG)."""
    width = int(width or 640)
    if width < 160:
        width = 160
    if width > 1600:
        width = 1600
    quality = int(quality or 55)
    if quality < 20:
        quality = 20
    if quality > 85:
        quality = 85
    with _grab_lock:
        proc = _grab[0]
        if proc is None or proc.poll() is not None:
            proc = _grab_start()
        if proc is None:
            return None
        try:
            proc.stdin.write(("%d %d\n" % (width, quality)).encode("ascii"))
            proc.stdin.flush()
            head = proc.stdout.readline()
            if not head:
                _grab[0] = None
                return None
            head = head.strip()
            if not head or head[:1] != b"J":
                return None
            size = int(head[1:])
            if size <= 0 or size > 4000000:
                return None
            data = proc.stdout.read(size)
            if not data or len(data) != size:
                _grab[0] = None
                return None
            _grab[1] = time.time()
            return data
        except Exception:
            _grab[0] = None
            return None


def capture_png(maxw):
    """صورة من شاشة الكمبيوتر، مصغّرة لعرض maxw، PNG."""
    if _user32 is None or _gdi32 is None:
        raise ActionError("صورة الشاشة شغالة على ويندوز بس")
    sw, sh = screen_size()
    if sw <= 0 or sh <= 0:
        raise ActionError("مش قادر أعرف مقاس الشاشة")
    maxw = int(maxw or 640)
    if maxw < 160:
        maxw = 160
    if maxw > sw:
        maxw = sw
    w = maxw
    h = int(round(float(sh) * w / float(sw)))
    if h < 2:
        h = 2
    hdc = _user32.GetDC(0)
    mdc = _gdi32.CreateCompatibleDC(hdc)
    bmp = _gdi32.CreateCompatibleBitmap(hdc, w, h)
    old = _gdi32.SelectObject(mdc, bmp)
    try:
        _gdi32.SetStretchBltMode(mdc, HALFTONE)
        _gdi32.StretchBlt(mdc, 0, 0, w, h, hdc, 0, 0, sw, sh, SRCCOPY)
        bi = _BITMAPINFO()
        bi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bi.bmiHeader.biWidth = w
        bi.bmiHeader.biHeight = -h
        bi.bmiHeader.biPlanes = 1
        bi.bmiHeader.biBitCount = 32
        bi.bmiHeader.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        got = _gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi),
                               DIB_RGB_COLORS)
        if not got:
            raise ActionError("مش قادر أقرا صورة الشاشة")
        src = buf.raw
    finally:
        try:
            _gdi32.SelectObject(mdc, old)
            _gdi32.DeleteObject(bmp)
            _gdi32.DeleteDC(mdc)
            _user32.ReleaseDC(0, hdc)
        except Exception:
            pass
    out = bytearray(w * h * 3)
    out[0::3] = src[2::4]
    out[1::3] = src[1::4]
    out[2::3] = src[0::4]
    return png_encode(w, h, bytes(out))


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


LANG_NAMES = {"ar": "عربي", "en": "English"}


def _hkl_lang(hkl):
    lang = int(hkl) & 0xFFFF
    if (lang & 0xFF) == 0x01:
        return "ar"
    return "en"


def active_lang():
    """لغة الكيبورد في البرنامج اللي قدامه على الكمبيوتر."""
    if _user32 is None:
        return ""
    try:
        hwnd = _user32.GetForegroundWindow()
        tid = _user32.GetWindowThreadProcessId(hwnd, None)
        hkl = _user32.GetKeyboardLayout(tid)
        if not hkl:
            hkl = _user32.GetKeyboardLayout(0)
        return _hkl_lang(hkl)
    except Exception:
        return ""


def find_hkl(want):
    """أول لغة مثبتة تطابق المطلوب (ar أو en)، وتحميلها لو مش محمّلة."""
    if _user32 is None:
        return 0
    want = "ar" if want == "ar" else "en"
    try:
        count = int(_user32.GetKeyboardLayoutList(0, None))
        if count > 0:
            buf = (ctypes.c_void_p * count)()
            got = int(_user32.GetKeyboardLayoutList(count, buf))
            for i in range(got):
                if _hkl_lang(buf[i]) == want:
                    return int(buf[i])
    except Exception:
        pass
    code = "00000C01" if want == "ar" else "00000409"
    try:
        hkl = _user32.LoadKeyboardLayoutW(code, 1)
        if hkl:
            return int(hkl)
    except Exception:
        pass
    return 0


def set_lang(want):
    """تغيير لغة الكيبورد للبرنامج اللي قدامه."""
    if _user32 is None:
        raise ActionError("مش قادر أغيّر لغة الكيبورد على النظام ده")
    hkl = find_hkl(want)
    if not hkl:
        raise ActionError("اللغة دي مش متثبتة على الكمبيوتر")
    WM_INPUTLANGCHANGEREQUEST = 0x0050
    done = False
    try:
        hwnd = _user32.GetForegroundWindow()
        if hwnd:
            _user32.PostMessageW(hwnd, WM_INPUTLANGCHANGEREQUEST, 0, hkl)
            done = True
    except Exception:
        pass
    try:
        _user32.ActivateKeyboardLayout(hkl, 0)
    except Exception:
        pass
    return hkl


def screen_size():
    if _user32 is None:
        return 0, 0
    try:
        return int(_user32.GetSystemMetrics(0)), int(_user32.GetSystemMetrics(1))
    except Exception:
        return 0, 0


def default_media_app():
    """البرنامج الافتراضي اللي ويندوز بيفتح بيه الميديا (من غير ما نفتح WMP)."""
    exts = (".mp4", ".mp3", ".mkv", ".m4a", ".avi")
    prog = ""
    for ext in exts:
        try:
            out = subprocess.run(
                ["reg", "query",
                 "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion"
                 "\\Explorer\\FileExts\\%s\\UserChoice" % ext,
                 "/v", "ProgId"],
                capture_output=True, timeout=6)
            text = out.stdout.decode("mbcs" if os.name == "nt" else "utf-8",
                                     "replace")
            if "ProgId" in text:
                part = text.split("ProgId")[-1]
                part = part.replace("REG_SZ", " ").strip()
                if part:
                    prog = part.split()[0]
                    break
        except Exception:
            continue
    return prog


def _reg_query(key, value="/ve"):
    """نقرا قيمة من الريجستري بأمر reg (من غير مكتبات زيادة)."""
    try:
        out = subprocess.run(["reg", "query", key, value],
                             capture_output=True, timeout=6)
    except Exception:
        return ""
    text = out.stdout.decode("mbcs" if os.name == "nt" else "utf-8", "replace")
    for line in text.splitlines():
        if "REG_SZ" in line:
            got = line.split("REG_SZ", 1)[1].strip()
            if got:
                return got
    return ""


def _exe_from_command(cmd):
    """نطلع مسار البرنامج من سطر الأمر اللي في الريجستري."""
    cmd = str(cmd or "").strip()
    if not cmd:
        return ""
    if cmd[0] == '"':
        end = cmd.find('"', 1)
        return cmd[1:end] if end > 1 else ""
    low = cmd.lower()
    idx = low.find(".exe")
    if idx < 0:
        return ""
    return cmd[:idx + 4].strip().strip('"')


MEDIA_PLAYERS = ("mpc-hc64.exe", "mpc-hc.exe", "vlc.exe",
                 "PotPlayerMini64.exe", "mpv.exe", "wmplayer.exe")

MEDIA_SUBPATHS = ("Windows Media Player" + os.sep + "wmplayer.exe",
                  "VideoLAN" + os.sep + "VLC" + os.sep + "vlc.exe",
                  "MPC-HC" + os.sep + "mpc-hc64.exe",
                  "MPC-HC" + os.sep + "mpc-hc.exe",
                  "DAUM" + os.sep + "PotPlayer" + os.sep
                  + "PotPlayerMini64.exe")


def media_launch_target():
    """(نوع، قيمة): ('exe', مسار برنامج) أو ('uri', لينك) أو ('', '').

    بنجيب البرنامج نفسه اللي ويندوز مسجله، مش بنبعت اسم ProgId كأنه ملف -
    ده اللي كان بيطلع رسالة "Windows cannot find".
    """
    prog = default_media_app()
    if prog and "!" in prog:
        return ("uri", "shell:AppsFolder" + os.sep + prog)
    if prog and not prog.lower().startswith("appx"):
        for root in ("HKEY_CLASSES_ROOT",
                     "HKEY_CURRENT_USER" + os.sep + "Software" + os.sep
                     + "Classes"):
            cmd = _reg_query(root + os.sep + prog + os.sep + "shell" + os.sep
                             + "open" + os.sep + "command")
            exe = _exe_from_command(cmd)
            if exe:
                exe = os.path.expandvars(exe)
                if os.path.basename(exe).lower() == "launchwinapp.exe":
                    continue
                if os.path.exists(exe):
                    return ("exe", exe)
    for name in MEDIA_PLAYERS:
        for root in ("HKEY_LOCAL_MACHINE", "HKEY_CURRENT_USER"):
            got = _reg_query(root + os.sep + "SOFTWARE" + os.sep + "Microsoft"
                             + os.sep + "Windows" + os.sep
                             + "CurrentVersion" + os.sep + "App Paths"
                             + os.sep + name)
            got = os.path.expandvars(str(got or "").strip().strip('"'))
            if got and os.path.exists(got):
                return ("exe", got)
    for base in (os.environ.get("ProgramFiles", ""),
                 os.environ.get("ProgramFiles(x86)", ""),
                 os.environ.get("LOCALAPPDATA", ""),
                 os.environ.get("SystemRoot", "")):
        if not base:
            continue
        for sub in MEDIA_SUBPATHS:
            path = os.path.join(base, sub)
            if os.path.exists(path):
                return ("exe", path)
    # آخر حل: اختصار مشغل في قائمة ابدأ
    for base in (os.environ.get("ProgramData", ""),
                 os.environ.get("APPDATA", "")):
        if not base:
            continue
        root = os.path.join(base, "Microsoft", "Windows", "Start Menu",
                            "Programs")
        if not os.path.isdir(root):
            continue
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                low = f.lower()
                if not low.endswith(".lnk"):
                    continue
                if ("media player classic" in low or low.startswith("vlc")
                        or "potplayer" in low or "mpc-hc" in low
                        or "windows media player" in low):
                    return ("lnk", os.path.join(dirpath, f))
    return ("", "")


def open_default_media():
    """بيفتح مشغل الميديا الافتراضي من غير أي اسم ملف مخترع."""
    kind, target = media_launch_target()
    if kind == "exe":
        try:
            subprocess.Popen([target], close_fds=True)
            return "بفتح " + os.path.basename(target)
        except Exception as exc:
            DIAG.add("ERR", "open player %r: %r" % (target, exc))
    if kind == "uri":
        try:
            subprocess.Popen(["explorer.exe", target])
            return "بفتح المشغل"
        except Exception as exc:
            DIAG.add("ERR", "open uri %r: %r" % (target, exc))
    if kind == "lnk":
        try:
            os.startfile(target)
            return "بفتح المشغل"
        except Exception as exc:
            DIAG.add("ERR", "open lnk %r: %r" % (target, exc))
    for uri in ("mswindowsmusic:", "shell:MusicLibrary"):
        try:
            os.startfile(uri)
            return "بفتح الموسيقى"
        except Exception:
            continue
    raise ActionError("مش لاقي مشغل ميديا على الجهاز")


class WindowsPC(object):
    name = "windows"

    def move(self, dx, dy):
        """حركة نسبية بس بنحط المؤشر في مكانه على طول (SetCursorPos)."""
        if _user32 is not None:
            pos = _POINT()
            try:
                if _user32.GetCursorPos(ctypes.byref(pos)):
                    _user32.SetCursorPos(int(pos.x) + int(dx), int(pos.y) + int(dy))
                    return
            except Exception:
                pass
        _send([_mouse_in(dx=dx, dy=dy, flags=MOUSEEVENTF_MOVE)])

    def move_abs(self, x, y):
        """حركة مطلقة: x و y من 0 لـ 1 بالنسبة لشاشة الكمبيوتر."""
        if _user32 is None:
            raise ActionError("مش قادر أحرك الماوس على النظام ده")
        sw, sh = screen_size()
        if sw <= 0 or sh <= 0:
            raise ActionError("مش قادر أعرف مقاس شاشة الكمبيوتر")
        px = int(round(float(x) * (sw - 1)))
        py = int(round(float(y) * (sh - 1)))
        if px < 0:
            px = 0
        elif px > sw - 1:
            px = sw - 1
        if py < 0:
            py = 0
        elif py > sh - 1:
            py = sh - 1
        _user32.SetCursorPos(px, py)
        try:
            ax = int(round(px * 65535.0 / max(1, sw - 1)))
            ay = int(round(py * 65535.0 / max(1, sh - 1)))
            _send([_mouse_in(dx=ax, dy=ay,
                             flags=MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
                             | MOUSEEVENTF_VIRTUALDESK)])
        except Exception:
            pass

    def click(self, button="left", count=1):
        table = {"left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
                 "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
                 "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP)}
        if button not in table:
            raise ActionError("زر ماوس مش معروف")
        down, up = table[button]
        for i in range(max(1, min(3, count))):
            if i:
                time.sleep(0.06)
            _send([_mouse_in(flags=down), _mouse_in(flags=up)])

    def button_down(self, button="left"):
        table = {"left": MOUSEEVENTF_LEFTDOWN, "right": MOUSEEVENTF_RIGHTDOWN,
                 "middle": MOUSEEVENTF_MIDDLEDOWN}
        if button not in table:
            raise ActionError("زر ماوس مش معروف")
        _send([_mouse_in(flags=table[button])])

    def button_up(self, button="left"):
        table = {"left": MOUSEEVENTF_LEFTUP, "right": MOUSEEVENTF_RIGHTUP,
                 "middle": MOUSEEVENTF_MIDDLEUP}
        if button not in table:
            raise ActionError("زر ماوس مش معروف")
        _send([_mouse_in(flags=table[button])])

    def scroll(self, amount, horizontal=False):
        step = 120 * max(-10, min(10, int(amount)))
        flags = MOUSEEVENTF_HWHEEL if horizontal else MOUSEEVENTF_WHEEL
        _send([_mouse_in(data=step, flags=flags)])

    def _tap(self, vk):
        ext = KEYEVENTF_EXTENDEDKEY if vk in EXTENDED_KEYS else 0
        sc = _vk_scan(vk)
        _send([_key_in(vk=vk, scan=sc, flags=ext),
               _key_in(vk=vk, scan=sc, flags=ext | KEYEVENTF_KEYUP)])

    def tap(self, name):
        key = str(name).strip().lower()
        if key not in VK:
            raise ActionError("مفتاح مش معروف: %s" % name)
        self._tap(VK[key])

    def combo(self, spec):
        parts = [p.strip().lower() for p in str(spec).split("+") if p.strip()]
        if not parts:
            raise ActionError("اختصار فاضي")
        for p in parts:
            if p not in VK:
                raise ActionError("مفتاح مش معروف: %s" % p)
        mods = [VK[p] for p in parts[:-1]]
        last = VK[parts[-1]]
        lsc = _vk_scan(last)
        lext = KEYEVENTF_EXTENDEDKEY if last in EXTENDED_KEYS else 0
        seq = [_key_in(vk=m, scan=_vk_scan(m)) for m in mods]
        seq.append(_key_in(vk=last, scan=lsc, flags=lext))
        seq.append(_key_in(vk=last, scan=lsc, flags=lext | KEYEVENTF_KEYUP))
        for m in reversed(mods):
            seq.append(_key_in(vk=m, scan=_vk_scan(m), flags=KEYEVENTF_KEYUP))
        _send(seq)

    def type_text(self, text):
        text = str(text)
        if len(text) > 4000:
            text = text[:4000]
        chunk = []
        for ch in text:
            if ch == "\n" or ch == "\r":
                sc = _vk_scan(0x0D)
                chunk += [_key_in(vk=0x0D, scan=sc),
                          _key_in(vk=0x0D, scan=sc, flags=KEYEVENTF_KEYUP)]
                continue
            if ch == "\t":
                sc = _vk_scan(0x09)
                chunk += [_key_in(vk=0x09, scan=sc),
                          _key_in(vk=0x09, scan=sc, flags=KEYEVENTF_KEYUP)]
                continue
            vk, need_shift = _char_vk(ch)
            if vk:
                sc = _vk_scan(vk)
                if need_shift:
                    ssc = _vk_scan(0x10)
                    chunk.append(_key_in(vk=0x10, scan=ssc))
                chunk.append(_key_in(vk=vk, scan=sc))
                chunk.append(_key_in(vk=vk, scan=sc, flags=KEYEVENTF_KEYUP))
                if need_shift:
                    chunk.append(_key_in(vk=0x10, scan=ssc,
                                         flags=KEYEVENTF_KEYUP))
            else:
                for unit in _utf16_units(ch):
                    chunk.append(_key_in(scan=unit, flags=KEYEVENTF_UNICODE))
                    chunk.append(_key_in(scan=unit,
                                         flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
            if len(chunk) >= 200:
                _send(chunk)
                chunk = []
                time.sleep(0.01)
        if chunk:
            _send(chunk)

    def open(self, target):
        target = str(target).strip()
        if not target:
            raise ActionError("مفيش حاجة مكتوبة")
        low = target.lower()
        if low in ("player", "media_player"):
            return open_default_media()
        if low == "browser":
            target = "https://www.google.com"
            low = target.lower()
        try:
            looks_like_path = (
                low.startswith(("http://", "https://", "www.", "ms-settings:",
                                "shell:", "mailto:"))
                or os.path.exists(target)
                or (len(target) > 2 and target[1] == ":" and target[2] in "\\/")
            )
            if looks_like_path:
                os.startfile(target)
            else:
                subprocess.Popen(target, shell=False)
        except FileNotFoundError:
            raise ActionError("مش لاقي حاجة اسمها %s" % target)
        except OSError as exc:
            raise ActionError("مش قادر أفتح %s (%s)" % (target, exc))

    def lock(self):
        if _user32 is None or not _user32.LockWorkStation():
            raise ActionError("مش قادر أقفل الكمبيوتر")

    def power(self, what):
        what = str(what or "").lower()
        try:
            if what == "shutdown":
                subprocess.Popen(["shutdown", "/s", "/t", "0"])
            elif what == "restart":
                subprocess.Popen(["shutdown", "/r", "/t", "0"])
            elif what == "sleep":
                ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
            elif what == "lock":
                self.lock()
            else:
                raise ActionError("أمر طاقة مش معروف")
        except ActionError:
            raise
        except Exception as exc:
            raise ActionError("مش قادر أنفذ الأمر (%s)" % exc)

    MEDIA_ALIASES = {"mute": "volume_mute", "volume_mute": "volume_mute",
                     "volume_up": "volume_up", "volume_down": "volume_down",
                     "play_pause": "media_play_pause", "play": "media_play_pause",
                     "next": "media_next", "prev": "media_prev",
                     "stop": "media_stop"}

    def type_clip(self, text, send=False):
        clipboard_set(text)
        time.sleep(0.06)
        self.combo("ctrl+v")
        if send:
            time.sleep(0.18)
            self._tap(VK["enter"])

    def media(self, name):
        key = self.MEDIA_ALIASES.get(str(name).strip().lower())
        if key is None or key not in VK:
            raise ActionError("أمر صوت مش معروف")
        self._tap(VK[key])


class NoBackend(object):
    name = "unsupported"

    def _no(self, *a, **k):
        raise ActionError("البرنامج ده متظبط لويندوز بس. النظام الحالي: %s" % sys.platform)

    move = move_abs = click = scroll = tap = combo = type_text = open = lock = media = power = _no
    type_clip = _no


def make_backend():
    if IS_WIN and _user32 is not None:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
        return WindowsPC()
    return NoBackend()


# ---------------------------------------------------------------------------
# تنفيذ الأوامر الجاية من الفون
# ---------------------------------------------------------------------------


def _int(value, default=0, lo=-1000, hi=1000):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))



# ---------------------------------------------------------------------------
# محرك الأوامر بالكلام: يفهم العربي وينفذ على الكمبيوتر
# ---------------------------------------------------------------------------

_AR_DIAC = dict.fromkeys(list(range(0x064B, 0x0653)) + [0x0670])
_AR_FOLD = {0x0623: 0x0627, 0x0625: 0x0627, 0x0622: 0x0627, 0x0649: 0x064A,
            0x0626: 0x064A, 0x0629: 0x0647, 0x0624: 0x0648}


def ar_norm(text):
    s = str(text or "").translate(_AR_DIAC)
    out = []
    for ch in s:
        o = ord(ch)
        if o in _AR_FOLD:
            ch = chr(_AR_FOLD[o])
        if ch.isalnum():
            out.append(ch.lower())
        else:
            out.append(" ")
    return " ".join("".join(out).split())


def _strip_al(x):
    if x.startswith("\u0627\u0644") and len(x) >= 4:
        return x[2:]
    return x


VERB_OPEN = ("افتح", "افتحي", "شغل", "شغلي", "اعرض", "روح", "خدني",
             "open", "show", "run", "launch")
DRIVE_WORDS = ("بارتيشن", "برتيشن", "درايف", "قرص", "سواق", "partition",
               "drive", "disk", "هارد")
LETTERS = {"سي": "c", "دي": "d", "دال": "d", "اي": "e", "اف": "f",
           "جي": "g", "جيم": "g", "اتش": "h", "ايتش": "h", "بي": "b",
           "زد": "z", "واي": "y", "اكس": "x", "كيو": "q", "دبليو": "w",
           "تي": "t", "ار": "r", "ام": "m", "ان": "n",
           "او": "o", "كاف": "k", "لام": "l"}

PROGRAM_ALIASES = {
    "الحاسبه": "calc", "حاسبه": "calc", "calculator": "calc",
    "المفكره": "notepad", "مفكره": "notepad", "notepad": "notepad",
    "الرسام": "mspaint", "رسام": "mspaint", "paint": "mspaint",
    "الوورد": "winword", "وورد": "winword", "word": "winword",
    "الاكسل": "excel", "اكسل": "excel", "excel": "excel",
    "الطرفيه": "cmd", "الاوامر": "cmd", "cmd": "cmd",
    "الاعدادات": "ms-settings:", "اعدادات": "ms-settings:", "settings": "ms-settings:",
    "الكاميرا": "microsoft.windows.camera:", "كاميرا": "microsoft.windows.camera:",
    "الاله الحاسبه": "calc", "حاسبه اله": "calc",
}

SYSTEM_DIRS = {"windows", "program files", "program files (x86)", "programdata",
               "$recycle.bin", "system volume information", "recovery",
               "perflogs", "appdata", "node_modules", ".git", "windows.old",
               "msocache", "boot", "config.msi", "intel", "drivers",
               "system32", "syswow64", "winsxs", "assembly", "installer"}
PREFERRED = {"desktop", "documents", "downloads", "pictures", "videos", "music",
             "سطح المكتب", "المستندات", "التنزيلات", "الصور", "الفيديو", "الموسيقي"}

_FOLDER_CACHE = {}


def fixed_roots():
    if not IS_WIN:
        return ["/"]
    roots = []
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if mask & (1 << i):
                root = chr(65 + i) + ":\\"
                if ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(root)) == 3:
                    roots.append(root)
    except Exception:
        roots = []
    return roots or ["C:\\"]


def find_folders(name, budget=4.0, max_depth=4, cap=8):
    target = ar_norm(name)
    roots = fixed_roots()
    if not target:
        return [], roots
    hit = _FOLDER_CACHE.get(target)
    if hit and (time.time() - hit[0]) < 120:
        return hit[1], roots
    exact, starts = [], []
    t0 = time.time()
    for root in roots:
        if time.time() - t0 > budget:
            break
        base = root.rstrip("\\").count(os.sep)
        for dirpath, dirnames, _files in os.walk(root, topdown=True):
            if time.time() - t0 > budget:
                break
            if dirpath.count(os.sep) - base >= max_depth:
                dirnames[:] = []
                continue
            keep = []
            for d in dirnames:
                nd = ar_norm(d)
                full = os.path.join(dirpath, d)
                if nd == target:
                    exact.append(full)
                elif nd.startswith(target) and len(nd) <= len(target) + 14:
                    starts.append(full)
                if nd in SYSTEM_DIRS:
                    continue
                keep.append(d)
            dirnames[:] = keep

    def key(path):
        nm = ar_norm(os.path.basename(path))
        sysd = 1 if any(ar_norm(x) in SYSTEM_DIRS for x in path.split(os.sep)) else 0
        pref = 0 if nm in PREFERRED else 1
        return (sysd, pref, path.rstrip("\\").count(os.sep), path.lower())

    hits = sorted(set(exact), key=key)
    seen = set(hits)
    for path in sorted(set(starts), key=key):
        if path not in seen:
            hits.append(path)
            seen.add(path)
    hits = hits[:cap]
    _FOLDER_CACHE[target] = (time.time(), hits)
    return hits, roots


def find_programs(name):
    target = ar_norm(name)
    if not target:
        return []
    dirs = []
    pd = os.environ.get("ProgramData")
    ad = os.environ.get("APPDATA")
    if pd:
        dirs.append(os.path.join(pd, "Microsoft", "Windows", "Start Menu", "Programs"))
    if ad:
        dirs.append(os.path.join(ad, "Microsoft", "Windows", "Start Menu", "Programs"))
    exact, starts = [], []
    for base in dirs:
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, files in os.walk(base):
            for f in files:
                if not f.lower().endswith(".lnk"):
                    continue
                nm = ar_norm(os.path.splitext(f)[0])
                full = os.path.join(dirpath, f)
                if nm == target:
                    exact.append(full)
                elif nm.startswith(target):
                    starts.append(full)
    return exact + starts


SEARCH_VERBS = ("ابحث", "بحث", "دور", "دورلي", "لاقي", "search", "find")


APP_BUILTINS = {
    "whatsapp": ["whatsapp"],
    "واتساب": ["whatsapp"], "واتس": ["whatsapp"], "الواتس": ["whatsapp"],
    "telegram": ["telegram"], "تليجرام": ["telegram"], "تلجرام": ["telegram"],
    "chrome": ["chrome"], "كروم": ["chrome"], "جوجل كروم": ["chrome"],
    "edge": ["msedge"], "ايدج": ["msedge"],
    "firefox": ["firefox"], "فايرفوكس": ["firefox"],
    "calc": ["calc"], "الحاسبه": ["calc"], "حاسبه": ["calc"],
    "notepad": ["notepad"], "المفكره": ["notepad"], "مفكره": ["notepad"],
    "mspaint": ["mspaint"], "الرسام": ["mspaint"], "رسام": ["mspaint"],
    "settings": ["ms-settings:"], "الاعدادات": ["ms-settings:"],
    "اعدادات": ["ms-settings:"],
    "explorer": ["explorer"], "الاكسبلورر": ["explorer"],
    "اكسبلورر": ["explorer"], "مستكشف الملفات": ["explorer"],
    "youtube": ["https://www.youtube.com"], "يوتيوب": ["https://www.youtube.com"],
    "الفيوتيوب": ["https://www.youtube.com"],
    "vlc": ["vlc"], "في ال سي": ["vlc"],
    "word": ["winword"], "وورد": ["winword"], "الوورد": ["winword"],
    "excel": ["excel"], "اكسل": ["excel"], "الاكسل": ["excel"],
    "cmd": ["cmd"], "الطرفيه": ["cmd"],
    "camera": ["microsoft.windows.camera:"], "الكاميرا": ["microsoft.windows.camera:"],
    "store": ["ms-windows-store:"], "المتجر": ["ms-windows-store:"],
}

_APP_INDEX = {"at": 0.0, "items": []}


def _start_menu_dirs():
    dirs = []
    for env in ("ProgramData", "APPDATA"):
        base = os.environ.get(env)
        if base:
            dirs.append(os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs"))
    return [d for d in dirs if os.path.isdir(d)]


def _registry_app_paths():
    out = []
    if not IS_WIN:
        return out
    try:
        import winreg
    except Exception:
        return out
    keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
    ]
    for root, path in keys:
        try:
            with winreg.OpenKey(root, path) as k:
                i = 0
                while True:
                    try:
                        name = winreg.EnumKey(k, i)
                    except OSError:
                        break
                    i += 1
                    try:
                        with winreg.OpenKey(k, name) as sk:
                            val = winreg.QueryValue(sk, None)
                    except OSError:
                        continue
                    if val:
                        out.append((os.path.splitext(name)[0], val))
        except OSError:
            continue
    return out


def _program_files_exes():
    out = []
    bases = []
    for env in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
        b = os.environ.get(env)
        if not b:
            continue
        bases.append(os.path.join(b, "Programs") if env == "LOCALAPPDATA" else b)
    for base in bases:
        if not os.path.isdir(base):
            continue
        try:
            top = os.listdir(base)
        except OSError:
            continue
        for name in top:
            full = os.path.join(base, name)
            if not os.path.isdir(full):
                continue
            exe = os.path.join(full, name + ".exe")
            if os.path.isfile(exe):
                out.append((name, exe))
            for sub in ("bin", "app"):
                exe2 = os.path.join(full, sub, name + ".exe")
                if os.path.isfile(exe2):
                    out.append((name, exe2))
    return out


def app_index():
    if _APP_INDEX["items"] and (time.time() - _APP_INDEX["at"]) < 300:
        return _APP_INDEX["items"]
    items = []
    seen = set()

    def add(name, target):
        key = (ar_norm(name), str(target).lower())
        if key in seen or not name:
            return
        seen.add(key)
        items.append((ar_norm(name), str(target)))

    for d in _start_menu_dirs():
        for dirpath, _dn, files in os.walk(d):
            for f in files:
                if f.lower().endswith(".lnk"):
                    add(os.path.splitext(f)[0], os.path.join(dirpath, f))
    for name, target in _registry_app_paths():
        add(name, target)
    for name, target in _program_files_exes():
        add(name, target)
    _APP_INDEX["items"] = items
    _APP_INDEX["at"] = time.time()
    return items


def find_apps(name, cap=8):
    t = ar_norm(name)
    if not t:
        return []
    out = []

    def push(target):
        if target and target not in out:
            out.append(target)

    bare = _strip_al(t)
    built = []
    for key, targets in APP_BUILTINS.items():
        if t == key or bare == key or t.startswith(key) or key.startswith(bare):
            for tg in targets:
                if tg not in built:
                    built.append(tg)
    if built:
        return built[:cap]
    exact, starts, contains, fuzzy = [], [], [], []
    for nm, target in app_index():
        if nm == t:
            exact.append(target)
        elif nm.startswith(t):
            starts.append(target)
        elif t in nm:
            contains.append(target)
        elif difflib.SequenceMatcher(None, t, nm).ratio() >= 0.8:
            fuzzy.append(target)
    for bucket in (exact, starts, contains, fuzzy):
        for target in bucket:
            push(target)
            if len(out) >= cap:
                return out
    return out


def _drive_from(words):
    for i, x in enumerate(words):
        if x in DRIVE_WORDS or _strip_al(x) in DRIVE_WORDS:
            for y in words[i + 1:]:
                if len(y) == 1 and "a" <= y <= "z":
                    return y
                if y in LETTERS:
                    return LETTERS[y]
    if any(w in VERB_OPEN for w in words) or any(w in SEARCH_VERBS for w in words):
        for x in words:
            if len(x) == 1 and "a" <= x <= "z":
                return x
            if x in LETTERS:
                return LETTERS[x]
            if _strip_al(x) in LETTERS:
                return LETTERS[_strip_al(x)]
    return None


def _folder_name(words):
    marks = ("فولدر", "فولدرز", "فولدرات", "مجلد", "مجلدات", "folder", "folders")
    for i, x in enumerate(words):
        if x in marks or _strip_al(x) in marks:
            rest = [y for y in words[i + 1:]
                    if y not in ("اللي", "اسمه", "اسمها", "بتاع", "بتاعت", "ال")]
            if rest:
                return " ".join(rest)
    return None


def _after_verb(words):
    if len(words) > 1 and words[0] in VERB_OPEN:
        return " ".join(words[1:])
    return None


SHELL_DIRS = ("Desktop", "Documents", "Downloads")


def _user_dir(name):
    home = os.path.expanduser("~")
    for cand in (name, name.lower()):
        path = os.path.join(home, cand)
        if os.path.isdir(path):
            return path
    return None


def _search_roots(where):
    if where == "desktop":
        d = _user_dir("Desktop")
        return [d] if d else []
    if isinstance(where, tuple) and where[0] == "drive":
        return [where[1].upper() + ":\\"]
    roots = []
    for nm in SHELL_DIRS:
        d = _user_dir(nm)
        if d:
            roots.append(d)
    roots.extend(fixed_roots())
    out = []
    for r in roots:
        if r and r not in out:
            out.append(r)
    return out


def find_items(name, where=None, want="any", budget=5.0, max_depth=5, cap=8):
    target = ar_norm(name)
    roots = _search_roots(where)
    if not target or not roots:
        return [], roots
    cache_key = "item:%s:%s:%s" % (target, where, want)
    hit = _FOLDER_CACHE.get(cache_key)
    if hit and (time.time() - hit[0]) < 120:
        return hit[1], roots

    exact, starts = [], []
    t0 = time.time()
    for root in roots:
        if time.time() - t0 > budget:
            break
        base = root.rstrip("\\").count(os.sep)
        for dirpath, dirnames, files in os.walk(root, topdown=True):
            if time.time() - t0 > budget:
                break
            if dirpath.count(os.sep) - base >= max_depth:
                dirnames[:] = []
                continue
            keep = []
            for d in dirnames:
                nd = ar_norm(d)
                full = os.path.join(dirpath, d)
                if want in ("any", "dir"):
                    if nd == target:
                        exact.append(full)
                    elif nd.startswith(target) and len(nd) <= len(target) + 14:
                        starts.append(full)
                if nd in SYSTEM_DIRS:
                    continue
                keep.append(d)
            dirnames[:] = keep
            if want in ("any", "file"):
                for f in files:
                    stem = os.path.splitext(f)[0]
                    nf = ar_norm(f)
                    if nf == target or ar_norm(stem) == target:
                        exact.append(os.path.join(dirpath, f))
                    elif nf.startswith(target) and len(nf) <= len(target) + 14:
                        starts.append(os.path.join(dirpath, f))

    shell = set()
    for nm in SHELL_DIRS:
        d = _user_dir(nm)
        if d:
            shell.add(d.rstrip("\\").lower())

    def key(path):
        parent = os.path.dirname(path).rstrip("\\").lower()
        pref = 0 if parent in shell else 1
        sysd = 1 if any(ar_norm(x) in SYSTEM_DIRS for x in path.split(os.sep)) else 0
        return (pref, sysd, path.rstrip("\\").count(os.sep), path.lower())

    hits = sorted(set(exact), key=key)
    seen = set(hits)
    for path in sorted(set(starts), key=key):
        if path not in seen:
            hits.append(path)
            seen.add(path)
    hits = hits[:cap]
    _FOLDER_CACHE[cache_key] = (time.time(), hits)
    return hits, roots


def _full_path(raw):
    m = re.search(r"[A-Za-z]:[\\/]", raw)
    if not m:
        return None
    cand = raw[m.start():].strip().strip('"').strip("'")
    cand = cand.rstrip(" .،؛")
    return cand or None


FILE_MARKS = ("ملف", "ملفات", "file", "files")
STOP_WORDS = ("في", "من", "على", "علي", "سطح", "المكتب", "اللي", "الملف",
              "الملفات", "بارتيشن", "درايف", "قرص")


def _file_query(words, text):
    if not any(w in FILE_MARKS or _strip_al(w) in FILE_MARKS for w in words):
        return None
    name = None
    for i, x in enumerate(words):
        if x in ("اسمه", "اسمها", "باسم", "name", "called"):
            name = " ".join(words[i + 1:])
            break
    if not name:
        for i, x in enumerate(words):
            if x in FILE_MARKS or _strip_al(x) in FILE_MARKS:
                name = " ".join([y for y in words[i + 1:] if y not in STOP_WORDS])
                break
    if not name:
        return None
    where = None
    if ("سطح" in words and "المكتب" in words) or "desktop" in text:
        where = "desktop"
    else:
        drv = _drive_from(words)
        if drv:
            where = ("drive", drv)
    return {"name": name, "where": where}


def _named_item(words):
    for i, x in enumerate(words):
        if x in ("اسمه", "اسمها", "باسم"):
            rest = [y for y in words[i + 1:] if y != "اللي"]
            if rest:
                return " ".join(rest)
    return None


ORDINALS = {
    "الاول": 1, "اول": 1, "اولاني": 1, "واحد": 1, "واحده": 1,
    "التاني": 2, "تاني": 2, "تانيه": 2, "اتنين": 2, "اثنين": 2,
    "التالت": 3, "تالت": 3, "تالته": 3, "تلاته": 3, "ثلاثه": 3, "الثالث": 3,
    "الثاني": 2, "ثاني": 2,
    "الرابع": 4, "رابع": 4, "رابعه": 4, "اربعه": 4,
    "الخامس": 5, "خامس": 5, "خمسه": 5,
    "السادس": 6, "سادس": 6, "سته": 6,
    "السابع": 7, "سابع": 7, "سبعه": 7,
    "الثامن": 8, "تامن": 8, "ثامن": 8, "ثمانيه": 8, "تمانيه": 8,
    "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8,
}

_CHOICES = {"list": [], "at": 0.0}


def _selection(text):
    w = strip_filler(ar_norm(text).split())
    w = [x for x in w if x not in VERB_OPEN and
         x not in ("رقم", "اختار", "هات", "افتحلي", "رقمه")]
    if len(w) != 1:
        return None
    return ORDINALS.get(w[0])


FILLER = ("يا", "من", "فضلك", "لو", "سمحت", "ممكن", "ياريت", "برجاء",
          "بقى", "كمان", "بليز", "please", "عايز", "عايزه", "عايزة",
          "محتاج", "لي", "ليا", "هو", "هي")


def strip_filler(words):
    out = [x for x in words if x not in FILLER]
    return out or words


def parse_command(text):
    raw = str(text or "").strip()
    n = ar_norm(raw)
    if not n:
        return {"kind": "none", "heard": raw}
    w = strip_filler(n.split())

    def sub(*a):
        return any(x in n for x in a)

    path = _full_path(raw)
    if path:
        return {"kind": "path", "heard": raw, "path": path,
                "label": "بفتح: " + path}

    fq = _file_query(w, n)
    if fq:
        return {"kind": "file", "heard": raw, "name": fq["name"],
                "where": fq["where"],
                "label": "بدور على ملف: " + fq["name"]}

    if sub("فك الكتم", "شغل الصوت", "رجع الصوت", "unmute", "الصوت يرجع"):
        return {"kind": "cmd", "heard": raw, "label": "بشغّل الصوت",
                "data": {"cmd": "mute_set", "muted": False}}
    if sub("كتم", "اسكت", "اقفل الصوت", "mute"):
        return {"kind": "cmd", "heard": raw, "label": "بكتم الصوت",
                "data": {"cmd": "mute_set", "muted": True}}
    if n in ("وقف", "كمل", "شغل", "شغل شويه", "وقف شويه", "بلاي", "play", "pause"):
        return {"kind": "cmd", "heard": raw, "label": "تشغيل / إيقاف الميديا",
                "data": {"cmd": "media", "media": "play_pause"}}
    if sub("وقف الموسيقي", "وقف الاغنيه", "وقف الفيديو", "شغل الموسيقي",
           "شغل الاغنيه", "شغل الفيديو", "كمل", "play", "pause", "بلاي"):
        return {"kind": "cmd", "heard": raw, "label": "تشغيل / إيقاف الميديا",
                "data": {"cmd": "media", "media": "play_pause"}}
    if sub("اللي بعده", "اللي بعدها", "بعدها", "التالي", "بعد كده", "الحلقه الجايه",
           "الحلقه الجاية", "الجاية", "الجايه", "next track", "next"):
        return {"kind": "cmd", "heard": raw, "label": "اللي بعده",
                "data": {"cmd": "media", "media": "next"}}
    if sub("اللي قبله", "اللي قبلها", "قبلها", "السابق", "اللي فاتت", "فاتت",
           "previous", "prev"):
        return {"kind": "cmd", "heard": raw, "label": "اللي قبله",
                "data": {"cmd": "media", "media": "prev"}}
    if sub("علي الصوت", "علي صوت", "ارفع الصوت", "زود الصوت", "الصوت اعلي",
           "اعلي الصوت", "volume up"):
        return {"kind": "cmd", "heard": raw, "label": "الصوت أعلى",
                "data": {"cmd": "volume_step", "delta": 8}}
    if sub("وطي", "نزل الصوت", "قلل الصوت", "اخفض", "اوطي", "الصوت اوطا",
           "volume down"):
        return {"kind": "cmd", "heard": raw, "label": "الصوت أوطى",
                "data": {"cmd": "volume_step", "delta": -8}}
    if sub("واتس", "واتساب", "whatsapp"):
        return {"kind": "app", "heard": raw, "app": "whatsapp",
                "label": "بفتح واتساب"}
    if sub("مشغل الميديا", "مشغل الفيديو", "الميديا بلاير", "media player",
           "مشغل الموسيقي"):
        return {"kind": "cmd", "heard": raw, "label": "بفتح مشغل الميديا",
                "data": {"cmd": "open", "target": "player"}}
    if sub("جوجل", "قوقل", "google"):
        return {"kind": "cmd", "heard": raw, "label": "بفتح جوجل",
                "data": {"cmd": "open", "target": "https://www.google.com"}}
    if sub("المتصفح", "البراوزر", "براوزر", "browser", "الانترنت"):
        return {"kind": "cmd", "heard": raw, "label": "بفتح المتصفح",
                "data": {"cmd": "open", "target": "browser"}}
    if sub("ماي كمبيوتر", "ماي كومبيوتر", "my computer", "this pc",
           "جهاز الكمبيوتر", "الكمبيوتر", "الملفات"):
        return {"kind": "cmd", "heard": raw, "label": "بفتح ماي كمبيوتر",
                "data": {"cmd": "open", "target": "shell:MyComputerFolder"}}

    name = _folder_name(w)
    if name:
        drv = _drive_from(w)
        return {"kind": "folder", "heard": raw, "name": name,
                "where": ("drive", drv) if drv else None,
                "label": "بدور على فولدر: " + name}
    drive = _drive_from(w)
    if drive:
        return {"kind": "drive", "heard": raw, "drive": drive,
                "label": "بفتح بارتيشن " + drive.upper()}
    name = _named_item(w)
    if name:
        return {"kind": "item", "heard": raw, "name": name, "where": None,
                "label": "بدور على: " + name}
    name = _after_verb(w)
    if name:
        return {"kind": "program", "heard": raw, "name": name,
                "label": "بفتح: " + name}
    guess = " ".join([x for x in w if x not in VERB_OPEN])
    if guess and len(guess) > 2:
        return {"kind": "item", "heard": raw, "name": guess, "where": None,
                "label": "بدور على: " + guess}
    return {"kind": "none", "heard": raw}


def _open_app(pc, name, heard, label):
    alias = PROGRAM_ALIASES.get(ar_norm(name))
    if alias:
        pc.open(alias)
        return {"ok": True, "heard": heard, "label": "بفتح " + name, "say": "بيفتح"}
    hits = find_apps(name)
    if not hits:
        try:
            pc.open(name)
            return {"ok": True, "heard": heard, "label": label, "say": "بيفتح"}
        except ActionError:
            raise ActionError("مش لاقي برنامج اسمه %s على الكمبيوتر" % name)
    if len(hits) == 1:
        _CHOICES["list"] = []
        pc.open(hits[0])
        shown = os.path.splitext(os.path.basename(str(hits[0]).replace("\\", "/")))[0]
        return {"ok": True, "heard": heard, "label": "بفتح " + (shown or name),
                "say": "بيفتح"}
    _CHOICES["list"] = list(hits)
    _CHOICES["at"] = time.time()
    choices = []
    for i, h in enumerate(hits):
        shown = os.path.splitext(os.path.basename(str(h).replace("\\", "/")))[0] or h
        choices.append({"label": "%d) %s\n%s" % (i + 1, shown, h), "path": h})
    return {"ok": True, "heard": heard,
            "label": "لقيت %d برامج - قول رقم أو دوس عليه" % len(hits),
            "choices": choices}


TYPE_RE = re.compile(r"(?:^|\s)(?:و\s?)?(?:اكتب|اكتبي|type|write)\s+(.+)$",
                      re.IGNORECASE | re.DOTALL)
SEND_RE = re.compile(r"\s*(?:و\s?)?(?:وابعت|وابعتها|وابعته|وابعتلي|and send|send it)\s*$",
                     re.IGNORECASE)


def _type_request(text):
    m = TYPE_RE.search(str(text or ""))
    if not m:
        return None
    body = m.group(1).strip()
    send = False
    m2 = SEND_RE.search(body)
    if m2:
        send = True
        body = body[:m2.start()].strip()
    if not body:
        return None
    return {"text": body, "send": send, "before": str(text or "")[:m.start()].strip()}


def run_say(pc, text):
    req = _type_request(text)
    if req:
        done = ""
        if req["before"]:
            first = parse_command(req["before"])
            if first.get("kind") == "cmd":
                run_action(pc, dict(first["data"]))
                done = first.get("label", "") + " ثم "
            elif first.get("kind") == "app":
                hits = find_programs(first["app"])
                if not hits:
                    raise ActionError("مش لاقي واتساب على الكمبيوتر")
                pc.open(hits[0])
                done = "بفتح واتساب ثم "
        pc.type_clip(req["text"], req["send"])
        return {"ok": True, "heard": text,
                "label": done + ("بكتب: " if not req["send"] else "بكتب وببعت: ") + req["text"],
                "say": "اتكتب" if not req["send"] else "اتبعت"}

    sel = _selection(text)
    if sel and _CHOICES["list"] and (time.time() - _CHOICES["at"]) < 900:
        if 1 <= sel <= len(_CHOICES["list"]):
            path = _CHOICES["list"][sel - 1]
            _CHOICES["list"] = []
            pc.open(path)
            return {"ok": True, "heard": text, "label": "بفتح: " + path,
                    "say": "بيفتح"}
        return {"ok": False, "heard": text,
                "error": "مفيش رقم %d في القايمة. القايمة فيها %d."
                         % (sel, len(_CHOICES["list"]))}
    p = parse_command(text)
    kind = p.get("kind")
    heard = p.get("heard", text)
    if kind == "none":
        return {"ok": False, "heard": heard,
                "error": "مش فاهم الطلب. جرب: افتح ماي كمبيوتر، افتح بارتيشن دي، "
                         "افتح فولدر أفلام، افتح جوجل، علي الصوت، وطي الصوت."}
    if kind == "cmd":
        msg = run_action(pc, dict(p["data"]))
        return {"ok": True, "heard": heard, "label": p["label"], "say": msg}
    if kind == "drive":
        target = p["drive"].upper() + ":\\"
        if not os.path.exists(target):
            return {"ok": False, "heard": heard,
                    "error": "مفيش بارتيشن اسمه %s على الكمبيوتر" % target}
        pc.open(target)
        return {"ok": True, "heard": heard, "label": p["label"], "say": "بيفتح"}
    if kind == "path":
        path = p["path"]
        if not os.path.exists(path):
            return {"ok": False, "heard": heard,
                    "error": "المسار ده مش موجود: " + path}
        pc.open(path)
        return {"ok": True, "heard": heard, "label": "بفتح: " + path,
                "say": "بيفتح"}
    if kind in ("folder", "file", "item"):
        name = p.get("name") or ""
        if kind == "folder" and ar_norm(name) in ("ويندوز", "windows"):
            path = os.environ.get("SystemRoot") or "C:\\Windows"
            pc.open(path)
            return {"ok": True, "heard": heard, "label": "بفتح " + path,
                    "say": "بيفتح"}
        want = {"folder": "dir", "file": "file", "item": "any"}[kind]
        hits, roots = find_items(name, where=p.get("where"), want=want)
        if not hits:
            return {"ok": False, "heard": heard,
                    "label": "مفيش حاجة اسمها " + name,
                    "error": "مفيش حاجة بالاسم ده. دورت في: " + " ، ".join(roots)}
        exacts = []
        tn = ar_norm(name)
        for h in hits:
            base = os.path.basename(h.rstrip("\\"))
            if ar_norm(base) == tn or ar_norm(os.path.splitext(base)[0]) == tn:
                exacts.append(h)
        if len(exacts) == 1:
            _CHOICES["list"] = []
            pc.open(exacts[0])
            return {"ok": True, "heard": heard, "label": "بفتح: " + exacts[0],
                    "say": "بيفتح"}
        if len(hits) == 1:
            pc.open(hits[0])
            return {"ok": True, "heard": heard, "label": "بفتح: " + hits[0],
                    "say": "بيفتح"}
        _CHOICES["list"] = list(hits)
        _CHOICES["at"] = time.time()
        choices = []
        for i, h in enumerate(hits):
            nm = os.path.basename(h.rstrip("\\")) or h
            choices.append({"label": "%d) %s\n%s" % (i + 1, nm, h), "path": h})
        return {"ok": True, "heard": heard,
                "label": "لقيت %d - قول رقم أو دوس عليه" % len(hits),
                "choices": choices}
    if kind == "app":
        return _open_app(pc, p["app"], heard, p["label"])
    if kind == "program":
        return _open_app(pc, p["name"], heard, p["label"])
    return {"ok": False, "heard": heard, "error": "مش فاهم الطلب"}


def clipboard_set(text):
    if not IS_WIN:
        raise ActionError("الكليبورد بيشتغل على ويندوز بس")
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002
    u32 = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    if not u32.OpenClipboard(None):
        raise ActionError("مش قادر أستخدم الكليبورد")
    try:
        u32.EmptyClipboard()
        data = str(text)
        size = (len(data) + 1) * 2
        handle = k32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not handle:
            raise ActionError("مش قادر أحجز مكان في الكليبورد")
        ptr = k32.GlobalLock(handle)
        ctypes.memmove(ptr, ctypes.create_unicode_buffer(data), size)
        k32.GlobalUnlock(handle)
        if not u32.SetClipboardData(CF_UNICODETEXT, handle):
            raise ActionError("مش قادر أحط الكلام في الكليبورد")
    finally:
        u32.CloseClipboard()


SCREEN_OFF = [False]


ES_CONTINUOUS = 0x80000000
ES_DISPLAY_REQUIRED = 0x00000002
_wake_at = [0.0]


def wake_display(force=False):
    """يصحّي الشاشة زي أي ماوس حقيقي: تنبيه النظام + أمر تشغيل + حركة صغيرة."""
    now = time.time()
    if not force and (now - _wake_at[0]) < 1.2:
        return
    _wake_at[0] = now
    if _user32 is None:
        return
    try:
        _user32.SetThreadExecutionState(ES_CONTINUOUS | ES_DISPLAY_REQUIRED)
        time.sleep(0.03)
        _user32.SetThreadExecutionState(ES_CONTINUOUS)
    except Exception:
        pass
    try:
        monitor_power(-1)
    except Exception:
        pass
    try:
        pos = _POINT()
        if _user32.GetCursorPos(ctypes.byref(pos)):
            _user32.SetCursorPos(int(pos.x) + 1, int(pos.y))
            _user32.SetCursorPos(int(pos.x), int(pos.y))
    except Exception:
        pass


def monitor_power(state):
    """state 2 = طفي الشاشة، -1 = رجعها."""
    if _user32 is None:
        raise ActionError("مش قادر أطفي الشاشة على النظام ده")
    HWND_BROADCAST = 0xFFFF
    WM_SYSCOMMAND = 0x0112
    SC_MONITORPOWER = 0xF170
    try:
        _user32.SendMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER,
                             int(state))
    except Exception as exc:
        raise ActionError("مش قادر أتحكم في الشاشة (%s)" % exc)


def mac_info():
    """(mac, iface, wireless) لأول كارت شبكة متوصل."""
    macs = []
    iface = ""
    wireless = False
    try:
        out = subprocess.check_output(["getmac", "/v", "/fo", "csv", "/nh"],
                                      stderr=subprocess.DEVNULL, timeout=8)
        txt = out.decode("utf-8", "replace")
        for line in txt.splitlines():
            line = line.replace('"', "")
            found = re.findall(r"([0-9A-Fa-f]{2}(?:-|:)[0-9A-Fa-f]{2}"
                               r"(?:-|:)[0-9A-Fa-f]{2}(?:-|:)[0-9A-Fa-f]{2}"
                               r"(?:-|:)[0-9A-Fa-f]{2}(?:-|:)[0-9A-Fa-f]{2})",
                               line)
            if not found:
                continue
            mac = found[0].replace("-", ":").upper()
            if mac in macs:
                continue
            macs.append(mac)
            low = line.lower()
            if ("wi-fi" in low or "wifi" in low or "wlan" in low
                    or "wireless" in low or "لاسلكي" in line):
                wireless = True
                if not iface:
                    iface = line.strip(",")
    except Exception:
        pass
    if not macs:
        try:
            import uuid
            n = uuid.getnode()
            if (n >> 40) % 2 == 0:
                macs.append(":".join("%02X" % ((n >> s) & 0xFF)
                                     for s in range(40, -1, -8)))
        except Exception:
            pass
    return (macs[0] if macs else ""), iface, wireless


def wol_send(mac, ip=None):
    clean = re.sub(r"[^0-9A-Fa-f]", "", str(mac or ""))
    if len(clean) != 12:
        raise ActionError("مش لاقي عنوان MAC سليم للكمبيوتر")
    body = bytes(int(clean[i:i + 2], 16) for i in range(0, 12, 2))
    packet = b"\xff" * 6 + body * 16
    targets = ["255.255.255.255"]
    if ip:
        bits = str(ip).split(".")
        if len(bits) == 4:
            targets.append("%s.%s.%s.255" % (bits[0], bits[1], bits[2]))
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for target in targets:
            for port in (9, 7):
                try:
                    sock.sendto(packet, (target, port))
                except Exception:
                    pass
    finally:
        sock.close()
    return targets


_INPUT_LOCK = threading.Lock()


def run_action(pc, data):
    t0 = time.time()
    with _INPUT_LOCK:
        try:
            out = _run_action(pc, data)
        except ActionError as exc:
            DIAG.add("ERR", "%s -> %s" % (_brief(data), exc))
            raise
        except Exception as exc:
            DIAG.add("ERR", "%s -> %r" % (_brief(data), exc))
            raise
        DIAG.add("IN", "%s ok %dms"
                 % (_brief(data), int((time.time() - t0) * 1000)))
        return out


def _run_action(pc, data):
    cmd = str(data.get("cmd") or "").strip().lower()
    if cmd == "sensor":
        return {"ok": True}
    if cmd != "screen":
        try:
            if SCREEN_OFF[0]:
                SCREEN_OFF[0] = False
                wake_display(True)
            else:
                wake_display()
        except Exception:
            pass
    if cmd == "move":
        if data.get("ax") is not None and data.get("ay") is not None:
            try:
                ax = float(data.get("ax"))
                ay = float(data.get("ay"))
            except (TypeError, ValueError):
                raise ActionError("إحداثيات مش مفهومة")
            pc.move_abs(ax, ay)
            return "الماوس اتحرك"
        dx = _int(data.get("dx"), 0, -1200, 1200)
        dy = _int(data.get("dy"), 0, -1200, 1200)
        pc.move(dx, dy)
        return "الماوس اتحرك"
    if cmd == "click":
        button = str(data.get("button") or "left").lower()
        count = _int(data.get("count"), 1, 1, 3)
        pc.click(button, count)
        return "تم الضغط"
    if cmd in ("drag_start", "drag_end"):
        try:
            ax = float(data.get("ax"))
            ay = float(data.get("ay"))
        except (TypeError, ValueError):
            raise ActionError("إحداثيات مش مفهومة")
        pc.move_abs(ax, ay)
        if cmd == "drag_start":
            pc.button_down("left")
            return "ماسك"
        pc.button_up("left")
        return "سايب"
    if cmd == "mouse_down":
        pc.button_down(str(data.get("button") or "left").lower())
        return "ماسك"
    if cmd == "mouse_up":
        pc.button_up(str(data.get("button") or "left").lower())
        return "سايب"
    if cmd == "scroll":
        amount = _int(data.get("amount"), 1, -10, 10)
        pc.scroll(amount, bool(data.get("horizontal")))
        return "سكرول"
    if cmd == "key":
        reps = _int(data.get("repeat"), 1, 1, 30)
        for i in range(reps):
            if i:
                time.sleep(0.02)
            pc.tap(data.get("key"))
        return "تم"
    if cmd == "combo":
        reps = _int(data.get("repeat"), 1, 1, 20)
        for i in range(reps):
            if i:
                time.sleep(0.02)
            pc.combo(data.get("combo"))
        return "تم"
    if cmd == "type":
        text = data.get("text")
        if not isinstance(text, str) or not text:
            raise ActionError("مفيش كلام")
        pc.type_text(text)
        return "اتكتب"
    if cmd == "open":
        pc.open(data.get("target"))
        return "بيفتح"
    if cmd == "lock":
        pc.lock()
        return "بيقفل"
    if cmd == "media_toggle":
        pc.media("play_pause")
        app_state = data.get("state")
        playing = not bool(app_state)
        return {"ok": True, "say": "شغال" if playing else "وقف",
                "playing": playing}
    if cmd == "media":
        pc.media(data.get("media"))
        return "تم"
    if cmd == "volume_step":
        delta = _int(data.get("delta"), 4, -50, 50)
        state = audio_state()
        if state is None:
            pc.media("volume_up" if delta > 0 else "volume_down")
            return "الصوت اتغير"
        new_level = max(0, min(100, state["level"] + delta))
        if not audio_set_level(new_level):
            raise ActionError("مش قادر أغير الصوت")
        return "الصوت %d" % new_level
    if cmd == "volume_set":
        level = _int(data.get("level"), 0, 0, 100)
        if not audio_set_level(level):
            raise ActionError("مش قادر أغير الصوت")
        return "الصوت %d" % level
    if cmd == "mute_set":
        want = bool(data.get("muted"))
        if not audio_set_mute(want):
            raise ActionError("مش قادر أغير الكتم")
        return "مكتوم" if want else "الصوت رجع"
    if cmd == "power":
        pc.power(data.get("action"))
        return "تم"
    if cmd == "screen":
        on = bool(data.get("on"))
        monitor_power(-1 if on else 2)
        SCREEN_OFF[0] = not on
        return "الشاشة رجعت" if on else "الشاشة اتطفت. أي أمر جديد بيرجعها"
    if cmd == "wake":
        mac = str(SETTINGS.get("mac") or "").strip() or mac_info()[0]
        if not mac:
            raise ActionError("مش لاقي عنوان MAC للكمبيوتر")
        wol_send(mac, SETTINGS.get("ip") or None)
        return "بعتت أمر التنشيط للكمبيوتر"
    if cmd == "lang":
        want = str(data.get("to") or "").strip().lower()
        if want not in ("ar", "en"):
            raise ActionError("لغة مش معروفة")
        set_lang(want)
        return "الكيبورد بقى %s" % LANG_NAMES[want]
    if cmd == "mac":
        mac, iface, wireless = mac_info()
        return "MAC: %s" % (mac or "مش معروف")
    raise ActionError("أمر مش معروف")


# ---------------------------------------------------------------------------
# السيرفر
# ---------------------------------------------------------------------------


WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


class WSConn(object):
    """اتصال WebSocket بسيط: قراءة وكتابة الفريمات."""

    def __init__(self, conn):
        self.conn = conn
        self.buf = b""

    def _fill(self, n):
        while len(self.buf) < n:
            try:
                chunk = self.conn.recv(65536)
            except Exception:
                return False
            if not chunk:
                return False
            self.buf += chunk
        return True

    def read(self, n):
        if n <= 0:
            return b""
        if not self._fill(n):
            return None
        out = self.buf[:n]
        self.buf = self.buf[n:]
        return out

    def frame(self):
        head = self.read(2)
        if not head:
            return None
        opcode = head[0] & 0x0F
        masked = head[1] & 0x80
        ln = head[1] & 0x7F
        if ln == 126:
            ext = self.read(2)
            if ext is None:
                return None
            ln = struct.unpack(">H", ext)[0]
        elif ln == 127:
            ext = self.read(8)
            if ext is None:
                return None
            ln = struct.unpack(">Q", ext)[0]
        if ln > 2000000:
            return None
        mask = self.read(4) if masked else b"\x00\x00\x00\x00"
        if mask is None:
            return None
        data = self.read(ln)
        if data is None:
            return None
        if masked:
            data = bytes(bytearray([data[i] ^ mask[i % 4] for i in range(len(data))]))
        return opcode, data

    def send(self, opcode, payload):
        head = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            head.append(n)
        elif n < 65536:
            head.append(126)
            head += struct.pack(">H", n)
        else:
            head.append(127)
            head += struct.pack(">Q", n)
        self.conn.sendall(bytes(head) + payload)

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass


class WSServer(threading.Thread):
    """سيرفر WebSocket صغير: حركة الماوس وصورة الشاشة."""

    def __init__(self, app, port, tls=False):
        threading.Thread.__init__(self)
        self.daemon = True
        self.app = app
        self.port = int(port)
        self.tls = bool(tls)
        self.stopping = False

    def run(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind(("0.0.0.0", self.port))
            srv.listen(8)
        except Exception:
            return
        if self.tls:
            try:
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                here = os.path.dirname(os.path.abspath(__file__))
                ctx.load_cert_chain(os.path.join(here, "cert.pem"),
                                    os.path.join(here, "key.pem"))
            except Exception:
                return
        while not self.stopping:
            try:
                conn, addr = srv.accept()
            except Exception:
                return
            if self.tls:
                try:
                    conn = ctx.wrap_socket(conn, server_side=True)
                except Exception:
                    try:
                        conn.close()
                    except Exception:
                        pass
                    continue
            threading.Thread(target=self.serve, args=(conn,),
                             daemon=True).start()

    def serve(self, conn):
        ws = None
        try:
            ws = WSConn(conn)
            req = b""
            while b"\r\n\r\n" not in req:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                req += chunk
                if len(req) > 16384:
                    return
            head, rest = req.split(b"\r\n\r\n", 1)
            ws.buf = rest
            text = head.decode("latin-1", "replace")
            lines = text.split("\r\n")
            first = lines[0].split(" ")
            path = first[1] if len(first) > 1 else "/"
            key = ""
            for line in lines[1:]:
                if line.lower().startswith("sec-websocket-key:"):
                    key = line.split(":", 1)[1].strip()
            qs = parse_qs(urlsplit(path).query)
            if self.app.check_pin(qs.get("pin", [None])[0]) != "ok":
                conn.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                return
            if not key:
                conn.sendall(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
                return
            accept = base64.b64encode(
                hashlib.sha1((key + WS_GUID).encode()).digest()).decode()
            conn.sendall(("HTTP/1.1 101 Switching Protocols\r\n"
                          "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                          "Sec-WebSocket-Accept: %s\r\n\r\n" % accept).encode())
            DIAG.add("WS", "open %s" % path)
            self.loop(ws)
        except Exception as exc:
            DIAG.add("ERR", "ws %r" % (exc,))
        finally:
            DIAG.add("WS", "closed")
            if getattr(self, "held", False):
                # لو الفون اتقطع وهو ماسك، بنسيب الزرار عشان ما يعلقش
                self.held = False
                try:
                    self.app.pc.button_up("left")
                except Exception:
                    pass
            if ws is not None:
                ws.close()
            else:
                try:
                    conn.close()
                except Exception:
                    pass

    def loop(self, ws):
        stop = threading.Event()
        try:
            while True:
                got = ws.frame()
                if got is None:
                    break
                opcode, data = got
                if opcode == 0x8:
                    break
                if opcode == 0x9:
                    ws.send(0xA, data)
                    continue
                if opcode == 0x2 and len(data) >= 5:
                    kind = data[0]
                    x = struct.unpack(">H", data[1:3])[0] / 65535.0
                    y = struct.unpack(">H", data[3:5])[0] / 65535.0
                    try:
                        with _INPUT_LOCK:
                            self.app.pc.move_abs(x, y)
                            if kind == 0x02:
                                self.app.pc.click("left", 1)
                            elif kind == 0x03:
                                self.app.pc.click("right", 1)
                            elif kind == 0x04:
                                self.app.pc.button_down("left")
                                self.held = True
                            elif kind == 0x05:
                                self.app.pc.button_up("left")
                                self.held = False
                    except Exception:
                        pass
                    self.app.note_request()
                    continue
                if opcode == 0x1:
                    try:
                        msg = json.loads(data.decode("utf-8", "replace"))
                    except Exception:
                        continue
                    if isinstance(msg, dict) and msg.get("t") == "screen":
                        if msg.get("on"):
                            width = int(msg.get("w") or 640)
                            fps = float(msg.get("fps") or 3)
                            if fps < 1:
                                fps = 1
                            if fps > 30:
                                fps = 30
                            old = getattr(self, "_own", None)
                            if old is not None:
                                try:
                                    old.set()
                                except Exception:
                                    pass
                            own = threading.Event()
                            self._own = own
                            threading.Thread(target=self.stream,
                                             args=(ws, width, fps, stop, own),
                                             daemon=True).start()
                        else:
                            stop.set()
                            old = getattr(self, "_own", None)
                            if old is not None:
                                try:
                                    old.set()
                                except Exception:
                                    pass
        finally:
            stop.set()

    def stream(self, ws, width, fps, stop, own=None):
        gap = 1.0 / fps
        qual = 52 if int(width) >= 1080 else 55
        n = 0
        tot = 0.0
        fails = 0
        said_fallback = False

        def dead():
            return stop.is_set() or (own is not None and own.is_set())

        DIAG.add("SCR", "start w=%d fps=%.0f q=%d" % (int(width), fps, qual))
        while not dead():
            t0 = time.time()
            png = None
            try:
                jpg = jpeg_frame(width, qual)
                if not jpg and not said_fallback:
                    said_fallback = True
                    DIAG.add("SCR", "jpeg encoder failed -> png fallback")
                png = jpg if jpg else capture_png(width)
            except ActionError as exc:
                DIAG.add("SCR", "capture error: %s" % exc)
                try:
                    ws.send(0x1, json.dumps({"t": "err",
                                             "say": str(exc)}).encode())
                except Exception:
                    pass
                break
            except Exception as exc:
                fails += 1
                DIAG.add("SCR", "capture failed %d: %r" % (fails, exc))
                if fails >= 5:
                    break
                time.sleep(0.25)
                continue
            if not png:
                fails += 1
                DIAG.add("SCR", "empty frame %d" % fails)
                if fails >= 5:
                    break
                time.sleep(0.15)
                continue
            fails = 0
            try:
                ws.send(0x2, b"\x11" + png)
            except Exception as exc:
                DIAG.add("SCR", "send failed: %r" % (exc,))
                break
            spent = time.time() - t0
            n += 1
            tot += spent
            if n % 20 == 0:
                DIAG.add("SCR", "frames=%d avg=%.0fms w=%d fps=%.0f"
                         % (n, tot / n * 1000.0, int(width), fps))
            wait = gap - spent
            if wait > 0:
                time.sleep(wait)
        DIAG.add("SCR", "stop frames=%d avg=%.0fms"
                 % (n, (tot / n * 1000.0) if n else 0.0))
        if not dead():
            # القناة اتكسرت والسوكت لسه مفتوح: نقفله عشان الفون يعيد لوحده
            DIAG.add("SCR", "closing dead frame socket")
            try:
                ws.close()
            except Exception:
                pass


class App(object):
    def __init__(self, pc, pin, port, ip):
        self.pc = pc
        self.pin = str(pin)
        self.port = int(port)
        self.ip = ip
        self.started = time.time()
        self.last = "لسه مفيش أوامر"
        DIAG.add("APP", "start v%s port=%d ip=%s pid=%d"
                 % (VERSION, self.port, self.ip, os.getpid()))
        self.hits = 0
        self.fails = 0
        self.lock_until = 0.0
        self.lock = threading.Lock()
        self.reqs_total = 0
        self.req_stamps = []
        self.open_conns = 0
        self.stat_lock = threading.Lock()
        self.tls_port = 0

    def note_request(self):
        now = time.time()
        try:
            with self.stat_lock:
                self.reqs_total += 1
                self.req_stamps.append(now)
                if len(self.req_stamps) > 500:
                    del self.req_stamps[:250]
        except Exception:
            pass

    def rate(self):
        now = time.time()
        try:
            with self.stat_lock:
                self.req_stamps = [s for s in self.req_stamps if now - s <= 5.0]
                count = len(self.req_stamps)
        except Exception:
            return 0.0
        return count / 5.0 if count else 0.0

    @property
    def url(self):
        """اللينك الرئيسي: https لو الشهادة شغالة، وإلا http."""
        if self.tls_port:
            return "https://%s:%d" % (self.ip, self.tls_port)
        return "http://%s:%d" % (self.ip, self.port)

    @property
    def url_plain(self):
        return "http://%s:%d" % (self.ip, self.port + 1)

    @property
    def url_with_pin(self):
        return "%s/?pin=%s" % (self.url, self.pin)

    @property
    def url_https(self):
        if not self.tls_port:
            return ""
        return "https://%s:%d" % (self.ip, self.tls_port)

    @property
    def url_plain_pin(self):
        return "%s/?pin=%s" % (self.url_plain, self.pin)

    @property
    def url_https_pin(self):
        if not self.tls_port:
            return ""
        return "%s/?pin=%s" % (self.url_https, self.pin)

    def check_pin(self, value):
        with self.lock:
            now = time.time()
            if now < self.lock_until:
                return "locked"
            if value is None or str(value) == "":
                return "bad"
            if str(value) == self.pin:
                self.fails = 0
                return "ok"
            self.fails += 1
            if self.fails >= 8:
                self.fails = 0
                self.lock_until = now + 60.0
                return "locked"
            return "bad"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    # نقفل الاتصال الفاضي بعد 5 ثواني، فمفيش اتصالات بتتراكم
    timeout = 5
    server_version = "PCControl/" + VERSION

    def log_message(self, fmt, *args):
        return

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store, max-age=0")
            self.end_headers()
            if body:
                self.wfile.write(body)
        except Exception:
            pass

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        try:
            self.server.app.note_request()
        except Exception:
            pass
        try:
            self._get()
        except Exception as exc:
            DIAG.add("ERR", "GET %r -> %r" % (self.path, exc))
            self._json(500, {"ok": False, "error": "خطأ داخلي"})

    def _get(self):
        parts = urlsplit(self.path)
        path = parts.path
        app = self.server.app
        if path in ("/", "/index.html"):
            self._send(200, PHONE_UI, "text/html; charset=utf-8")
            return
        if path == "/api/ping":
            qs = parse_qs(parts.query)
            got = qs.get("pin", [None])[0]
            res = app.check_pin(got)
            sw, sh = screen_size()
            self._json(200, {"ok": True, "auth": res == "ok",
                             "name": socket.gethostname(),
                             "version": VERSION, "sw": sw, "sh": sh,
                             "lang": active_lang()})
            return
        if path == "/api/volume":
            qs = parse_qs(parts.query)
            if app.check_pin(qs.get("pin", [None])[0]) != "ok":
                self._json(403, {"ok": False, "auth": True, "error": "الرقم غلط"})
                return
            state = audio_state()
            if state is None:
                self._json(200, {"ok": True, "known": False})
                return
            self._json(200, {"ok": True, "known": True,
                             "level": state["level"], "muted": state["muted"]})
            return
        if path == "/api/log":
            qs = parse_qs(parts.query)
            if app.check_pin(qs.get("pin", [None])[0]) != "ok":
                self._json(403, {"ok": False, "auth": True,
                                 "error": "الرقم غلط"})
                return
            out = {"ok": True, "lines": DIAG.tail(qs.get("n", ["200"])[0])}
            out.update(DIAG.info())
            self._json(200, out)
            return
        if path == "/manifest.json":
            man = {
                "name": "جهاز التحكم - وليد فتحي",
                "short_name": "التحكم",
                "description": "تحكم في الكمبيوتر من الفون على نفس الواي فاي",
                "id": "/",
                "start_url": "/?pin=" + app.pin,
                "scope": "/",
                "display": "standalone",
                "display_override": ["standalone", "fullscreen"],
                "orientation": "any",
                "background_color": "#07070a",
                "theme_color": "#07070a",
                "lang": "ar",
                "dir": "rtl",
                "icons": [
                    {"src": "/icon-192.png", "sizes": "192x192",
                     "type": "image/png", "purpose": "any"},
                    {"src": "/icon-512.png", "sizes": "512x512",
                     "type": "image/png", "purpose": "any"},
                    {"src": "/icon-maskable-512.png", "sizes": "512x512",
                     "type": "image/png", "purpose": "maskable"},
                ],
            }
            self._send(200, json.dumps(man, ensure_ascii=False),
                       "application/manifest+json; charset=utf-8")
            return
        if path in ("/icon-192.png", "/icon-512.png",
                    "/icon-maskable-512.png", "/apple-touch-icon.png"):
            fp = os.path.join(_HERE, path.lstrip("/"))
            data = b""
            if os.path.exists(fp):
                try:
                    with open(fp, "rb") as fh:
                        data = fh.read()
                except Exception:
                    data = b""
            if not data:
                b64 = _ICON_B64.get(path.lstrip("/"))
                if b64:
                    try:
                        data = base64.b64decode(b64)
                    except Exception:
                        data = b""
            if data:
                self._send(200, data, "image/png")
            else:
                self._json(404, {"ok": False, "error": "مش موجود"})
            return
        if path in ("/ca.crt", "/ca.pem", "/cert.pem"):
            data = b""
            try:
                with open(CERT_FILE, "rb") as fh:
                    data = fh.read()
            except Exception:
                data = b""
            if data:
                self._send(200, data, "application/x-x509-ca-cert")
            else:
                self._json(404, {"ok": False, "error": "مش موجود"})
            return
        if path == "/ca.html":
            self._send(200, CA_HTML, "text/html; charset=utf-8")
            return
        if path == "/sw.js":
            self._send(200, SW_JS, "application/javascript; charset=utf-8")
            return
        if path == "/offline.html":
            self._send(200, OFFLINE_HTML, "text/html; charset=utf-8")
            return
        if path == "/favicon.ico":
            self._send(204, b"")
            return
        self._json(404, {"ok": False, "error": "مش موجود"})

    def do_POST(self):
        try:
            self.server.app.note_request()
        except Exception:
            pass
        parts = urlsplit(self.path)
        if parts.path != "/api/do":
            self._json(404, {"ok": False, "error": "مش موجود"})
            return
        app = self.server.app
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 200000:
            self._json(400, {"ok": False, "error": "طلب فاضي"})
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError
        except Exception as exc:
            DIAG.add("ERR", "bad body from %s: %r"
                     % (self.client_address[0], exc))
            self._json(400, {"ok": False, "error": "طلب مش مفهوم"})
            return

        cmd0 = str(data.get("cmd") or "").strip().lower()
        if cmd0 != "sensor":
            DIAG.add("REQ", "%s %s" % (self.client_address[0], _brief(data)))
        if cmd0 == "say":
            if app.check_pin(data.get("pin")) != "ok":
                self._json(403, {"ok": False, "auth": True, "error": "الرقم غلط"})
                return
            try:
                out = run_say(app.pc, data.get("text"))
            except ActionError as exc:
                out = {"ok": False, "error": str(exc)}
            except Exception as exc:
                out = {"ok": False, "error": "حصل خطأ: %s" % exc}
            app.hits += 1
            app.last = "%s  (%s)" % (out.get("label") or out.get("error") or "",
                                     time.strftime("%H:%M:%S"))
            self._json(200, out)
            return
        if cmd0 == "open_path":
            if app.check_pin(data.get("pin")) != "ok":
                self._json(403, {"ok": False, "auth": True, "error": "الرقم غلط"})
                return
            path = str(data.get("path") or "")
            if not path or not os.path.isdir(path):
                self._json(200, {"ok": False, "error": "المسار ده مش موجود"})
                return
            try:
                app.pc.open(path)
            except ActionError as exc:
                self._json(200, {"ok": False, "error": str(exc)})
                return
            self._json(200, {"ok": True, "say": "بيفتح", "label": "بفتح " + path})
            return

        res = app.check_pin(data.get("pin"))
        if res == "locked":
            self._json(429, {"ok": False, "auth": True,
                             "error": "محاولات كتير غلط. استنى دقيقة وجرب تاني."})
            return
        if res == "bad":
            self._json(403, {"ok": False, "auth": True, "error": "الرقم غلط"})
            return

        try:
            msg = run_action(app.pc, data)
        except ActionError as exc:
            app.last = "خطأ: %s" % exc
            self._json(200, {"ok": False, "error": str(exc)})
            return
        except Exception as exc:
            app.last = "خطأ: %s" % exc
            self._json(200, {"ok": False, "error": "حصل خطأ: %s" % exc})
            return

        app.hits += 1
        if isinstance(msg, dict):
            out = {"ok": True}
            out.update(msg)
            app.last = "%s  (%s)" % (out.get("say") or "",
                                     time.strftime("%H:%M:%S"))
            self._json(200, out)
            return
        app.last = "%s  (%s)" % (msg, time.strftime("%H:%M:%S"))
        self._json(200, {"ok": True, "say": msg})


def all_ips():
    """كل عناوين IPv4 المحلية (الشبكة + هوت سبوت الفون لو موجود)."""
    found = []
    try:
        import socket as _s
        out = subprocess.run(["ipconfig"], capture_output=True, timeout=8)
        text = out.stdout.decode("mbcs" if os.name == "nt" else "utf-8", "replace")
        for line in text.splitlines():
            line = line.strip()
            for token in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", line):
                if token.startswith("127.") or token.endswith(".255"):
                    continue
                if token not in found:
                    found.append(token)
    except Exception:
        pass
    if not found:
        try:
            found.append(lan_ip())
        except Exception:
            pass
    return found


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        finally:
            s.close()
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not ip.startswith("127."):
                return ip
    except OSError:
        pass
    return "127.0.0.1"




CA_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#07070a">
<title>تثبيت الشهادة</title>
<style>
html,body{margin:0;background:#07070a;color:#e8e8f0;
 font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif}
.wrap{padding:18px 16px 40px;max-width:520px;margin:0 auto}
h1{font-size:20px;margin:6px 0 4px}
p{font-size:15px;line-height:1.8;color:#b6bccb;margin:8px 0}
ol{font-size:15px;line-height:1.9;color:#dfe3ec;padding-inline-start:22px}
li{margin:6px 0}
.b{display:block;text-align:center;padding:14px;border-radius:12px;
 background:#1d4ed8;color:#fff;font-size:17px;font-weight:800;
 text-decoration:none;margin:16px 0}
.g{display:block;text-align:center;padding:12px;border-radius:12px;
 background:#1b1b26;border:1px solid #2a2a38;color:#cfd6e4;
 text-decoration:none;margin:10px 0;font-size:15px}
.n{font-size:13px;color:#7d8496;line-height:1.7;margin-top:14px}
</style></head><body><div class="wrap">
<h1>تثبيت الشهادة على الفون</h1>
<p>دي خطوة مرة واحدة بس. بعدها كروم مش هيحذّرك تاني، والمايك هيتشتغل، وتقدر تضيف الصفحة للشاشة الرئيسية كتطبيق.</p>
<a class="b" href="/ca.crt">تحميل الشهادة</a>
<p>بعد ما تنزّل الملف، اعمل الآتي:</p>
<ol>
<li>افتح الإعدادات في الفون.</li>
<li>اختار «الأمان» (أو «الحماية»).</li>
<li>اختار «التشفير وبيانات الاعتماد».</li>
<li>اضغط «تثبيت شهادة»، وبعدين اختار «شهادة CA».</li>
<li>لو ظهر تحذير اضغط «تثبيت على أي حال».</li>
<li>اختار الملف اللي نزّلته (اسمه ca.crt أو cert.pem) واضغط تثبيت.</li>
<li>اقفل كروم وافتحه تاني.</li>
</ol>
<a class="g" href="/">رجوع للصفحة</a>
<div class="n">الشهادة دي شهادة جهازك انت بس، ومش بتاعت أي موقع على الإنترنت. لو غيرت الراوتر أو اتغير عنوان الكمبيوتر، نزّلها وثبّتها تاني.</div>
</div></body></html>
"""


SW_JS = """
var C = "pcctl-offline-v1";
self.addEventListener("install", function(e){
  e.waitUntil(caches.open(C).then(function(c){ return c.addAll(["/offline.html"]); })
    .then(function(){ return self.skipWaiting(); }));
});
self.addEventListener("activate", function(e){
  e.waitUntil(self.clients.claim());
});
self.addEventListener("fetch", function(e){
  var u;
  try { u = new URL(e.request.url); } catch(err){ return; }
  if(e.request.method !== "GET"){ return; }
  if(u.pathname.indexOf("/api/") === 0){ return; }
  if(u.pathname === "/ws" || u.pathname === "/sw.js"){ return; }
  e.respondWith(fetch(e.request).catch(function(){
    if(e.request.mode === "navigate"){ return caches.match("/offline.html"); }
    return caches.match(e.request);
  }));
});
"""

OFFLINE_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#07070a">
<title>الكمبيوتر مش متاح</title>
<style>
html,body{margin:0;height:100%;background:#07070a;color:#e8e8f0;
 font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif}
.wrap{height:100%;display:flex;flex-direction:column;align-items:center;
 justify-content:center;gap:16px;padding:24px;text-align:center}
.t{font-size:22px;font-weight:800}
.p{font-size:15px;line-height:1.7;color:#a9b0c0;max-width:420px}
.b{display:inline-block;padding:12px 22px;border-radius:12px;
 background:#1d4ed8;color:#fff;font-size:16px;font-weight:700;text-decoration:none}
.h{font-size:13px;color:#7d8496;max-width:420px;line-height:1.7}
</style></head><body><div class="wrap">
<div class="t">الكمبيوتر مش متاح</div>
<div class="p">الصفحة دي محتاجة الكمبيوتر يكون شغال والبرنامج مفتوح، والفون على نفس الواي فاي.</div>
<a class="b" href="/">جرّب تاني</a>
<div class="h">شغّل البرنامج على الكمبيوتر، وبعدين اضغط جرّب تاني.</div>
</div></body></html>
"""


# أيقونات التطبيق جوّه الملف نفسه، عشان الشاشة الرئيسية ما تحتاجش ملفات جانبيه
_ICON_B64 = {
    'icon-192.png': (
        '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'
    ),
    'icon-512.png': (
        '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'
    ),
    'icon-maskable-512.png': (
        'iVBORw0KGgoAAAANSUhEUgAAAgAAAAIACAIAAAB7GkOtAABh+ElEQVR4nO293a4lx3XnuVbski70BKRJAxSGFueCLBkCSPUApHoGxDzAXAww6GmLtLupS5+G6zWmDNetjLZpu7sxwADzAgNipk02YMmAYZfqwpQJSIBJiw9xdqy5iFgf8ZG5c+9zqoqn8v/j4Tm58ysic5P//4oVkZH8rW9/hwAAAOyP9LwrAAAA4PkAAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ0CAwAAgJ1y73lXAOweft4VeI7I864A2DcwAPBMYNq30i+weEsE3gCeATAA8HQ4ofgMO2gQapsD3f2BH4CnAgwA3Co86vqo9bzyaV+YrFe/lGGr1M12lwRWAG4NGAC4Dfp4P4o+T3bg5s9+qTdA9JfLPEl7e8wMqsWiTQBuARgAuBkx5PdldsWP0s/RGZAFUoq4c1mU6gRcPrHtEfYXv3toEIAbAAMAlzKRftV9V39mGo2BgjeEj93Si8iY4gl/hYhYyr9lhQib3BczCC0DCQ0C2AC4CBgAOJ8x0m9/M3GwhLo+OMGQIJqX8hRq/rxQfZ5dU7SBkguSmhISYpHqByJSPMCcgNQPSGAD4DJgAOAcPJ/TiX6Rd9V95vKBmKcmwX4GP+/+aKTfRJ9IWHyZRISERFiEmOrHrsfYbQB9A+AMYABgMxb4N7LOxMy97ifi+pEobCVuzjPrBnixewYm8qyBP5OF8FIWRIRM+oVIsjtBNQJpbUD7BtAUANuAAYANhJx+/cw1t8NUtD5VG9AfpmTLemDtEGj7hykaQlfk7VX+Im5ZRZtRPnp6/2Uhv2jgXy1BSiMgkzCXZSlbMxEL50nfAJoCYBswAHCKMfC3uJ5ZpT8RMyUL/0PLQI/qM0K0oPxPr/7n8pTjaK+WB/5EJFxzPlTzP0XuJZFIaQRwLuuZpCaLqreIdQ2gKQA2AQMAq/TDe7iN9JNLf9V9awroAnXtgDYF5IU8HTOYn3W6dqaVT1E/JYizD/spvz32J9FGQBYRksSSiUUkc2a1gVxbBsUBvINAiBkeAFaAAYBlOtWugX9U/OQLxQ8Sa4MgxQPv//nfP8fruIs8/v3fJYmJoEySSURyIsksiTirDbBIpixMIpRd/YlrOggeABbgb337O8+7DuAbSey5bVM6zIlSIk7MXBYo1aYAW/4nJYj+bfH493+Xcq6dAcUGJFPOJJlyaRmUhWwpo6YBQcgFgTkwADBjUH9WWdfAP7kNJM0FpUTM9z/+h+dd+xeWxx9+n0RU67PkIP05k9hCsAF4AFgGBgAG5upvos/MB0r9x/t/8fh513tHPP7gPuUscqSsrYHuY+0zgAeANWAAoGWi/qnG/jXeLy2AAydbToj6nz2PP/x+FfqcJWfKx7Jcf+ds+SJ4AFgCBgACU/VPmvRPqQT7HJYR+D9fQlOg6n5Z1rwQPACsgXcCA8VGfK6p/4Hrzz06HKD+z537f/GYDgdO98r3QukwJOi0W57GJ7HB3kELABCRPevL4bHekPlJB/vNfLhA+n/x0dtENIlAz41GbTJRf5bA5pj2iedI56SID68F3Rvmmwgv5BIpwy5Jx+DrCPsyxL5uJl1uD78gth4nVWUmorf+9G/POs3jD+7T8ShyLOmg8DvmgrJWFc8JAyIYAKjEwf5lfGfp9W3Vv7QANqr/k4/ekZh20OddJajtREPXa0iNB7A/mWxOoDagv9mvq33kzIS3mY5BVb5W0z7qLGwSbEz/6dX/tKu1BmZL8RlpvSgmfvNPf37qhEREjz+4L/nYqr95gI4WFSSCgAMDAG3qP6kBVMVPnA7EBz6kkmHYov4u/TZ3TYk6c6f7FocGG+imy+lC9W4aiSrrxCHS1/xV0P06cYUdFc4moSwiD/kpOIEuWMvAnrptxXQIq8XqPL0iq0ybmUk1XdPOrbTJBh5/cJ/yUfJRjpnkKNn6Bo76uAA6A4ADA9g9Y8dv0997oHSG+j/56B0RISpCQ94Dqf2Qrq1EcwPoqzdUVRe4zfCoZqpoJiYiTo0rEGlqaESD/qj1UhwrByeLbQJSe6DYlIkJrllBiwZAmqhy3a+5OCqukJhP20DjAVk9wHqJ0SEMAjCA3dMnfxIl5hTUv/Qunsr7P/nJD6vcl2dTiwf4JDYS5FJmcqlZlKUeyjiDkIXIXnOK0u/xvn8MPqFn0Vlzgv1YtkfEdL96Q2MDY5qIgo0tq6pfYGNmusDB1XxKJVP/8qgdc3rzpz9b+S5qf0BVf2sH6FMCSAQBBQawb9rkT3nK13L9dDhQSqnE/n/5i5XTPPnoHQv2h1kKpCYftE+VQu68S8CvVVJD5LpGO3uHhA/X+YiSin5KmiMqcTR5LsgQrU5tuAgJUc7VDMrsm+4HMSlEoXO4m+FtRVtjJsq6rcMVkfXE8DjfRvWA1abA4x+/RfmY85FyLmZQ+wPq08JoBAAiGMDeaRMOnvS3MYWHxOneuvr/4qO3fX6CkmQoGefsHY/2bpPl7P8J9W/G/1gHaUzvlGRJ8ABK7cqmG2AwAAodAEXlM5EG/qb+dWXnBERuBuGa1rQ1Nmio7Qng2AFQA//SK1PHZemsG+sjhR7/+C3J1yERFLoEQlIOBrBnMBvojrEe0So4NvqzSgxrT8DSCWrapww0zMcq/fYwas3/mNxQ2wfQjZtcTv+3A2Y8ic8sMfmTWDJzYiIW4bKZmEWYSai+WlezRjHXZKOTmhQQac4qyH2xgdwngkj3LedpL2hJXmfG5n0AJBrpCyeSTCmRCKdERMJS9v3FR2+vpYNSYjlQIinvGGBhLr+TUA45N0wXul/QAtgx1QB8emeN/RMd7nE68GGt4/fJT34YZiXLmmXuJibTboCY/ylI+DAKEMdFblWS2qQ/NYn+xMxETQtAOwlSSLM0ZZgVacdvyPyQ/hYhl/4swSpiCsjP1gwJmvcGxzGpXQ9HrbF9NXECPu2hcate8oDaIVxSQMdrHRh6jF/N/P6DfYAWwF5phlHaDP6JkmWcmXhtpocg/WUWGh1ynuOclM2wk9plSjSE/9T3/9omDlrKzCVirUIbxnVmluIBwkJlN6kPukt5RSKX8vWhMW6KF+2W8OFJVs/seSFqOoebngCh9gLbq5hfmNoF2x+/Rim91MwsSVgoCYtIqiUxHUSEElFabmMQ3f+Lx49//BalTJIoJSIhScTCRMK53nPBOwP2Cwxg53CQRDYnYJvyc4EnH71NVe7rCJPJfGTWAUCkHkCrmZ+ZBkmMjkWIiSQO5BTLnxeJZqnCKUxS3prLJHYI/3f/z/+ydFFf/M//t3cDkOf6feCnkJtZTAHZXjHuPyGpjcURaY5Kqjy7ExQbIBEWtpFUQhy+nCcfvf3mUn9ATQSJSNIUEEu5a8JtTcDuQApol9RMSBn8ExILh1RmlaHDgQ/3FpM/H71TZx7WrsXS09iPMxERykE0qQ+6N9VT/1jyp9a9y/942sdHAWn3LzH/zv/7v26/Pf/0P/1f3k2ayUcBDemgJgtkFxWz/xvVtemUZv+CmJiaRFAZoxUfzuB0KJNyL40LevzBfTle68DQazq2yTqS8AWBfQED2CWe/0ll8I+O+am/Od27/1dPpofWEZ/2fGkzziR7CyD0nRKRquGlGtOqf82eJzcAzfUTJe0PUFf4nf/6v11W5j/96//TtL5mfrJ1Eng3QH1YbO4BHW2aa/Fi2a/ZHwfjMBd3fEDvnj+zvTw29PHvvSn5Wo7H0iVQbTu00rzmYE8gBbRXSvhPFkr7g2B1lOECOrS/jPTXzE9R/9K7GFP/OpamO8emYJPDUk1ZSA2NLW3NXRKjyez/zqf/ZtOtWKA4xy/f/S+kOX4tS7yURjqbZxvCPvGsy1duXcJ2tjJaqQ5hYiaSLMwhfcbEdCRmEWLhtduaEksiFmEhzmYqUpJBDPXfKZgOen/EkfVxEL2OovH3uQ88+egdEtHO3jDRmGV+6lbxQSYujhJcYQMSlTS4SGxS2E5MREImjizf++xG6m9877N/E09b+56b+rXhswSHkDXB7/EeBfFz1oerhbKI96vXG27tMBvd/+Sjd+YnL629FL5o/wn7gJ2BFsCe0bHnNd2cTBSW3vAVZpS0F1E1vb6T2WboZtFlkzUR7QAucattq72o+ku+999+b+WU//Q//pdx5e/8f4uG8b3/9m8//x/+KrQugq5z17O9PgRoM+VUrA0CLVpy5pQkZ04kmUt3d9V0SSRZZC7i9z/+h8c/fsvaecRZjy1dwQj/dwr6APaHPmtqL3vhdK92/x7urYz9f/LRO1IH+x/peJ3zkY5Hydf+BMDTm2uM428dulr6eBM14/0TvfE3P56e45f/+j9TcIz4FEC0ke/91/99evjn/+ovKVPzfED9qB0AMft/i4rqjy6PD2yX7+6Q0oEO93TipnlPgD8TcLzWruBre3GYN9HAnkALYGc0ExB4EqAONbGfKTX8t3E+JQtRcz4+2cOtq//8QjR5bZfDRCxv/M0H476/fO8/1YH/cZRmvDI/Lf3yR/+ZRL736b/tTvLG3/z48x/+RS3LmhxijYCnhnd4kA7cF84ilJmYOFMuQzszCdefKTHdR0m0J4DKuNl4RWA3oA9gb3C3wPVRAJ98Zpr/efKTd8QS0/4klE4tSfK0Yv+x+mzuVdawrqE3frag/iTkz77qeJ7uxzZJJpJfvvefxlPV87OPRPKacLi1t47f0vY+x5k2suiTZfLkJ5OegPsf/4O+602nGxr+Y3ia1wC+iaAFsF9mU88v///vii/inZB1pk+VIUuAPPUw0odK1m4MeuPnvfr/8r2/IupyMtoI6CroHQo2TZCUw7/3adOd8MbPP/j87Y/1MV0dqvMMomaxQUFUEk9MJMKchThLZuLMkkQyy1qFuE6gZE09GwsE9ggMYIdwCJ+pSMDJ/E8Y12/TPseP7eiXW6/vdI3F3WkhcvV0T9D9hWFIUmNiTaC42s5KT0RZS5dZ5uRp5VJscBHXZo0kEWH/LlL9auY1b8xeO4EJTwXvFqSA9ofnfswJgqCebgTYMP88zPTwTJI/XlmdxILojZ9/2O3+y3f/qlSa1KooC+VM3oXb5n90q6ZYqpnpeZw3fv6h3ULPo3TVexq0iaB62+1biA/fLcHtHbR+IB9ABfYFDGBPDJlem3zY5sq//+d/Px735KO3SxOgGahuXaoSA/+nH0J6bS2k7XcJ6m/Sr8/x1pTV8FMuQvfUa5p7QFO01edZEO6zZvxrPfWrKRf55KO3x4Pv//nf66BfHQEcHwrpFsAOgAHsitn/5bUFcFLDNM9T1b97qYjv9ZQJsar+HsN/r4z/1N4KG74Ze7MpE7kNSHPgjDd+/mFXh/jnKdLc5/hsXQ4faf1r8D5rblf3C+DFBwawV6zhT2FWtYX/+cOU92ItAW8EmBg9xdrqb5cpa7v0+9aA3Uel1ixQK/1U34lSF4INxEPUA8ZGgE2l0T5ZHWr79IgtsJIJ8rRQ9YDlft3x617N+4EXGnQC7xuP+8eQsKUb5i/Du72eVg3HhTDscq3dos9lta/66p/YIuvI1ZFAIlKn1yEdeTMrQzuNvSbltNb9+7T6gf0CyxB+7wSOX9AS2uDzSwA7Bi2AHcLxX6Y2lz1HNNCMij+ozDMYTdgKPhO98bMPZ/uJ/9XGSshi0exHhj2HswXe+NmHXU2eUe5kcpP166j/dP7WELtP9Fv3LqGnU2PwzQUGsEt8IFBctTL+h3wAYvQA//hs4H5xNf/jIt6pvIu7rG1tTzLvCu7r8Aw1tLn5Mvu4RPiuzbgg/rsEBrAzPGHNw6qTBGmUVoCe5ZNElrjYVO8wnkeatfokQztq3vo2Nqa2qgc8s1FAikf54buoqzZ9F80dnPxXAXYBDGCfzELp5U5g61osYbIvPf2K3hon5TEG/ncHa8JI+x0tX0YYOPu82i7gGwMMYL+wN/9X8z/OinbeLZbS6HeLm3wdNvJnbfoP8MIDA9gNN/n/vOsOjV2md5LxXtxdFQw92+Vj+/cS7u7NAGcCA9gfK/97v8D/549PEow7PJtR/M+XfX77YAEYwL7pBwCuDASahZSy+OEpMg7kX4PDE1vNWp0XuZ0DVff0/NjJylAMwJ8NMl0MK1dq014YRH/fwAD2TIyKt4ldk/Z59n2mg/ANhX/vs98jCtfUXWJ8iKxuWN7anqSeeazOc3HBeQ26xxdW6K4T7BQYADiT55v6b0NtIfr8hx/P9gtNGg//uVd5HtS/2XM4W+DzH37c1eR5d4g841YIeBHAVBDgm42o/PqCkHB4dGsxqV/fo8g6sUN9i6Qe3j3IGxyCdVDs2uMG3YNjlnXpGkgAfINBCwDcBcZR/DYh2moWSF99yMxEiSnVj5T0NTJ1wVZyc8hy/ic8Xxak/w4+SQD2DAwA3C2k11mhz9/5eL5vm+HR16FHG+BW+k39T/SMfP7Ox10dvgk5IADOBQYA7g4WasdHXmcjcDRgZyp5nCD0zMSJJz8cmwI2MohpqftX/MlbGfM/ANwFYADgG88k1o4Po5HMGgGaCKoewKmkgDTqT9T8MNtWTv6QLM3U//N3PpahDmO7BIBvPugEBncOIWEhYeHgActjGa0zmKkcREKT5E58OzJpB/C0eA//dfZl5H/A3QQGAO4CcSxQgTXozkSJSOQf3/74v//bD+NBJXj/5bt/VV/rQuIq38l1Ny3a0sB/on98++PqOrlrjmD8D7h7IAUE7g5xSiILvT0XL9Pe4DAoSHsCaHgIgMLWZfX//J2PqS20D/8h/eBOgRYAuCOMjQAiEWFiEqIslFiyfP7Ox+M74r0pUFidAHMq/VRS/1lqWdb3Kwj/wR0GBgDuFGIJHCHiMiiUs1Aqr+RlyTT1AArKHpzA9XpJ9wufv/Ox5NDrm8Mr42M/MAB3ChgAuDuY+rN+Fv2chYgpCRGteEBhXetHPPYXoWwtgFnyBx4A7hToAwB3kxB9e2dA1jVZPn/741sp5/O3W/XvStw6+RoA30TQAgB3itgIEF8lJJzDbD/MwvKPb3/MTCtNgXXqeP8Y7+cF9Uf4D+4mMABw15h4QFktXHJB5ZleYsoiTJ+//TGdaQNlpofmeeOVjl+oP7izwADAnaXpEKbSDqhDfIINiAgxldYAMb3xsw+Xzvf5D4vux37dmPYhWor9AbibwADAHSQOCW1zQeVBXS5rS1KIiYSJRZiIuTQIpucUiuIepxvqZh8a1B82AO4mMABwN1nygPJgAAuzqj9zeQaYmIl12jYezmYLMfzv0j4E9QcvFDAAcGdZbAdQTQcJuQ1I+w7Efu6gOKeb6IJO8zkO9of6gxcCGAC4y4weYL0C9RlhtQGi6gSFXv/DcP6i+cEGGnsgqD94cYABgDtOjfhHOS4KzsRU+oHdCYiIZdyXou4TpB+8+MAAwAvBPB1EQdqDE9CCgkfdp2XRh/qDFwUYAHhR6JoCHBScqcby7g0LvcBTlYf0gxcUGAB4sYhNgcIkO0SLWj7V/dUjALi7wADAC4e1AOJHWnKChcPX1wDwQgADAC8onQ3QoOOjQyydBIAXFBgAeKGJ4f/SppWjAHihgQGAfbDiBOM+33TW3mgGwHZgAGBn3BmVB+CpgxfCAHB3QVMA3AgYALiY7t3qEKPnARPuPLgYpIDAM2Nj8gVyBsAzAgYAbsCJkfX9tAzb2NJdu2N4sgTAZcAAwI2oAr+o89LtvM58hrZbV7qFF8LcEcrMphw+DIsAbAMGAM4kzqgs8e84KX9/xPZzD05wG+q2Hjvb/KBP2wkWq7GhApOKc/hG4AHgPGAA4GYw+2T648bZqsX4W+Je1K4Yn+s9h7andKECHDbL7dsAz/60e4R56sJ0pM0Z2ogfgg9uBgwAnMMQ/pdl7rI1g3qejE2juJmhrMzcvJVwXh7WtDtKUF2+TRsY60DzO2IvrKxu5Lu0/jfmfzi6FwBbgQGAs2Hm1e5d6eLUdqEXt5A0qqFvUbOZDZzTDmBqpTfWaXYGzTOxli03t4G+DjSK+MJx0rYBxp25+430D7gAGADYDPcfuLx6l9rFYV8mIpZ+DVUP4Ub8iYhIeGoDbY58VfCiJDLP18xQ1S1VNhu4yANuVAc7R+cE9UA2L+HoBP0iAOvAAMA2OIq2qzYLEbGoRLLvoh9V+jlsDqdtD6jaXjSv2oB1Dyy3OboTtv+6YHr0vdD9qhG/NkVKJc5uCtxaHdp2SfdJ+wAmVoLmANgGDABsYiK+7LE4N0G52CLbMqtejR4Q39kV0j0l7hYNdmWLB0yC7iC7zOzFdzYUXxsWKiPl6rTwLU2BRvlvWAeRth1Uj/Rj9Td36wHYBAwAXERQ/26Bwy4u/UH0fIeZrNuyVO0XEZ7tPIwNXVH/Irvsq5qKaltGXxhcZZ6L/ooQ81YPWFH/y+pAwQZiMUtaD/0H5wADAGfARMLMQX2nD2up4ostc2gBcDiAg5yX354L4tgUaNJBKpFd2UH96z8qt1V8B/31w0WEmS3s9ypQDcn5dJdA50C3VId62yU0siz6Z9ZMUikI8g/OAwYAzqFLWsTkj7i4B4FyA9A10gevXCVWNKzNej5TQVHVZSLrTeamDWBro/JyVd7qSPUjqQAbNcgWEVd4ZpISkLPnpoo2D10CMfAni/fpFuogWmTYV0dZ9f3J3UcATgIDAFvhMITTY1Su+m2xPKtgNQZAxCxfPjrx39urV9cinKzj19oaNRtj1aBeFK0ypv4acav+MjE/+PQ36xV4+N7LRYJLwqkKck0EERGrBxC5+9Gg/nZnKJZ+QR1sZWwRMMeLj+0OrwUAW4ABgNPEuFtXlUyQi6FpkuZ5JIb/Xz06bCmoOMQrV8f6WYrketYodAO0jQgOSxpsR+V98NnXWypQ1Pnhuy8F90kam5M1DMJl+y0qt6WpQ6v+F9SBrBqxe9oGFNktbppe3tMMwDp4HwA4myi39sdTHpoCYabElFg2qr/x1aNDYun0zc7clNxWI2RXiDidq7zGg8++DtqthXomq8b78cfWU1MHumEdOgthc1SP+ee3BIAtwADAZqIa+som5+Firb9Ppn2mfPnongmdekDIOWlTw1LpmnQn8qwLXaa8hdYD2EQ/qHxzE2x90w1wqfpbHYiZOZkVNQXbZVLnRXACsBWkgMAGPOVfP5b0T8iBF4kWMuknYaYv29j/9QfX5hCRkvEXoS8e+n+QXz06lFxQTXtoNdqu4NgB2mfbR+V99P5rFEfOxPJFSOTqk1/bzg8++/rhuy/pYNRaoo8NHS/DOn7Ngm6nDi8ze4dIufF+jKe8oP3gbNACAGcQc948rg/DPUv+J1LUn5kSldRQ+NHWw+sPrtviJOaUyAPgth2inQ+qqZ5/j3s9ev+7nJIG1IkT1x9fkx69/13qz+ypHG9pzPqfLe9jfQCqzjeqAye9HO3ctgZX8yW0NUInANgCDADcgCBxnoRQmfrnP/Hw//UH15yqK/Dsp65PjQd8+eges6jO6eNQoUT7wya7IWcUx9s8ev81Tkxc1JYplZR68mXd+uj91+yoB5/+JiSUvDOg94Cwxvcs4f+N6/BHf/0v1Uu1Fu1ND/fCsmMAbAMpIHAWnmeQsFw12qaqmWRHiImS5inGAJqEElOePN5bs+9szwb7eJj+V92RrcM0nihZHM2tgXB9zMtSO21UxMz6NLLX1a5qcn/UB3nY4dI6MLFwYsllc80FqdwzcRwTBQcA24EBgIsoAXc3CYQF34MMuSUMqaGyNVNrKb6NSDdx6IngOBLUWwYhEz5miUqAbj26uj08bUvdrKXlABEmpvBkQF3bPgXQh/+u8jeuQ/U/SmFI7HCLTq0CYAQGADahOkw+zoWIuPT1SrfnRMdDamh+fpPCdpYFDkXbrv5UcLOX50Gmsbmn8ampYjmdaCrp1PvNvOTxEtsqz67ywjqUDcLN/fH+AHPARQcGYAb6AMD5NOlvXxFzHtM4fuU063uWvefKxhTXehq8T7/QRJon55r1njYpLZ6c32sWrn/SUXyDOlhJ3J1lKBqAzcAAwGZWFSZuXAzzgzh7tMzNpvkhYf+499ADGhYXK8nDdo4HD8do+dsG1vjeND/lBXUY9l24PtgAOBMYALgRPFla369ds7R+fY2v5/Vdwr7Dnl3TYdhzPPYsVs5zQR264+afATgTGAAAAOwUGAC4EcN8lSf3a9csrV9f4+tlfZew77BnWwEZ9hyPPYuV81xQh+64+WcAzgQGADazqjdx49JAGpviX8SlT6TZND9EWqnUve3YuixhcbGSMmyXePBwjJa/zQd8b5qf8oI6DPsuXF9wRAC2AAMA5xNlqhVi29Lp0KKujSuXC41y3x9g5UaT6XcbdHNyrpnMS1wpk/N7zcL1j5d3kzpYSdKdZSgagM3AAMAmgq6GPMYsaJUFORKpP/PzL2yVUTK1BjLfS7RiQwkipq5BRevqummx8UCxiIW6Sbvb7CovrEM9pr0sMWfSgv28sAOwBTwIBi5CqtowtdE3E5WXpgy7k04XkYfRjqZ4y37Sy6quY/9bH6Xi+q7ITizrY8b21vUmpidS2R1MSNfbX18bT8BSXuBYKkJMQtztdXkdND+U9WYRUbiJMo4HgvyDTcAAwFl0aQ7VXiEyM7A5E+JhQsSUhRLPGwdElGViAEIixNY48GSMhbl1Gh3zAuFpul4ycdLXO0p5nNjrXn8V/c1d5WKo3kb8gxZHSR+ekb64DkJCkn0fK734SVuriR0AsABSQOAGhKDYBVKTOb/9H4624xcP70kmEcriO8Sfuj43rwQorwhW0dcJEkKJ9qdmQ0SzIiJE8vC9l+1UV5/8WrKQiGQREcoiUj/UZd0ap+N/+N7LZY7+Sfjf9gEEBbeAXURuoQ5//KPfotw2EJqbHnNAK9knACbAAMAZxDhzSMh4UrroUm616IuH96rWE2Vpf9Q2ovoTkRAHU6nyqi2BuJ+agFetZNubva4++ZXkLJKpaG2W+uNr8tUnv6L+zJoCChn6WWeFy78mcaJpXF4HyXo50eFqidGE2urACcAG+Fvf/s7zrgN4JtQ5Cuq8+5wSpwMdDpzu8eEeH+7R4cCHe2/92d+Nhz75gx+IHOl4lHxNx2s6HiUfKR9JMknmErrXl7dIXWBikjS8FGw7r1wdvXFQPYBV4sleCSY2RZBeYHgpWLr4dYxUXssuQlID9caFSi1MY+2Z5PhSsFuqA1Wp114Xk/pwmZQSpUP4Qg+U0lv/cfJV/uIPfiDlGzxey/Facv02JWcqbTRrZoAdgBYA2IyFts3KGJK6elgm5tWr68mpTvHq1bWEeFckKL7mOepf76W1alrSRkSkaOi5qPq79JMWp5fa3ARb7wl6PfYmdSjNAj1VW7BdJnU9FBBvsBUYADiboEH+JyTAXf2yUBYur/bdzitXxyzcqr9nlpqS22pY2keESuR+mf626u+pf1f/VnJd9MNu7ks3qIO0RqIZpujD81sCwBYwCgicZhJW+tiYuoeNBdKBkEyigyKJXvnDI7N8+ejEf2+119dULvRxDuovYbSL2FT6ZRRQGYZZ3tlSqvDw3ZeofUHjlIfvvUy97GayZga5+ntFiOpQpLK1Tu1P+iKxdJM6WOanyf7YmNN6zUIhN1Zqy7ADsAEYANiKhF8uL223bLEBDmJdYRLhV66O5T3v/UDFGuBzefNiVH/9zYPocmMBVhli4Sp/przVi4SLBJPm6sNxmsCxuF3sY3ShVv1b/XcPIH+DpegbHC+vQy0o3nImEu38qK2N8FAAAFuBAYBz6DIvpoFSHwJwSeQqmKyvrNVHn2ZT3sdehGAAlvnxHSgKsEXEpI2O1gNqDM6iDwoISek1lv6ti9qgcc119Rfr1pgYYKgK69WVPf2JtBvUwc7mzSvSeD8UF56HG7wXgEVgAOAMohRNNJCINOgWKSNyQt8sVRuoamkha9ih6WH1vD+Pe07KLokRUg8gIere3Ss1Mi9Bef/wll5c/cc+dpmf5REysq0OwsTLdWj+MQdqL7VehxZTvVfGGwPAOjAAcBGyuGCRaozQLUdhaRtPz4ejbIxLcIJT6h+rFPW3Pm5r5Up9127Q3PapZB1mE2W3l+BT4yO1DmR1GesQdm3roImmrg7x4omozHVh7YuxAgBsBgYANjERliD9LkVCYW6IEp1KZwN1F4uQKUifSW7Nlej6k+pvm0f9ZdZOU9FMkTYZwlld7ulS9Q910H+9LzhMUCTsbjg0pKx9JW2VYgGu/vrbWkxwAHAOMACwDQtGw28y6R7Ex8N8mwROPcGEv9Eq4XAObuL9jepvOzX6Gw2oO89wPsvzdCpMUyFerQNpl4Dm7oVkqMD0WPVB6daYcTJr66FclYz9KugGANuAAYDNyPBhWWei5pb+gKB/88nKrCtzkL6xqNXpzqr+U+13JU/FlHz8Wp1DI4BWrGIrMSVVR+8wW/5rvQpNg0Pidma9NksgLd4pAFaAAYCzCY8ALOmOdwH0yY5l6e6UWebL22a6tOjYh+cTkdvAavFtA+XiaFpDfymNIGsWaJasGQ7bPVzX39fx3tXskuWTwkhQALYCAwC3QxPTqsaFRIVuUWkbRwE1R/ufG0S0om2A0CSYFxkPiSXePJci+nhaO1Qz/Ds7pP7tOwiCn/LkAADOBAYAzqGXmmYcjbQbrNNzsIHpaPVOebsT8qB622vM4U+pz1oL4KklU0zX671Z3uVUuSt3Al4AzgEGAG7ComKp4vNk78mDwOO62ADg2UGbK8itB1BMl3BnNY3635aY9p20J7pPjGYoLfUX0ZxtsgzAaTAZHLiMmO/hcaVumiPtz8aCbpPoXM9ANi8rYsPduXEZYNfAAMAFbBZlvlTAn3aHJoc/z6nzlNufpX0GRDch9gc3BSkgcC7cLsuwtRmP0uYstqa/rRf5poShNl4sd5fgz66FMjk8qHYucYBmf7lM09XWRzzeUJ6tnC0CcCYwAHAOK2qzptdLojfssu1hqXNo1X/a/Rs36eSdetAF1RD7HSyHqL/6Zjxq7BL3gbP+NF1T7+XhsrADcB4wAHAxY2gr3QJPdufwLxG1Q+D10Bp+37ARwF38z3F9jw8Q8tmk61sNLis8LPV3aih/dILWBmRwEwBuARgAOBubTKc8z9S8+cV3iZ/03yEZUz7ZCHl9QraIPwvVAfxn20DnMuzSv6ie9alhqRWypoAr8Ul8pyHHFCu1quBaXOeljQc0CSC7RPgCOBsYANjMJJ4vAsX1LVg69duYbfdYfFGnuMxxQHXuNNJpoM9vCvDkXxfIFQuwB8fqDA7CfjUni5+pf4j9y6WxrZ6+sktNR8oeYXjsqewaOgXAJcAAwDYG3azZkZCqqDMvDPmORoyX9TeOd/cJRq2MjV2ybWGhAmMjoOlv6J5RqKvK1P318E0VGNWf67In/Tk8+eDWJtTPT8pErQ3YUnGIrtDRdwFYBwYAzoJNzzycVaWk2IFKIez3NyB6xoKi9tVcC5NOn68nE5u+TWjDsJwmz9Srf6iAV8LUVecNEtFCNbm1pQL9gJ9gMqIVqTvYgt9RTfdoDVoXqi98oZgF4niKQe0h/2AjMABwDnNpmb+ipI3B/Z+YCFdt4ybmbobA1Lk8+aQHTNW/qwCHWLmpQF0t0lTA00EbKjBRfxb2FoBVatjTp8wIqf9gA40jNCUNCwCcAwwAnAsTq6yxdtHW2DXmg5oAvKhvSAJ1Oev6zhQObYgaicez175hLbE5Q/uv6r0Wvq0C4V2LdRVbYSc8oNP0krzp1J+jDXRViNcZLKn0SpT+gOiuXcJKT4jUDzgPGADYjAqn2MfaO2tht8WvFFWYq+xx0WIalKqkW+oLeXUEKNdsTMwtmT/Ep6NCVqRusrRPLfEWKkCxHdAF5JPYv4p+q/uhBdDOBW3VsMR/WRYSrq/J9HGiQ0GDmQGwFRgAOAtPscR57YV1bnrdJeR8uKZimB98+pv1sz987+WiwtbBXPWuKjRpO6CpDDWxv6q/Rv18wwp0DREJrYRWbaMNmMRH9WciZvny0Yn/6V69uhZ7a6Siiah6lfXex3G1/s0AsBUYANgAW7aHQoDvCX22rltfpZkWZmZ+8NnXW8opAv3w3ZdM/e1VitorW8oZUzBNxmlU/8srEC4uDEjlkIbxm0Kt+qeo/kxfPTpsqUNxiFeujkTa72tvfWRdF72PB9kfhmIBMAWTwYELsIjT8i4W6VOMuPkc8TUefPZ1c5KSTWkG08SOVOo30YXqv1gBtzxeF1evV0z4MCWWjepvfPXokFhSbEHpPY9xf8x8nXV+AAgGAM7BEtsmRSG3bZvdAxKdL76FIMExr2PJfdImSKOKXZfzZeo/VEB/kxUexjL5hXsUbmKt8k0n0z5Tvnx0zzNI8YrN9bq437odANgGUkDgDDwrUtSojpwx0RFqtJoffNbk3B+9/5qKKQX1KoMthUSuPvm17fzgs68fvvuSxAEy3u3QTtETu3Q5OlCv/pdXoL6Bt/TSaj3In9wKuixN0p/6zM/rD66nDYlychH64qH/X/nlo8MrV8f23fJEzBIsSHo/ai8OgGXQAgCn6cWK200xKLXBNsScmqMevf9dTqk0C5gTJ64/viY9ev+7bUEhlRQDYAqZ9XaN56HiphtUgEICqv5rDQz9OIqvbeV2yoei/syUiBK3P3pNrz+4joek4CXe4Om+DQ7LAGwGBgDOIsg9hZx3TAaVHRL/0V//ix326P3XODFxEVymVEQ9+bJuffT+a3bUg09/4xLLWlgr7UGQozIzUTPm5+IKhExUOHnMwtvNCMkfc6uY/Hn9wTWn0iXQ+Jf91PWp8YB//pOD7xPshuMHAC4CKSCwFe7neWCxyX9EJ/KvGaA0NBqStwyihZQQOcy8QNwEJcyJKLcTQ7RPH+ipvIOgNgDa4ObSChAz62Ni9SawDsTxVFAIw4NMd+FVUfAUEvo9QokpN89T+8ltYGw5MAyT9QQcDAGcBQwAbGRQlmgIMSL3HtOwrwbGFr7bEe3kB9IX48Kry5aSHwuIUfEtVYCZ61PKOjN1+yCwiXDfWzuG59ZeIqbUXycxU6bwJNhwD1gvP04IUQ0JHb/gIpACAhsICZ+mxzGmpXWXkBpvTmEjGVWvqkaaaJKNs+zK9m5bq8tw8rYkmp3n0gp4sX3R3H5ol6Yn6rottm7lydlqZcKt4XBVAGwBBgAuoEmCm+Isq+eCK0yi/WFwTNO0iAmXYZ9O9if7XFQBMn+JSts4XZTsFfGdG8ts7eI9iH0u3X5oBIDzgQGAs5jpY13PS5/Cahp02tcsCdgwanMxQrcFXjjZJRWIWr+FBRNpt5cTh7YCN5tmteiuYrUAALYBAwA3YkP8WlZxv61VdR72PFXa1A8Wj71pBU6p6ugQ07swX7O0fq2wLZUC4AQwAAAA2CkwAHAjZi9HmayzgTPS7SXUrV996ZfMlqcrb7sCK5Wy7TKsOXkSWV2/VtiWSgFwAhgAOIvldyLGuRnaT2G1bWtVW8rs9wtFSieT0x2brbJwsksqILr3RrmV0yZWr0dc/0WaTbNadFexWgAA24ABgAto4umgaMsK1uwYV3afB+2MkbmXNNunE/bJPhdVgEx9/dQSXaH3vkXmxrWhvREKdvPo91s0UAAWgQGADYSQVWI0XGPXkFaRBaktb9dSgRXfp65WJZ0cqHob6zKcvC1piPFvUgEvti9a2g/t0vREpWpLWr24VWY3tG7w3SVcFQBbwJPAYCODqkzDTy461D/oqtNY1nkcaNDLqryj/AWrqbJe0yVhP9Z3ZQn5YJ8u1r+0AmG9qAXO7oK9t9KnyOipL5YhIqE8DDs16xEa6qA7iJ6krtUJSkkEQ4LABcAAwFYGRY2ZF5W88iZ1ydLNqCOZOOl7DcucPlTtguxXkdrcFpNLiC4u000ozlp2LbkagRA157m4AiQWWGuhTRamXriQvg9NX2E21KBqdy72OPqpEJVpj2YGEHM+9da7x53RQQBABCkgcBamxOVTzElr9kKV7I9/9Ft22NUnv5YsJEXPhbKI1A91WbfGGfkfvveyJWosVWMpHq2Qx+26UH8evvfyzStQSgvXp1kkvwsh52O5Gk3mvHrl83p+8fCeZBKhrFu7n7o+N68E+O3/cPR9QoZH4gcALgIGAE6zlPagmDQJEln1MjdHXX3yK8lZJFOR2yz1x9fkq09+1RYkqr/aCjDlj8IZ1lS11gNvXoGQfQpdBV1nx5C2CjbQpGa+eHivaj1RlvZHrymqP5G6grUDgv/6tyFhGYDN8Le+/Z3nXQfwTCjPqtb5xhKnxOlAhwOne3y4x4d7dDjw4d5bf/Z346G/+Hc/oJzleJR8Tcej5CPlI+VMNT9T9dHS7/WlXMxEdNkbGam8mV2EPAWUiTQHNPaT+mTQxJyovj4gXfxKyKEC5iiaEQq6W1I+Pp2DvhTM5v0/94XAxqtXxywkxNr8YamTkjJxkvL2AE6UDuXbpMM9TvfocGA+vDn9Kv/gB3K8puNRjtdyvLYvVHKm0jzRPg+wB9ACANsJOQhNRscYXDw8LoqZSeThuy9dUJKKr6blNUcf1F9crUjz95bK96bIzStgw5C8s6CJuu1zbIqUPoBZImg7r15dW8dvTCtR2xrwangzAYBNwADABZj+9QmZkIbR1M35EtyLb0jC+O+mE6DdRNUB7CQ3rYA7zono2OsV6itCWfiVq+NZdXjl6piFs91XSyuR1qf7BhC0g/PBKCCwAXHV8S5Pj05FypiU4gtch8RIGK/48N2XiJt3NE55+N7LTdAdUv8aY8tU6nz0TxkJRCRhOOaNKiCmulFw+yr4xUrJRAkLZWoG/Lzyh0dmiS+JnPLq1bUIW+AvmgIi1uDe3g5WSq6bm9oML9YBYAIMAJyF6l/QQU276LjEoZeyjtIXLipMw3TNLrKW8ZH2I3muKZxZ5ZCq5dS6mAfYAM0bVaBZoBhr618fl8+6l3pA7Rtx4eZXro5c9Ll/VqLE+Fz6jSU6bLjnzYVRfTOaXr4WTgBsAgYANtPpr3+M+fG6jnVEfHn0iq2NIOUdu8ODYiatGvU3obeJu+7fZODLI17aGavl6sMBxLdQge7y+4Dbw397P6/Ygk70z24Vs3cPBKGP4T+FlZXQAuCg/WPFAFgHBgDOJYyBtDCVWn2morzUrCKp748vj8yyn8+Pr2qvwb53egazGTXOU0+s7QCuClxeIm8VqI60UIHmn3MqMHiAJ6GsKuK7teG7nb7u0HVzlHRQU9Pu0v1JNIT/4DxgAOAc5gGmDVKJe7AwkdtAkV6Ksts+D6tDaTzupo3i63VjDcFLq0NqAsYrEHZtK+DplYsrMLYD3Gk8D9XvOVRilvPpbrwfHxYAOB8YADiLUeulWd/vqRn5KsdCGh9TI8dNCqkT31naZ7F22h2sXqA5IO1BFQ6S2Z0vDPch72veVAGL6RtlZ22Y2JQTFGYtshxOTCsN0h/7d9l+Sch5eanxNpy6VQAQDABsRXrxM7XsY+MQd+vMO0RN6N/+bc8YnCAO+Nk8ylHMWXzQTBwUs3YaLVeCDJ9ueYzlW5U5OgOH87AJfxvaczDSZmiPxKXavyLkPQ7tVHjDlwXAFBgA2EyfhvDlqJhxc9UwswEdn7N4+tjpSeerv52oDkq1dFDNxjBb2mW9/KjOG8v2VE7jAWFoEJe0WN00j9HFe7JDtVYQGwa18QAAHBgAOJvQqzpJpDR7VnWqWRmzgfWTNrp7WTAb/Idt0mS2xkk7CrMb19nZzhnlN8ml2Obos07LCZphQH938vaMWknrWwfgLGAA4GJk+L24Ux2c4+Pkl/ZuHeWGqQxtCrAnzsl1eHruy9V/Wriey7P3ROGyxlFAQ0Vid8FwZgBuBgwAnMNWQbT9TAO1KUAnWgBPJ5dhut4q8WSXmxdq2fjQ+SH2mJwV7vejq0SfR+tTPGNx3QkA2AoMANwSQw4nCJdpoO6pfcRD1oX6k9y0Vp3dbI3reaLO2+Hwuw/Ye29s1k+fD5vQJIEAuBQYALgRF8pP7Lp82gp2Wcbk6evqlhJm+5ivRGtDTghcAmYDBTfiQuHh8OdpadeawHL789S5rIzzKgcPAGeDFgC4JThMVsmTPAfHPaldrQmX8FQsh0ekzkLCafqBMdz9bdb3HcPtg8p8aVOC7FGwprQN/RChC6A9lpbWwAPAecAAwDlsVZipwi50/8ZNIo0HnO0APiSpc56xq3Q6AsfHa7KNyY+JqpsMwFlyn2GXk0+tnTwDANuAAYCLsa5OWRHrkOwxBVweBaSzKJOJ9EVdsVH9+0bAUPjoBK7D2jN7w/5g7tWfqb0lzbMIXm7XT2J7LzRsADgTGAA4G5vNh3Ri5SV97AN/Xm4C1Hk865NbftoQhK/ie0xzIqa2a2KpZZncxkxWO1Jpg+Z2F2+az81m21nTUDZlnoSBQTzcAH0D8aqrArAODABsZjEZzXWqt/Cc16L0r1iAiNuAv1BFBXDNA2bqH2L/MiME2+pRTskDfil7aIPEegZan9uYC2qumt2Flo5lEqnzV/i0daF3pDmNtcCa60Z7AGwHBgC2MWgWxxcTCtm8Z/2e7OLnH4ma9McwOr6uqu+TIdrWJzyqP9dlT/pzjKtjf2s3OSnrdEIX5IKiQnukzmHdokj3bQ5/xcysG3nJTdAcANuAAYCzYNNUD6lVqqnJBrGnXPwtjC6C5HpaVunTsyK1RVEcxt/veMID2ni/rBEOEslhweuoGR0t3ixIXzKsEbf0HrDQCGjSPLX42U2wC2+SS/rOHDW/yeQZ8R5ysybcWwC2AAMA5zCXF1V/llZdowIysUW+3PwKliFB5psQ2F6tsuABE/VnYW8BWEWGPQdldxvQXLzUd4uNHjCtx6D+3U2ISt3cBL1iam4CmQ00Nzxe9OxGALABGAA4FyZWaWUdsOO5EtLxO03wW+Q/5D+6fEZ9TSMHdRURrm88l6LT7gHUjBX1etmaQf052kBXPocrCEkhf4UY++z7ax7Qqb+ant6AbTeBhUNDKnhS6Hy26zR3CV8KANuBAYDNqGiFIUDEPly+9uDGvEQN+6v0ctFBMntQaoxb3ghco9/yDgH9yO4BFMsMTY6g/ir68be3AKTTXtIz6aTV1QYk9E54N8DUA9o66I3ieNUX3gR7gXHYVy++71fvPgJwEhgAOAsXmTi3vjDXeZd1l5Du4BqoMj/49DfrZ3/43stFATmkYYgaDxiqEwYd1YJlVH8mYpYvH534D/7Vq+sw/IaIrXu4qLFee7wX3c2Zxv6X3gRbGVsExXmj6XC8fgA2AwMAG2DL9lAI8MOwFu219PwKa5aDmZkffPb1lnKKOD589yVPwtdWQImILfCP8bcJsgp9XK4GRF89OmypQHGIV66O9bNQYsqjB0xSQJ35cQ3xg/pfcBPI74P3CWgTIya2vP1DmnID4CSYDA5cgCVRLAy1SL+PebcLn/Hgs6/DSZJmuWsaJRYbF139uVH/xLJR/Y2vHh0SS0wcWbFr+RXzPT/qbPU3yk0YbmbwNL9uLx6As4ABgO2oxJogxvy6bXYPSHS+8BWCB8SuTtKOVA2vrWDXQ4nqz0wn0z5Tvnx0T/1DrziYnV6sEbt2KeT9L1T/woPPvrbbqL4SYnu7P0Tt9wInAFtBCgicAfsgRSbmmv8nU0dREazK/eCzJt/96P3XmoErlTLaU0jk6pNf284PPvv64bsv1WeCLeui2RAt1DsAPOm/nPl5/cE1cy/eWgMSoS8e+v8RXz06vPKHx/bimuFAno7y61Hdp0X1P/8mvMwc7oC94dKeomC7dGg/OA+0AMBpesHkdpOGxNoaUAVMzVGP3v8up6TxbOLE9cfXpEfvf7ctyLMeFKPbvtNTh9hY0qVGw02ivqg/MyWixO2P1v31B9dt+WLNnl5ctQz/G62FbfVNbwInv6We96ch099/RfACcBoYADiLIPdEUYw8GVR2SPxHf/0vdtij91/jxMRF7JhSyWgnX9atj95/zY568Olvuoy+619bC/cBEt23GfPz+oNrTprSmf3U9anxAEsEudDbFcd7QmYR3hdSw/8w5ueym/BHf/0vlNTcPM8WTHe8EQBsAykgsBVuhr5wHZhTFEk0EVIzQGloNCQKulhPVw4QojD1A3ETlJSdyyxxNj0mi/+xulmHrbYAuD0PMdWE/hCXE5EO+Bnmd0hEWddJSIHFUaqzbgFtutzKTSAWTiy5bNbMl7VMWELJcACwHRgA2MggLNEQQiespSuafVWsuG0nUD8BQ/8OL1JFJBYbC9pKb2sD/ZKfxjal8VKYMoUnwYbrZpsvjutDwlaBZkcN/P1ib+cmlGKT9zwMNTy5CoARpIDABkLCp+ls5D7t4FHpoKMcInP2fUwtq3fMnKZJc3Q6TyqqsbLTVIhle+aXuLCVYyn9HRkNw04wLebim1CP6QylzYfpl9O0LQBYAwYALoA7AVSDmArvuGNc2X0eOi8tuxLaGOOx5lBLAr+gx1v3HDd5L69JOLVVnJrJZTchFsvdWUzuIfngbGAA4CyWtKmNThcC7aDljZauKDcHhesy58zjHlUJl4woeFVoUHCzaeHyTu3R7q0NockBl9yEft+FqsAGwJnAAMCN2BhDN02GuDRkTE6OX2x9ZnO1ltZs2HOM0U+r7Py+3PAmTBoLANwEGAAAAOwUGAC4EbNXo0zW2Wtc+vkthbr1J1/8KHFxad9x/dKaDXv2K06/m3LpvtzwJowVAeBGwADAWSyJnzQTNUs/bbOutm1C/d7TI+wNLeVXfS1KlU0Z99BJHRbEUcKxfrQ0mxYu79Qe7d6iczvMT3XuTej3XaiK0OYqAkAEAwAX0cSyQVWXNXKqoJOIdjAYCYIZj5qdaVlCF/xgY/tltqleq2p9e+0yP/vFNyEWK91ZzP0g/eBsYABgAyFslig20kej+ml0AimvuqqK6fvU1XXT1ELauD+ePET9TVplakQi9Wd+iQtbJZbS35FReO0EC45z4U2ox7TVE2vIaA39vLADsAU8CQw2Mo1nbVk/cFGz/mHb+gRrfb1Le3QNl6caZ2eWqoy9GNcXh9mZ6seJiejYGqE8DLc0yZ00IUTbH6qureh7+UL1vTG1KNaM1S3chFKBHG5IuAYZxwNB/sEmYABgK10I7GKsoSwT1Ve5S5Z2NhuSTJxEX/VLzHU+n3pw+VXkL7fFlKjZirMEib8fjLiKcpk2QuqaITJnysWapvZAlGViADk2KdyM2htSLyzM1Fxf8dvds0tvAglJ9n28UKI6L9HMkQA4BVJA4Cw0Oq0SKL5gGRRV0z/+0W/ZYVef/FqykIhkERHKRdizL+vWOBv+w/de9kSH2kDMeoTCdYFY9+VXr3xezy8e3pNMIpQ11dP91PW5eSXAq1fXEsP/xvfCPSHzh3q6cj9E5OF7L9/wJvzxj36LcttAiN9C3y2O2B+cAQwAnKbvlJR2UxQjVT4iKTGrcfXJryRnkUxF6rLUH1+Trz75VVuQnsrib1e6WBfv/RVPs1M3cdoXD+9VrSfK0v5o3aP6E5EIm/RP0/JuDKbMeiRFpb7BTZDst1T9Sm/OYEPN9wLAKfhb3/7O864DeCbUSRLqtPecEqcDHQ6c7vHhHh/u0eHAh3tv/dnfjYf+4t/9gHKW41HyNR2Pko+Uj5QzlehVQ39LyJR5y8q8DZe9DZHKW9FFrAiJoXjJ6Hg2XMK8DuIzPzPx5tfBj7xydWwaB0QiHAwozEZNNv1nWfbXgRGni18JWW4CVakX7YBXaQ9FUEqUDuELPVBKb/3H2Vf5Bz+Q4zUdj3K8luO1faGSM5UmkgjsYz+gBQC24+FuE3irEFsMrJKdSaRI2Lmo+nsupRZhLY44VqYZJMohY0QiFBNB27HkTw7JH6sD9RqptmTVDKYlN7gJdhttnFDoC9H7Q9R+LxBvsBUYALgAk5lGjEz3ovZdIH9B/UsLoBbhmj/LfFjmp+01oCz8ytXxrAq8cnXMxUjc52pZsqKu1QM0TjfrusFNGG5mcDa/bi8egLPAKCCwAfHg1tLwbd+sjbuRMibH3plVDnj47kvUvh9xysP3XqZO9bz4KP1N9O0F6RLbsu74yh8eu5dETnn16rrkeSzZnj3Rz6taW+9BuRHl1TEixKEiF9wEy/w0l88ixFqbUow1BMp9EJ5VEYAOGAA4i9DHqR8t+cFBpKL+qBJyUUDSZLmfNHbgUpf5CenvMfyWMhzePYCE6msVuWoyuU7yK1dHJpnMmuwSX8ayurtN1H+0AS2bVfCllsIi9h7JS2+COavvyUQi9fiaGAoPBQCwFRgA2Iz0OqQfxWSI6sciyyRcH3tiayMI63tt21PX3I1JnrggBvUfHcZCXWHVfPFXNopO48/eHJnNue8ja0L/gdUoFDdvBJjH6MMQ5R3G2g4oL7O86CbYfbZ4P1xzvRaVfy8dgG3AAMC56ECRKlOmndS6g/QPu5JwNQQumSI7n542/hPD4Vb9W31zXZTaHhAqbiC0YAY1U+WPbPmprLSo/qbUJ9LtosmZumtJgxEzxwQa16elF26CW164Cd3lmteVYurFC8J/cC4wAHAOS8on4betDVGumCTXszCJp2dCUB8D/6DHC+of62XdADUzYgrr+Zd+z6EGwc7cCbapv9cjeEB95Jeam+DpKmpvgt9D6aS/ubFcbY3jiUIFANgMDACcxaj10qxv9i2xOLN1hvpcCePeJndNr+cW9deaNcpe5V98qgUKXQOWSgkK20p/mE2iSQF5gQsTLqgHkHmBiN4E1oFMNktENEWL6cPtmORzovrr75kBA3ASGADYxqBEJtcmoibT4ZWHTQhMJ8JnVeCoxCb8G5TNC5KYJrEeiVonE/7mlMJBQdsBP1ti/64epDl/9Zyq93GX6SnN8NpOZ6179TgmcxBv9HQnAeAkMACwGRk/LEl2mzepqSDpBuyMZ59p/hb19zxK4wFk6SBie1yYiPreV6sBh8LjBY1V2DLfWvAB8nRQ6RNYPWYm/bFC2pyYGyvEH2wGBgDOJvRo2qchnUPkExZXBSxrmbqBmOHZ1nim7YE/kZ1OI/5QwT7ltCzdnSzLfHnzVJsWofvQIKqjgoimY5GaO3vq6tvTxpGgAGwFBgAuphf9cUE1sBmlSFGOF055pvpPThNzQRQtQc85jgLqa3Fu5mdeFW0D1Hy/d1KvHXK60LYPAICLgAGAc1iPSE9u68R4sssNtcw10cN9sUfUrOTpcPlWdnsD4mgrZyKhIn3rqN1xehfs04bS4QXgHGAA4FwWUiNxTZAsXtm6DE8EeiNsJ6BhpOSSlMpk3VjNS1MsoSJN7wjbabvc11AFb0FYugf5HnALwADABWzW5lNp95uXsMxaqd+IQDnkxC6r0MVNEgAKmA0UXIYrVnjxYS9jS/LE7c/Ggi7kMo18BsrK4c9FxUH9wQ1BCwDcBH+sSoYNRNSt5u5vs77v+Wyf0r00Bc/dYVs7IeZXdRlhzFPzhMRYK+mK1RFM3dHI/4BbAgYAzmE1Tz6Zl2Au+c0wyJjr9yGb7EeHFMnFOY8l6xl2CQ8LXFTQWun6Z7kSzSwW/eHnFAXAJmAA4Hbg/oNM1s/Ub3QCl2LtnL1JfzD36s/h31JSaGp4oSzUz9RzUR26+H81ivcBQnVC/+XCefgNwNnAAMDZsD+E6rPptFrZq79J35pWacBvPcdx0E43IOZUFbWmbfHxc9xZc1A2U1sRf51QlC6ygc5o2KV/sfb1qWGpdeqbAsPp4yXBBcD5wADAZoYgfyVAbjLcTJZbYQqzgkZU66TsoaGw9Qy0Ra3mgvrA36Sf7eP8MJE6jadE/b24FcDdvy79KxZgD47pWE+ezAXUtCusrHERgHVgAGAbIXiOj5/WdgALy8QPGumvuuxj7n13oX5aTK6TcfK5uaAm0Dcr4NAIWBTItsFRPaa80MaaBZtolD9I/6QR0HQ5dI8pNDYwFEC87GhoDoBtwADAJibiG0yAG+mqnbikcs+mV10WyA6M0zZX8bNJNKv+yRYPmKh/iP+ZQ8OA27OVOjPp5KX6JhkJ73PhmPFar0NTl3kdGkPVQ/Q2WLnhtY/hroUbHNeMTgHAKjAAcBGxCdAucNill/7wYDCbRchwmmbYZ323GJ/0gEH9mTlIsP/jEXRjWFVlTeY5xOCahznlAVMH6upgV97XwW9IrIPdgKaYJa2H/oNzgAGAM2Aqr7P1HHyXtbBlNmXl+rFpAYS9ba7+clpLCvkrxOz1utol0BVNjeLWworWktpA/ehJoFgD0ry/cOh2FX3veq2ddQkseUCn/pfVIbzIgBpTjCk3v8tuJ8zNCQHYAAwAnAO3H0IOh3ToCjUCpb+9BTCEs0RUpd/TMjIzA+8SKOdveoJtbVRerspbzYetTdD1BNRci4i4wpf5+/Vj9RzzAGq6BGLap9bB0j43q4O9PDjsqw7Ydyl3HwE4CQwAbIVNemKMqgE8WwpIBasxACJm+fLRif/eXr26lvjWSGtrFHVsUkCzCdGi+mvErfrLxPzg09+sV+Dhey8XCWZLROlrHavCS+iT5sEBtA56IyiWfkEdbGVsETDHi4/tDq8FAFuAAYDTxLhbV5VMkIuhaVLRQiaJ4f9Xjw5bCioO8crVsX4Wy4nXeoRugDEnrksabEflffDZ11sqUNT54bsvBfdJGpuTNQzCZfstKrelqUOr/hfUgawaoU/Ari5k1mLTq3ofACfBZHDgbObP1lrKQ1MgzJSYEstG9Te+enRILJ2+2ZmbkttqhOwKEadzldd48NnXQbutvzpkskjroz+2npo60A3r0FkIm6N6zD+/JQBsAQYANhPV0Fc2OQ8Xa/19Mu0z5ctH90zo1ANCzkmbGpZK98E1nnWhy5S30HoAm+jH3ox4E2x90w1wqfpbHYiZOZkVNQXbZVLnRXACsBWkgMAGPOVfP5b0T8iBF4kOw35ImOnLNvZ//cG1OUSkjO0RoS8e+n+QXz06lFxQTXtoNdqu4NgB2mfbR+V99P5rFEfOxPJFSOTqk1/bzg8++/rhuy/VzJa9WrL2RsjkMqzj1yzodurwMrN3iOgwIT3GU17QfnA2aAGAM4g5bx7XW8BOVPI/kaL+zJSopIbCj7YeXn9w3RYnMadEHgC37RDtfFBN9fx73OvR+9/llDSgTpy4/via9Oj971J/Zk/leEtj1v9seR/rA1B1vlEdOOnlaOe2NbiaL6GtEToBwBZgAOAGBInzJITK1D//iYf/rz+45lRdgWc/dX1qPODLR/eYRXVOLGi2Eu0Pm+yGnFEcb/Po/dc4MXFRW6ZUUurJl3Xro/dfs6MefPqbkFDyzoDeA8Ia37OE/zeuwx/99b9UL9VaWAEh9VSrgTYAOAukgMBZeJ5BwnLVaB2Yz0P8WdYkzVOMATQJJaY8TPJm2Xe2eXF8PEz/q+7I1mEaT5QsjubWQMozZiG100ZFzKwP43pd7aom90d9kIcdLq0DEwsnllw2s8+2Ue9NHBMFBwDbgQGAiygBdzcJxBCStrvXndMgUcyUqbUU30akmzj0RHAcCeotg5AJH7NEJUC3Hl3d3k5BMRnvWh5NCE8G1LXtUwB9+O8qf+M6VP+jFIbEDrfo1CoARpACApuw5IKLF5Hn5sc9Zyo/pOVPb+VQtO2qgj/dayFHTzqQxl3KQ3X7xGtZFC9ioW7c7ja7ygvrwNq2iSW1w5OqJy84MAAzYABgM8ua4t0APN93eujUDBYL6bIm3QFWbmsE7W6DsE7ONes9bVJaPDm/1yxc/9TNLq6DlaSnbU1xaX8A1oABgHOYalpZGPRwerSJp0fL3GyaHxL2j3sPPaBhcbH6PGznePBwjJa/bWCN703zU15QB8sddZ/Hs8IKwFnAAMAzYRJWr65fX+PrZ+HwfN9hz67pMOw5HnsWK+e5oA6zApaaWysrAWiAAYDbA5rzLEDuB9waMIA9I/pbqHnSd4lTarNyjnGTrK7fctrwnqyTtZdxz7YCMuw5HnsWK+e5oA7NaaYflvJuiyeR5e8A7AUYwL7ppWdJC5aS6rZ1a2lVcsS1R6TZND9EWq3Sve3YuixhceFsddKJZrvEg4djtPxtPuB70/yUF9Rh6du5SLmDbV56CvDCAAPYH2fF6eeczKRFBq2c69ps7WIVRKLc9weYRkaT6XcbfGFyrpnMN9cjk/N7zYJWj5d3cR38oAWX2s6tfvvgroMHwXaD3CxhvDSeRc9N9S3uy7urek1zFSL1p18/SqbUp6Gk2cuKlfIiraGY+nYvItJ3bLWaWoR3sfFAoSJ9Jod9B7sHCzdgQx26GD1ULu5aSlsYNHReOmis5o2OBncIGMB+ESH2TMXq//Qu7WGaMzsPhWlBico0oX38LZSJEhMJ5UG4rPxJ3Bw3tavd01R4y7sj67si2xPpG73UPYY0SJX+wYR0vf31te0dUN+p1RHibq+tdZD+5rXbrcRhH6I6wHaD1y9cCdgZMIB9MkTPsm4Dkz6ATmVaqZtJPFOW6gH9qYSIKMvEAIREiK1xIG1HqlAxH7b3A5f3x0/yOJKJk77eUYhL8M21wPqraHzuKieeumlvkdXVrzZIur3E8oI65L4OY/to9lVtCfyl6YFZPx940UEfwM7wGFKGVacOtdiffTr+7mkm79EV/u3/cLQNXzy8VxQsi6tZ/Knrc/NKgPKKYNUrtjxJ0xkgts5OV83s4Xsv26muPvm1ZCERySIilEWkfqjLujVOx//wvZfLHP2T8L/tAwgKrnuKiNxCHf74R79V66B3dhK0z6elWyPewtl/FWAXwAB2iWlnk4PY8D9/jbLVBrz9wDW10XhAc+gX/4d6AFGW9kdj3Kj+5bSipzKNtaRV2E9NwK9KZAiZrz75leQskqlobZb642vy1Se/ov7MmgIKvQSzzgqXf00kRdO4vA4SL95Ot9hcWx+vpffVpZ86LwC7gr/17e887zqAZwXr/AScKCXmxIcDHQ6c7vHhHh/u0eFw/+N/GI978u/fpnwtkul4Tfkox2vKx/ojmSSXHE1xBK4/xCxM/UvBtvPK1dEbB9UD2FMX2gYRmyKoTsIQXwqWxhdybefhuy+JCEkN1BsXKrUw0bRnkuNLwW6lDu+93DQv4rbyPTJzOlBKlA6cDpQOfDhQSpwOb/7p344nfPzh9+l4lOO1HK8lX9PxKMejSKacSbIn2sA+QAtg3zQ59eWB7hzMw2NMWw66rKfUSJhevTounHSNV6+uPUFU411VfPGYNWbuQxrDkjYiIg/ffemCCqj6u/STFucXaYiv9whdj728DlX9xS9paNb0cPxqZnh/xqyZBnYGDGCveA6hUdnlA1z6ucaeMfXMpv5ErIl7LjH7uR7wytUxCzfqT24qtfrNteglmVILlcj9Mv1t1d9T/zFAlvbH1lNTB7q8DkX9Xf/jRcerV8W3GeJOjAIdv+5TpgJeXDAKaFeI6oV4hGh9izS8hyTCzMzSTGNZxrOXTI+oBwQpkToaMxG9cnXckg6qvb6qohJFtVf/cAmkdec6CqgMw6ydEkRC9PDdl6h9QeOUILv2O5M1M2iWivFrJZIytl9Ih/owpcvqYIXWAkWvk8tF6oRx5Up1mUNH/RLWQlsYBQQz2BHoA9gZrAqeEqdEnPhw4HSPDgfvBvjzvx+Pe/Lv36Z8lHykfC3HI+XSGXAkyZSPXNLH2vPJVQGro5QFnwJaczl+9qpJHGNoofibQx9vvZLGAnxGTZ25mfUNYfoSRmpexdUIpFgCx+L2qr1t6r9R/0kfAHsdQmfArA7TKF1LD/UJpYidvFwAJyrfoPUB1K9yuQPg93/XOgDoeJTyVUqWnClnbRzAAHYEWgD7Q4NVEiGOuQVZywZwMA8PM4sKc3llLrON0WF/CopL+r4G4+FJ2eZp3i7Sb2P/Vv2jcVgRJSYuuwiXZ9HsWmPDh0Ta9znaqSzAD4kXCurfFD70AbD+q1tLMUt1WJq7LVQjdCiQX6d9GaFLn6zTe3xMrzt7SFnpVx87VcDOgAHskPJ/O6sYi4hl3FcDwJIFqi9vTMTCnIWTypmIPx0g9qxrNQWuj+YKj6kiFSL9LXGZXP9aAW6Pt7xIldsq8/5EsNjI1VKjTiJFb0WMu1v1j7H4PAfU/msesLUOfubgT7Pvw94NGZ1Y2xz6eskZ4Vu21ka4s3CA3QED2C8iwiydKCymjutjrWVco0jKJNUGiMuwz0RUn18tET+XrA7VORFq1lqm8uk9veoBHD/act15VLjqAURUZ2Uol1caI9UcLJAW67T2w0X/WLdvDMZPqL/XoW0LnK5DvJCYYFLfiTT5Lo4JJbVk65lf/BpFmm+8NnfAXsEooL0h3YJo5kelIT/+8PvjYW/+9OeeBdJEUGgNcNhkBViyn4sT5PrEL4cfEqEsXIcM6YLVL/7uTrt0da6drY7bcP4pcQfq1f9sjVysA3V1yLEKpsiTlpiF/J750Z+UOH4FxG/+9GdjlR5/+H2qj5up9A//MaARsDfQAtgZMRXt4T8JZZZ0IgukvZfCiVMSEpaq2MQl/C9xbR2RElLXRZfDoJ1wUgrR/TTkb2uzNlJpvMo6LEfK42La+uCZ0MXwe1H9l8N/L1jsoqwt4nXQPJiWOK0KhZU8WUhJw/9k7ls8gCktvhkmNvUoa65NmouC/u8MtAB2iSe1SwMgawqozlIwPejNn/48xPup/bF3mrNw9QTLRfiMDqXw2iCwqF97fWkUWJbwuNmQuFm/RM/ZEGnSu3y28vxHy/cROPFor88JAwpDgZpjrQ5aOb/g+U932ibq1zFOiZgpNTZAPA//tXj9fkVIsv8HQMuuD15oYAB7Rkz0VBFqhDjNAhGRB5sl7VDGkqY6HlE4SRiLIkRuBkHBTXJVBsv6mv8h8kM6TZKl5Lavbwd3dn9r966tbARX2hx80yLoCptWg3v1n9eh8aWpFcVSVfepHYJVZphI+i2UZW0ETKpc8z8SpF8LXrpKsA9gAPujkaB2WIiUJP3JRkCNOsPvg8pQ2z7QASvWDVBtQEIjwBSIW/VbgoefsBR2G5Mn9arnktsXrEfNJ9oMKXiT5tEWpnWQmdTXLUREdU6lqfqXO5zsVlfrNQ9YCf9JcumB6fuBgz/OjwUvLugD2CvibycJY0CzCJMwd/PRR5gpJcpEyUWs5tczcSrT6YuNCCIpKmbjbMpJdJvED0NK3HPl56CyW/simsEzpw+u5TGRaM6+nPAsfdxah9DKKYVYO4KDA4XMG2vU74/ypdgDvEDOmv/JjeWXMiH9ewVPAu+SIjL2SHBVkwMdEqd7nA7lweD7f/F4evSTn7xDWSgfRY6Us+Qj5WN9mjQfdRIeF5pWYmKaPywNEiTDbs0u3ku6lBWKW7j7OwjxmPL3dP1YeF/F7XWYV6lNYEXpjzkfZjLFL99XOnB4GHgp/H/8wX199Pco+ZqO5SvLdRJQGrqCwW6AAeyVmlvwjsQwmbBNKjCfHZqInnz0NolQziJHOWaS4AGSSbLUVFIm0kQT0Zh0ng+wlPZXWElzJeZxkXvRH/Mz/ZmnNaAojRslcksd2g4DZh045MexPuWb/EHf6NbpUOf0TolSevOnP5/Wpc7/XCfwONbfuUwBrV0ChPzPTkEKaOcUpWMqD06JiGQWlpyIj5wXUwpv/unfPvnobUqJsnCqGsk1v081QVRfDSC1C0DKLmJPBxPRRIaldga0Wz0dtDRw0vbpIu1FA+h3WNnOVSDXyj6zDmPzZHixQR1YlUo7QPP+teM9qD8vqj8RVZPOJb+XPfOjPd+nrge8yMAA9ooNUS/qJpmJSJgyE2XiTJmJ8+MP7i8lgsrYf04HccFm4nKGI9ceBdKBLllVVKjOBiGlwFqZNliu8bBH3yE1P1fs6bqTSf8lRQ/F1NCYBw2XySFb6xBdwpat19c9wGb4YU6USr6uTP2W2HuAFy/z8Qf3te+3JOhqs0wHg+rVIfzfK0gB7ZhmdHkRFNbMcnlTWF1YTAT95IdFX6SmfXIRmviGKX2wwAacTPoDuoRLx2yIzihYvPApplkmt2By6mlXw1KaaKkCszpM+iR8raWL4tShXfKHKR380V99AHgx9V+TP0fJx7Kg87lK0xs8XDPYD2gB7JjaCLAPmSXVFJAwZ67z96wkgn76MyJ68tHbLEkycSISrvNAM0tOJLk+GFx7hom64ec1rA/RflNaN0hoG73Sjz3Aq0fP+qiJLhwF1NSBhzXksT/Hnnl74Cv5oFuywf668OafLmd+yJI/asmeArLw//zrAi8WaAHsG2sEkD9TyvaC2cOBUkrpQOlw/y9/sXKaMi5IlaU0BaRpATTDgcJDuWQyO+8NPmdsSi/wC6mRFR+YxfmnY//tdRhcIeaV9LvQB32pjvyxB32TPuqVEjOv5f2JHv/4LcrHnI+Ucwj/1QZyGJoFA9gxMIDds5gIsoGGmgha6gwgIksH1eeMwkIub9TKkxSQiIvp2nDLlqU91qT25kzGI11eh2YIkL0bps7sH7L/PtEetwuLD3wRUUn9W/Kn/s5I/oARGMDuiY2AIjG1jzF4wKEurHsAlaZA86xplhj7q+ho7j9m2JeV6FyNunXxL5xVjcU6zAaGWm9wHPhP5MP/2S1hPfCnov5loOcxu/rXJzZy2xSDAewdGADoE0H6zNHBHzjiMzyAiJ785J1mvoE6DVoYdmLdACfj/hsK1A3N4ObyeNoJQv6HtClG+s7IoP4npZ869ReL/TPlozbIoP7AgQEAIhoTQRyHnLe/N3kAeWuA2mdNdU2h06AXX5KG+URtFFB4EsB6g8uvLdJP5Ylffyo7/s7949m0h1sNTgMDAERkWen46Kn2N7YewHy6P2DkFx+9TTQbdQ4Zit3EoTXw1uyt7ivUvL9M1d/759uBWGDvwACA4gPSLe2Q6sgT7xU4cHgSden5APAsefzh90nlXrM9R7LRn3kYiEXwXVDBdNBAsey8dti6fFQ10Wlk6pxix8cf3H/Odd49OuDn2sf8LKk/Qf1BD1oAoGUcFBRzQT4jjTYFOKEp8Fyogb9kC/ztYewh84OOXzAHBgAGJh4Qp6Lkdjqa+vHcXgFwEx5/cF/bZF0TTWweDolpH6g/mAEDADPmHqCz0HAzGRkne4IsETNaA0+P+mZHm9pBZ3kLom+xP9QfnAYGABYYPMBswKWfw0sK49ghZkrp/p///XO+hBeFx7//u6TPcPl8Pj71XrCB7o2PUH+wCgwALBOfUfIHlOK8NMkXygMEcfKycCDM4Fwe//7vNmP2bSo3e2mzzerjCyKSrQ+/HkhQf7AIDACs0kxW3KaDbO6gOE9ZfH0V13mNm7kN/JzUzpP8lCZw+MYSX4bWPhbnoq8PUcdJNbwFYA0CaxzEwJ8w5gecBNNBg1XKlNH6xq/6KC8xSVF5KdM/syRhocRMmTgJM3G2xFGd58bnuqFm/svbmHDhbtNPjyESl2NKR7KQBOkP8+5N37gA9QerwADAKUSqZIu+j1HIpvDnslxtgE36mRJx+Vi1XupMB9EASgHTaZtfvAZBr8XS/uqnyojtABEhf5grNAVIKNcZlvqHvPCsLzgNDABsoEgScxUXbQqQsHAmYqZMQmKvMeEk1gII85oJDSkg1tN3q15QJqo8mRmpqn+I6+trNSXk9ycJHwT+4ExgAGAzsSkQ1lIJ/Ou7TFiItBFQDUBi4G8vv2qknsPp9kMzG3ZtC8j4W6Lua8KHWum3syHwB2cAAwDnYE2BXmiEiIWEhImpvhKSSHuASTt6a5eyzKS/50VqCayJcmMDRNY9bLNn28qpPcQzQPvBecAAwPnURBAHASrLTFwaBEKiLziUqvvqB+UUsQ9gYelFRKafJPxpBd3bBqPiY1JVcGNgAOBS3AZo7Bug2jsswkQW8HMM/ufZ/j0qWRB9DfP9U1iYRfqQfnADYADgZpj0930DpIEqE1nngUpakX55scP97cSxQLomNguobRk0OwBwOTAAcBuYPNUsfytP3OkXN+q2ZxeYDg1tPo2jhiD84NaAAYBbxeTJH+4dY1Vp8j8QNFrQ+rgZdwk8BWAA4OnQKVo/2QMUbR3cH/AsgAGAZ8JKhIsUEADPCRgAeN5ABAF4TuCdwAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFNgAAAAsFP+f15cayOUaa2mAAAAAElFTkSuQmCC'
    ),
    'apple-touch-icon.png': (
        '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'
    ),
}


class ControlServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, app):
        self.app = app
        ThreadingHTTPServer.__init__(self, address, handler)

    def process_request(self, request, client_address):
        try:
            self.app.open_conns += 1
        except Exception:
            pass
        return ThreadingHTTPServer.process_request(self, request, client_address)

    def shutdown_request(self, request):
        try:
            self.app.open_conns -= 1
            if self.app.open_conns < 0:
                self.app.open_conns = 0
        except Exception:
            pass
        return ThreadingHTTPServer.shutdown_request(self, request)


def make_server(port, app):
    last = None
    for candidate in range(port, port + 25):
        try:
            srv = ControlServer(("0.0.0.0", candidate), Handler, app)
            app.port = candidate
            return srv
        except OSError as exc:
            last = exc
            continue
    raise SystemExit("مش لاقي بورت فاضي: %s" % last)


class Beacon(threading.Thread):
    """بينادي على الشبكة كل شوية عشان أي برنامج/فون يعرف عنوان الكمبيوتر لوحده.

    مش بيبعت الرقم السري، العنوان والبورتس بس.
    """

    PORT = 8769

    def __init__(self, app):
        threading.Thread.__init__(self)
        self.daemon = True
        self.app = app

    def run(self):
        s = None
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        except Exception:
            return
        while True:
            try:
                info = {
                    "app": "pc-control",
                    "name": socket.gethostname(),
                    "ip": self.app.ip,
                    "port": self.app.port,
                    "https": self.app.tls_port or 0,
                    "pin_needed": True,
                }
                data = json.dumps(info, ensure_ascii=False).encode("utf-8")
                s.sendto(data, ("255.255.255.255", self.PORT))
                for ip in broadcast_targets():
                    s.sendto(data, (ip, self.PORT))
            except Exception:
                pass
            time.sleep(3)


def local_ips():
    """عناوين IPv4 بتاعة الجهاز (مش 127)."""
    out = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None,
                                       socket.AF_INET, socket.SOCK_STREAM):
            ip = info[4][0]
            if ip and ip not in out:
                out.append(ip)
    except Exception:
        pass
    try:
        main = lan_ip()
        if main and main not in out:
            out.append(main)
    except Exception:
        pass
    return out


def broadcast_targets():
    """عناوين البث لكل كارت شبكة، عشان البث المحدود مش دايمًا بيعدي."""
    out = []
    try:
        for ip in local_ips():
            if ip.startswith("127."):
                continue
            parts = ip.split(".")
            if len(parts) == 4:
                out.append(".".join(parts[:3] + ["255"]))
    except Exception:
        pass
    return out



def make_tls_server(port, app):
    if not (os.path.exists(CERT_FILE) and os.path.exists(KEY_FILE)):
        return None
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    try:
        ctx.load_cert_chain(CERT_FILE, KEY_FILE)
    except Exception as exc:
        print("  مش قادر أقرا الشهادة: %s" % exc)
        return None
    last = None
    for candidate in range(port, port + 25):
        try:
            srv = ControlServer(("0.0.0.0", candidate), Handler, app)
            srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
            app.tls_port = candidate
            return srv
        except OSError as exc:
            last = exc
            continue
    print("  مش لاقي بورت فاضي للـ https: %s" % last)
    return None


def add_firewall_rule(port):
    if not IS_WIN:
        print("ده بيشتغل على ويندوز بس.")
        return
    name = "PC-Control-%d" % port
    ps = (
        "$ErrorActionPreference='Stop';"
        "$a = @('advfirewall','firewall','add','rule','name=%s','dir=in',"
        "'action=allow','protocol=TCP','localport=%d','profile=any');"
        "Start-Process -Verb RunAs -Wait -FilePath netsh -ArgumentList $a;"
        "Write-Host 'تم'"
    ) % (name, port)
    print("هتظهرلك نافذة صلاحيات من ويندوز، اضغط عليها نعم (أو Alt+Y).")
    speak("هيظهرلك سؤال صلاحيات من ويندوز، اضغط نعم.",
          "A Windows permission window will appear. Press yes.")
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-Command", ps], check=False)
    except Exception as exc:
        print("مش قادر أضيف القاعدة: %s" % exc)
        return
    print("لو النافذة ظهرت ووافقت عليها، القاعدة بقت موجودة باسم %s" % name)


# ---------------------------------------------------------------------------
# نافذة الكمبيوتر
# ---------------------------------------------------------------------------


def run_window(app, pc):
    try:
        import tkinter as tk
        from tkinter import font as tkfont
    except Exception as exc:
        print("مفيش واجهة رسومية هنا (%s). البرنامج شغال من غير نافذة." % exc)
        return idle_forever()

    try:
        root = tk.Tk()
    except Exception as exc:
        print("مش قادر أفتح نافذة (%s). البرنامج شغال من غير نافذة." % exc)
        return idle_forever()
    root.title("%s - الكمبيوتر" % APP_TITLE)
    root.configure(bg="#0b0b0d")
    _sw, _sh = root.winfo_screenwidth(), root.winfo_screenheight()
    _w = min(900, max(520, _sw - 80))
    _h = min(900, max(500, _sh - 120))
    root.geometry("%dx%d" % (_w, _h))
    root.minsize(min(680, _w), min(500, _h))

    big = tkfont.Font(family="Segoe UI", size=30, weight="bold")
    mid = tkfont.Font(family="Segoe UI", size=17)
    small = tkfont.Font(family="Segoe UI", size=14)

    BG = "#07070a"
    root.configure(bg=BG)
    neon_small = tkfont.Font(family="Segoe UI", size=13, weight="bold")
    neon_big = tkfont.Font(family="Segoe UI", size=26, weight="bold")

    # شريط البراند: بنرسمه بإيدينا على كانفس بمكان محسوب لكل كلمة،
    # عشان ترتيب الكلمات ميتقلبش من ترتيب تِك الداخلي.
    brand = tk.Frame(root, bg=BG, bd=0)
    brand.pack(fill="x", padx=26, pady=(16, 8))
    brand_cv = tk.Canvas(brand, height=94, bg=BG, highlightthickness=0,
                         bd=0, takefocus=0)
    brand_cv.pack(fill="x")

    f_word = tkfont.Font(family="Segoe UI", size=15, weight="bold")
    f_name = tkfont.Font(family="Segoe UI", size=27, weight="bold")

    def draw_brand(event=None):
        try:
            brand_cv.delete("all")
            w = int(brand_cv.winfo_width() or 0)
            if w < 80:
                w = 760
            h = 94
            brand_cv.create_rectangle(2, 2, w - 3, h - 3,
                                      outline="#38bdf8", width=2)
            brand_cv.create_rectangle(8, 8, w - 9, h - 9,
                                      outline="#123a5e", width=1)
            parts = [("تصميم", f_word, "#bfe9ff"),
                     ("وليد فتحي", f_name, "#ffffff"),
                     ("\"أبو نور\"", f_word, "#eaf9ff")]
            gap = 16
            widths = [f.measure(t) for (t, f, c) in parts]
            total = sum(widths) + gap * (len(parts) - 1)
            x = max(14, (w - total) / 2.0)
            for (txt, fnt, col), wd in zip(parts, widths):
                brand_cv.create_text(x, h / 2.0, text=txt, font=fnt,
                                     fill=col, anchor="w")
                x += wd + gap
        except Exception:
            pass

    brand_cv.bind("<Configure>", draw_brand)
    root.after(80, draw_brand)

    tk.Label(root, text="افتح اللينك ده من الفون (نفس الواي فاي، مفيش نت مطلوب)",
             font=mid, bg=BG, fg="#d4d4d8").pack(pady=(2, 6))

    link_box = tk.Frame(root, bg="#061018", highlightthickness=2,
                        highlightbackground="#22c55e", bd=0)
    link_box.pack(fill="x", padx=26, pady=4)

    # الأزرار تحت اللينك على طول، مش تحت خالص
    buttons = tk.Frame(root, bg=BG)
    buttons.pack(pady=(10, 0))
    tk.Label(link_box, text="افتح ده", font=neon_small, bg="#061018",
             fg="#22c55e").pack(anchor="e", padx=10, pady=(6, 0))
    main_url = app.url_with_pin if app.tls_port else app.url_plain_pin
    url_var = tk.StringVar(value=main_url)
    url_box = tk.Entry(link_box, textvariable=url_var,
                       font=("Consolas", 15, "bold"), justify="left",
                       bg="#061018", fg="#7df7a8", insertbackground="#7df7a8",
                       relief="flat", bd=10, state="readonly",
                       readonlybackground="#061018")
    url_box.pack(fill="x", padx=6, pady=(0, 6))
    url_box.xview_moveto(0)

    plain_var = tk.StringVar(value=app.url_plain_pin)
    tk.Label(root, text="لو المتصفح رفض الشهادة (من غير ميك):",
             font=small, bg=BG, fg="#71717a").pack(pady=(6, 0))
    tk.Entry(root, textvariable=plain_var, font=("Consolas", 11), justify="left",
             bg="#0b0b0d", fg="#8b8b98", relief="flat", bd=6, state="readonly",
             readonlybackground="#0b0b0d").pack(fill="x", padx=26, pady=2)

    ips = all_ips()
    if len(ips) > 1:
        tk.Label(root, text=("عناوين الكمبيوتر: " + "   ".join(ips)),
                 font=("Consolas", 10), bg=BG, fg="#7dd3fc").pack(pady=(4, 0))

    mac_var = tk.StringVar(value=("MAC: " + (SETTINGS.get("mac") or "مش معروف")
                                  + "   (لازم يتظبط في الراوتر/البيوس للتنشيط)"))
    tk.Label(root, textvariable=mac_var, font=("Consolas", 10), bg="#0b0b0d",
             fg="#8b8b98").pack(pady=(8, 0))

    opt = tk.Frame(root, bg=BG, highlightthickness=1,
                   highlightbackground="#123a5e", bd=0)
    opt.pack(pady=(10, 0), padx=26)

    auto_var = tk.StringVar(
        value=("يشتغل مع الويندوز: شغال" if autostart_state()
               else "يشتغل مع الويندوز: مقفول"))

    def auto_click():
        try:
            if autostart_state():
                autostart_off()
            else:
                autostart_on()
            auto_var.set("يشتغل مع الويندوز: شغال" if autostart_state()
                         else "يشتغل مع الويندوز: مقفول")
        except ActionError as exc:
            try:
                import tkinter.messagebox as mb
                mb.showwarning("بدء التشغيل", str(exc))
            except Exception:
                pass

    tk.Button(opt, textvariable=auto_var,
              font=("Segoe UI", 11, "bold"), bg="#0d2a1b", fg="#b8ffd4",
              activebackground="#124a2d", activeforeground="#fff",
              relief="flat", bd=0, padx=14, pady=7, cursor="hand2",
              highlightthickness=1, highlightbackground="#22c55e",
              command=auto_click).pack(side="right", padx=6, pady=4)

    stat_var = tk.StringVar(value="طلبات/ثانية: 0.0   اتصالات مفتوحة: 0")
    stat_card = tk.Frame(root, bg="#070d16", highlightthickness=1,
                         highlightbackground="#1e3a5f", bd=0)
    stat_card.pack(pady=(8, 0), padx=26)
    tk.Label(stat_card, textvariable=stat_var, font=("Consolas", 10),
             bg="#070d16", fg="#7dd3fc").pack(padx=12, pady=5)

    def stat_tick():
        try:
            stat_var.set("طلبات/ثانية: %.1f   اتصالات مفتوحة: %d   إجمالي: %d"
                         % (app.rate(), app.open_conns, app.reqs_total))
        except Exception:
            pass
        try:
            root.after(1000, stat_tick)
        except Exception:
            pass

    try:
        root.after(800, stat_tick)
    except Exception:
        pass

    pin_box = tk.Frame(root, bg="#0b0a06", highlightthickness=2,
                       highlightbackground="#facc15", bd=0)
    pin_box.pack(padx=26, pady=(12, 0))
    tk.Label(pin_box, text="الرقم السري", font=neon_small, bg="#0b0a06",
             fg="#facc15").pack(pady=(6, 0))
    pin_var = tk.StringVar(value=str(app.pin))
    tk.Label(pin_box, textvariable=pin_var, font=big,
             bg="#0b0a06", fg="#ffe680").pack(padx=18, pady=(0, 6))
    tk.Label(root, text="الرقم في اللينك وفي الكادر ده واحد. لو مختلفين، دوس تحديث.",
             font=small, bg=BG, fg="#71717a").pack(pady=(8, 0))

    def sync_pin_now():
        v = str(app.pin)
        pin_var.set(v)
        url_var.set(app.url_with_pin if app.tls_port else app.url_plain_pin)
        plain_var.set(app.url_plain_pin)
        url_box.xview_moveto(0)

    def say_again():
        speak("اللينك مكتوب على الشاشة. الرقم السري " + " ".join(app.pin),
              "The link is on the screen. Address %s. Port %d. Code %s."
              % (spoken_ip(app.ip), app.port, " ".join(app.pin)))

    def change_pin():
        from tkinter import simpledialog, messagebox
        new = simpledialog.askstring(
            "تغيير الرقم", "اكتب الرقم الجديد (٤ ل ٨ أرقام):", parent=root)
        if new is None:
            return
        clean = "".join(ch for ch in str(new) if ch.isdigit())
        if not (4 <= len(clean) <= 8):
            messagebox.showwarning(
                "الرقم مش مظبوط", "الرقم لازم يكون من ٤ ل ٨ أرقام.")
            return
        app.pin = clean
        app.fails = 0
        app.lock_until = 0.0
        remember_pin(clean)
        pin_var.set(clean)
        url_var.set(app.url_with_pin if app.tls_port else app.url_plain_pin)
        plain_var.set(app.url_plain_pin)
        status_var.set("الرقم اتغير")
        speak("الرقم الجديد " + " ".join(clean),
              "New code %s" % " ".join(clean))

    def copy_link():
        try:
            root.clipboard_clear()
            root.clipboard_append(app.url_with_pin)
            root.update()
            status_var.set("اللينك اتنسخ")
        except Exception:
            pass

    def neon_btn(parent, text, cmd):
        b = tk.Button(parent, text=text, font=("Segoe UI", 14, "bold"),
                      command=cmd, bg="#0b1220", fg="#bfe9ff",
                      activebackground="#123a5e", activeforeground="#ffffff",
                      relief="flat", padx=18, pady=10, bd=0, cursor="hand2",
                      highlightthickness=2, highlightbackground="#38bdf8",
                      highlightcolor="#7dd3fc")
        return b

    neon_btn(buttons, "تغيير الرقم", change_pin).pack(side="right", padx=8)
    neon_btn(buttons, "انسخ اللينك", copy_link).pack(side="right", padx=8)
    neon_btn(buttons, "اسمع العنوان تاني  (F5)", say_again).pack(side="right", padx=8)

    speech_btn = tk.Button(buttons, font=mid, bg="#1f1f27", fg="#f4f4f5",
                           activebackground="#3b3b46", relief="flat",
                           padx=18, pady=12)
    speech_btn.pack(side="right", padx=8)

    def paint_speech():
        speech_btn.configure(
            text="الصوت مقفول" if not SPEECH_ON[0] else "الصوت شغال")

    def toggle_speech():
        set_speech(not SPEECH_ON[0])
        paint_speech()
        if SPEECH_ON[0]:
            speak("الصوت شغال", "Sound on")

    speech_btn.configure(command=toggle_speech)
    paint_speech()

    status_var = tk.StringVar(value="مستني الفون...")
    tk.Label(root, textvariable=status_var, font=mid,
             bg="#0b0b0d", fg="#16a34a").pack(pady=(6, 2))
    last_var = tk.StringVar(value="")
    tk.Label(root, textvariable=last_var, font=small,
             bg="#0b0b0d", fg="#71717a").pack()

    if pc.name != "windows":
        tk.Label(root, text="تنبيه: النظام مش ويندوز، الأوامر مش هتشتغل.",
                 font=small, bg="#0b0b0d", fg="#f87171").pack(pady=(10, 0))

    root.bind("<F5>", lambda e: say_again())
    root.bind("<Control-c>", lambda e: copy_link())
    root.attributes("-topmost", True)
    root.after(1500, lambda: root.attributes("-topmost", False))

    def tick():
        n = app.hits
        if n:
            status_var.set("متصل - %d أمر وصل" % n)
        last_var.set(app.last)
        root.after(700, tick)

    tick()
    try:
        root.after(200, sync_pin_now)
        root.after(1200, sync_pin_now)
        root.bind("<FocusIn>", lambda _e: sync_pin_now())
    except Exception:
        pass
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass


def idle_forever():
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


# ---------------------------------------------------------------------------


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="جهاز التحكم - برنامج الكمبيوتر")
    parser.add_argument("--port", type=int, default=8765, help="البورت (افتراضي 8765)")
    parser.add_argument("--pin", default=None, help="رقم سري ثابت بدل العشوائي")
    parser.add_argument("--no-ui", action="store_true", help="من غير نافذة")
    parser.add_argument("--no-speech", action="store_true",
                        help="مكتوم (ده الافتراضي)")
    parser.add_argument("--speech", action="store_true",
                        help="شغّل الصوت في التشغيل ده من غير ما تفتكره")
    parser.add_argument("--test-volume", action="store_true",
                        help="يطبع مستوى الصوت الحالي ويقفل")
    parser.add_argument("--fix-firewall", action="store_true",
                        help="يضيف قاعدة في جدار الحماية عشان الفون يوصل (مرة واحدة)")
    args = parser.parse_args(argv)

    setup_console()
    global SETTINGS
    SETTINGS = load_settings()
    try:
        if not str(SETTINGS.get("mac") or "").strip():
            _m = mac_info()[0]
            if _m:
                SETTINGS["mac"] = _m
                save_settings()
    except Exception:
        pass
    SPEECH_ON[0] = bool(SETTINGS.get("speech", False))
    if args.no_speech:
        SPEECH_ON[0] = False
    if args.speech:
        SPEECH_ON[0] = True

    if args.test_volume:
        state = audio_state()
        if state is None:
            print("مش قادر أقرا مستوى الصوت من ويندوز على الجهاز ده.")
        else:
            print("مستوى الصوت: %d%%   مكتوم: %s"
                  % (state["level"], "أيوه" if state["muted"] else "لأ"))
        return 0

    if args.fix_firewall:
        add_firewall_rule(args.port)
        return 0

    autostart_repair()

    pin = args.pin or pin_from_settings()
    if not pin:
        pin = "%06d" % random.randrange(0, 1000000)
        remember_pin(pin)
    pc = make_backend()
    ip = lan_ip()
    app = App(pc, pin, args.port, ip)
    # البورت الأساسي عليه https (الميك)، والبورت اللي بعده http للاحتياط
    tls = make_tls_server(args.port, app)
    if tls is not None:
        threading.Thread(target=tls.serve_forever, daemon=True).start()

    server = make_server(args.port if tls is None else args.port + 1, app)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        Beacon(app).start()
    except Exception:
        pass

    WSServer(app, args.port + 2, tls is not None).start()
    WSServer(app, args.port + 3, False).start()

    line = "=" * 62
    print(line)
    print("  %s - شغال" % APP_TITLE)
    print("")
    print("  اللينك من الفون:  %s" % app.url)
    print("  الرقم السري:      %s" % app.pin)
    print("")
    print("  اللينك الكامل (فيه الرقم):")
    print("  %s" % app.url_with_pin)
    if app.tls_port:
        print("")
        print("  لينك الميك (https - المتصفح هيحذرك مرة، دوس متابعة):")
        print("  %s" % app.url_https_pin)
    print("")
    print("  الفون والكمبيوتر لازم يكونوا على نفس شبكة الواي فاي.")
    print("  لو الفون مش عارف يوصل: شغّل مرة واحدة")
    print("     python pc_control.py --fix-firewall")
    print(line)
    sys.stdout.flush()

    try:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "address.txt"), "w", encoding="utf-8") as fh:
            fh.write(app.url_with_pin + "\n")
            if app.url_https_pin:
                fh.write(app.url_https_pin + "\n")
    except Exception:
        pass

    speak("برنامج جهاز التحكم شغال. الرقم السري " + " ".join(app.pin),
          "Control program is running. Address %s. Port %d. Code %s."
          % (spoken_ip(app.ip), app.port, " ".join(app.pin)))

    if args.no_ui:
        idle_forever()
    else:
        run_window(app, pc)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nاتقفل.")
