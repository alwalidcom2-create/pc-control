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
import ctypes
import json
import os
import random
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

APP_TITLE = "جهاز التحكم"
VERSION = "0.1"
IS_WIN = sys.platform.startswith("win")

PHONE_UI = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0a0a0c">
<meta name="mobile-web-app-capable" content="yes">
<title>جهاز التحكم</title>
<style>
  :root{color-scheme:dark;
    --bg:#0a0a0c;--card:#141419;--card2:#1b1b22;--line:#2a2a33;
    --txt:#f2f2f5;--muted:#9a9aa5;--accent:#2563eb;--accent2:#3b82f6;--gold:#facc15}
  *{box-sizing:border-box;-webkit-user-select:none;user-select:none;
    -webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}
  html,body{margin:0;padding:0;background:var(--bg);color:var(--txt);
    font-family:system-ui,"Segoe UI",Tahoma,sans-serif;
    touch-action:manipulation;overscroll-behavior:none}
  body{padding:10px 10px 18px;-webkit-text-size-adjust:100%}
  input,textarea{-webkit-user-select:text;user-select:text}

  h1{font-size:20px;margin:0;font-weight:700;letter-spacing:-.2px}
  h2{font-size:14px;margin:0 0 6px;color:var(--muted);font-weight:600}
  .bar{display:flex;align-items:center;justify-content:space-between;
    gap:8px;margin-bottom:10px}
  .pill{font-size:13px;color:var(--muted);display:flex;align-items:center;
    gap:6px;background:var(--card);border:1px solid var(--line);
    border-radius:999px;padding:4px 10px}
  .dot{width:8px;height:8px;border-radius:50%;background:#b91c1c;
    display:inline-block}
  .dot.on{background:#22c55e}

  .tabs{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;
    background:var(--card);border:1px solid var(--line);border-radius:14px;
    padding:5px;margin-bottom:10px}
  button{appearance:none;-webkit-appearance:none;border:1px solid var(--line);
    background:var(--card2);color:var(--txt);border-radius:11px;
    padding:4px 6px;min-height:52px;font-size:17px;font-weight:600;
    line-height:1.2;width:100%;font-family:inherit;
    touch-action:manipulation}
  button:active{background:#2b2b35}
  button:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
  .tab{min-height:42px;font-size:15px;font-weight:600;background:transparent;
    border-color:transparent;color:var(--muted);border-radius:10px}
  .tab.on{background:var(--accent);border-color:var(--accent2);color:#fff}
  button.on{border-color:var(--gold);box-shadow:0 0 0 2px var(--gold) inset}
  button.primary{background:var(--accent);border-color:var(--accent2)}
  button.danger{background:#7f1d1d;border-color:#991b1b}
  button.small{min-height:46px;font-size:15px;font-weight:600;
    background:#17171d;color:#c2c2cb;border-color:#242430}
  .speeds button{min-height:44px;font-size:15px}

  .panel{background:var(--card);border:1px solid var(--line);
    border-radius:14px;padding:10px}
  .grid{display:grid;gap:7px}
  .g2{grid-template-columns:1fr 1fr}
  .g3{grid-template-columns:1fr 1fr 1fr}
  .g4{grid-template-columns:repeat(4,1fr)}
  .gap{margin-top:8px}

  input,textarea{width:100%;background:#0a0a0c;color:var(--txt);
    border:1px solid var(--line);border-radius:11px;padding:11px;
    font-size:17px;font-family:inherit}
  textarea{min-height:78px;resize:none}
  input:focus,textarea:focus{outline:3px solid var(--gold);outline-offset:1px}
  label{display:block;font-size:13px;margin-bottom:5px;color:var(--muted)}
  .hint{font-size:13px;line-height:1.45;color:var(--muted);
    margin:6px 2px 8px;text-align:center}
  .sr{position:absolute;width:1px;height:1px;overflow:hidden;
    clip:rect(0 0 0 0);white-space:nowrap;border:0;padding:0;margin:-1px}
  p{font-size:16px;line-height:1.55;color:var(--muted);margin:0 0 10px}

  #pad{position:relative;width:100%;max-width:240px;aspect-ratio:1 / 1;
    margin:0 auto;border-radius:50%;border:2px solid var(--line);
    background:radial-gradient(circle at 50% 45%,#1c1c24 0%,#101014 72%);
    touch-action:none;display:flex;align-items:center;justify-content:center}
  #pad:focus-visible{outline:3px solid var(--gold);outline-offset:3px}
  #pad .cross{position:absolute;left:50%;top:50%;background:#242430;
    pointer-events:none}
  #pad .cross.h{width:1px;height:64%;transform:translate(-50%,-50%)}
  #pad .cross.v{height:1px;width:64%;transform:translate(-50%,-50%)}
  #ball{width:72px;height:72px;border-radius:50%;background:#2b2b36;
    border:2px solid #4b4b57;pointer-events:none;
    transition:transform .12s ease-out}
  #ball.drag{background:var(--accent);border-color:#60a5fa;transition:none}
</style>
</head>
<body>

<div id="live" class="sr" role="status" aria-live="polite" aria-atomic="true"></div>

<div id="gate">
  <h1>جهاز التحكم</h1>
  <div style="height:10px"></div>
  <p>اكتب الرقم اللي بيقوله الكمبيوتر.</p>
  <label for="pin">الرقم السري</label>
  <input id="pin" inputmode="numeric" autocomplete="one-time-code"
         maxlength="6" enterkeyhint="go" autofocus>
  <div style="height:10px"></div>
  <button type="button" class="primary" id="gateBtn">دخول</button>
</div>

<div id="app" hidden>
  <header class="bar">
    <h1>جهاز التحكم</h1>
    <span class="pill"><span id="dot" class="dot"></span><span id="status">جاري التوصيل</span></span>
  </header>

  <nav class="tabs" role="tablist" aria-label="أقسام التحكم">
    <button type="button" class="tab on" role="tab" data-tab="mouse" aria-selected="true">الماوس</button>
    <button type="button" class="tab" role="tab" data-tab="keys" aria-selected="false" tabindex="-1">الكيبورد</button>
    <button type="button" class="tab" role="tab" data-tab="open" aria-selected="false" tabindex="-1">افتح</button>
    <button type="button" class="tab" role="tab" data-tab="more" aria-selected="false" tabindex="-1">المزيد</button>
  </nav>

  <section class="panel" data-panel="mouse">
    <div id="pad" tabindex="0" role="group"
         aria-label="دايرة تحريك الماوس. اسحب للتحريك، ودوس دوسة خفيفة للضغط."
         aria-describedby="padHint">
      <div class="cross h" aria-hidden="true"></div>
      <div class="cross v" aria-hidden="true"></div>
      <div id="ball" aria-hidden="true"></div>
    </div>
    <p class="hint" id="padHint">اسحب للتحريك. ارفع صباعك ودوس دوسة خفيفة للضغط.</p>
    <div class="grid g3 speeds">
      <button type="button" id="speedSlow">أبطأ</button>
      <button type="button" id="speedMid" class="on">متوسطة</button>
      <button type="button" id="speedFast">أسرع</button>
    </div>
    <div class="grid g3 gap" dir="ltr">
      <div aria-hidden="true"></div>
      <button type="button" data-act="move" data-dx="0" data-dy="-1">فوق</button>
      <div aria-hidden="true"></div>
      <button type="button" data-act="move" data-dx="-1" data-dy="0">شمال</button>
      <button type="button" class="primary" data-act="click" data-button="left">دوس</button>
      <button type="button" data-act="move" data-dx="1" data-dy="0">يمين</button>
      <div aria-hidden="true"></div>
      <button type="button" data-act="move" data-dx="0" data-dy="1">تحت</button>
      <div aria-hidden="true"></div>
    </div>
    <div class="grid g2 gap">
      <button type="button" data-act="scroll" data-amount="1">سكرول لفوق</button>
      <button type="button" data-act="scroll" data-amount="-1">سكرول لتحت</button>
      <button type="button" class="small" data-act="click" data-button="right">كليك يمين</button>
      <button type="button" class="small" data-act="click" data-count="2">دبل كليك</button>
    </div>
  </section>

  <section class="panel" data-panel="keys" hidden>
    <label for="txt">اكتب على الكمبيوتر</label>
    <textarea id="txt" placeholder="اكتب هنا، أو استخدم المايك في الكيبورد"></textarea>
    <div class="gap"></div>
    <button type="button" class="primary" id="sendText">اكتب الكلام</button>
    <div class="gap"></div>
    <div class="grid g3">
      <button type="button" data-act="key" data-key="enter">إدخال</button>
      <button type="button" data-act="key" data-key="space">مسافة</button>
      <button type="button" data-act="key" data-key="backspace">امسح</button>
      <button type="button" data-act="key" data-key="tab">تاب</button>
      <button type="button" data-act="key" data-key="esc">إلغاء</button>
      <button type="button" data-act="key" data-key="delete">امسح لقدام</button>
    </div>
    <div class="grid g4 gap" dir="ltr">
      <button type="button" data-act="key" data-key="left">شمال</button>
      <button type="button" data-act="key" data-key="up">فوق</button>
      <button type="button" data-act="key" data-key="down">تحت</button>
      <button type="button" data-act="key" data-key="right">يمين</button>
    </div>
    <div class="grid g3 gap">
      <button type="button" data-act="combo" data-combo="ctrl+c">نسخ</button>
      <button type="button" data-act="combo" data-combo="ctrl+v">لصق</button>
      <button type="button" data-act="combo" data-combo="ctrl+x">قص</button>
      <button type="button" data-act="combo" data-combo="ctrl+z">تراجع</button>
      <button type="button" data-act="combo" data-combo="ctrl+a">حدد الكل</button>
      <button type="button" data-act="combo" data-combo="ctrl+s">حفظ</button>
      <button type="button" data-act="combo" data-combo="alt+tab">بدل النافذة</button>
      <button type="button" data-act="combo" data-combo="win+d">سطح المكتب</button>
      <button type="button" data-act="combo" data-combo="alt+f4">اقفل النافذة</button>
    </div>
  </section>

  <section class="panel" data-panel="open" hidden>
    <label for="openIn">اسم برنامج، أو لينك، أو مسار ملف</label>
    <input id="openIn" placeholder="مثلا: notepad" enterkeyhint="go">
    <div class="gap"></div>
    <button type="button" class="primary" id="openBtn">افتح</button>
    <div class="grid g3 gap">
      <button type="button" data-act="open" data-target="notepad">المفكرة</button>
      <button type="button" data-act="open" data-target="calc">الحاسبة</button>
      <button type="button" data-act="open" data-target="explorer">الملفات</button>
    </div>
  </section>

  <section class="panel" data-panel="more" hidden>
    <h2>الصوت</h2>
    <div class="grid g2">
      <button type="button" data-act="media" data-media="play_pause">تشغيل / إيقاف</button>
      <button type="button" data-act="media" data-media="mute">كتم الصوت</button>
      <button type="button" data-act="media" data-media="volume_up">صوت أعلى</button>
      <button type="button" data-act="media" data-media="volume_down">صوت أوطى</button>
    </div>
    <h2 style="margin-top:12px">الكمبيوتر</h2>
    <div class="grid g2">
      <button type="button" data-act="lock" class="danger">اقفل الكمبيوتر</button>
      <button type="button" id="testBtn">جرب الاتصال</button>
    </div>
  </section>
</div>

<script>
(function(){
  "use strict";
  var PIN = "";
  var STEP_SLOW = 30, STEP_MID = 70, STEP_FAST = 140;
  var GAIN_SLOW = 1.0, GAIN_MID = 1.8, GAIN_FAST = 3.2;
  var STEP = STEP_MID;
  var GAIN = GAIN_MID;
  var MAX_SEND = 400;
  var TAP_SLOP = 12;

  var live = document.getElementById("live");
  var gate = document.getElementById("gate");
  var app = document.getElementById("app");
  var statusEl = document.getElementById("status");
  var txt = document.getElementById("txt");
  var openIn = document.getElementById("openIn");
  var padEl = document.getElementById("pad");
  var ballEl = document.getElementById("ball");
  var tabBtns = document.querySelectorAll("[data-tab]");
  var panels = document.querySelectorAll("[data-panel]");

  function say(msg){
    live.textContent = "";
    window.setTimeout(function(){ live.textContent = msg; }, 70);
  }

  function setOnline(on){
    document.getElementById("dot").className = on ? "dot on" : "dot";
    statusEl.textContent = on ? "متصل" : "مش متصل";
  }

  function showGate(msg){
    try { localStorage.removeItem("pcctl_pin"); } catch(e){}
    PIN = "";
    app.hidden = true;
    gate.hidden = false;
    if(msg){ say(msg); }
    var el = document.getElementById("pin");
    if(el){ el.value = ""; el.focus(); }
  }

  function showApp(){
    gate.hidden = true;
    app.hidden = false;
    ping();
  }

  function showTab(name){
    var i;
    for(i = 0; i < tabBtns.length; i++){
      var on = tabBtns[i].getAttribute("data-tab") === name;
      tabBtns[i].className = on ? "tab on" : "tab";
      tabBtns[i].setAttribute("aria-selected", on ? "true" : "false");
      tabBtns[i].tabIndex = on ? 0 : -1;
    }
    for(i = 0; i < panels.length; i++){
      panels[i].hidden = panels[i].getAttribute("data-panel") !== name;
    }
    try { localStorage.setItem("pcctl_tab", name); } catch(e){}
  }

  function post(payload, okMsg, quiet, onOk){
    payload.pin = PIN;
    fetch("/api/do", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload),
      cache: "no-store"
    }).then(function(r){ return r.json(); }).then(function(j){
      if(!j || !j.ok){
        if(j && j.auth){ showGate("الرقم مش مظبوط. اكتب الرقم اللي بيقوله الكمبيوتر."); return; }
        setOnline(false);
        say((j && j.error) || "حصل خطأ");
        return;
      }
      setOnline(true);
      if(!quiet){
        if(navigator.vibrate){ try{ navigator.vibrate(18); }catch(e){} }
        say(okMsg || j.say || "تم");
      }
      if(onOk){ onOk(); }
    }).catch(function(){
      setOnline(false);
      if(!quiet){ say("مش قادر اوصل للكمبيوتر. اتأكد إن البرنامج شغال وإن الفون على نفس الواي فاي."); }
    });
  }

  function ping(){
    fetch("/api/ping?pin=" + encodeURIComponent(PIN), {cache:"no-store"})
      .then(function(r){ return r.json(); })
      .then(function(j){
        if(j && j.auth === false){
          showGate("الرقم القديم مش شغال. اكتب الرقم الجديد اللي بيقوله الكمبيوتر.");
          return;
        }
        setOnline(!!(j && j.ok));
      })
      .catch(function(){ setOnline(false); });
  }

  /* ---------------- trackball ---------------- */

  var padActive = false, padCX = 0, padCY = 0, padR = 0;
  var lastX = 0, lastY = 0, accX = 0, accY = 0, lastFlush = 0;
  var padFromX = 0, padFromY = 0, padMoved = false;

  function pointOf(ev){
    var t = ev.touches;
    if(t && t.length){
      var sx = 0, sy = 0;
      for(var i = 0; i < t.length; i++){ sx += t[i].clientX; sy += t[i].clientY; }
      return {x: sx / t.length, y: sy / t.length};
    }
    return {x: ev.clientX, y: ev.clientY};
  }

  function padStart(ev){
    if(ev.cancelable){ ev.preventDefault(); }
    var r = padEl.getBoundingClientRect();
    padCX = r.left + r.width / 2;
    padCY = r.top + r.height / 2;
    padR = r.width / 2;
    var p = pointOf(ev);
    lastX = p.x; lastY = p.y;
    padFromX = p.x; padFromY = p.y;
    padMoved = false;
    padActive = true; accX = 0; accY = 0; lastFlush = 0;
    ballEl.className = "drag";
    if(navigator.vibrate){ try{ navigator.vibrate(10); }catch(e){} }
  }

  function padMove(ev){
    if(!padActive){ return; }
    if(ev.cancelable){ ev.preventDefault(); }
    var p = pointOf(ev);
    if(Math.abs(p.x - padFromX) > TAP_SLOP || Math.abs(p.y - padFromY) > TAP_SLOP){
      padMoved = true;
    }
    accX += (p.x - lastX) * GAIN;
    accY += (p.y - lastY) * GAIN;
    lastX = p.x; lastY = p.y;

    var lim = Math.max(8, padR - 40);
    var ox = p.x - padCX, oy = p.y - padCY;
    if(ox > lim){ ox = lim; } else if(ox < -lim){ ox = -lim; }
    if(oy > lim){ oy = lim; } else if(oy < -lim){ oy = -lim; }
    ballEl.style.transform = "translate(" + ox + "px," + oy + "px)";

    var now = Date.now();
    if(now - lastFlush >= 45){ lastFlush = now; flushPad(); }
  }

  function clampSend(v){
    if(v > MAX_SEND){ return MAX_SEND; }
    if(v < -MAX_SEND){ return -MAX_SEND; }
    return v;
  }

  function flushPad(){
    var guard = 0;
    while(guard++ < 6){
      var dx = Math.round(accX), dy = Math.round(accY);
      if(!dx && !dy){ return; }
      var sx = clampSend(dx), sy = clampSend(dy);
      accX -= sx; accY -= sy;
      post({cmd:"move", dx: sx, dy: sy}, "", true);
    }
  }

  function padEnd(){
    if(!padActive){ return; }
    padActive = false;
    flushPad();
    ballEl.className = "";
    ballEl.style.transform = "";
    if(!padMoved){
      post({cmd:"click", button:"left", count:1}, "دوس");
    }
  }

  if("ontouchstart" in window){
    padEl.addEventListener("touchstart", padStart, {passive:false});
    padEl.addEventListener("touchmove", padMove, {passive:false});
    padEl.addEventListener("touchend", padEnd);
    padEl.addEventListener("touchcancel", padEnd);
  } else {
    padEl.addEventListener("mousedown", padStart);
    window.addEventListener("mousemove", padMove);
    window.addEventListener("mouseup", padEnd);
  }

  /* ---------------- no text selection, no long-press menu ---------------- */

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

  /* ---------------- tabs ---------------- */

  document.addEventListener("click", function(ev){
    var t = ev.target.closest ? ev.target.closest("[data-tab]") : null;
    if(!t){ return; }
    showTab(t.getAttribute("data-tab"));
  });

  /* ---------------- buttons ---------------- */

  document.addEventListener("click", function(ev){
    var b = ev.target.closest ? ev.target.closest("button[data-act]") : null;
    if(!b){ return; }
    var a = b.getAttribute("data-act");
    if(a === "move"){
      var mx = Number(b.getAttribute("data-dx"));
      var my = Number(b.getAttribute("data-dy"));
      var word;
      if(my < 0){ word = mx < 0 ? "فوق شمال" : (mx > 0 ? "فوق يمين" : "فوق"); }
      else if(my > 0){ word = mx < 0 ? "تحت شمال" : (mx > 0 ? "تحت يمين" : "تحت"); }
      else { word = mx < 0 ? "شمال" : "يمين"; }
      post({cmd:"move", dx: mx * STEP, dy: my * STEP}, word);
    } else if(a === "click"){
      var btn = b.getAttribute("data-button") || "left";
      var cnt = Number(b.getAttribute("data-count") || "1");
      var w = btn === "right" ? "كليك يمين" : (cnt === 2 ? "دبل كليك" : "دوس");
      post({cmd:"click", button:btn, count:cnt}, w);
    } else if(a === "scroll"){
      var am = Number(b.getAttribute("data-amount") || "1");
      post({cmd:"scroll", amount:am}, am > 0 ? "سكرول لفوق" : "سكرول لتحت");
    } else if(a === "key"){
      post({cmd:"key", key:b.getAttribute("data-key")}, b.textContent.trim());
    } else if(a === "combo"){
      post({cmd:"combo", combo:b.getAttribute("data-combo")}, b.textContent.trim());
    } else if(a === "open"){
      post({cmd:"open", target:b.getAttribute("data-target")}, "بيفتح " + b.textContent.trim());
    } else if(a === "media"){
      post({cmd:"media", media:b.getAttribute("data-media")}, b.textContent.trim());
    } else if(a === "lock"){
      post({cmd:"lock"}, "بيقفل الكمبيوتر");
    }
  });

  function sendTyped(){
    var v = txt.value;
    if(!v){ say("مفيش كلام مكتوب"); return; }
    post({cmd:"type", text:v}, "اتكتب على الكمبيوتر", false, function(){
      txt.value = "";
      try { txt.focus(); } catch(e){}
    });
  }

  document.getElementById("sendText").addEventListener("click", sendTyped);

  txt.addEventListener("keydown", function(ev){
    if(ev.key === "Enter" && !ev.shiftKey){
      ev.preventDefault();
      sendTyped();
    }
  });

  document.getElementById("openBtn").addEventListener("click", function(){
    var v = openIn.value.trim();
    if(!v){ say("اكتب اسم البرنامج أو اللينك"); return; }
    post({cmd:"open", target:v}, "بيفتح");
  });

  document.getElementById("testBtn").addEventListener("click", function(){
    ping();
    say("بجرب الاتصال");
  });

  var speedBtns = {
    slow: document.getElementById("speedSlow"),
    mid: document.getElementById("speedMid"),
    fast: document.getElementById("speedFast")
  };

  function setSpeed(which){
    if(which === "slow"){ STEP = STEP_SLOW; GAIN = GAIN_SLOW; say("حركة أبطأ"); }
    else if(which === "fast"){ STEP = STEP_FAST; GAIN = GAIN_FAST; say("حركة أسرع"); }
    else { STEP = STEP_MID; GAIN = GAIN_MID; say("حركة متوسطة"); }
    speedBtns.slow.className = which === "slow" ? "on" : "";
    speedBtns.mid.className = which === "mid" ? "on" : "";
    speedBtns.fast.className = which === "fast" ? "on" : "";
  }

  speedBtns.slow.addEventListener("click", function(){ setSpeed("slow"); });
  speedBtns.mid.addEventListener("click", function(){ setSpeed("mid"); });
  speedBtns.fast.addEventListener("click", function(){ setSpeed("fast"); });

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
    var saved = null;
    try { saved = localStorage.getItem("pcctl_tab"); } catch(e){}
    if(saved){ showTab(saved); }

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
    if(!app.hidden){ ping(); }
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
if IS_WIN:
    try:
        _user32 = ctypes.WinDLL("user32", use_last_error=True)
    except Exception:
        _user32 = None


def _key_in(vk=0, scan=0, flags=0):
    inp = _INPUT()
    inp.type = INPUT_KEYBOARD
    inp.u.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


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


class ActionError(Exception):
    pass


class WindowsPC(object):
    name = "windows"

    def move(self, dx, dy):
        _send([_mouse_in(dx=dx, dy=dy, flags=MOUSEEVENTF_MOVE)])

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

    def scroll(self, amount, horizontal=False):
        step = 120 * max(-10, min(10, int(amount)))
        flags = MOUSEEVENTF_HWHEEL if horizontal else MOUSEEVENTF_WHEEL
        _send([_mouse_in(data=step, flags=flags)])

    def _tap(self, vk):
        ext = KEYEVENTF_EXTENDEDKEY if vk in EXTENDED_KEYS else 0
        _send([_key_in(vk=vk, flags=ext),
               _key_in(vk=vk, flags=ext | KEYEVENTF_KEYUP)])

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
        seq = [_key_in(vk=m) for m in mods]
        seq.append(_key_in(vk=last))
        seq.append(_key_in(vk=last, flags=KEYEVENTF_KEYUP))
        for m in reversed(mods):
            seq.append(_key_in(vk=m, flags=KEYEVENTF_KEYUP))
        _send(seq)

    def type_text(self, text):
        text = str(text)
        if len(text) > 4000:
            text = text[:4000]
        chunk = []
        for ch in text:
            if ch == "\n":
                chunk += [_key_in(vk=0x0D), _key_in(vk=0x0D, flags=KEYEVENTF_KEYUP)]
            elif ch == "\t":
                chunk += [_key_in(vk=0x09), _key_in(vk=0x09, flags=KEYEVENTF_KEYUP)]
            elif ch == "\r":
                continue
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

    MEDIA_ALIASES = {"mute": "volume_mute", "volume_mute": "volume_mute",
                     "volume_up": "volume_up", "volume_down": "volume_down",
                     "play_pause": "media_play_pause", "play": "media_play_pause",
                     "next": "media_next", "prev": "media_prev",
                     "stop": "media_stop"}

    def media(self, name):
        key = self.MEDIA_ALIASES.get(str(name).strip().lower())
        if key is None or key not in VK:
            raise ActionError("أمر صوت مش معروف")
        self._tap(VK[key])


class NoBackend(object):
    name = "unsupported"

    def _no(self, *a, **k):
        raise ActionError("البرنامج ده متظبط لويندوز بس. النظام الحالي: %s" % sys.platform)

    move = click = scroll = tap = combo = type_text = open = lock = media = _no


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


def run_action(pc, data):
    cmd = str(data.get("cmd") or "").strip().lower()
    if cmd == "move":
        dx = _int(data.get("dx"), 0, -1200, 1200)
        dy = _int(data.get("dy"), 0, -1200, 1200)
        pc.move(dx, dy)
        return "الماوس اتحرك"
    if cmd == "click":
        button = str(data.get("button") or "left").lower()
        count = _int(data.get("count"), 1, 1, 3)
        pc.click(button, count)
        return "تم الضغط"
    if cmd == "scroll":
        amount = _int(data.get("amount"), 1, -10, 10)
        pc.scroll(amount, bool(data.get("horizontal")))
        return "سكرول"
    if cmd == "key":
        pc.tap(data.get("key"))
        return "تم"
    if cmd == "combo":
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
    if cmd == "media":
        pc.media(data.get("media"))
        return "تم"
    raise ActionError("أمر مش معروف")


# ---------------------------------------------------------------------------
# السيرفر
# ---------------------------------------------------------------------------


class App(object):
    def __init__(self, pc, pin, port, ip):
        self.pc = pc
        self.pin = str(pin)
        self.port = int(port)
        self.ip = ip
        self.started = time.time()
        self.last = "لسه مفيش أوامر"
        self.hits = 0
        self.fails = 0
        self.lock_until = 0.0
        self.lock = threading.Lock()

    @property
    def url(self):
        return "http://%s:%d" % (self.ip, self.port)

    @property
    def url_with_pin(self):
        return "%s/?pin=%s" % (self.url, self.pin)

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
            self._json(200, {"ok": True, "auth": res == "ok",
                             "name": socket.gethostname(),
                             "version": VERSION})
            return
        if path == "/favicon.ico":
            self._send(204, b"")
            return
        self._json(404, {"ok": False, "error": "مش موجود"})

    def do_POST(self):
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
        except Exception:
            self._json(400, {"ok": False, "error": "طلب مش مفهوم"})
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
        app.last = "%s  (%s)" % (msg, time.strftime("%H:%M:%S"))
        self._json(200, {"ok": True, "say": msg})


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
    root.geometry("820x600")
    root.minsize(620, 460)

    big = tkfont.Font(family="Segoe UI", size=30, weight="bold")
    mid = tkfont.Font(family="Segoe UI", size=17)
    small = tkfont.Font(family="Segoe UI", size=14)

    tk.Label(root, text="الشاشة دي للكمبيوتر", font=mid,
             bg="#0b0b0d", fg="#a1a1aa").pack(pady=(18, 4))
    tk.Label(root, text="افتح اللينك ده من الفون (نفس الواي فاي)", font=mid,
             bg="#0b0b0d", fg="#d4d4d8").pack(pady=(0, 10))

    url_var = tk.StringVar(value=app.url_with_pin)
    url_box = tk.Entry(root, textvariable=url_var, font=big, justify="left",
                       bg="#15151a", fg="#f4f4f5", insertbackground="#f4f4f5",
                       relief="flat", bd=12)
    url_box.pack(fill="x", padx=24, pady=6)

    tk.Label(root, text="الرقم السري", font=mid, bg="#0b0b0d", fg="#a1a1aa").pack(pady=(14, 0))
    tk.Label(root, text=app.pin, font=big, bg="#0b0b0d", fg="#facc15").pack()

    def say_again():
        speak("اللينك مكتوب على الشاشة. الرقم السري " + " ".join(app.pin),
              "The link is on the screen. Address %s. Port %d. Code %s."
              % (spoken_ip(app.ip), app.port, " ".join(app.pin)))

    def copy_link():
        try:
            root.clipboard_clear()
            root.clipboard_append(app.url_with_pin)
            root.update()
            status_var.set("اللينك اتنسخ")
        except Exception:
            pass

    buttons = tk.Frame(root, bg="#0b0b0d")
    buttons.pack(pady=16)
    tk.Button(buttons, text="اسمع العنوان تاني  (F5)", font=mid, command=say_again,
              bg="#1f1f27", fg="#f4f4f5", activebackground="#3b3b46",
              relief="flat", padx=18, pady=12).pack(side="right", padx=8)
    tk.Button(buttons, text="انسخ اللينك", font=mid, command=copy_link,
              bg="#1f1f27", fg="#f4f4f5", activebackground="#3b3b46",
              relief="flat", padx=18, pady=12).pack(side="right", padx=8)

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
    url_box.focus_set()
    url_box.selection_range(0, "end")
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
    parser.add_argument("--fix-firewall", action="store_true",
                        help="يضيف قاعدة في جدار الحماية عشان الفون يوصل (مرة واحدة)")
    args = parser.parse_args(argv)

    setup_console()
    global SETTINGS
    SETTINGS = load_settings()
    SPEECH_ON[0] = bool(SETTINGS.get("speech", False))
    if args.no_speech:
        SPEECH_ON[0] = False
    if args.speech:
        SPEECH_ON[0] = True

    if args.fix_firewall:
        add_firewall_rule(args.port)
        return 0

    pin = args.pin or ("%06d" % random.randrange(0, 1000000))
    pc = make_backend()
    ip = lan_ip()
    app = App(pc, pin, args.port, ip)
    server = make_server(args.port, app)

    threading.Thread(target=server.serve_forever, daemon=True).start()

    line = "=" * 62
    print(line)
    print("  %s - شغال" % APP_TITLE)
    print("")
    print("  اللينك من الفون:  %s" % app.url)
    print("  الرقم السري:      %s" % app.pin)
    print("")
    print("  اللينك الكامل (فيه الرقم):")
    print("  %s" % app.url_with_pin)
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
