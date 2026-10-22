# -*- coding: utf-8 -*-
"""R85-A 诊断：弹簧劲度系数 k 为什么「50 和 50000 差不多」（先量，不改码）。

用户原话（R84 第 5 条）：
  「还有这个弹簧的劲度系数是不是有问题，我调了50和50000对一个1kg的小球的拉力效果大差不大」

从源码读出的**待验证**假设（三个独立的夹子，任一个都足以吃掉 k）：
  ① `stepSprings`：`f = clamp(ks*(dEff-len) + damp*vrel, -24000, 24000)`
     ⇒ k=50000 时 Δx 只要超过 0.48px，力就顶死在 24000。
  ② `springForceOn`：竖直加速度夹到 `SPR_AY_G*GRAV*m = 1.35*2600*1 = 3510`，
     水平夹到 `SPR_AX_G*GRAV*m*asp = 0.90*2600*1*1 = 2340`（球 asp=1）。
     ⇒ k=50000 在 Δx > 3510/50000 = **0.070px** 时就吃满竖直上限；k=50 要 Δx > 70px。
     ⇒ 用户「拉」的时候 Δx 是 100~300px —— **两者都被夹在同一个 1.35g 上**，凭什么是 k。
  ③ 质量口径 `m=1` 与 Matter 真实质量无关（R63 有意保留）⇒ 这里只讨论 JS 口径。

本诊断量四件事（全部只打印数据）：
  A 静平衡伸长 Δstatic = cur − len（理论 mg/k = 2600/k）—— 这是 k 唯一「还活着的」通道。
  B **夹子命中率**：包一层 `springForceOn`，用「实际写进速度的加速度 ÷ 原始弹力/质量」
    作为比值，< 0.999 记一次夹住。比值是**观测到的效果**，不是抄产品公式。
  C 沿轴拉伸 150px 后松手的**峰值上冲速度**（纯轴向 ⇒ 没有摆动的干扰）。
  D 同上但水平拉 150px（用户「拉小球」的形态）—— 峰值速度与夹子命中率。

用法： D:/python3.12.1/python.exe _diag_r85a_springk.py [index.html]
"""
import sys

from _harness import Suite

