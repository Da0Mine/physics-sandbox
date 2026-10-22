# -*- coding: utf-8 -*-
"""_diag_ 定位台 R133h：用户报「字符用力撞到墙壁后，轨迹会自动关闭」的真因。

★为什么必须新开一版（前几轮都查错了对象）：
  录屏 `rec_2026-10-07-08-20-38.json` 里 `bs` 恒空、`fl` 从 1 变 2，我此前据此认定
  「用户拖的是自由字母」。实测（`_tmp_probe_drag.py`）**推翻**了它：从调色板把 `m` 拖到
  画布上，产品建的是一个 **body**（`kind=null`、`mem=''`、**`mb` 不存在**）——
  而 `recSnap` 对 `!mb && 非杆 && 非场源` 的体**直接 continue** ⇒ **录屏对这类体全程失明**。
  所以「撞墙关轨迹」要查的是**体**这条路，不是自由字母那条。

本台复刻用户真实手势链（全部走真实鼠标，不用合成事件）：
  D1 从调色板拖出 m → 落成体
  D2 右键该字符 → 点「参数」→ 点轨迹胶囊 `.tsw`（= 用户开轨迹那一刻）
  D3 关面板
  D4 **快速上抛撞顶墙**（复刻录屏 t=13.0s 那一下：up(692.5,23.5)）
  D5 逐帧时间线：谁还在、谁被消灭、`trailOn`/`trail`/`en` 怎么变

探针纪律：只读产品（除「真实用户手势」本身）、自身异常一律捕获、末行只报 DONE。
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_STATE = r"""
()=>{
  function rect(el){if(!el)return null;try{var r=el.getBoundingClientRect();
    return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}catch(e){return null;}}
  function rowB(B,i){
    var g=[];
    try{for(var q=0;q<(B.glyphs||[]).length;q++)g.push(String((B.glyphs[q]&&B.glyphs[q].ch)||'?'));}catch(e){}
    var m=[];
    try{for(var q2=0;q2<(B.mem||[]).length;q2++)m.push(String((B.mem[q2]&&B.mem[q2].ch)||'?'));}catch(e2){}
    return {b:i, kind:String(B.kind), mem:m.join(''), massG:(B.massG&&B.massG.ch)||null,
            glyphs:g.join(''), hasMb:!!B.mb, fixed:!!B.fixed, dead:!!B.dead,
            x:Math.round(B.x||0), y:Math.round(B.y||0), vx:Math.round(B.vx||0), vy:Math.round(B.vy||0),
            sp:Math.round(Math.hypot(B.vx||0,B.vy||0)),
            on:(typeof B.trailOn==='undefined')?'undef':String(B.trailOn),
            en:!!trailEnabled(B), frozen:!!trailFrozen(B), retired:!!B.trailRetired,
            pts:(B.trail===null?-1:(B.trail?B.trail.length:-2)),
            ownerCh:(function(){try{var o=trailOwner(B);return o===B?'self':String(o&&o.ch);}catch(e){return 'ERR';}})()};
  }
  function rowF(d,i){
    return {f:i, ch:String(d.ch), st:String(d.state), dead:!!d.dead,
            inBody:!!d.inBody, hasBody:!!d.body, ghost:!!d.trailRetired,
            wx:Math.round(d.wx||0), wy:Math.round(d.wy||0),
            on:(typeof d.trailOn==='undefined')?'undef':String(d.trailOn),
            en:!!trailEnabled(d),
            pts:(d.trail===null?-1:(d.trail?d.trail.length:-2)), rect:rect(d.el)};
  }
  var bs=[],fs=[];
  for(var i=0;i<bodies.length;i++){if(bodies[i]&&!bodies[i].dead)bs.push(rowB(bodies[i],i));}
  for(var j=0;j<freeL.length;j++){if(freeL[j]&&!freeL[j].dead)fs.push(rowF(freeL[j],j));}
  return {nb:bodies.length, nfl:freeL.length, bodies:bs, free:fs,
          retiredN:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
          tgt:(function(){try{var t=trailTarget();return t?(String(t.ch||t.kind||'?')):'null';}catch(e){return 'ERR';}})()};
}
"""

JS_WATCH_ON = r"""
()=>{
  window.__W=[];
  window.__WON=true;
  function snap(tag){
    if(!window.__WON)return;
    if(window.__W.length>6000)return;
    var s=window.__stateFun();
    s.tag=tag; s.tt=(typeof trailTime==='number')?+trailTime.toFixed(3):-1;
    s.ms=+(performance.now()).toFixed(0);
    window.__W.push(s);
  }
  window.__Wsnap=snap;
  (function loop(){ snap('frame'); requestAnimationFrame(loop); })();
  return true;
}
"""

JS_WATCH_OFF = r"""()=>{
  window.__WON=false;
  var w=window.__W||[];
  /* 只留「有变化」的帧 + 每 10 帧一采，压体积 */
  var out=[],prev=null;
  for(var i=0;i<w.length;i++){
    var s=w[i];
    var key=JSON.stringify({b:s.bodies.map(function(r){return [r.b,r.on,r.en,r.pts,r.dead,r.hasMb,r.kind,r.mem,r.massG,r.x,r.y,r.sp];}),
                            f:s.free.map(function(r){return [r.f,r.ch,r.st,r.on,r.en,r.pts,r.inBody,r.hasBody,r.wx,r.wy,r.ghost];}),
                            n:[s.nb,s.nfl,s.retiredN]});
    if(key!==prev||i%10===0){out.push(s);prev=key;}
  }
  window.__WON=false;
  return {n:w.length, kept:out.length, frames:out};
}
"""

JS_ELEM_AT = r"""
([sel])=>{
  var list=document.querySelectorAll(sel||'.char');
  var out=[];
  for(var i=0;i<list.length;i++){
    var r=list[i].getBoundingClientRect();
    if(r.width<2||r.height<2)continue;
    var st=getComputedStyle(list[i]);
    if(st.display==='none'||st.visibility==='hidden')continue;
    out.push({txt:String(list[i].textContent||'').slice(0,4),
      cx:Math.round(r.left+r.width/2), cy:Math.round(r.top+r.height/2),
      rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
      inPanel:!!list[i].closest('#panel')});
  }
  return out;
}
"""


def main():
    recp = sys.argv[1] if len(sys.argv) > 1 else "D:/111临时文件/rec_2026-10-07-08-20-38.json"
    out = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(1500)
        pg.evaluate("()=>{ window.__stateFun = %s; return 1; }" % JS_STATE)
        pg.evaluate("()=>{var t=document.getElementById('panelToggle');if(t)t.click();}")
        pg.wait_for_timeout(500)

        # --- D1 从调色板拖出 m ----
        pal = pg.evaluate(JS_ELEM_AT, [".char"])
        mbtn = None
        for c in pal:
            if c["txt"] == "m" and c["inPanel"]:
                mbtn = c; break
        print("D1 调色板 m:", mbtn)
        pg.mouse.move(mbtn["cx"], mbtn["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(50)
        for k in range(1, 9):
            pg.mouse.move(mbtn["cx"] + (700 - mbtn["cx"]) * k / 8.0,
                          mbtn["cy"] + (300 - mbtn["cy"]) * k / 8.0)
            pg.wait_for_timeout(30)
        pg.mouse.up(); pg.wait_for_timeout(350)
        st = pg.evaluate(JS_STATE)
        print("D1 落成体后:", json.dumps(st, ensure_ascii=False))
        out["D1"] = st

        # 找到画布上那个 char 元素
        cs = pg.evaluate(JS_ELEM_AT, [".char"])
        oncanvas = [c for c in cs if not c["inPanel"]]
        print("   画布上的 char:", oncanvas)
        if not oncanvas:
            print("!! 没有画布字符，中止"); br.close(); print("DONE"); return
        tgt = oncanvas[0]

        # --- D2 右键 → 参数 → 轨迹胶囊 ---
        pg.mouse.move(tgt["cx"], tgt["cy"]); pg.wait_for_timeout(80)
        pg.mouse.down(button="right"); pg.wait_for_timeout(60); pg.mouse.up(button="right")
        pg.wait_for_timeout(400)
        items = pg.evaluate(JS_ELEM_AT, [".menu-item"])
        print("D2 菜单项:", items)
        pitem = None
        for it in items:
            if "参数" in (it["txt"] or "") or it["txt"] in ("参数",):
                pitem = it; break
        if pitem is None and items:
            pitem = items[0]
        if pitem is None:
            print("!! 右键菜单没出来，中止"); br.close(); print("DONE"); return
        pg.mouse.move(pitem["cx"], pitem["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(350)
        st = pg.evaluate(JS_STATE)
        print("D2 开参数面板后:", json.dumps(st, ensure_ascii=False))
        out["D2"] = st

        sws = pg.evaluate(JS_ELEM_AT, [".tsw"])
        print("   轨迹胶囊:", sws)
        if not sws:
            print("!! 面板里没有轨迹胶囊（trailFrozen？），中止"); br.close(); print("DONE"); return
        sw = sws[0]
        pg.mouse.move(sw["cx"], sw["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(300)
        st = pg.evaluate(JS_STATE)
        print("D2b 点轨迹胶囊后:", json.dumps(st, ensure_ascii=False))
        out["D2b"] = st

        # --- D3 关面板 ---
        closes = pg.evaluate(JS_ELEM_AT, ["#pclose"])
        if closes:
            c = closes[0]
            pg.mouse.move(c["cx"], c["cy"]); pg.wait_for_timeout(60)
            pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(300)
        st = pg.evaluate(JS_STATE)
        print("D3 关面板后:", json.dumps(st, ensure_ascii=False))
        out["D3"] = st

        # --- D4 上抛撞顶墙 ---
        pg.evaluate(JS_WATCH_ON)
        cs = pg.evaluate(JS_ELEM_AT, [".char"])
        oncanvas = [c for c in cs if not c["inPanel"] and (c["txt"] or "").startswith("m")]
        if not oncanvas:
            oncanvas = [c for c in cs if not c["inPanel"]]
        cur = oncanvas[0]
        print("D4 上抛起点:", cur)
        pg.mouse.move(cur["cx"], cur["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(40)
        # 先往右下慢带一点（产生速度样本），再猛地往上甩并松手
        for k in range(1, 5):
            pg.mouse.move(cur["cx"] + 4 * k, cur["cy"] + 8 * k); pg.wait_for_timeout(18)
        for k in range(1, 13):
            pg.mouse.move(cur["cx"] + 16 - 2 * k, cur["cy"] + 32 - (cur["cy"] + 8 - 2) * k / 12.0)
            pg.wait_for_timeout(8)
        pg.mouse.up()
        pg.wait_for_timeout(2500)
        st = pg.evaluate(JS_STATE)
        print("D4 撞顶墙后:", json.dumps(st, ensure_ascii=False))
        out["D4"] = st

        w = pg.evaluate(JS_WATCH_OFF)
        out["watch"] = w
        print()
        print("=" * 78)
        print("D4 逐帧时间线（只在有变化时打印）")
        print("=" * 78)
        prev = None
        for s in w["frames"]:
            key = json.dumps({"b": [[r["b"], r["on"], r["en"], r["pts"], r["x"], r["y"], r["sp"]] for r in s["bodies"]],
                              "f": [[r["f"], r["ch"], r["st"], r["on"], r["en"], r["pts"], r["wx"], r["wy"]] for r in s["free"]],
                              "n": [s["nb"], s["nfl"], s["retiredN"]]}, ensure_ascii=False)
            if key == prev:
                continue
            prev = key
            print("  ms=%-6s tt=%-7s nb=%s nfl=%s ret=%s | B: %s | F: %s"
                  % (s["ms"], s["tt"], s["nb"], s["nfl"], s["retiredN"],
                     "  ".join("b%d[%s|%s] on=%s en=%s pts=%s (%d,%d) v=%d"
                               % (r["b"], r["kind"], r["mem"] or r["massG"] or "", r["on"],
                                  "T" if r["en"] else "F", r["pts"], r["x"], r["y"], r["sp"])
                               for r in s["bodies"]) or "-",
                     "  ".join("f%d:%s %s on=%s en=%s pts=%s (%d,%d)"
                               % (r["f"], r["ch"], r["st"], r["on"], "T" if r["en"] else "F",
                                  r["pts"], r["wx"], r["wy"])
                               for r in s["free"]) or "-"))
        print()
        print("PAGEERRORS:", len(errs))
        for e in errs[:6]:
            print("   !", e[:150])
        br.close()
    try:
        io.open("_diag_r133h_wallcrash.json", "w", encoding="utf-8").write(
            json.dumps(out, ensure_ascii=False, indent=1))
    except Exception as ex:
        print("dump fail", ex)
    print("DONE")


main()
