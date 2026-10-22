# -*- coding: utf-8 -*-
"""R93b 诊断（只打印，不改产品）：弹簧的**连接点沿物体表面滑动**有多大、从哪来。

用户澄清（R93 追问）：「我知道弹簧现在状态下是刚体，但是有个问题就是弹簧与物体连接后，**弹簧会在
与物体的连接面上移动**，但是我要的是它**不移动**，连带着固定点成为弹簧垂直方向的刚体」。

━━ 机理推断（待本仪器验证）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`refreshSpringGeom` 每帧把端点**投影回导轨**（只保留轴向坐标、垂直坐标强制等于导轨）：
```js
le.x = Lk.mx + Lk.ux*lt;  le.y = Lk.my + Lk.uy*lt;   // lt = 轴向坐标（保留），垂直分量被改写
```
⇒ 端点的**世界位置** = (锚点的轴向坐标, 导轨的垂直坐标)。锚点记在宿主上（a.ox/a.oy），宿主一动，
两者就分开：**滑动量 = 宿主锚点相对导轨的垂直偏移 o_i**，也就是「弹簧的端点在物体的那个面上
爬了多远」。所以滑动 = 0 ⇔ 宿主锚点正好在导轨上。

导轨参考（springRailFollow 的三个优先级）决定谁会滑：
  · ① 有静止/固定锚 ⇒ 导轨**钉死**在它身上 ⇒ o_static = 0（墙那边不滑），**自由端全量滑**，
    而且只能靠 springGuideForce 这根**无阻尼**横向弹簧慢慢拉回来 ⇒ 高中模式 damp=0 ⇒ **永远摆**。
  · ② 拖拽中 ⇒ 导轨跟随被拖的锚 ⇒ 被拖的一侧不滑，另一侧由 R66 硬搬块归零。
  · ③ 都不是 ⇒ 导轨取两端偏移**平均值** ⇒ 两端各滑 |o|/2。

本仪器要量：
  (a) 静止锚 + 自由方块，给方块一个垂直初速（GRAV=0）→ 滑动是否长期存在（无阻尼振荡）；
  (b) 同一夹具但开重力（方块被水平弹簧吊在空中）→ 静态滑动有多大；
  (c) 两端都自由、给 A 垂直初速 → 滑动是否 ≈0（刚性状态下 o_i 应恒等于 0）；
  (d) 真鼠标拖 B 垂直 60px 松手 → 松手后滑动是否会自己回来。
读数：o_i（带符号，垂直偏移 = 滑动量）、dist_i = |锚点 − 端点|（同一件事的模长）、导轨 my、
弹簧方向角，另外记 B 的垂直位移供对照。

用法： D:/python3.12.1/python.exe _diag_r93b_slide.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, grab_pt_A, drag_rel

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SLIDEFIX = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode;
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;
  var hw=45,hh=45;
  function box(x,y){return mkBoundary([[x-hw,y-hh],[x+hw,y-hh],[x+hw,y+hh],[x-hw,y+hh]],
                                     {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.cy),B=box(cfg.ax+cfg.gap,cfg.cy);
  if(!A||!B)return {err:'box null'};
  var S=makeSpring(A.x+hw,A.y,B.x-hw,B.y);
  S.anc[0]={B:A};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  refreshSpringGeom(S);
  if(cfg.noLock)S.dirLock=null;
  if(cfg.staticA){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  [A,B].forEach(function(b){Matter.Body.setVelocity(b.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b.mb,0);Matter.Sleeping.set(b.mb,false);});
  window.__A=A;window.__B=B;window.__S=S;
  window.__rec=[];window.__recOn=false;
  if(!window.__recLoop){
    window.__recLoop=true;
    (function loop(){
      if(window.__recOn&&window.__S){
        var S2=window.__S,Lk=S2.dirLock;
        var w0=springAnchoredWorld(S2,0),w1=springAnchoredWorld(S2,1);
        var o0=null,o1=null;
        if(Lk){var nx=-Lk.uy,ny=Lk.ux;
          o0=(w0.x-Lk.mx)*nx+(w0.y-Lk.my)*ny;
          o1=(w1.x-Lk.mx)*nx+(w1.y-Lk.my)*ny;}
        window.__rec.push([o0,o1,w0?Math.hypot(w0.x-S2.e0.x,w0.y-S2.e0.y):0,
          w1?Math.hypot(w1.x-S2.e1.x,w1.y-S2.e1.y):0,
          Lk?Lk.my:0, S2.th*57.29578, S2.cur,
          window.__B.mb?window.__B.mb.position.y:0]);
      }
      requestAnimationFrame(loop);
    })();
  }
  return {len:S.len,GRAV:GRAV,dirLock:!!S.dirLock,auto:!!(S.dirLock&&S.dirLock.auto),
          A:{x:A.x,y:A.y},B:{x:B.x,y:B.y},isStatic:!!(A.mb&&A.mb.isStatic)};}"""