KS = [50, 500, 5000, 50000]

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__origSFO){springForceOn=window.__origSFO;window.__origSFO=null;}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE=cfg.phmode||'uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var cx=cfg.cx, ay=cfg.ay, by=cfg.by, rb=cfg.rb;
  var ha=10;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'no-anchor'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,by+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  if(!ball)return {err:'no-ball'};
  var S=makeSpring(cx,ay,cx,by);
  if(!S)return {err:'no-spring'};
  S.anc[0]={B:anc}; springAnchorOffset(S,0);
  S.anc[1]={B:ball};springAnchorOffset(S,1);
  S.ks=cfg.ks;
  refreshAllPairs();
  window.__ball=ball;window.__S=S;window.__anc=anc;

  // 夹子命中率：包一层 springForceOn，只统计**球**这一侧。
  var log={n:0,clip:0,rMin:1e9,rSum:0,fMax:0,accMax:0};
  window.__klog=log;
  window.__origSFO=springForceOn;
  springForceOn=function(h,fx,fy,dt,px,py){
    if(h!==window.__ball||!h.mb)return window.__origSFO.apply(null,arguments);
    var vx=h.mb.velocity.x, vy=h.mb.velocity.y;
    var r=window.__origSFO.apply(null,arguments);
    var m=(h.mass&&h.mass>0)?h.mass:1;
    var ax=(h.mb.velocity.x-vx)*60/dt, ay=(h.mb.velocity.y-vy)*60/dt;
    var raw=Math.hypot(fx,fy), app=Math.hypot(ax,ay)*m;
    log.n++;
    if(raw>1){
      var ratio=app/raw;
      if(ratio<log.rMin)log.rMin=ratio;
      log.rSum+=ratio;
      if(ratio<0.999)log.clip++;
      if(raw>log.fMax)log.fMax=raw;
    }
    if(Math.hypot(ax,ay)>log.accMax)log.accMax=Math.hypot(ax,ay);
    return r;
  };
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  return {ks:S.ks,damp:springDamp(S),phmode:PHYS_MODE,GRAV:GRAV,
          len:S.len,cur:S.cur,th:deg(S.th),massBall:(ball.mass!=null?ball.mass:null),
          mbMass:Math.round(ball.mb.mass*1000)/1000,massJS:(ball.mass!=null?ball.mass:1),
          anc:[!!S.anc[0],!!S.anc[1]]};
}"""

SETTLE = r"""()=>{
  var S=window.__S,log=window.__klog;
  return {cur:S.cur,len:S.len,d:S.cur-S.len,th:Math.round(S.th*18000/Math.PI)/100,
          ballY:window.__ball.y, ancY:window.__anc.y,
          n:log.n,clip:log.clip,rMin:(log.rMin===1e9?null:log.rMin),
          rAvg:(log.n?log.rSum/Math.max(1,log.n):null),
          fMax:log.fMax,accMax:Math.round(log.accMax*10)/10};}"""

# 沿轴（竖直）拉伸 dpx 后松手，rAF 逐帧采峰值上冲速度与夹子命中
RELEASE = r"""(cfg)=>{
  var S=window.__S,ball=window.__ball;
  var log=window.__klog;log.n=0;log.clip=0;log.rMin=1e9;log.rSum=0;log.fMax=0;log.accMax=0;
  var sgn=cfg.axis==='x'?[0,1]:[1,0];
  var bx=ball.mb.position.x, by=ball.mb.position.y;
  var tx=bx+sgn[0]*cfg.d, ty=by+sgn[1]*cfg.d;
  Matter.Body.setPosition(ball.mb,{x:tx,y:ty},false);
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  ball.x=tx;ball.y=ty;
  var R=window.__rel={on:true,n:0,vMax:0,vMin:0,aMax:0,up:0,d0:cfg.d,rows:[],
                      n0:log.n,clip0:log.clip};
  var t0=performance.now();
  (function loop(){
    var Q=window.__rel;if(!Q||!Q.on)return;
    var vx=ball.mb.velocity.x,vy=ball.mb.velocity.y;
    var v=Math.hypot(vx,vy);
    if(v>Q.vMax)Q.vMax=v;
    Q.vMin=v;
    // 竖直轴向上为正（把 Matter 的 px/子步 折成 px/s：×60 是「1/60 步」，本页 runner 也是 60Hz）
    var vu=-vy*60;
    if(vu>Q.up)Q.up=vu;
    Q.accMax=log.accMax;
    if(Q.rows.length<120)Q.rows.push([Math.round((performance.now()-t0)),
                                      Math.round(v*60),
                                      Math.round(vu)]);
    Q.n++;
    if(performance.now()-t0<600)requestAnimationFrame(loop);else Q.on=false;
  })();
  return {d0:cfg.d,axis:cfg.axis,clipBefore:log.clip};
}"""

RELQ = r"""()=>{var Q=window.__rel,log=window.__klog;
  Q.on=false;
  return {n:Q.n,vMax:Q.vMax,up:Q.up,accMax:Math.round(log.accMax*10)/10,
          clip:log.clip,n0:log.n,clipRate:(log.n?log.clip/log.n:null),
          rows:Q.rows.slice(0,40)};}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    phmode = sys.argv[2] if len(sys.argv) > 2 else "uni"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 104)
        print("R85-A 弹簧 k 通道诊断  基线 = %s  PHYS_MODE = %s" % (html, phmode))
        print("=" * 104)
        for ks in KS:
            pg.goto(s.url)
            pg.wait_for_timeout(600)
            st = pg.evaluate(FIX, {"ks": ks, "cx": 700, "ay": 150.0, "by": 500.0,
                                   "rb": 20, "phmode": phmode})
            if "err" in st:
                print("ks=%-7s 建夹具失败: %s" % (ks, st))
                continue
            print("\n--- ks = %-6s（damp=%s  GRAV=%s  len=%.0f  球: JS质量=%s  Matter质量=%s）"
                  % (ks, st["damp"], st["GRAV"], st["len"], st["massJS"], st["mbMass"]))
            print("    理论静伸长 mg/k = %.3fpx   理论「吃满竖直上限」所需 Δx = %.4fpx"
                  % (2600.0 / ks, 1.35 * 2600 / ks))

            # ① 静平衡（等 3s，让摆稳定下来）
            pg.wait_for_timeout(3000)
            q = pg.evaluate(SETTLE)
            print("    A 静平衡：Δ = cur − len = %.3fpx（理论 %.3f）  夹子 %d/%d 次  "
                  "比值 min=%.4f avg=%.4f  原始力峰值 %.0f  实测加速度峰值 %.0f px/s²"
                  % (q["d"], 2600.0 / ks, q["clip"], q["n"],
                     q["rMin"] if q["rMin"] is not None else float("nan"),
                     q["rAvg"] if q["rAvg"] is not None else float("nan"),
                     q["fMax"], q["accMax"]))
            sys.stdout.flush()

            # ② 竖直拉伸 150px 后松手
            pg.evaluate(RELEASE, {"d": 150.0, "axis": "y"})
            pg.wait_for_timeout(750)
            q2 = pg.evaluate(RELQ)
            print("    C 竖直拉 150px 后松手：0.6s 内峰值速度 %.0f px/s，峰值上冲 %.0f px/s，"
                  "加速度峰值 %.0f px/s²" % (q2["vMax"] * 60, q2["up"], q2["accMax"]))
            print("       夹子命中 %d/%d（%.1f%%）"
                  % (q2["clip"], q2["n0"], 100.0 * (q2["clipRate"] or 0)))
            print("       逐帧 (t_ms, |v|px/s, v_up px/s) 前 12 帧: %s"
                  % q2["rows"][:12])
            sys.stdout.flush()

            # ③ 水平拉 150px 后松手（用户「拉小球」的形态）
            pg.goto(s.url)
            pg.wait_for_timeout(600)
            pg.evaluate(FIX, {"ks": ks, "cx": 700, "ay": 150.0, "by": 500.0,
                              "rb": 20, "phmode": phmode})
            pg.wait_for_timeout(2500)
            pg.evaluate(RELEASE, {"d": 150.0, "axis": "x"})
            pg.wait_for_timeout(750)
            q3 = pg.evaluate(RELQ)
            print("    D 水平拉 150px 后松手：0.6s 内峰值速度 %.0f px/s，加速度峰值 %.0f px/s²"
                  % (q3["vMax"] * 60, q3["accMax"]))
            print("       夹子命中 %d/%d（%.1f%%）"
                  % (q3["clip"], q3["n0"], 100.0 * (q3["clipRate"] or 0)))
            sys.stdout.flush()

        print("\nPAGEERRORS:", s.pageerrors[:3])
        print("R85A_DIAG_DONE: True")


if __name__ == "__main__":
    main()
