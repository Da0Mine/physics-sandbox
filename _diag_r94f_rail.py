# -*- coding: utf-8 -*-
"""R94f 诊断（只打印，不改产品）：**水平导轨 + 一块被地面挡住 + 另一块悬空** ⇒ 拉锯/穿模。

R94e 的教训：夹具必须尊重 R76 的**方向吸附**（makeSpring 在吸附后会重排 e1），否则端点落在
宿主 SPR_PAD(15px) 之外 ⇒ springTryAnchor 不吸附 ⇒ 探针录不到样本（①②③④⑦ 全无样本的真因）。

本仪器直接从**导轨**起手，再造两块：
  · rail: 水平直线 y=R，长 L=250（∈[110,340]，不触发 L0 clamp）
  · 弹簧 makeSpring(X0,R,X0+L,R) ⇒ 水平方向与吸附结果一致（零跳变）
  · A：中心放在 R + hA + 8 ⇒ 最近表面点 = A 顶面（离 R 仅 8px < 15）⇒ 锚点落在**顶面**
  · B：中心放在 R − hB − 8 ⇒ 锚点落在**底面**
  ⇒ 两块**质心高差 = hA + hB + 16 ≈ 106px**（= 用户说的「两个物体高度不一致」），
     A 压地、B 悬空，锚点都在导轨高度上（这才是 R93 对齐真正要维护的约束）。

要判的：R93 的对齐把锚点每帧搬到导轨 ⇒ 参考取**两端平均**时，落不了地的那一块会把
另一半的锚点一起拖下去 ⇒ 被地面挡住的那块被**每帧按进地面**（穿模），接触又把它顶回来 ⇒ 拉锯。
判据：① 穿模量 pen=(底−地面)；② 每帧被搬量 |Δ|；③ 导轨自身 my 的漂移；④ B 是否在下降。

用法： D:/python3.12.1/bin/python.exe _diag_r94f_rail.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='high';
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;MW.engine.gravity.y=GRAV/1000;
  var gy=(typeof groundY!=='undefined')?groundY:800;
  var hA=cfg.hA||45,hB=cfg.hB||45,L=cfg.L||250;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  function circ(x,y,r){var s=shapeOutline('circle',x-r,y-r,x+r,y+r);
                       return mkBoundary(s.pts,{shape:'circle',rad:s.rad});}
  var R=cfg.R, X0=cfg.X0;                         // 导轨线：y=R，从 X0 到 X0+L
  var S,A,B;
  if(cfg.vert){
    var Y0=cfg.Y0;                                // 竖直轨：x=X0，从 Y0 到 Y0+L
    S=makeSpring(X0,Y0,X0,Y0+L);                  // 竖直方向 == 吸附结果（零跳变）
    if(!S)return {err:'no spring'};
    A=box(X0-hA-8,cfg.Ay,hA);                     // 锚点落在 A 右面
    B=box(X0+hB+8,Y0,hB);                         // 锚点落在 B 左面
  }else{
    S=makeSpring(X0,R,X0+L,R);                    // 水平方向 == 吸附结果（零跳变）
    if(!S)return {err:'no spring'};
    var mkA=cfg.aCirc?circ:box,mkB=cfg.bCirc?circ:box;
    A=mkA(X0,R+hA+8,hA),B=mkB(X0+L,R-hB-8,hB);    // 锚点将分别落在 A 顶面 / B 底面
  }
  if(!A||!B)return {err:'box null'};
  springTryAnchor(S);
  var a0=!!S.anc[0],a1=!!S.anc[1];
  var oyA=S.anc[0]?S.anc[0].oy:null, oyB=S.anc[1]?S.anc[1].oy:null;
  refreshSpringGeom(S);
  if(cfg.aFix){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  if(cfg.bFix){B.fixed=true;Matter.Body.setStatic(B.mb,true);}
  [A,B].forEach(function(b){if(!b.mb.isStatic){Matter.Body.setVelocity(b.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b.mb,0);}Matter.Sleeping.set(b.mb,false);});
  if(!window.__patched){
    window.__patched=true;
    var orig=Matter.Body.setPosition;
    window.__mv={};window.__rail=[];
    Matter.Body.setPosition=function(b,pos,uv){
      if(window.__recOn){
        if(b.id===window.__idA){var m=window.__mv.A||(window.__mv.A=[0,0]);m[0]+=pos.x-b.position.x;m[1]+=pos.y-b.position.y;}
        else if(b.id===window.__idB){var n=window.__mv.B||(window.__mv.B=[0,0]);n[0]+=pos.x-b.position.x;n[1]+=pos.y-b.position.y;}
      }
      return orig.call(Matter.Body,b,pos,uv);
    };
  }
  window.__idA=A.mb.id;window.__idB=B.mb.id;
  window.__A=A;window.__B=B;window.__S=S;window.__gy=gy;
  window.__rec=[];window.__recOn=false;window.__mv={};
  if(!window.__loop){
    window.__loop=true;
    (function loop(){
      if(window.__recOn&&window.__S){
        var S2=window.__S,Lk=S2.dirLock,A2=window.__A,B2=window.__B;
        var mA=window.__mv.A||[0,0],mB=window.__mv.B||[0,0];
        window.__mv.A=[0,0];window.__mv.B=[0,0];
        var posA=A2.mb.position,posB=B2.mb.position;
        window.__rec.push([posA.x,posA.y,posB.x,posB.y,S2.cur,
                           Lk?Lk.my:null, Lk?Lk.mx:null,
                           mA[0],mA[1],mB[0],mB[1],
                           (posA.y+A2.hh)-window.__gy,(posB.y+B2.hh)-window.__gy]);
      }
      requestAnimationFrame(loop);
    })();
  }
  return {err:null,a0:a0,a1:a1,oyA:oyA,oyB:oyB,th:S.th*57.29578,len:S.len,L:L,R:R,gy:gy,
          A0:{x:A.x,y:A.y+hA+8-0},B0:{x:B.x,y:B.y},hA:hA,hB:hB,
          Ay:A.y,By:B.y,dyCentre:(A.y-B.y)};}"""