RECON = "()=>{window.__rec=[];window.__recOn=true;return true;}"
REGOFF = "()=>{window.__recOn=false;return {d:window.__rec};}"


def rep(tag, tr, extra=""):
    """打印一个窗口的读数：滑动量（垂直偏移 o）与端点脱开量。"""
    o = [max(abs(r[0]) if r[0] is not None else 0, abs(r[1]) if r[1] is not None else 0) for r in tr]
    dd = [max(r[2], r[3]) for r in tr]
    o0 = [(r[0] if r[0] is not None else 0) for r in tr]
    o1 = [(r[1] if r[1] is not None else 0) for r in tr]
    th = [r[5] for r in tr]
    print("    %-26s 滑动 |o| 峰值 %7.2f 末值 %7.2f | o0 %+7.2f~%+7.2f  o1 %+7.2f~%+7.2f"
          " | 端点脱开峰值 %7.2f | 方向角峰峰 %5.2f° %s"
          % (tag, max(o), o[-1], min(o0), max(o0), min(o1), max(o1), max(dd),
             max(th) - min(th), extra))
    sys.stdout.flush()


def main():
    print("=" * 104)
    print("R93b 诊断：弹簧连接点在物体表面上的**滑动量**  基线 = %s" % HTML)
    print("=" * 104)
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page

        # (a) 静止锚 + 自由方块，垂直初速
        print("\n(a) 一端静止锚 + 自由方块（水平弹簧），给方块一个垂直初速 200px/s")
        print("-" * 104)
        for name, extra in [("高中+auto锁（GRAV=0）", {}),
                            ("高中+无锁（GRAV=0）", {"noLock": True}),
                            ("高中+auto锁（GRAV=默认）", {"grav": None})]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            c = {"mode": "high", "ax": 500, "cy": 430, "gap": 460, "staticA": True, "grav": 0.0}
            c.update(extra)
            st = pg.evaluate(SLIDEFIX, c)
            if st.get("err"):
                print("  %s 夹具失败 %s" % (name, st)); continue
            pg.wait_for_timeout(700)
            pg.evaluate("()=>{var B=window.__B;Matter.Sleeping.set(B.mb,false);"
                        "Matter.Body.setVelocity(B.mb,{x:0,y:200/60});return 1;}")
            pg.evaluate(RECON); pg.wait_for_timeout(1500)
            tr = pg.evaluate(REGOFF)["d"]
            rep(name, tr, "dirLock=%s" % st["dirLock"])
            pg.evaluate(RECON); pg.wait_for_timeout(1500)
            rep("   ↑ 继续观察 1.5s", pg.evaluate(REGOFF)["d"])
            pg.evaluate(RECON); pg.wait_for_timeout(1500)
            rep("   ↑ 继续观察 1.5s（共 4.5s）", pg.evaluate(REGOFF)["d"])

        # (b) 两端都自由 + 垂直初速
        print("\n(b) 两端都自由（水平弹簧），给 A 一个垂直初速 200px/s（GRAV=0）")
        print("-" * 104)
        for name, extra in [("高中+auto锁", {}), ("高中+无锁", {"noLock": True})]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            c = {"mode": "high", "ax": 460, "cy": 430, "gap": 460, "staticA": False, "grav": 0.0}
            c.update(extra)
            st = pg.evaluate(SLIDEFIX, c)
            if st.get("err"):
                print("  %s 夹具失败 %s" % (name, st)); continue
            pg.wait_for_timeout(700)
            pg.evaluate("()=>{var A=window.__A;Matter.Sleeping.set(A.mb,false);"
                        "Matter.Body.setVelocity(A.mb,{x:0,y:200/60});return 1;}")
            pg.evaluate(RECON); pg.wait_for_timeout(1500)
            rep(name, pg.evaluate(REGOFF)["d"])

        # (c) 真鼠标拖自由方块垂直 60px 后松手
        print("\n(c) 静止锚 + 真鼠标把自由方块垂直拖 60px 松手（GRAV=0）")
        print("-" * 104)
        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(SLIDEFIX, {"mode": "high", "ax": 500, "cy": 430, "gap": 460,
                                    "staticA": True, "grav": 0.0})
        if not st.get("err"):
            pg.wait_for_timeout(700)
            pg.evaluate(RECON)
            drag_rel(pg, 0, 60, 600)
            rep("拖拽中", pg.evaluate(REGOFF)["d"])
            pg.evaluate(RECON); pg.wait_for_timeout(800)
            rep("松手后 0.8s", pg.evaluate(REGOFF)["d"])
            pg.evaluate(RECON); pg.wait_for_timeout(2000)
            rep("松手后 2.8s", pg.evaluate(REGOFF)["d"])

        print("\n[页内错误] %s" % (s.pageerrors or "无"))
    print("=" * 104)


if __name__ == "__main__":
    main()
