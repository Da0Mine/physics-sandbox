# -*- coding: utf-8 -*-
"""_diag_z_vgroove.py —— 用户截图场景：球卡在两块斜的「地面器件」形成的 V 里，
给一个沿斜面的初速，看它会不会停下来。

用法：python _diag_z_vgroove.py [html]
读数：前 1.5s 与末 1.5s 的**位移振幅**；末段/前段 < 0.5 视为已衰减。
"""
import json
import sys

from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); ensureMatter(); TIME_SCALE=1; GRAV=2600;
  var cx=700, cy=430, R=40;
  function board(ang,off){
    var L=150,T=8;
    var c=Math.cos(ang),s=Math.sin(ang);
    var px=cx+off*Math.cos(ang+Math.PI/2), py=cy+off*Math.sin(ang+Math.PI/2);
    var wp=[[-L,-T],[L,-T],[L,T],[-L,T]].map(function(q){
      return [px+q[0]*c-q[1]*s, py+q[0]*s+q[1]*c];});
    var b=mkBoundary(wp,{closed:true,shape:'poly'});
    b.x=px;b.y=py;
    if(b.mb){Matter.Body.setPosition(b.mb,{x:px,y:py});Matter.Body.setAngle(b.mb,0);}
    b.fixed=true; if(b.mb)Matter.Body.setStatic(b.mb,true);
    b.wFrict=0.08; b.wBounc=0;
    if(typeof applyWFrict==='function')applyWFrict(b,0.08);
    if(typeof applyWBounc==='function')applyWBounc(b);
    return b;
  }
  /* 左板 +45°、右板 −45°，交叉点在球下方（V 形），板面向内 */
  var A=board( Math.PI/4, -R*1.42), Bb=board(-Math.PI/4, R*1.42);
  var ball=mkBoundary([[cx,cy-R],[cx+R,cy],[cx,cy+R],[cx-R,cy]],
                      {closed:true,shape:'circle',rad:R});
  ball.x=cx;ball.y=cy;
  if(ball.mb){Matter.Body.setPosition(ball.mb,{x:cx,y:cy});
              Matter.Body.setAngle(ball.mb,0);
              Matter.Body.setVelocity(ball.mb,{x:(60*Math.cos(Math.PI/4))/60,y:(60*Math.sin(Math.PI/4))/60});
              Matter.Body.setAngularVelocity(ball.mb,0.9/60);
              Matter.Sleeping.set(ball.mb,false);}
  ball.wFrict=0.08; ball.wBounc=0;
  if(typeof applyWFrict==='function')applyWFrict(ball,0.08);
  if(typeof applyWBounc==='function')applyWBounc(ball);
  window.__V={ball:ball,ys:[],xs:[]};
  return {ball:[+ball.x.toFixed(1),+ball.y.toFixed(1)],mu:wEffMu(ball),
          rf:+ball.mb.restitution.toFixed(2),n:bodies.length};
}"""

READ = r"""()=>{var B=window.__V.ball;
  return {x:+B.mb.position.x.toFixed(2),y:+B.mb.position.y.toFixed(2),
          om:+((B.mb.angularVelocity||0)*60).toFixed(2),sleep:!!B.mb.isSleeping};}"""

s = Suite(viewport=(1400, 900))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    st = pg.evaluate(SETUP)
    print("产品=%s  %s" % (HTML, json.dumps(st, ensure_ascii=False)))
    rows = []
    for k in range(200):          # 4s
        rows.append(pg.evaluate(READ))
        pg.wait_for_timeout(20)
    a = rows[10:85]; b = rows[-75:]
    def amp(seg, key):
        v = [r[key] for r in seg]
        return max(v) - min(v)
    print("  前段 x/y 幅 %.2f / %.2f   →   末段 %.2f / %.2f"
          % (amp(a, "x"), amp(a, "y"), amp(b, "x"), amp(b, "y")))
    print("  末态 %s" % json.dumps(rows[-1], ensure_ascii=False))
    ok = amp(b, "x") < amp(a, "x") * 0.5
    print("  结论：%s" % ("✅ 会停下" if ok else "❌ 仍在永动"))
    print("PAGEERRORS:", s.pageerrors[:3])