RECON = "()=>{window.__rec=[];window.__mv={};window.__recOn=true;return true;}"
REGOFF = "()=>{window.__recOn=false;return {d:window.__rec};}"
ALIVE = ("()=>{var T=(window.MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null;"
         "return {t:T};}")


def amp(v):
    return (max(v) - min(v)) if v else 0.0


def alt_rate(vals):
    d = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
    if len(d) < 2:
        return 0.0
    n = 0
    for i in range(1, len(d)):
        if abs(d[i]) > 1e-9 and abs(d[i - 1]) > 1e-9 and (d[i] > 0) != (d[i - 1] > 0):
            n += 1
    return n / float(len(d) - 1)


def rep(tag, tr, st):
    if not tr:
        print("    %-34s (无样本)" % tag)
        return
    n = len(tr)
    k1, k2 = n // 3, 2 * n // 3
    ya = [r[1] for r in tr]
    yb = [r[3] for r in tr]
    cur = [r[4] for r in tr]
    rmy = [r[5] for r in tr if r[5] is not None]
    mA = [abs(r[8]) for r in tr]
    mB = [abs(r[10]) for r in tr]
    penA = [r[11] for r in tr]
    penB = [r[12] for r in tr]
    print("    %-34s 样本%4d  吸附 anc=[%s,%s] 锚点 oy=(%s , %s)  质心高差=%.0fpx"
          % (tag, n, st["a0"], st["a1"], st["oyA"], st["oyB"], st["dyCentre"]))
    print("         th=%6.1f° L0=%.0f  穿模 A max%8.2f 末max%7.2f ｜ B max%8.2f 末max%7.2f"
          % (st["th"], st["len"], max(penA), max(penA[k2:]), max(penB), max(penB[k2:])))
    print("         每帧被搬 |Δy| 均值 A%.3f B%.3f 峰值 A%.2f B%.2f ｜ 导轨 my 漂移合计%8.2f 末段摆动%7.3f"
          % (sum(mA) / n, sum(mB) / n, max(mA), max(mB),
             (rmy[-1] - rmy[0]) if rmy else 0.0, amp(rmy[k2:]) if len(rmy) > k2 else 0.0))
    print("         yA 振幅 首%7.2f→末%7.2f 变号%.3f ｜ yB 振幅 首%7.2f→末%7.2f 变号%.3f ｜ cur %.1f~%.1f"
          % (amp(ya[:k1]), amp(ya[k2:]), alt_rate(ya), amp(yb[:k1]), amp(yb[k2:]), alt_rate(yb),
             min(cur), max(cur)))
    # 渲染侧抖动（肉眼所见）：末段逐帧位移幅度 —— 对齐的「搬」若被接触当场抵消，位置上看不出来，
    # 但速度每帧被改写 ⇒ 物体永不入睡。两个都报，避免把「改正量」当「可见抖动」。
    def jit(v):
        w = v[k2:]
        return (sum(abs(w[i] - w[i - 1]) for i in range(1, len(w))) / max(1, len(w) - 1)) if len(w) > 1 else 0.0
    print("         末段逐帧 |Δy|（渲染抖动）A%.4f B%.4f px/帧" % (jit(ya), jit(yb)))
    sys.stdout.flush()


