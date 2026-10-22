# -*- coding: utf-8 -*-
"""独立验「原长无净力」——不劫持 f，用**能量守恒**：原长的弹簧不该给宿主做功。
做法：把宿主从 e1 正下方挂好（锚偏移≈0），GRAV=0，静置 1.5s，
量宿主质心位移净变化 + 速度量级。有净力 ⇒ 质点会被持续推动，速度单调涨。
无净力 ⇒ 只受阻尼 ⇒ 摆动衰减，速度单调降。"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")
print("基线:", BASE)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width":1400,"height":900})
    pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate("""()=>{
      clearAll(); GRAV=0;
      var pts=[];for(var i=0;i<=7;i++)pts.push([200+i*20,200]);
      var W=mkBoundary(pts,{shape:'poly',closed:false});
      W.fixed=true; if(W.mb)Matter.Body.setStatic(W.mb,true);
      var S=makeSpring(300,200,500,200);
      var sq=[[460,215],[540,215],[540,295],[460,295]];
      var H=mkBoundary(sq,{shape:'poly',closed:true}); H.mass=1;
      window.__S=S; window.__H=H;
      return 1; }""")
    pg.wait_for_timeout(200)
    pg.evaluate("""()=>{var S=window.__S,H=window.__H;
      H.x=S.e1.x;H.y=S.e1.y+8.5;H.vx=0;H.vy=0;
      if(H.mb){Matter.Body.setPosition(H.mb,{x:H.x,y:H.y});
               Matter.Body.setVelocity(H.mb,{x:0,y:0});Matter.Sleeping.set(H.mb,false);}
      S.anc[1]={B:H};springAnchorOffset(S,1);springSyncEnds(S);
      window.__L0=S.len;
      window.__E=[]; var t0=performance.now();
      (function tk(){ var v=H.mb?H.mb.speed:0;
        window.__E.push([+performance.now().toFixed(0),+H.x.toFixed(3),+v.toFixed(3),+S.cur.toFixed(2)]);
        if(performance.now()-t0<2500)requestAnimationFrame(tk); })(); return 1; }""")
    pg.wait_for_timeout(2700)
    E = pg.evaluate("()=>window.__E") or []
    L0 = pg.evaluate("()=>window.__L0")
    b.close()
n = len(E)
if n < 10:
    print("样本太少", n); sys.exit(1)
# 取**后半段**（前半段是挂上去的瞬态，cur 摆动大，不算原长窗口）
tail = [r for r in E[n//2:] if abs(r[3]-L0) <= 1.0]
print("总帧 %d，后半段 %d 帧，其中 |cur-L0|<=1 的 %d 帧" % (n, n-n//2, len(tail)))
if len(tail) < 5:
    print("原长窗口不足，改用后半段全部帧看速度趋势")
    tail = E[n//2:]
sp = [r[2] for r in tail]
xs = [r[1] for r in tail]
print("窗口内  速度: 首 %.3f 末 %.3f  max %.3f" % (sp[0], sp[-1], max(sp)))
print("窗口内  宿主 x: 首 %.2f 末 %.2f  极差 %.2f" % (xs[0], xs[-1], max(xs)-min(xs)))
print("速度趋势: %s" % ("衰减(好)" if sp[-1] <= sp[0]*1.05 else "增长(坏!)"))
