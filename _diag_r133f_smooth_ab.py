# -*- coding: utf-8 -*-
"""R133f 一次性诊断台：**验证 U18 这条尺子真的有判别力**（只读产品，不入册不删）。

背景（L044「该红的没红 ⇒ 立新变异体 / 重造判据，绝不放宽阈值」）：
  `_verify_r133_trail_ui.py` 的 U18 现在是**绿的**（相邻色带最大跳变 0.0251 ≤ 0.03125）。
  但「绿」本身不能证明尺子有效 —— 必须证明**旧实现下它会红**。

做法：同一条夹具（rAF 每帧挪 3px、1.9s）跑两遍，只切换产品里的 `TRAIL_NA`：
  · `TRAIL_NA=12`  = **改动前的旧行为**（12 段等值色带，每档 1/12=0.0833）⇒ 期望 **红**
  · `TRAIL_NA=96`  = 改动后的现状                                        ⇒ 期望 **绿**
★`TRAIL_NA` 是内联 classic script 的顶层 `var` ⇒ 也是 `window` 的属性，可以直接改写。
★两遍都用**同一个**夹具、同一套渲染层量尺（劫持 `strokeStyle` setter），不碰产品文件。

判据（本诊断台自己的）：
  · 判别力成立 ⇔ `jump(12) > 0.03125 >= jump(96)`
  · 且 `jump(12)` 与理论值 `1/12=0.0833` 同量级（0.06~0.12）
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

INSTALL = """()=>{
  if(window.__TRAILPROBE)return true;
  window.__TRAILPROBE=1;
  window.__INT=0; window.__FRAMES=[];
  var proto=CanvasRenderingContext2D.prototype;
  var d=Object.getOwnPropertyDescriptor(proto,'strokeStyle');
  if(d&&d.set){
    Object.defineProperty(proto,'strokeStyle',{configurable:true,get:d.get,
      set:function(v){ if(window.__INT)window.__FRAME.push(String(v)); return d.set.call(this,v); }});
  }
  var oD=window.drawTrails;
  window.drawTrails=function(){
    window.__INT=1; window.__FRAME=[]; window.__FRAMES.push(window.__FRAME);
    if(window.__FRAMES.length>120)window.__FRAMES.shift();
    try{return oD.apply(this,arguments);} finally{window.__INT=0;}
  };
  /* 夹具本体：清场 → 造一个公式体 → 开轨迹 → rAF 每帧挪 3px（> TRAIL_MIN_SEG=2）、
     300~900 之间反弹、持续 1.9s（> life 1.6s）。返回一个 Promise 由调用方等待。 */
  window.__runFixture=function(na){
    return new Promise(function(res){
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      window.TRAIL_NA=na;
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0],300,300);
      window.__S=S; S.trailOn=1;
      window.__FRAMES.length=0;
      var mx=300, md=1;
      (function loop(){
        var B=window.__S;
        if(B){
          mx+=3.0*md;
          if(mx>900){mx=900;md=-1;}
          if(mx<300){mx=300;md=1;}
          B.x=mx; B.y=300; B.vx=0; B.vy=0;
        }
        requestAnimationFrame(loop);
      })();
      setTimeout(function(){ res(true); }, 1900);
    });
  };
  return true;}"""

MEASURE = """()=>{
  window.__MOVE=0;
  var L=(window.__S&&window.__S.trail)?window.__S.trail.length:0;
  var fr=window.__FRAMES.filter(function(f){return f.length;});
  var last=fr.length?fr[fr.length-1]:[];
  var segAll=fr.map(function(f){return f.length;});
  return {pts:L, frames:fr.length, seg:last.length,
          segMax:Math.max.apply(null,segAll.concat([0])), ss:last.slice()};}"""


def jump_of(res):
    a = []
    for s in res["ss"]:
        # 只认产品轨迹那条 rgba(...,alpha) —— 其它 strokeStyle（如 'rgba(0,0,0,1)' 网格）一并收，
        # 但网格每帧只设 1 次、且透明度固定 ⇒ 不产生"相邻跳变"，不影响最大值判定。
        if s.startswith("rgba("):
            body = s[5:-1].split(",")
            if len(body) == 4:
                try:
                    a.append(float(body[3]))
                except ValueError:
                    pass
    diffs = [abs(a[i] - a[i - 1]) for i in range(1, len(a))]
    return (max(diffs) if diffs else 9.9), (max(a) - min(a) if a else 0.0)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(900)
    pg.evaluate(INSTALL)

    out = {}
    for na in (12, 96):
        pg.evaluate("(na)=>{return window.__runFixture(na);}", na)
        pg.wait_for_timeout(2400)          # 夹具 1.9s + 余量
        r = pg.evaluate(MEASURE)
        j, span = jump_of(r)
        out[na] = {"pts": r["pts"], "seg": r["seg"], "segMax": r["segMax"],
                   "jump": j, "span": span}
        print("TRAIL_NA=%2d ⇒ 点数=%-4d 本帧色带=%-3d 段(各帧最多=%-3d) 跨度=%.3f"
              " ｜ 相邻色带最大跳变=%.4f  %s"
              % (na, r["pts"], r["seg"], r["segMax"], span, j,
                 "❌红(应红)" if j > 0.03125 else "✅绿(应绿)"))

    j12, j96 = out[12]["jump"], out[96]["jump"]
    theory_ok = 0.06 <= j12 <= 0.12
    power_ok = (j12 > 0.03125) and (j96 <= 0.03125)
    print()
    print("理论值 1/12 = 0.0833 ｜ 实测 12 档 = %.4f（同量级=%s）" % (j12, theory_ok))
    print("判别力成立（12档必红 且 96档必绿）= %s" % power_ok)
    print("PAGEERRORS:", errs if errs else "无")
    print("DIAG_R133F_SMOOTH_AB_DONE")
    b.close()
