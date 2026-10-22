# -*- coding: utf-8 -*-
"""R75-B 诊断 3：球心到 host 各段的最近距离 —— 确认球到底压在哪一段上。

运行：D:/python3.12.1/python.exe _diag_r75_nearest.py [index.html]
"""
import os, sys, json
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(TARGET).replace("\\", "/")

JS = r"""()=>{
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  if(typeof PHYS_MODE!=='undefined')PHYS_MODE='uni';
  function wipe(){for(var i=bodies.length-1;i>=0;i--){removeMatterBody(bodies[i]);bodies.splice(i,1);}}
  function segDist(px,py,ax,ay,bx,by){
    var dx=bx-ax,dy=by-ay,L2=dx*dx+dy*dy,t=0;
    if(L2>1e-9){t=((px-ax)*dx+(py-ay)*dy)/L2;t=t<0?0:(t>1?1:t);}
    return Math.hypot(px-(ax+t*dx),py-(ay+t*dy));
  }
  function run(fix){
    wipe();
    var o=shapeOutline('tub',380,330,1020,770);
    var host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
    applyParam(host,PARAM_DEFS.wfrict,0);
    host.fixed=true;Matter.Body.setStatic(host.mb,true);
    var s=shapeOutline('circle',0,0,68,68);
    var ball=mkBoundary(s.pts,{shape:'circle',rad:s.rad});
    applyParam(ball,PARAM_DEFS.wfrict,0);
    applyParam(ball,PARAM_DEFS.wbounc,0);
    Matter.Body.setPosition(ball.mb,{x:497.5,y:396.9});
    Matter.Body.setVelocity(ball.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);
    var ELZ=(typeof EL_Z!=='undefined')?EL_Z:[];
    perfectElasticMB();
    var wp=host.pts,m=wp.length,rows=[];
    var bbox={x0:1e9,y0:1e9,x1:-1e9,y1:-1e9};
    for(var i=0;i<m;i++){var q=wp[i];
      if(q[0]<bbox.x0)bbox.x0=q[0];if(q[0]>bbox.x1)bbox.x1=q[0];
      if(q[1]<bbox.y0)bbox.y0=q[1];if(q[1]>bbox.y1)bbox.y1=q[1];}
    var midSeg=-1,best=1e9;
    for(var i2=0;i2<m;i2++){
      var a=wp[i2],c=wp[(i2+1)%m];
      var d=segDist(700,605,a[0],a[1],c[0],c[1]);
      if(d<best){best=d;midSeg=i2;}
    }
    for(var f=0;f<240;f++){
      for(var st=0;st<4;st++){
        var PRE={},EL=perfectElasticMB();
        if(fix&&(EL.length||ELZ.length))snapVelocities(PRE);
        Matter.Engine.update(MW.engine,1000/240);
        if(fix&&(EL.length||ELZ.length))elasticContactFix(PRE,EL);
      }
      refreshAllPairs();
      if(f%15===0){
        var b=ball.mb,v=b.velocity;
        var md=1e9,mi=-1;
        for(var j=0;j<m;j++){
          var a2=wp[j],c2=wp[(j+1)%m];
          var d2=segDist(b.position.x,b.position.y,a2[0],a2[1],c2[0],c2[1]);
          if(d2<md){md=d2;mi=j;}
        }
        rows.push({t:+(f/60).toFixed(2),x:Math.round(b.position.x),y:Math.round(b.position.y),
                   sp:+Math.hypot(v.x,v.y).toFixed(2),near:+md.toFixed(1),is:mi});
      }
    }
    return {fix:fix,rows:rows,
            meta:{npts:m,bbox:bbox,ballR:ball.mb.circleRadius,
                  segAtBottom:midSeg,distToBottomSeg:+best.toFixed(1),
                  ptsHead:wp.slice(0,4),ptsBottom:wp.slice(22,25)}};
  }
  var out=[run(true),run(false)];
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
        print("=== fix=%s meta=%s" % (r["fix"], json.dumps(r["meta"])))
        print("    t     x     y    sp  最近段距离 段号")
        for q in r["rows"]:
            print("  %4.1f %5d %5d %6.2f   %6.1f     %d" % (q["t"], q["x"], q["y"], q["sp"], q["near"], q["is"]))
    print("\nPAGEERRORS:", errs)
    br.close()
