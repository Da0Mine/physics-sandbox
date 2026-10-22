# -*- coding: utf-8 -*-
"""一次性：实测「黑洞旁被抓的字母会永久变透明」（bug 1791272101066）。
只读产品，不写任何产品文件。

判据：
  · 字母进入淡出半径 -> d.fade 应 < 1（且 placeLetter 写的 opacity 同步变小）
  · 字母离开半径 / 黑洞消失 -> d.fade 应复位（null）=> opacity 回 1
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_SETUP = r"""
()=>{
  // 1) 造黑洞：走产品自己的公式示例路径（spawnWhole + 2GM/c²）
  var ps=null;
  for(var i=0;i<WHOLE_PRESETS.length;i++){
    if(WHOLE_PRESETS[i].name==='2GM/c²')ps=WHOLE_PRESETS[i];
  }
  if(!ps)return {err:'no-preset'};
  var B=spawnWhole(ps,W/2,H/2);
  window.__H=B;
  return {ok:!!B};
}
"""

JS_HOLE_STATE = r"""
()=>{
  var b=window.__H;
  if(!b)return {err:'no-hole'};
  return {idx:bodies.indexOf(b), stage:(b.bh?b.bh.stage:null),
          r:(b.bh?Math.round(b.bh.r):null), x:Math.round(b.x), y:Math.round(b.y),
          dead:!!b.dead};
}
"""

JS_PLACE = r"""
(dx)=>{
  var b=window.__H;
  var d=GD('r');
  d.cat=1;d.pop=0;d.state='free';
  d.wx=b.x+dx; d.wy=b.y; d.vx=0;d.vy=0;
  if(freeL.indexOf(d)<0)freeL.push(d);
  placeLetter(d);
  window.__L=d;
  window.__PIN={x:d.wx,y:d.wy};        // 逐帧钉住：不钉住会被吸进去（<113px 就被吞）
  window.__SAMP=[];
  if(!window.__HOOK){
    window.__HOOK=1;
    (function rec(){
      var L=window.__L,H=window.__H;
      if(L&&H){
        if(window.__PIN&&!L.dead){L.wx=window.__PIN.x;L.wy=window.__PIN.y;L.vx=0;L.vy=0;}
        if(L.state!=='dock'){
          var fd=Math.hypot(H.x-L.wx,H.y-L.wy);
          window.__SAMP.push({fade:(L.fade==null?null:+L.fade.toFixed(3)),
                              fd:Math.round(fd),
                              op:L.el.style.opacity||'1',
                              dead:!!L.dead});
        }
      }
      requestAnimationFrame(rec);
    })();
  }
  return {wx:Math.round(d.wx),wy:Math.round(d.wy)};
}
"""

JS_TELEPORT = r"""
(dx)=>{ var b=window.__H,d=window.__L;
  d.wx=b.x+dx; d.wy=b.y; d.vx=0;d.vy=0;
  window.__PIN={x:d.wx,y:d.wy};     // 挪到新位置后继续钉住（不钉住会被吸回来）
  window.__SAMP=[];                 // 清采样，只看之后的
  return {wx:Math.round(d.wx)}; }
"""

JS_UNPIN = r"""
()=>{ window.__PIN=null; return {ok:true}; }
"""

JS_TAIL = r"""
()=>{ var s=window.__SAMP.slice(-6);
  return {tail:s, live:!!window.__L&&!window.__L.dead}; }
"""

JS_KILLHOLE = r"""
()=>{
  var b=window.__H;
  if(b){ if(b.bh)b.bh.dead=true; b.bh=null; }
  window.__SAMP=[];
  return {ok:true};
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(700)

    print("① 造黑洞:", pg.evaluate(JS_SETUP))
    pg.wait_for_timeout(1400)
    st = pg.evaluate(JS_HOLE_STATE)
    print("② 黑洞状态:", st)
    if st.get("stage") != 1:
        print("   ❌ 黑洞没到 stage1，无法继续")
    else:
        r = st["r"]
        print("③ 放字母 r 于 fd=200:", pg.evaluate(JS_PLACE, 200))
        pg.wait_for_timeout(450)
        t = pg.evaluate(JS_TAIL)
        print("   进入半径后采样(末 6 帧):", t["tail"])
        fade_in = [x["fade"] for x in t["tail"] if x["fade"] is not None]
        print("   ⇒ fade 已被写入:", fade_in[-1] if fade_in else "无")

        # ---- 场景 A：拖出淡出半径 ----
        print("④ 把字母拖到 fd=1200:", pg.evaluate(JS_TELEPORT, 1200))
        pg.wait_for_timeout(500)
        tA = pg.evaluate(JS_TAIL)
        print("   离开半径后采样(末 6 帧):", tA["tail"])
        fadeA = tA["tail"][-1]["fade"] if tA["tail"] else None
        opA = tA["tail"][-1]["op"] if tA["tail"] else None
        print("   ⇒ 离开半径 fade=%r  opacity=%r  %s"
              % (fadeA, opA, "已复位 ✅" if fadeA is None else "未复位 ❌（永久半透明）"))

        # ---- 场景 B：黑洞消失（字母仍在半径附近）----
        pg.evaluate(JS_TELEPORT, 200)
        pg.wait_for_timeout(400)
        t0 = pg.evaluate(JS_TAIL)
        print("⑤ 拉回 fd=200 采样:", t0["tail"][-2:])
        print("⑥ 让黑洞消失:", pg.evaluate(JS_KILLHOLE))
        pg.wait_for_timeout(500)
        tB = pg.evaluate(JS_TAIL)
        print("   黑洞消失后采样(末 6 帧):", tB["tail"])
        fadeB = tB["tail"][-1]["fade"] if tB["tail"] else None
        opB = tB["tail"][-1]["op"] if tB["tail"] else None
        print("   ⇒ 黑洞消失后 fade=%r  opacity=%r  %s"
              % (fadeB, opB, "已复位 ✅" if fadeB is None else "未复位 ❌（永久半透明）"))

    print("PAGEERRORS:", errs)
    b.close()
