# -*- coding: utf-8 -*-
"""诊断：④ 杆吊着「画笔画的图形」→ **越摆越快（能量增加）** + 偶尔「低点突然翘起」。

用户第八批原话：
> 「还有这个杆的拖动有问题吧，怎么连接这个画笔的图形后，**越摆越快了，能量不但不减少，
>   还增加了**？而且有时的运动摆动也相当离谱，比如**哪边原来位于低点，但却突然无故翘起来了**」

★场景来自用户录屏 `rec_2026-10-16-04-13-40.json`（**逐字照抄**它的初始几何）：
   · 体0 = 静止横条（W 矩形 260×18，static）@(662.5,121)
   · 体2 = **画笔画的图形**（W poly **开链** 21 点，录制里的 pts）@(508.06,393.98) θ=0.2887
   · 体3 = **杆 T**，len=166，两端分别锚在「图形」与「横条」上（e0=[519.1,276.3] / e1=[597.5,129.9]）
   ⇒ 这就是一根**复摆**：枢轴 = 静止横条，摆锤 = 画笔图形。

量法（逐帧、页面内 rAF，一次 evaluate 取全）：
  · `E_k = Σ ½m(vx²+vy²) + ½Iω²`（Matter 的 v 是 px/步、ω 是 rad/步 ⇒ **步单位一致**）
  · `E_p = Σ m·GRAV·y`
  · `E = E_k+E_p`；**正漂 = max(E − E_ref) / max(E_k)**（本项目 R131 的既有口径）
  · `θ_p`（图形的朝向）与 `ω_p` 的逐帧最大跳变 ⇒ 抓「突然翘起」
  · 杆端残差（e0/e1 与锚点世界的距离）⇒ 顺便看约束有没有松

三档对照（`ROD_HINGE_TORQUE` 是产品里本来就有的三态开关，R131-64b 留的）：
  A = 默认(1，只对铁砧端施复摆力矩) ｜ B = 0（全停）｜ C = 2（含动态端）
判据（打印）：**正漂**越小越守恒；改前预期 A 显著 > 0（用户看到的"越摆越快"）。

末行：`R143N_ROD_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1432, 751          # ★与录屏逐位相同（视口差一点就复现不出来）

# 录屏 frame0 的图形外轮廓（21 点，开链）
PEN_PTS = [[-74.7, -50.1], [-126.2, -57.6], [-175.2, -91.1], [-145.2, -110.1],
           [-100.7, -48.6], [-99.2, 20.9], [-51.7, 55.4], [73.3, 31.9],
           [138.3, 24.9], [238.8, 22.9], [272.3, -6.6], [221.3, 78.4],
           [175.3, 112.4], [-30.7, 54.4], [-174.2, -21.6], [-121.2, -99.1],
           [-77.2, -116.1], [-17.7, -116.1], [-42.7, -12.1], [-112.2, 67.4],
           [-113.2, 65.4]]

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  if(cfg.tq!=null&&typeof ROD_HINGE_TORQUE!=='undefined')ROD_HINGE_TORQUE=cfg.tq;

  /* ── 体0：静止横条（录制：@662.5,121 a=-π hw=130 hh=9）── */
  var bar=mkBoundary([[-130,-9],[130,-9],[130,9],[-130,9]],{shape:'poly',closed:true});
  if(!bar)return {err:'bar null'};
  bar.fixed=true;Matter.Body.setStatic(bar.mb,true);
  Matter.Body.setPosition(bar.mb,{x:662.5,y:121});Matter.Body.setAngle(bar.mb,-3.1416);
  bar.x=662.5;bar.y=121;bar.th=-3.1416;

  /* ── 体2：画笔图形（开链 21 点）── */
  var pen=mkBoundary(cfg.pts,{shape:'poly',closed:false});
  if(!pen)return {err:'pen null'};
  Matter.Body.setPosition(pen.mb,{x:cfg.penx,y:cfg.peny});
  Matter.Body.setAngle(pen.mb,cfg.pena);
  Matter.Body.setVelocity(pen.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(pen.mb,0);
  pen.x=cfg.penx;pen.y=cfg.peny;pen.th=cfg.pena;

  /* ── 体3：杆（len=166，两端分别锚在图形与横条上）──
     ★★夹具坑（第一版踩到，实测杆端残差 **142.43px** ⇒ 起点就在违规状态 ⇒ 能量读数全是假的）：
       `springAnchorOffset` 取的是 `anyEndPoint(B,i)` ⇒ 对杆就是 `rodEndWorld(B,i)`
       ⇒ **必须在调用它之前先把杆的 x/y/th 摆对**（`makeRod` 出来 th=0，端点落在水平线上、
       离宿主的表面很远 ⇒ 吸附到几十~两百像素外的表面点）。
       实测（`_diag_r143n_rod.py` 里那组录屏数据）：`rodEndWorld(0)=e0` 要求
       `th = atan2(e0.y−e1.y, e0.x−e1.x) = atan2(146.4, −78.4) = 2.0628` —— 与录屏记的
       `a=2.0628` **逐位一致**，这也反过来证明「录屏的 a 就是 B.th」。 */
  var R=makeRod(cfg.rodx,cfg.rody,0,0);
  if(!R)return {err:'rod null'};
  R.len=cfg.len;
  R.x=cfg.rodx;R.y=cfg.rody;R.th=cfg.roda;
  R.anc[0]={B:pen};springAnchorOffset(R,0);
  R.anc[1]={B:bar};springAnchorOffset(R,1);
  /* ★不要对杆调 refreshSpringGeom：杆**没有** e0/e1 字段（端点由 `rodEndWorld`/`anyEndPoint`
     从 x/y/th/len 现算）⇒ 那里会读 undefined.x 抛 TypeError（实测踩到）。 */
  rodResyncRodPose(R);

  /* ★把「摆锤」整体绕**铁砧端枢轴**转过 cfg.swing 弧度再释放 —— 否则录屏那个姿态
     恰好是「锚点在质心正上方」的**稳定平衡**，量不到摆动（第一版就是这么白跑的）。 */
  if(cfg.swing){
    var piv=springAnchoredWorld(R,1),a=cfg.swing,c=Math.cos(a),s=Math.sin(a);
    var px=pen.x-piv.x,py=pen.y-piv.y;
    pen.x=piv.x+px*c-py*s;pen.y=piv.y+px*s+py*c;pen.th=(pen.th||0)+a;
    Matter.Body.setPosition(pen.mb,{x:pen.x,y:pen.y});
    Matter.Body.setAngle(pen.mb,pen.th);
    rodResyncRodPose(R);
  }
  Matter.Body.setVelocity(pen.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(pen.mb,0);
  if(R.mb){Matter.Body.setVelocity(R.mb,{x:0,y:0});Matter.Body.setAngularVelocity(R.mb,0);}

  window.__PEN=pen;window.__BAR=bar;window.__ROD=R;

  /* ★逐帧能量台账 */
  window.__EN=[];window.__EON=false;
  function tick(){
    if(window.__EON){
      var bs=[],ek=0,ep=0,th=0,w=0;
      for(var i=0;i<bodies.length;i++){
        var B=bodies[i];
        if(B.dead||!B.mb||B.mb.isStatic)continue;
        if(B.kind!=='W'&&B.kind!=='T')continue;
        var m=B.mb.mass||0,I=B.mb.inertia||0;
        var vx=B.mb.velocity.x,vy=B.mb.velocity.y,om=B.mb.angularVelocity||0;
        ek+=0.5*m*(vx*vx+vy*vy)+0.5*I*om*om;
        /* ★y 轴**向下** ⇒ 重力势能 = −m·g·y（第一版写成 +m·g·y，读数全反 —— 量尺自己骗人，别删这行注释） */
        ep-=m*(GRAV||0)*B.mb.position.y;
        if(B===window.__PEN){th=B.mb.angle;w=om;}
      }
      /* 杆端残差：两端锚点世界位置 vs 杆端 */
      var R2=window.__ROD,res=null,dL=null;
      if(R2){
        try{
          var p0=springAnchoredWorld(R2,0),p1=springAnchoredWorld(R2,1);
          var q0=rodEndWorld(R2,0),q1=rodEndWorld(R2,1);
          res=Math.max(Math.hypot(p0.x-q0.x,p0.y-q0.y),Math.hypot(p1.x-q1.x,p1.y-q1.y));
          dL=Math.hypot(q0.x-q1.x,q0.y-q1.y)-R2.len;
        }catch(e){}
      }
      window.__EN.push([+(performance.now()).toFixed(1),ek,ep,ek+ep,th,w,dL,res,
                        (R2?(R2.th||0):null),(R2&&R2.anc)?1:0]);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return {ok:true,len:R.len,penMass:pen.mb.mass,penI:pen.mb.inertia,
          penP:[+pen.x.toFixed(1),+pen.y.toFixed(1)],
          rodP:[+R.x.toFixed(1),+R.y.toFixed(1)],
          anc0:[R.anc[0]?+R.anc[0].ox.toFixed(2):null,R.anc[0]?+R.anc[0].oy.toFixed(2):null],
          anc1:[R.anc[1]?+R.anc[1].ox.toFixed(2):null,R.anc[1]?+R.anc[1].oy.toFixed(2):null],
          tq:(typeof ROD_HINGE_TORQUE!=='undefined')?ROD_HINGE_TORQUE:null};
}"""


