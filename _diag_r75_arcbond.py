# -*- coding: utf-8 -*-
"""_diag_r75_arcbond.py —— 只量不改：弧碗（μ=0）能量漂移随夹具参数的变化，找一个「真在碗里晃」的口径。"""
import sys
from _harness import Suite

JS = r"""(cfg)=>{
  var oRAF=requestAnimationFrame; requestAnimationFrame=function(){};
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(B.kind==='W'&&!B.dead){if(B.mb)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
    bodies=bodies.filter(function(x){return !x.dead;});
  }
  function run(c){
    wipe();
    var R=shapeArcPts(700,560,c.r,c.r,Math.PI/2-c.span,Math.PI/2+c.span);
    var H=mkBoundary(R.pts,{shape:'arc',closed:false,ell:R.ell});
    applyParam(H,PARAM_DEFS.wfrict,0);applyParam(H,PARAM_DEFS.wbounc,0);
    H.fixed=true;Matter.Body.setStatic(H.mb,true);
    // 碗底世界坐标 = (700, 560+r)；球放在底部 + xOff，抬 c.drop
    var bx=700+c.xoff, by=560+c.r-c.rad-c.drop;
    var o=shapeOutline('circle',bx-c.rad,by-c.rad,bx+c.rad,by+c.rad);
    var B=mkBoundary(o.pts,{shape:'circle',rad:o.rad,closed:true});
    applyParam(B,PARAM_DEFS.wfrict,0);applyParam(B,PARAM_DEFS.wbounc,0);
    Matter.Sleeping.set(B.mb,false);
    if(c.kick)Matter.Body.setVelocity(B.mb,{x:c.kick,y:0});
    perfectElasticMB();
    var E=[],frames=c.secs*60,f,q;
    for(f=0;f<frames;f++){
      for(q=0;q<4;q++){
        var PRE={},EL=perfectElasticMB();
        if(EL.length||EL_Z.length)snapVelocities(PRE);
        Matter.Engine.update(MW.engine,1000/240);
        if(EL.length||EL_Z.length)elasticContactFix(PRE,EL);
      }
      refreshAllPairs();
      if(f%15===0||f===frames-1){
        var b=B.mb,v=b.velocity;
        var KE=0.5*b.mass*(v.x*v.x+v.y*v.y)+0.5*b.inertia*b.angularVelocity*b.angularVelocity;
        E.push({t:f/60,E:KE+b.mass*(GRAV/1000)*(1400-b.position.y),y:b.position.y,x:b.position.x});
      }
    }
    var ns=Math.floor(frames/60),means=[];
    for(var s=0;s<ns;s++){
      var vals=[],sum=0;
      for(q=0;q<E.length;q++)if(Math.floor(E[q].t)===s)vals.push(E[q].E);
      if(vals.length){for(q=0;q<vals.length;q++)sum+=vals[q];means.push(sum/vals.length);}
    }
    var drift=means.length>=2?((means[ns-1]-means[0])/Math.max(1,means[0])):0;
    var ys=E.map(function(e){return e.y;});
    var xs=E.map(function(e){return e.x;});
    return {drift:drift,means:means.map(function(m){return Math.round(m);}),
            y:[Math.round(Math.min.apply(null,ys)),Math.round(Math.max.apply(null,ys))],
            x:[Math.round(Math.min.apply(null,xs)),Math.round(Math.max.apply(null,xs))]};
  }
  var out=[];
  for(var i=0;i<cfg.length;i++)out.push(run(cfg[i]));
  requestAnimationFrame=oRAF;
  return out;
}"""


def main():
    cfgs = []
    for span in (0.85, 1.15):
        for drop, xoff, kick in ((30, 0, 0), (20, 60, 0), (20, 80, 0), (60, 60, 0), (10, 60, 3.0)):
            cfgs.append({"span": span, "r": 140, "rad": 20, "drop": drop, "xoff": xoff,
                         "kick": kick, "secs": 6})
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        res = pg.evaluate(JS, cfgs)
        print("span  drop xoff kick | 漂移     y范围            x范围           means")
        for c, r in zip(cfgs, res):
            print("%4.2f  %4d %4d %4.1f | %+6.1f%%  %-15s %-15s %s"
                  % (c["span"], c["drop"], c["xoff"], c["kick"], 100 * r["drift"],
                     str(r["y"]), str(r["x"]), r["means"]))
        print("\npageerrors:", s.pageerrors[:3])
        print("R75_ARCBOND_DONE")


if __name__ == "__main__":
    sys.exit(main())
