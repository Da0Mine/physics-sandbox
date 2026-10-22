# -*- coding: utf-8 -*-
"""R75-B 诊断 2：只要轨迹。看清「球到底有没有在滚」——先量后改。

运行：D:/python3.12.1/python.exe _diag_r75_traj.py [index.html]
"""
import os, sys, json
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(TARGET).replace("\\", "/")

JS = r"""()=>{
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  if(typeof PHYS_MODE!=='undefined')PHYS_MODE='uni';
  function wipe(){for(var i=bodies.length-1;i>=0;i--){removeMatterBody(bodies[i]);bodies.splice(i,1);}}

  function traj(geo,fix){
    wipe();
    var host,o,AC=null;
    if(geo==='tub'){
      o=shapeOutline('tub',380,330,1020,770);
      host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
      AC={cx:700,cy:330,r:Math.min(440*0.92,640*0.43)};
    }else{
      o=shapeArcPts(700,400,340,340,0,Math.PI);
      host=mkBoundary(o.pts,{shape:'arc',open:true,ell:o.ell});
      AC={cx:700,cy:400,r:340};
    }
    applyParam(host,PARAM_DEFS.wfrict,0);
    host.fixed=true;Matter.Body.setStatic(host.mb,true);

    var s=shapeOutline('circle',0,0,68,68);
    var ball=mkBoundary(s.pts,{shape:'circle',rad:s.rad});
    applyParam(ball,PARAM_DEFS.wfrict,0);
    applyParam(ball,PARAM_DEFS.wbounc,0);

    var p;
    if(geo==='tub'){p=[497.5,396.9];}
    else{p=[700-299.1,400+52.7];}
    Matter.Body.setPosition(ball.mb,{x:p[0],y:p[1]});
    Matter.Body.setVelocity(ball.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);

    var ELZ=(typeof EL_Z!=='undefined')?EL_Z:[];
    perfectElasticMB();
    var rows=[];
    for(var f=0;f<360;f++){
      for(var st=0;st<4;st++){
        var PRE={},EL=perfectElasticMB();
        if(fix&&(EL.length||ELZ.length))snapVelocities(PRE);
        Matter.Engine.update(MW.engine,1000/240);
        if(fix&&(EL.length||ELZ.length))elasticContactFix(PRE,EL);
      }
      refreshAllPairs();
      if(f%30===0){
        var b=ball.mb,v=b.velocity;
        var pl=MW.engine.pairs.list,np=0;
        for(var q=0;q<pl.length;q++){var pr=pl[q];
          if((pr.bodyA===b||pr.bodyB===b)&&pr.isActive)np++;}
        var dArc=Math.hypot(b.position.x-AC.cx,b.position.y-AC.cy);
        rows.push({t:+(f/60).toFixed(2),x:Math.round(b.position.x),y:Math.round(b.position.y),
                   sp:+Math.hypot(v.x,v.y).toFixed(2),np:np,sleep:b.isSleeping?1:0,
                   dArc:Math.round(dArc),w:+(b.angularVelocity||0).toFixed(3)});
      }
    }
    return {geo:geo,fix:fix,rows:rows,
            meta:{mass:+ball.mb.mass.toFixed(3),hasG:!!ball.hasG,GRAV:GRAV,
                  gy:MW.engine.gravity.y,inertia:+ball.mb.inertia.toFixed(2),
                  arcR:Math.round(AC.r),nbodies:bodies.length,
                  hostParts:host.mb.parts?host.mb.parts.length:1}};
  }
  var out=[traj('tub',true),traj('arc',true),traj('tub',false)];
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
    for r in res:
        print("=== %s fix=%s  meta=%s" % (r["geo"], r["fix"], json.dumps(r["meta"])))
        print("   t     x     y    sp   np  sleep  dArc     w")
        for q in r["rows"]:
            print("  %4.1f %5d %5d %6.2f  %2d   %d   %5d  %6.3f" % (
                q["t"], q["x"], q["y"], q["sp"], q["np"], q["sleep"], q["dArc"], q["w"]))
    print("\nPAGEERRORS:", errs)
    br.close()
