# -*- coding: utf-8 -*-
"""_diag_r105j.py —— R105-1 修复的**干净 A/B**：只量「锚点落在中线 vs 落在碰撞面」。

为什么需要这个 A/B：_diag_r105e/f/g/h/i 那套夹具里，被铰小方框会绕销**转进**大方框，穿透缓慢
爬升到 30px 量级 —— 那是第二个机制（销的位置修正在 Matter 求解器之外），会把第一个机制的
读数淹没。所以这里把**转动**去掉（重力关掉、销在载荷边中点 ⇒ 无力矩 ⇒ 只可能平移），
让「两个锚点重合时两个碰撞体是互埋还是相切」这一个变量单独显形。

冻结转动之后，唯一的运动就是 hingeSolve->conPull 把 B 的锚点拉到 A 的锚点上：
  · 锚点在中线（旧）：两端 470 / 476 相距 6px ⇒ 拉拢后两个**碰撞体互埋 2·BND_INK = 4.65px**，
    这是一个无解构型（Matter 顶开、conPull 拖回）⇒ 帧边界稳定停在 4.65px。
  · 锚点在碰撞面（新）：两端 472.325 / 473.675 相距 1.35px ⇒ 拉拢后两个碰撞体**正好相切** ⇒ 0px。

判据（帧边界读数，即用户看到的量）：A1 旧 ≤5px 且 >3px（复现 4.65 量级）；
A2 新 ≤0.6px。两者在同一会话同一夹具里靠 `hostSurfacePad` 开关切换，避开跨运行漂移。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

TOOLS = r"""()=>{
  window.__GDEF=(typeof GRAV!=='undefined')?GRAV:2600;
  window.__grav=function(on){var v=on?window.__GDEF:0;try{GRAV=v;}catch(e){}
    if(MW&&MW.engine)MW.engine.gravity.y=v/1000;return v;};
  window.__box=function(cx,cy,hx,hy,fixed){
    var K=mkBoundary([[cx-hx,cy-hy],[cx+hx,cy-hy],[cx+hx,cy+hy],[cx-hx,cy+hy]],
                     {shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(!B.dead)try{killBody(B);}catch(e){}}return bodies.length;};
  window.__pen=function(){
    var A=window.__PA,B=window.__PB;if(!A||!B)return -1;
    try{var c=Matter.Collision.collides(A.mb,B.mb);
      return (c&&c.collided)?+c.depth.toFixed(3):0;}catch(e){return -2;}};
  window.__pair=function(){
    var A=window.__box(400,260,70,70,true);
    var B=window.__box(511,260,35,35,false);
    var H=makeHinge(472.5,260);springTryAnchor(H);
    window.__PA=A;window.__PB=B;window.__H=H;
    return {e0:[+H.e0.x.toFixed(3),+H.e0.y.toFixed(3)],e1:[+H.e1.x.toFixed(3),+H.e1.y.toFixed(3)],
            gap:+Math.abs(H.e1.x-H.e0.x).toFixed(3)};};
  window.__st=function(){
    var B=window.__PB,H=window.__H;
    return {x:+B.x.toFixed(2),th:+(B.th||0).toFixed(5),pen:window.__pen(),
            d:+(H?Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y):-1).toFixed(3)};};
  window.__noPad=function(off){
    if(off){if(!window.__hsp0)window.__hsp0=window.hostSurfacePad;
      window.hostSurfacePad=function(){return 0;};return 1;}
    if(window.__hsp0)window.hostSurfacePad=window.__hsp0;return 0;};
  window.__watch=function(){window.__W=[];window.__Won=true;
    function tick(){if(!window.__Won)return;try{window.__W.push(window.__st());}catch(e){}
      requestAnimationFrame(tick);}requestAnimationFrame(tick);return 1;};
  window.__unwatch=function(){window.__Won=false;return 1;};
  window.__wstat=function(){
    var W=window.__W||[],i,n=W.length;if(!n)return {n:0};
    var h0=Math.floor(n/2),pm=-1e9,pmn=1e9,jx=0,dmx=-1e9,jth=0;
    for(i=h0;i<n;i++){if(W[i].pen>pm)pm=W[i].pen;if(W[i].pen<pmn)pmn=W[i].pen;
      if(W[i].d>dmx)dmx=W[i].d;}
    for(i=h0+1;i<n;i++){var dx=Math.abs(W[i].x-W[i-1].x),dt2=Math.abs(W[i].th-W[i-1].th);
      if(dx>jx)jx=dx;if(dt2>jth)jth=dt2;}
    return {n:n,penHalfMin:+pmn.toFixed(3),penHalfMax:+pm.toFixed(3),
            dMax:+dmx.toFixed(3),jx:+jx.toFixed(3),jth:+jth.toFixed(5),
            thLast:W[n-1].th,tail:W.slice(-2)};};
  return 'r105j_ready';}"""


def main():
    s = Suite(viewport=(1400, 900))
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        pg.grave = pg.evaluate("()=>{ensureMatter();window.__grav(false);return 1;}")
        print("  重力已关（去掉绕销转动的自由度）:", pg.grave)

        # ---------------- 旧行为：锚点落在墨迹中线 ----------------
        print("\n############ A 组 旧：锚点落在墨迹中线（hostSurfacePad 关）############")
        pg.evaluate("()=>{window.__clear();window.__noPad(true);}")
        info = pg.evaluate("()=>window.__pair()")
        print("  锚定后两端:", json.dumps(info, ensure_ascii=False))
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(1600)
        a = pg.evaluate("()=>window.__wstat()")
        pg.evaluate("()=>window.__unwatch()")
        print("  A 组:", json.dumps(a, ensure_ascii=False))
        s.chk("A1 旧行为复现：两个碰撞体互埋 4.65px 量级（3px<pen≤5px）",
              3.0 <= a["penHalfMax"] <= 5.0, "后半窗穿透 max=%.3fpx" % a["penHalfMax"])

        # ---------------- 新行为：锚点落在碰撞面 ----------------
        print("\n############ B 组 新：锚点落在碰撞面（hostSurfacePad 开）############")
        pg.evaluate("()=>{window.__clear();window.__noPad(false);}")
        info2 = pg.evaluate("()=>window.__pair()")
        print("  锚定后两端:", json.dumps(info2, ensure_ascii=False))
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(1600)
        b = pg.evaluate("()=>window.__wstat()")
        pg.evaluate("()=>window.__unwatch()")
        print("  B 组:", json.dumps(b, ensure_ascii=False))
        s.chk("A2★新行为：两个碰撞体正好相切（后半窗穿透 ≤0.6px）",
              b["penHalfMax"] <= 0.6,
              "后半窗穿透 max=%.3fpx（旧 %.3fpx，降低 %.1f%%)"
              % (b["penHalfMax"], a["penHalfMax"], 100.0 * (1 - b["penHalfMax"] / max(1e-9, a["penHalfMax"]))))
        s.chk("A3 两侧销钉都被保住（后半窗 d ≤1px）",
              a["dMax"] <= 1.0 and b["dMax"] <= 1.0,
              "旧 max d=%.3f 新 max d=%.3f" % (a["dMax"], b["dMax"]))
        s.chk("A4 无转动（转角始终 ~0，确认本 A/B 只暴露平移这一个变量）",
              abs(b["thLast"]) <= 1e-3 and abs(a["thLast"]) <= 1e-3,
              "旧 θ=%.5f 新 θ=%.5f" % (a["thLast"], b["thLast"]))

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105J_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
