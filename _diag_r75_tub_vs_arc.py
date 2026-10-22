# -*- coding: utf-8 -*-
"""R75-B 诊断（只量不改）：凹槽 vs 圆弧，μ=0、e=0，四路对照。

  tub+fix / tub-nofix / arc+fix / arc-nofix
  目的：把「越滑越低」拆成两个可独立的量
        ① 求解器原始损耗（nofix 组）
        ② 补偿通道的覆盖效果（fix 组 − nofix 组）
  并记录：接触对数（是否多段同时接触）、每秒平均能量（与相位无关）、末端速率。

运行：D:/python3.12.1/python.exe _diag_r75_tub_vs_arc.py [index.html]
"""
import os, sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(TARGET).replace("\\", "/")

JS = r"""()=>{
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  if(typeof PHYS_MODE!=='undefined')PHYS_MODE='uni';

  function wipe(){for(var i=bodies.length-1;i>=0;i--){removeMatterBody(bodies[i]);bodies.splice(i,1);}}

  function run(geo,fix,secs){
    wipe();
    var host,o;
    if(geo==='tub'){
      o=shapeOutline('tub',380,330,1020,770);
      host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
    }else{
      o=shapeArcPts(700,400,340,340,-0.15,Math.PI+0.15);
      host=mkBoundary(o.pts,{shape:'arc',open:true,ell:o.ell});
    }
    applyParam(host,PARAM_DEFS.wfrict,0);
    host.fixed=true;Matter.Body.setStatic(host.mb,true);

    var s=shapeOutline('circle',0,0,68,68);
    var ball=mkBoundary(s.pts,{shape:'circle',rad:s.rad});
    applyParam(ball,PARAM_DEFS.wfrict,0);
    applyParam(ball,PARAM_DEFS.wbounc,0);

    var p;
    if(geo==='tub'){p=[497.5,396.9];}
    else{var a=170*Math.PI/180,R=340-(34+BND_INK+2);p=[700+Math.cos(a)*R,400+Math.sin(a)*R];}
    Matter.Body.setPosition(ball.mb,{x:p[0],y:p[1]});
    Matter.Body.setVelocity(ball.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);

    var ELZ=(typeof EL_Z!=='undefined')?EL_Z:[];
    perfectElasticMB();
    var inZ=ELZ.indexOf(ball.mb)>=0;

    var frames=Math.round(secs*60),E=[],nPairHist={},twoPlus=0;
    for(var f=0;f<frames;f++){
      for(var st=0;st<4;st++){
        var PRE={},EL=perfectElasticMB();
        if(fix&&(EL.length||ELZ.length))snapVelocities(PRE);
        Matter.Engine.update(MW.engine,1000/240);
        if(fix&&(EL.length||ELZ.length))elasticContactFix(PRE,EL);
      }
      refreshAllPairs();
      // 本帧小球的对数（多段同时接触 = 凹槽/弧的接缝效应）
      var pl=MW.engine.pairs.list,np=0;
      for(var q=0;q<pl.length;q++){
        var pr=pl[q];
        if((pr.bodyA===ball.mb||pr.bodyB===ball.mb)&&pr.isActive)np++;
      }
      nPairHist[np]=(nPairHist[np]||0)+1;
      if(np>=2)twoPlus++;
      if(f%30===0||f===frames-1){
        var b=ball.mb,v=b.velocity;
        var KE=0.5*b.mass*(v.x*v.x+v.y*v.y)+0.5*b.inertia*b.angularVelocity*b.angularVelocity;
        var PE=b.mass*(GRAV/1000)*(900-b.position.y);
        E.push({t:f/60,E:KE+PE,x:b.position.x,y:b.position.y,sp:Math.sqrt(v.x*v.x+v.y*v.y)});
      }
    }
    var means=[];
    for(var s2=0;s2<secs;s2++){
      var vals=[],sum=0,q2;
      for(q2=0;q2<E.length;q2++)if(Math.floor(E[q2].t)===s2)vals.push(E[q2].E);
      if(vals.length){for(q2=0;q2<vals.length;q2++)sum+=vals[q2];means.push(Math.round(sum/vals.length));}
    }
    return {geo:geo,fix:fix,inZ:inZ,nseg:host.pts?host.pts.length:0,
            means:means,drift:means.length>1?(means[means.length-1]-means[0])/Math.max(1,means[0]):0,
            twoPlusPct:+(100*twoPlus/frames).toFixed(1),
            pairHist:nPairHist,
            end:{x:Math.round(E[E.length-1].x),y:Math.round(E[E.length-1].y),sp:+E[E.length-1].sp.toFixed(2)}};
  }

  var out=[];
  out.push(run('tub',true,6));
  out.push(run('tub',false,6));
  out.push(run('arc',true,6));
  out.push(run('arc',false,6));
  requestAnimationFrame=oRAF;
  return out;
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(800)
    res = pg.evaluate(JS)
    print("%-10s %-6s %-5s %-6s  每秒平均能量                          drift    多接触占比  末端" % ("几何", "补偿", "inZ", "段数"))
    for r in res:
        print("%-10s %-6s %-5s %-6s  %-36s %+7.1f%%  %5.1f%%     %s" % (
            r["geo"], "on" if r["fix"] else "off", r["inZ"], r["nseg"],
            str(r["means"]), 100 * r["drift"], r["twoPlusPct"], r["end"]))
    print("\n接触对数直方图（帧数）:")
    for r in res:
        print("  %-4s %-4s %s" % (r["geo"], "on" if r["fix"] else "off", r["pairHist"]))
    print("\nPAGEERRORS:", errs)
    br.close()
