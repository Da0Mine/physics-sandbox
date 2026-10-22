# -*- coding: utf-8 -*-
"""R82-C 诊断：解析「环 vs 圆」分支在同一**子步**内会产生几条接触？——只打印，不改产品。

假设（待测）：Detector 对环的每个 part 分别调用 Collision.collides(part, ball)，
而本支的几何量全部由**环心**决定 ⇒ 每根与球 AABB 相交的 part 都算出**同一份**接触
（同法线、同 depth、同支撑点）⇒ 一个子步内产生 2~3 条**重复**接触 ⇒ 冲量被放大 2~3 倍。
若假设成立，就能解释 _probe_r82 的 C1/C2：带速度的球被过强的法向冲量推穿薄壁。

量什么：
  · 每子步的接触条数分布（众数/最大）
  · 每子步涉及的**不同 part id** 数（= 重复度的直接证据：条数 > 不同 part 数 ⇒ 有重复）
  · 各条接触的 depth/normal 是否逐位相同（重复的签名）
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var cx=cfg.cx,cy=cfg.cy,rad=cfg.rad;
  var o=shapeOutline('ring',cx-rad,cy-rad,cx+rad,cy+rad);
  var ring=mkBoundary(o.pts,{shape:'ring',rad:o.rad,closed:true});
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);
  var IN=rad-BND_INK,rb=cfg.rb,rbCol=rb+BND_INK;
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,cy+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  var a0=(cfg.a0||240)*Math.PI/180;
  Matter.Body.setPosition(ball.mb,{x:cx+Math.cos(a0)*(IN-rbCol),y:cy+Math.sin(a0)*(IN-rbCol)},false);
  Matter.Body.setVelocity(ball.mb,{x:cfg.vx||0,y:cfg.vy||0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  refreshAllPairs();

  // 逐子步统计：包一层 Collision.collides 记录本子步内的接触，再包 Engine.update 归零
  window.__d={per:[],parts:[],keys:[],curN:0,curParts:[],curKeys:[]};
  window.__colOrig=Matter.Collision.collides;
  var orig=window.__colOrig;
  Matter.Collision.collides=function(bA,bB,pairs){
    var c=orig(bA,bB,pairs);
    if(c&&c.collided&&c._ringX){
      window.__d.curN++;
      var rp=(bA&&bA._ringOut>0)?bA:bB;
      window.__d.curParts.push(rp.id);
      window.__d.curKeys.push(Math.round(c.depth*1e6)/1e6+'|'+
                              Math.round(c.normal.x*1e6)/1e6+'|'+
                              Math.round(c.supports[0].x*100)/100+','+
                              Math.round(c.supports[0].y*100)/100);
    }
    return c;
  };
  var upd=Matter.Engine.update;
  Matter.Engine.update=function(E,dt){
    window.__d.curN=0;window.__d.curParts=[];window.__d.curKeys=[];
    var r=upd(E,dt);
    // 环的解析接触也可能来自 stepPhysics 的额外子步；每个 update 记一笔
    var P=window.__d.curParts.slice();P.sort();
    var uniq=[];for(var i=0;i<P.length;i++)if(i===0||P[i]!==P[i-1])uniq.push(P[i]);
    var K=window.__d.curKeys;
    var kset={};for(var j=0;j<K.length;j++)kset[K[j]]=1;
    window.__d.per.push(window.__d.curN);
    window.__d.parts.push(uniq.length);
    window.__d.keys.push(Object.keys(kset).length);
    return r;
  };
  window.__g={ring:ring,ball:ball,cx:cx,cy:cy,IN:IN,rbCol:rbCol,rad:rad};
  return {rad:rad,IN:IN,rbCol:rbCol,ringParts:ring.mb.parts.length};
}"""

READ = r"""()=>{
  Matter.Engine.update=window.__updOrig||Matter.Engine.update;
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  var d=window.__d,per=d.per,pt=d.parts,kd=d.keys;
  function hist(A){var h={};for(var i=0;i<A.length;i++)h[A[i]]=(h[A[i]]||0)+1;return h;}
  var withC=0;for(var i=0;i<per.length;i++)if(per[i]>0)withC++;
  var dup=0;for(i=0;i<per.length;i++)if(per[i]>kd[i])dup++;
  var g=window.__g,b=g.ball.mb;
  return {n:per.length,touchSteps:withC,perHist:hist(per),partHist:hist(pt),keyHist:hist(kd),
          dupSteps:dup,
          example:d.keys.length?d.keys.slice(0,6):[],
          endD:Math.round(Math.hypot(b.position.x-g.cx,b.position.y-g.cy)*100)/100};
}"""

with Suite() as s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(700)
    pg.evaluate("()=>{window.__updOrig=Matter.Engine.update;}")
    st = pg.evaluate(FIX, {"cx": 700, "cy": 360, "rad": 80.0, "rb": 20.0, "a0": 240,
                           "vx": 600, "vy": 0})
    print("夹具:", st)
    pg.wait_for_timeout(2500)
    r = pg.evaluate(READ)
    print("\n子步总数 %d，其中有解析接触的 %d 步" % (r["n"], r["touchSteps"]))
    print("每子步接触**条数**分布 :", dict(sorted(r["perHist"].items(), key=lambda x: int(x[0]))))
    print("每子步涉及**不同 part 数**分布:", dict(sorted(r["partHist"].items(), key=lambda x: int(x[0]))))
    print("每子步**不同几何**（depth|normal|support）数分布:", dict(sorted(r["keyHist"].items(), key=lambda x: int(x[0]))))
    print("⇒ 条数 > 不同几何数 的子步数 = %d（>0 即证明存在重复接触）" % r["dupSteps"])
    print("末态球心距 = %.2f（贴壁应为 %.2f）" % (r["endD"], st["IN"] - st["rbCol"]))
    print("PAGEERRORS:", s.pageerrors[:3])
