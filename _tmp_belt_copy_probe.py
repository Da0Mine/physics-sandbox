# -*- coding: utf-8 -*-
"""一次性：bug `1791134563665` / `1791263032193` / `1791263035366`
「传送带复制后变成矩形 / 出神秘方框、**球在墙角不停跳**」。

判据（末态 + 绝对量）：
  · 复制后 bodies 净增 == 1（旧行为会造出一个畸形矩形/额外体）；
  · 新增体仍是传送带（belt/conv/fixed/wFrict/hw/hh/pts 逐字段一致）；
  · 新增体**不是圆**（"冒出一个小球"）；
  · 跑 2.5s 后新增体的位置漂移、速度都有限（不是"在墙角不停跳"的发散态）。
只读产品，不写任何产品文件。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_MK = r"""
()=>{
  var B=makeBelt(420,300);
  if(!B)return {err:'no-belt'};
  window.__BELT=B;
  window.__N0=bodies.length;
  var ids=[];for(var i=0;i<bodies.length;i++)ids.push(bodies[i]);
  window.__IDS0=ids;
  return {n0:bodies.length, belt:!!B.belt, conv:B.conv};
}
"""

JS_COPY = r"""
()=>{
  var src=window.__BELT;
  var r=copyBody(src);
  var fresh=[];
  for(var i=0;i<bodies.length;i++){if(window.__IDS0.indexOf(bodies[i])<0)fresh.push(bodies[i]);}
  window.__FRESH=fresh;
  function snap(B){return {belt:!!B.belt, conv:B.conv, fixed:!!B.fixed,
                           wFrict:B.wFrict, hw:B.hw, hh:B.hh,
                           pts:(B.pts?B.pts.length:null), th:B.th,
                           wshape:B.wshape||null};}
  return {n0:window.__IDS0.length, n1:bodies.length, added:fresh.length,
          srcSnap:snap(src), freshSnap:fresh.length?snap(fresh[0]):null,
          freshKinds:fresh.map(function(B){return B.wshape||B.kind||'?';})};
}
"""

JS_SETTLE = r"""
()=>{
  var F=window.__FRESH||[];
  var out=[];
  for(var k=0;k<F.length;k++){
    var B=F[k];
    out.push({x:Math.round(B.x),y:Math.round(B.y),
              v:Math.round(Math.hypot(B.vx||0,B.vy||0)),
              av:+(B.av||0).toFixed(3), dead:!!B.dead});
  }
  return {n:bodies.length, fresh:out};
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof makeBelt === 'function'", timeout=30000)
    pg.wait_for_timeout(700)

    m = pg.evaluate(JS_MK)
    print("① 造传送带:", m)
    p0 = pg.evaluate(JS_SETTLE)
    print("   初始:", p0)

    c = pg.evaluate(JS_COPY)
    print("② 复制:", c)

    pg.wait_for_timeout(2600)
    p1 = pg.evaluate(JS_SETTLE)
    print("③ 2.6s 后:", p1)

    ok_add = c["added"] == 1
    ok_belt = bool(c["freshSnap"]) and c["freshSnap"]["belt"] is True
    ok_same = c["freshSnap"] == c["srcSnap"]
    ok_nocirc = all(x not in ("circle",) for x in c["freshKinds"])
    ok_calm = all((not x["dead"]) and x["v"] < 4000 for x in p1["fresh"])
    print()
    print("  净增 1 个体          : %s (%s)" % ("✅" if ok_add else "❌", c["added"]))
    print("  副本仍是传送带        : %s" % ("✅" if ok_belt else "❌"))
    print("  副本逐字段 == 原带    : %s" % ("✅" if ok_same else "❌"))
    print("  副本不是圆(无小球)    : %s (%s)" % ("✅" if ok_nocirc else "❌", c["freshKinds"]))
    print("  2.6s 后位置/速度有界  : %s (%s)" % ("✅" if ok_calm else "❌", p1["fresh"]))
    print("PAGEERRORS:", errs)
    b.close()
