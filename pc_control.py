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
    accX += (p.x - lastX) * GAIN * padBoost;
    accY += (p.y - lastY) * GAIN * padBoost;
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

  function airZero(){ airLast = null; }

  /* زاوية الشاشة بالنسبة لوضع الفون الطبيعي: عشان الاتجاه يتبع اللي هو شايفه
     على الشاشة مش وضع الفون في إيده. */
  function screenAngle(){
    var a = 0;
    try {
      if(typeof screen !== "undefined" && screen.orientation &&
         typeof screen.orientation.angle === "number"){
        a = screen.orientation.angle;
      } else if(typeof window.orientation === "number"){
        a = window.orientation;
      }
    } catch(e){ a = 0; }
    a = Math.round((a % 360) / 90) * 90;
    if(a < 0){ a += 360; }
    return a;
  }

  /* بنحوّل حركة الفون من محاور الفون لمحاور الشاشة اللي هو شايفها. */
  function airToScreen(dg, db){
    var a = screenAngle();
    if(a === 90){ return {x: -db, y: dg}; }
    if(a === 180){ return {x: -dg, y: -db}; }
    if(a === 270){ return {x: db, y: -dg}; }
    return {x: dg, y: db};
  }

  function airHandler(ev){
    if(!airOn){ return; }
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
    var mv = airToScreen(dg / flat, db / flat);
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
                "start_url": "/?pin=" + app.pin,
                "scope": "/",
                "display": "standalone",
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
            if os.path.exists(fp):
                with open(fp, "rb") as fh:
                    self._send(200, fh.read(), "image/png")
            else:
                self._json(404, {"ok": False, "error": "مش موجود"})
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
