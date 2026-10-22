# -*- coding: utf-8 -*-
"""R82-b 微探针：Matter 0.20 的 Detector 传给 Collision.collides 的是复合体的 root 还是 part？
以及：环形几何能否直接复用 bndSegs/segCompound（即 B.pts 取中线 48 边形）。
只打印，不改产品。
"""
from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  ensureMatter();
  // 18 个矩形的复合体（模拟环）
  var parts=[];
  for(var i=0;i<18;i++){var a=i/18*6.2832;
    parts.push(Matter.Bodies.rectangle(700+Math.cos(a)*70,430+Math.sin(a)*70,14,4.6,{angle:a+Math.PI/2}));}
  var comp=Matter.Body.create({parts:parts});
  Matter.Composite.add(MW.wLayer,comp);
  var all=Matter.Composite.allBodies(MW.engine.world);
  var nRoot=0,nPart=0,i2;
  for(i2=0;i2<all.length;i2++){ if(all[i2]===comp)nRoot++; else if(all[i2].parent===comp)nPart++; }
  return {allBodies:all.length, rootPresent:nRoot, partsPresent:nPart,
          compParts:(comp.parts||[]).length, compPos:[comp.position.x,comp.position.y]};
}"""

# 用真实 body 走 bndSegs：把 B.pts 设成中线圆，看 bndSegs 产出的段几何
SETUP2 = r"""()=>{
  ensureMatter();
  var rad=70, N=48, cx=900, cy=430;
  var B=BODY(cx,cy);
  B.kind='W'; B.wshape='ring'; B.rad=rad; B.closed=true;
  B.pts=[];
  for(var i=0;i<N;i++){var a=i/N*6.2832;B.pts.push([Math.cos(a)*rad,Math.sin(a)*rad]);}
  B.bndM=2*Math.PI*rad; B.bndI=B.bndM*rad*rad;
  B.hw=rad; B.hh=rad; B.mass=1; B.bounc=0; B.vx=0;B.vy=0; B.pop=1;
  var sg=bndSegs(B);
  var Ls=sg.map(function(s){return s.hw*2;});
  var hs=sg.map(function(s){return s.hh*2;});
  var rmid=sg.map(function(s){return Math.hypot(s.x-cx,s.y-cy);});
  return {segN:sg.length, hw2min:Math.min.apply(null,Ls), hw2max:Math.max.apply(null,Ls),
          hh2min:Math.min.apply(null,hs), hh2max:Math.max.apply(null,hs),
          rmidMin:Math.min.apply(null,rmid), rmidMax:Math.max.apply(null,rmid),
          BND_INK:BND_INK, PEN_HW:PEN_HW,
          bndM:B.bndM, bndI:B.bndI,
          expectSeg:2*rad*Math.sin(Math.PI/N)};
}"""

with Suite() as s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(600)
    r = pg.evaluate(SETUP)
    print("A  Detector 的 body 列表构成：", r)
    print("   ⇒ 传给 collides 的是 %s" % ("**root**（part 不在列表里）" if r["partsPresent"] == 0 else "**part**"))
    r2 = pg.evaluate(SETUP2)
    print("\nB  复用 bndSegs 做环：", r2)
    print("   ⇒ 段长 %.3f（理论 %.3f）、厚 %.3f（理论 2·BND_INK=%.3f）、中线半径 %.3f~%.3f"
          % (r2["hw2min"], r2["expectSeg"], r2["hh2max"], 2 * r2["BND_INK"],
             r2["rmidMin"], r2["rmidMax"]))
    print("PAGEERRORS:", s.pageerrors[:3])