def main():
    print("=" * 132)
    print("R94f 诊断：水平导轨 + 一块压地 + 一块悬空 ⇒ 拉锯与穿模   基线 = %s" % HTML)
    print("=" * 132)
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page

        def run(tag, cfg, ms=6000):
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            st = pg.evaluate(FIX, cfg)
            if st.get("err"):
                print("    %-34s 夹具失败 %s" % (tag, st))
                return
            alive = False
            t_prev = pg.evaluate(ALIVE)["t"]
            for _ in range(30):
                pg.wait_for_timeout(100)
                t_now = pg.evaluate(ALIVE)["t"]
                if t_prev is not None and t_now is not None and t_now > t_prev:
                    alive = True
                    break
                t_prev = t_now
            if not alive:
                print("    %-34s ★模拟未起步" % tag)
            pg.wait_for_timeout(300)
            pg.evaluate(RECON)
            pg.wait_for_timeout(ms)
            rep(tag, pg.evaluate(REGOFF)["d"], st)

        G = 800
        R0 = G - 45 - 53          # A 中心 = 755（压地），A 的锚点在其顶面 ⇒ 导轨 y = 702
        # ① 用户场景：两块都可动、A 压地、B 悬空（质心高差 ≈106px）
        run("① 两块可动/A压地/B悬空", {"R": R0, "X0": 420})
        # ② 对照：A 固定（导轨被钉死在 A 上）
        run("② 同①但A固定(导轨钉死)", {"R": R0, "X0": 420, "aFix": True})
        # ③ 对照：B 也压地（两块同高、都受支撑）
        run("③ 同①但B也压地", {"R": G - 45 - 53, "X0": 420, "bFix": True})
        # ④ 对照：GRAV=0（不落地就不会被拖）
        run("④ 同①但GRAV=0", {"R": R0, "X0": 420, "grav": 0.0})
        # ⑤ 竖直轨：A 压地、B 在上方悬空（轴向振子）
        run("⑤ 竖直/A压地/B上方悬空", {"vert": True, "X0": 640, "Y0": 505, "R": 0,
                                      "Ay": G - 46})
        # ⑥ 大体量：两块 220px、L0=340 ⇒ 锚点偏移差 220+220+16 = 456px（用户肉眼场景的放大版）
        run("⑥ 大体量/A压地/B悬空", {"R": G - 110 - 126, "X0": 430, "L": 340,
                                     "hA": 110, "hB": 110})
        # ⑦ 中等：两块 150px、L0=300
        run("⑦ 中体量/A压地/B悬空", {"R": G - 75 - 91, "X0": 430, "L": 300,
                                     "hA": 75, "hB": 75})
        # ⑧ 圆压地 + 方块悬空（圆是点接触、走手写解析通道，拉锯可能更凶）
        run("⑧ 圆压地/A圆B方", {"R": G - 60 - 68, "X0": 430, "L": 250,
                                "hA": 60, "hB": 45, "aCirc": True})
        # ⑨ 双圆
        run("⑨ 双圆/A圆B圆", {"R": G - 60 - 68, "X0": 430, "L": 250,
                              "hA": 60, "hB": 60, "aCirc": True, "bCirc": True})

        print("\n[页内错误] %s" % (s.pageerrors or "无"))
    print("=" * 132)


if __name__ == "__main__":
    main()
