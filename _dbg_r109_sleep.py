# -*- coding: utf-8 -*-
"""_dbg_r109_sleep.py —— 查「删掉固定平台后，压在上面的物体为什么悬空不掉」。

假设：Matter 的 sleeping。物体在平台上静止 ⇒ 进入睡眠；支撑被删掉时没人唤醒它 ⇒ 一直挂着。
判别法：删掉平台后强制 `Matter.Sleeping.set(body,false)`，若它立刻掉下去 ⇒ 假设成立。

（对照已证明这不是新器件引入：普通固定方框当平台，删掉后同样悬空。）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"

TOOLS = r"""()=>{
  window.__mkBox=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__P=null;window.__A=null;return bodies.length;};
  window.__rig=function(){
    window.__clear();ensureMatter();
    var P=window.__mkBox(575,591,825,609,true);
    window.__P=P;
    return 1;};
  window.__box=function(){var B=window.__mkBox(675,535,725,585,false);window.__A=B;return 1;};
  window.__st=function(){
    var A=window.__A;
    return {sleeping:!!(MW&&MW.engine&&MW.engine.enableSleeping),
            isSleep:A&&A.mb?!!A.mb.isSleeping:null,
            y:A?+A.y.toFixed(2):null,
            alive:A?(bodies.indexOf(A)>=0):null};};
  window.__killP=function(){if(window.__P&&!window.__P.dead)killBody(window.__P);return 1;};
  window.__wake=function(){
    var A=window.__A;
    if(A&&A.mb&&Matter.Sleeping)Matter.Sleeping.set(A.mb,false);
    return window.__st();};
  return 'sleep_probe_ready';}"""

s = Suite(viewport=(1400, 900), html=HTML)
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)
    pg.evaluate(TOOLS)
    pg.evaluate("()=>{ensureMatter();return 1;}")
    pg.evaluate("()=>window.__rig()")
    pg.evaluate("()=>window.__box()")
    pg.wait_for_timeout(2000)
    a = pg.evaluate("()=>window.__st()")
    print("落地后: ", a)
    pg.evaluate("()=>window.__killP()")
    pg.wait_for_timeout(2500)
    bb = pg.evaluate("()=>window.__st()")
    print("删掉平台后: ", bb)
    c = pg.evaluate("()=>window.__wake()")
    pg.wait_for_timeout(1800)
    d = pg.evaluate("()=>window.__st()")
    print("强制唤醒后: ", d)
    fell = (d["y"] is not None and bb["y"] is not None and (d["y"] - bb["y"]) >= 30)
    print("\n结论: enableSleeping=%s ｜ 删后 isSleeping=%s ｜ 唤醒后掉了=%s"
          % (a["sleeping"], bb["isSleep"], fell))
    print("⇒ " + ("假设成立：是 Matter 休眠，删支撑时没人唤醒" if fell
                  else "假设不成立（唤醒也没掉），另有原因"))
    s.chk("Z9 无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