def run_arm(s, pg, tag, cfg, ms=4200, drag=None):
    pg.goto(s.url)
    pg.wait_for_timeout(800)
    st = pg.evaluate(SETUP, cfg)
    if st.get("err"):
        print("  %s 夹具失败：%s" % (tag, st["err"])); return None
    pg.wait_for_timeout(700)                 # 先让它自己稳一下
    pg.evaluate("()=>{window.__EN=[];window.__EON=true;}")
    dtag = ""
    if drag:
        gp = pg.evaluate(drag["grab"])
        piv = pg.evaluate("()=>{var p=springAnchoredWorld(window.__ROD,1);return [p.x,p.y];}")
        pg.mouse.move(gp[0], gp[1]); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(60)
        import math
        for i in range(1, drag["n"] + 1):
            # 绕枢轴把载荷「甩」一圈半 —— 就是用户「杆的拖动」那个动作
            t = i / float(drag["n"])
            ang = drag["a0"] + t * drag["da"]
            r = drag["rad"]
            pg.mouse.move(piv[0] + r * math.cos(ang), piv[1] + r * math.sin(ang))
            pg.wait_for_timeout(drag["step"])
        pg.wait_for_timeout(120)
        pg.mouse.up()
        dtag = "（含 %d 步真鼠标拖动）" % drag["n"]
        pg.wait_for_timeout(ms)
    else:
        pg.wait_for_timeout(ms)
    en = pg.evaluate("()=>{window.__EON=false;return window.__EN;}")
    if len(en) < 30:
        print("  %s 采样太少（%d）" % (tag, len(en))); return None
    ref = en[0][3]
    ekmax = max(r[1] for r in en) or 1e-9
    drift = (max(r[3] for r in en) - ref) / ekmax
    ths = [r[4] for r in en]
    wspk = max(abs(r[5]) for r in en)
    dth = [abs(ths[i + 1] - ths[i]) for i in range(len(ths) - 1)]
    dLmax = max(abs(r[6]) for r in en if r[6] is not None) if any(r[6] is not None for r in en) else None
    resmax = max((r[7] for r in en if r[7] is not None), default=None)
    print("  %s%s  tq=%s 帧=%d ｜ E0=%.4e ｜ Ek峰=%.3e ｜ **正漂=%.4f** ｜ "
          "θ∈[%.3f,%.3f] |ω|峰=%.4f 单帧Δθ峰=%.4f"
          % (tag, dtag, st.get("tq"), len(en), ref, ekmax, drift, min(ths), max(ths), wspk, max(dth)))
    if dLmax is not None:
        print("       杆长残差峰 %.3fpx ｜ 杆端残差峰 %s"
              % (dLmax, ("%.3fpx" % resmax) if resmax is not None else "—"))
    # ★振幅走势：把整段按 1/4 切开，看每段的 |θ| 峰 —— **"越摆越快"就是它单调上涨**
    n = len(ths)
    q = [max(abs(ths[i]) for i in range(k * n // 4, (k + 1) * n // 4)) for k in range(4)]
    wq = [max(abs(en[i][5]) for i in range(k * n // 4, (k + 1) * n // 4)) for k in range(4)]
    print("       |θ| 四段峰：%s ｜ |ω| 四段峰：%s"
          % (" ".join("%.3f" % v for v in q), " ".join("%.4f" % v for v in wq)))
    # ★★能量漂移的**参考无关**口径（第一版用 E/E0 比值 ⇒ E0 是负数时比值失去意义 → 假读数）：
    #   把 ΔE 换算成「等效高度」：dE_px = ΔE /(m·g) —— 直接读成「载荷凭空升高/降低了多少 px」。
    scale = (st.get("penMass") or 1.0) * 2600.0
    dE = [(r[3] - ref) / scale for r in en]
    print("       ★能量漂移（等效高度 px）：末 %+.2f ｜ 最大 %+.2f ｜ 最小 %+.2f ｜ 四段末值 %s"
          % (dE[-1], max(dE), min(dE),
             " ".join("%+.2f" % dE[(k + 1) * n // 4 - 1] for k in range(4))))
    # ★载荷高度（只有图形是动态体 ⇒ ep = m·G·y 直接反解 y）
    mg = -((st.get("penMass") or 1.0) * 2600.0)
    ys = [r[2] / mg for r in en]
    print("       ★载荷高度 y：首 %.1f 末 %.1f（**Δy=%.1fpx**）｜ y 四段末值：%s ｜ min %.1f / max %.1f"
          % (ys[0], ys[-1], ys[-1] - ys[0],
             " ".join("%.1f" % ys[(k + 1) * n // 4 - 1] for k in range(4)), min(ys), max(ys)))
    return {"drift": drift, "ekmax": ekmax, "dthmax": max(dth), "ths": ths,
            "wspk": wspk, "st": st, "en": en, "q": q, "wq": wq}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        cfg = dict(tq=None, pts=PEN_PTS, penx=508.06, peny=393.98, pena=0.2887,
                   rodx=558.32, rody=203.10, roda=2.0628, len=166.0, swing=0.62)
        print("=" * 100)
        print("场景 = 用户录屏 rec_2026-10-16-04-13-40（静止横条 + 画笔图形 + 杆）")
        print("=" * 100)
        pg.goto(s.url); pg.wait_for_timeout(700)
        st0 = pg.evaluate(SETUP, cfg)
        if st0.get("err"):
            print("夹具失败：", st0["err"]); return
        print("  图形 mass=%.3f I=%.1f ｜ 杆 len=%.0f" % (st0["penMass"], st0["penI"], st0["len"]))
        print("  锚偏移：图形端 %s ｜ 横条端 %s" % (st0["anc0"], st0["anc1"]))
        print("")
        DRAG = dict(grab="()=>{var p=window.__PEN,v=wWorldOf(p,272.3,-6.6);return [v.x,v.y];}",
                    n=90, step=22, rad=195.0, a0=0.0, da=4.4)
        print("  ── 第一组：静止释放（测自守恒）──")
        A = run_arm(s, pg, "A 默认(tq=1 只铁砧端)", dict(cfg, tq=None))
        B = run_arm(s, pg, "B 全停(tq=0)          ", dict(cfg, tq=0))
        print("")
        print("  ── 长跑档：15s 不碰它，看**杆的摆角包络**（最不可能骗人的量）──")
        for tg, tq in (("L1 杆长跑(tq=1)", None), ("L0 杆长跑(tq=0)", 0)):
            pg.goto(s.url); pg.wait_for_timeout(700)
            stL = pg.evaluate(SETUP, dict(cfg, tq=tq))
            if stL.get("err"):
                print("  %s 夹具失败" % tg); continue
            pg.wait_for_timeout(250)
            pg.evaluate("()=>{window.__EN=[];window.__EON=true;}")
            pg.wait_for_timeout(15000)
            enL = pg.evaluate("()=>{window.__EON=false;return window.__EN;}")
            nL = len(enL)
            wl = 12
            amps = []
            for k in range(wl):
                seg = enL[k * nL // wl:(k + 1) * nL // wl]
                rr = [r for r in seg if r[8] is not None]
                if rr:
                    amps.append(max(r[8] for r in rr) - min(r[8] for r in rr))
            print("  %s 帧=%d ｜ **杆角摆幅（每 1.25s 一段，度）**：%s"
                  % (tg, nL, " ".join("%.1f" % (v * 57.2958) for v in amps)))
        print("")
        print("  ── 第二组：真鼠标拖动（用户的『杆的拖动』）──")
        A2 = run_arm(s, pg, "A2 默认 + 拖动        ", dict(cfg, tq=None), ms=2500, drag=DRAG)
        B2 = run_arm(s, pg, "B2 全停 + 拖动        ", dict(cfg, tq=0), ms=2500, drag=DRAG)
        C = None
        print("")
        if A:
            print("  判别：正漂 = max(E−E0)/Ek峰，**0 = 守恒**；越大越『越摆越快』。")
            print("        A=%.4f ｜ B=%.4f ｜ C=%.4f" % (A["drift"], B["drift"] if B else -1,
                                                     C["drift"] if C else -1))
        print("页内异常：", s.pageerrors[:3])
        print("R143N_ROD_MEASURED: True")


if __name__ == "__main__":
    main()
