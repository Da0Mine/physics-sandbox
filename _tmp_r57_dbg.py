# -*- coding: utf-8 -*-
"""只读诊断：把 _verify_r57.py 的夹具原样复现，打印 t4a 尾部 20 帧看它为什么不静止。"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width":1400,"height":900})
    pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate("()=>{clearAll();GRAV=0;return 1;}")
    pg.evaluate("""()=>{
      var pts=[];for(var i=0;i<=7;i++)pts.push([200+i*20,200]);
      var W=mkBoundary(pts,{shape:'poly',closed:false});
      W.fixed=true;if(W.mb)Matter.Body.setStatic(W.mb,true);
      window.__WALL=W;
      window.__SP=makeSpring(300,200,500,200);
      var sq=[[460,215],[540,215],[540,295],[460,295]];
      var H=mkBoundary(sq,{shape:'poly',closed:true});H.mass=1;window.__HOST=H;
      return 1;}""")
    pg.wait_for_timeout(150)
    pg.evaluate("""()=>{
      var S=window.__SP,H=window.__HOST;
      H.x=S.e1.x;H.y=S.e1.y+8.5;H.vx=0;H.vy=0;
      if(H.mb){Matter.Body.setPosition(H.mb,{x:H.x,y:H.y});
               Matter.Body.setVelocity(H.mb,{x:0,y:0});Matter.Sleeping.set(H.mb,false);}
      S.anc[1]={B:H};springAnchorOffset(S,1);springSyncEnds(S);
      window.__L0=S.len;
      window.__T=[];var t0=performance.now();
      (function tk(){window.__T.push([+performance.now().toFixed(1),+S.cur.toFixed(2),+H.x.toFixed(3)]);
        if(performance.now()-t0<2800)requestAnimationFrame(tk);})();return 1;}""")
    pg.wait_for_timeout(2900)
    T = pg.evaluate("()=>window.__T") or []
    L0 = pg.evaluate("()=>window.__L0")
    b.close()
print("L0 =", L0, " 帧数 =", len(T))
print("尾部 20 帧 (t, cur, H.x):")
for r in T[-20:]:
    print("   %8.1f  cur=%6.2f  x=%8.3f  dx=%+.4f" % (r[0], r[1], r[2], r[2]-T[-20][2]))
xs=[r[2] for r in T]; print("全程 x: min %.2f max %.2f  极差 %.2f" % (min(xs),max(xs),max(xs)-min(xs)))
cs=[r[1] for r in T]; print("全程 cur: min %.2f max %.2f" % (min(cs),max(cs)))
