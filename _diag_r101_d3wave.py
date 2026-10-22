# -*- coding: utf-8 -*-
"""_diag_r101_d3wave.py —— 只量一件事：D3 那个量的**真实波形**。

背景：core 回归里 `_probe_r101.py` 的 D3（弹簧被重力拉长，末 d > 100px）出 flaky：
      连跑四次 = 96.512 / 108.136 / 99.220 / 105.233（阈值 100）⇒ 交替红绿。
      `collect()` 已改成按物理时间采样，**未奏效** ⇒ 嫌疑从「窗口口径」转到「判据形状」。
本脚本不改任何判据，只把 (物理时间, d, 载荷 y, 竖直速度) 的时序打出来，回答两个问题：
      Q1 这个量是**仍在阻尼振荡**（⇒ 取末点 = 抽相位），还是**根本没走到稳态**（⇒ 窗口不够长）？
      Q2 稳态值是多少？振荡周期/衰减时间常数是多少？（决定改成什么形状的判据）

夹具与 `_diag_r101h_devices.py` 的 D 组**逐字相同**（自己复制一份，不 import 别的探针）。
"""
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("D3 波形测量  基线 = %s" % HTML)

SETUP = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;
  if(MW&&MW.engine)MW.engine.gravity.y=GRAV/1000;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=null,B=null,E=null;
  if(cfg.ax!=null){
    A=box(cfg.ax,cfg.ay,cfg.ah||18);
    A.fixed=true;Matter.Body.setStatic(A.mb,true);
  }
  B=box(cfg.bx,cfg.by,cfg.bh||18);
  if(cfg.which==='rope')E=makeRope(cfg.e0[0],cfg.e0[1],cfg.e1[0],cfg.e1[1]);
  else if(cfg.which==='hinge')E=makeHinge(cfg.bx,cfg.by);
  else E=makeSpring(cfg.e0[0],cfg.e0[1],cfg.e1[0],cfg.e1[1]);
  if(!E)return {err:'null element: '+cfg.which};
  E.e0.x=cfg.e0[0];E.e0.y=cfg.e0[1];E.e1.x=cfg.e1[0];E.e1.y=cfg.e1[1];
  E.len=(cfg.len!=null)?cfg.len:((cfg.which==='hinge')?0:E.len);
  if(cfg.ks!=null)E.ks=cfg.ks;
  if(A){E.anc[0]={B:A};springAnchorOffset(E,0);}
  if(cfg.anchorB!==false){E.anc[1]={B:B};springAnchorOffset(E,1);}
  refreshSpringGeom(E);springSyncEnds(E);
  window.__E=E;window.__A=A;window.__B=B;
  if(B.mb&&!B.mb.isStatic){
    Matter.Body.setVelocity(B.mb,{x:(cfg.bvx||0)/60,y:(cfg.bvy||0)/60});
    Matter.Body.setAngularVelocity(B.mb,(cfg.bw0||0)/60);
    Matter.Sleeping.set(B.mb,false);
  }
  if(A&&A.mb&&!A.mb.isStatic)Matter.Body.setVelocity(A.mb,{x:0,y:0});
  window.__rec=[];
  return {which:cfg.which,len:+E.len.toFixed(2),cur:+E.cur.toFixed(3),
          d:+Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y).toFixed(3),
          grav:+GRAV.toFixed(1),
          Bmass:(B.mb?+B.mb.mass.toFixed(4):null),Bim:(B.mb?+B.mb.inverseMass.toFixed(5):null),
          ks:+(E.ks||0).toFixed(3),
          simT:(MW&&MW.engine&&MW.engine.timing)?+MW.engine.timing.timestamp.toFixed(1):null};}"""

READ = r"""()=>{
  var E=window.__E,A=window.__A,B=window.__B;
  var e0=E.e0,e1=E.e1;
  function wy(){
    var f=(typeof springAnchoredWorld==='function')?springAnchoredWorld(E,1):null;
    return f?+f.y.toFixed(3):null;
  }
  return {d:+Math.hypot(e1.x-e0.x,e1.y-e0.y).toFixed(4),
          len:+E.len.toFixed(3),cur:+(E.cur||0).toFixed(3),
          ax:(A!=null)?+A.x.toFixed(3):null,ay:(A!=null)?+A.y.toFixed(3):null,
          e0y:+e0.y.toFixed(3),e1y:+e1.y.toFixed(3),w1y:wy(),
          bx:+B.x.toFixed(3),by:+B.y.toFixed(3),
          bvy:B.mb?+((B.mb.velocity.y||0)*60).toFixed(3):null,
          simT:(MW&&MW.engine&&MW.engine.timing)?+MW.engine.timing.timestamp.toFixed(2):null};}"""

CFG = dict(which="spring", ax=400, ay=300, bx=400, by=380, e0=[400, 300], e1=[400, 380],
           len=80, ks=100)

with Suite(viewport=(1400, 900), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)
    # 验「模拟在跑」
    t0 = pg.evaluate("()=>(MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null")
    pg.wait_for_timeout(300)
    t1 = pg.evaluate("()=>(MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null")
    print("引擎在跑检查：simT %s → %s（Δ=%.1f）" % (t0, t1, (t1 or 0) - (t0 or 0)))

    st = pg.evaluate(SETUP, CFG)
    print("SETUP: %s" % st)
    print("理论：mg/k 下垂量 = ?, 工作点 ks=%s, 质量 m=%s" % (st.get("ks"), st.get("Bmass")))

    # 密集采样：按物理时间取，最多 12s 物理时间 / 25s 墙钟
    rows = [pg.evaluate(READ)]
    cap = 0
    while True:
        pg.wait_for_timeout(20)
        cap += 20
        rows.append(pg.evaluate(READ))
        t = rows[-1]["simT"]
        if (t is not None and t - (rows[0]["simT"] or 0) >= 12000) or cap >= 25000:
            break

    print("\nsimT(ms)     d(px)    下垂    载荷y    竖直v    弹簧cur")
    for r in rows:
        if r["simT"] is None:
            continue
        print("%9.1f %9.4f %8.3f %9.3f %9.2f %9.3f"
              % (r["simT"], r["d"], r["d"] - 80.0, r["by"], r["bvy"] or 0.0, r["cur"]))

    # ---- 摘要：按物理时间分窗统计 ----
    print("\n---- 按物理时间分窗：min / max / mean / 末值 ----")
    def win(a, b):
        return [r for r in rows if r["simT"] is not None and a <= r["simT"] <= b]
    for a, b in [(0, 500), (500, 1000), (1000, 1500), (1500, 2000), (2000, 3000),
                 (3000, 4000), (4000, 6000), (6000, 8000), (8000, 10000), (10000, 12000)]:
        w = win(a, b)
        if not w:
            continue
        ds = [r["d"] for r in w]
        print("  [%5d,%5d]ms  n=%4d  min=%.3f  max=%.3f  mean=%.3f  末=%.3f"
              % (a, b, len(w), min(ds), max(ds), sum(ds) / len(ds), ds[-1]))

    # ---- 峰值定位：找 d 的局部极大，估周期与衰减 ----
    downs = [r for r in rows if r["simT"] is not None]
    peaks = []
    for i in range(1, len(downs) - 1):
        if downs[i]["d"] > downs[i - 1]["d"] and downs[i]["d"] >= downs[i + 1]["d"]:
            peaks.append(downs[i])
    # 去重：相邻 < 80ms 的并成一个
    ded = []
    for p in peaks:
        if not ded or p["simT"] - ded[-1]["simT"] > 80:
            ded.append(p)
        elif p["d"] > ded[-1]["d"]:
            ded[-1] = p
    print("\n---- 局部极大（找周期/衰减）----")
    for i, p in enumerate(ded[:24]):
        gap = (p["simT"] - ded[i - 1]["simT"]) if i else 0
        print("  #%2d  simT=%8.1f  d=%.3f  下垂=%.3f  Δt(前峰)=%7.1fms"
              % (i, p["simT"], p["d"], p["d"] - 80.0, gap))
    print("\nD3_WAVE_DONE")
