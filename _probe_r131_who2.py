# -*- coding: utf-8 -*-
# _probe_r131_who2.py —— 抓「到底是谁在改摆锤的 ω」。
#   前提（本轮已实证）：
#     · 无接触（_diag_r131c9：156 帧全部 no-contact）却每帧 ω 都在变；
#     · Matter 的 setAngle/setPosition（两参）是纯瞬移，不改 ω（_probe_r131_setangle/comp）；
#     · 位置相位完全不转宿主（M11）ω 仍在涨 ⇒ 位置相位不是源头；
#     · 弹簧那路的力矩在 springForceOn（2679），但本夹具是**杆**（kind T），不走那条。
#   做法：包住 Matter.Body.setAngularVelocity，记录每次调用的 Δω 与调用栈（前 4 帧），
#         跑自转泵臂 120 帧，按「调用点」聚合 Δω 的代数和 ⇒ 谁在注入一目了然。
# 用法：python _probe_r131_who2.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode;
  var g=placeDevice('ground',700,1400);
  var R=55, L=cfg.len||110;
  var ap=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;ap.push([600+Math.cos(a)*R*1.42,300+Math.sin(a)*R*1.42]);}
  var A=mkBoundary(ap,{shape:'poly',closed:true});
  A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var PX=600+L*Math.sin(0.5), PY=300+R+L*Math.cos(0.5);
  var pts=[];for(k=0;k<17;k++){var t=k/16;
    pts.push([PX-60+120*t+Math.sin(t*6.2832*2)*8, PY+12+Math.cos(t*6.2832*2)*3]);}
  var B=mkBoundary(pts,{closed:false});
  var rod=makeRod((600+PX)/2,(300+R+PY)/2);
  rodPlaceEnds(rod,600,300+R,PX,PY,true);
  rodTryAnchor(rod);
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setAngularVelocity(B.mb,cfg.spin/60);

  // ---- 包装 setAngularVelocity ----
  var LOG=[];
  var orig=Matter.Body.setAngularVelocity;
  Matter.Body.setAngularVelocity=function(mb,v){
    if(mb===B.mb){
      var d=(v-(mb.angularVelocity||0))*60;
      var st='';
      try{var e=new Error();var lines=(e.stack||'').split('\n');
        st=lines.slice(2,5).map(function(s){return s.trim().slice(0,60);}).join(' | ');}catch(err){st='?';}
      LOG.push({d:+d.toFixed(4),st:st});
    }
    return orig.apply(this,arguments);
  };
  window.__LOG=LOG; window.__B=B;
  for(var i=0;i<(cfg.frames||120);i++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);stepGravity(1/60);stepField(1/60);
  }
  Matter.Body.setAngularVelocity=orig;
  return {omEnd:+(B.mb.angularVelocity*60).toFixed(2)};
}"""

READ = r"""()=>{var L=window.__LOG,agg={};
  var sum=0;
  for(var i=0;i<L.length;i++){var k=L[i].st||'(none)';
    if(!agg[k])agg[k]={n:0,sum:0,maxAbs:0};
    agg[k].n++;agg[k].sum+=L[i].d;agg[k].maxAbs=Math.max(agg[k].maxAbs,Math.abs(L[i].d));
    sum+=L[i].d;}
  var out=[];for(var k in agg)out.push({st:k,n:agg[k].n,sum:+agg[k].sum.toFixed(2),maxAbs:+agg[k].maxAbs.toFixed(3)});
  out.sort(function(a,b){return Math.abs(b.sum)-Math.abs(a.sum);});
  return {n:L.length,net:+sum.toFixed(2),agg:out.slice(0,12)};}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(600)
    r = pg.evaluate(JS, {"mode": "uni", "len": 110, "spin": 3.5, "frames": 120})
    d = pg.evaluate(READ, {})
    print("ω 末值=%s ；被显式改写次数=%d ；Δω 代数和=%s rad/s" % (r["omEnd"], d["n"], d["net"]))
    print("按调用点聚合（Δω 代数和 / 次数 / 单次最大）：")
    for e in d["agg"]:
        print("   sum %+8.2f  n=%4d  max|Δω|=%6.3f   %s" % (e["sum"], e["n"], e["maxAbs"], e["st"][:110]))
    br.close()
print("DONE")
