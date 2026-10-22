# -*- coding: utf-8 -*-
"""_dbg_r111_roll.py —— 滚动「某阶段必然速度骤减」：逐帧记 x/y/v/ω，找骤减那一刻发生了什么。

用户：「滚动还是那样啊，就是在一个阶段必然速度骤减」。
上一轮已排除：撞画布边界（球在长器件上、行程够）。本脚本直接**逐帧看位置**。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"

TOOLS = r"""()=>{
  window.__mkBall=function(cx,cy,r){
    var pts=[],n=24,i;
    for(i=0;i<n;i++){var a=i/n*6.2831853;pts.push([cx+Math.cos(a)*r,cy+Math.sin(a)*r]);}
    return mkBoundary(pts,{shape:'circle',rad:r,closed:true});};
  window.__run=function(len){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();GRAV=2600;
    var G=placeDevice('ground',700,600);
    applyParam(G,PARAM_DEFS.gndlen,len||1600);
    var cy=591-9-18-5;
    var S=window.__mkBall(200,cy,18);window.__S=S;
    Matter.Sleeping.set(S.mb,false);
    Matter.Body.setVelocity(S.mb,{x:600/60,y:0});
    Matter.Body.setAngularVelocity(S.mb,(600/18)/60);
    window.__rec=[];window.__go=true;
    var _sm=stepMatter;
    stepMatter=function(dt){
      var r=_sm.apply(null,arguments);
      if(window.__go&&window.__S&&!window.__S.dead){
        var mb=window.__S.mb;
        window.__rec.push([+performance.now().toFixed(0),
          +window.__S.x.toFixed(1),+window.__S.y.toFixed(1),
          +(mb.velocity.x*60).toFixed(1),+(mb.angularVelocity*60).toFixed(2),
          mb.isSleeping?1:0]);
      }
      return r;};
    return {ok:!!S,dev:!!G,len:len||1600,cy:cy};};
  window.__stop=function(){window.__go=false;return (window.__rec||[]).length;};
  window.__rec2=function(){var R=window.__rec||[];var o=[];
    for(var i=0;i<R.length;i++)o.push(R[i]);return o;};
  return 'roll_dbg_ready';}"""

s = Suite(viewport=(1400, 900), html=HTML)
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)
    pg.evaluate(TOOLS)
    pg.evaluate("()=>{ensureMatter();return 1;}")
    print("夹具:", pg.evaluate("()=>window.__run(1600)"))
    pg.wait_for_timeout(3000)
    n = pg.evaluate("()=>window.__stop()")
    rec = pg.evaluate("()=>window.__rec2()")
    print("记录 %d 帧\n" % n)
    print("  t(ms)   x      y     vx      \u03c9     \u7761?")
    prev = None
    for row in rec:
        v = row[3]
        mark = ""
        if prev is not None and prev > 5 and v < prev * 0.75:
            mark = "   <== \u9aa4\u51cf %.0f\u2192%.0f" % (prev, v)
        prev = v
        if mark or row[0] % 200 < 20:
            print("  %6d %7.1f %7.1f %7.1f %7.2f   %d%s" % tuple(row + [mark]))
    s.chk("Z9 无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
