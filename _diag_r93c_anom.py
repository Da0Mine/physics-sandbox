# -*- coding: utf-8 -*-
"""R93c 定点诊断（只打印）：**C 段的反常读数 ΔA=0.00px** 到底是真的没动，还是仪器没记录到。

背景：`_probe_r93.py` 的变异测试里，m1（对齐退回「只在拖拽时」）与 m3（只对齐一端）在 C 段
（两端自由 + 给 A 一个 200px/s 垂直初速，t1=1200ms）报出 **ΔA 峰值 0.00px**，可**同一夹具、
同一 kick** 的 A3 段（t1=1500ms）却报了 136px。t1 差 300ms 不可能把 136 变成 0 ⇒ 要么是
C 段夹具/采样出了岔子，要么这两处代码路径真的不同。本仪器把 C 段拆开逐帧打印：
  · kick 后立刻读 A/B 的 prop 速度（应当 A≠0、B=0）
  · 每 5 帧打印 ΔA/ΔB/o/y 与 A 的速度 —— 看它是「根本没动」还是「动了又立刻被抹平」
用法： D:/python3.12.1/python.exe _diag_r93c_anom.py <html> [kick_t1_ms]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
T1 = int(sys.argv[2]) if len(sys.argv) > 2 else 1200

FIX = r"""(cfg)=>{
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
  window.__y0={a:A.mb.position.y,b:B.mb.position.y};
  window.__n=0;window.__log=[];window.__recOn=false;
  if(!window.__loop){
    window.__loop=true;
    (function loop(){
      if(window.__recOn&&window.__S){
        var S2=window.__S,Lk=S2.dirLock;
        var w0=springAnchoredWorld(S2,0),w1=springAnchoredWorld(S2,1);
        var o0=null,o1=null,nx=0,ny=0;
        if(Lk){nx=-Lk.uy;ny=Lk.ux;
          o0=(w0.x-Lk.mx)*nx+(w0.y-Lk.my)*ny;
          o1=(w1.x-Lk.mx)*nx+(w1.y-Lk.my)*ny;}
        window.__n++;
        var A2=window.__A,B2=window.__B;
        if(window.__n<=3||window.__n%5===0)
          window.__log.push([window.__n,
            +(A2.mb.position.y-window.__y0.a).toFixed(3),
            +(B2.mb.position.y-window.__y0.b).toFixed(3),
            o0==null?null:+o0.toFixed(3), o1==null?null:+o1.toFixed(3),
            +((A2.mb.velocity?A2.mb.velocity.y:0)*60).toFixed(2),
            +((B2.mb.velocity?B2.mb.velocity.y:0)*60).toFixed(2)]);
      }
      requestAnimationFrame(loop);
    })();
  }
  return {dirLock:!!S.dirLock,auto:!!(S.dirLock&&S.dirLock.auto),len:S.len};}"""


def main():
    print("=" * 118)
    print("R93c 定点诊断：C 段（两端自由 + kick A 200px/s，t1=%dms）逐帧追踪  基线 = %s" % (T1, HTML))
    print("=" * 118)
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(FIX, {"mode": "high", "ax": 460, "cy": 430, "gap": 460,
                               "staticA": False, "grav": 0.0})
        if st.get("err"):
            print("  夹具失败 %s" % st); return
        pg.wait_for_timeout(700)
        print("  dirLock=%s auto=%s len=%s" % (st["dirLock"], st["auto"], st["len"]))
        before = pg.evaluate("()=>[window.__A.mb.velocity.y*60,window.__B.mb.velocity.y*60]")
        pg.evaluate("()=>{var A=window.__A;Matter.Sleeping.set(A.mb,false);"
                    "Matter.Body.setVelocity(A.mb,{x:0,y:200/60});return 1;}")
        after = pg.evaluate("()=>[window.__A.mb.velocity.y*60,window.__B.mb.velocity.y*60]")
        print("  kick 前 A/B 竖直速度(px/s) = %s  →  kick 后 = %s" % (before, after))
        pg.evaluate("()=>{window.__log=[];window.__n=0;window.__recOn=true;return 1;}")
        pg.wait_for_timeout(T1)
        log = pg.evaluate("()=>{window.__recOn=false;return window.__log;}") or []
        print("  帧号     ΔA(px)    ΔB(px)     o0      o1     vA(px/s) vB(px/s)")
        for r in log[:60]:
            print("  %5d  %8.3f %8.3f  %7s %7s  %8.2f %8.2f"
                  % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
        if len(log) > 60:
            print("  ... 共 %d 个采样点；末尾：" % len(log))
            for r in log[-5:]:
                print("  %5d  %8.3f %8.3f  %7s %7s  %8.2f %8.2f"
                      % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
        if log:
            print("  ⇒ ΔA 峰值 %.3f   ΔB 峰值 %.3f   |o| 峰值 %.3f"
                  % (max(abs(r[1]) for r in log), max(abs(r[2]) for r in log),
                     max(max(abs(r[3] or 0), abs(r[4] or 0)) for r in log)))
        print("\n[页内错误] %s" % (s.pageerrors or "无"))
    print("=" * 118)


if __name__ == "__main__":
    main()
