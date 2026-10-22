# -*- coding: utf-8 -*-
# _diag_r130r.py —— R130e 自由摆夹具（最纯钟摆动力学测试，不含拖拽）
# 场景：A 圆(600,300) 抓住不动；B 圆放斜 30° 位置、杆 110 连内侧表面；松手自由摆 4.5s。
# 理论：GRAV=2600、摆长(B质心绕A锚点)=155px ⇒ T≈1.54s、无阻尼 off 应 +77→0→−77 震荡。
# 判据：off 过零反号（min<0）= 有摆动回复力；单调蠕到 0 / 冻结 = 钟摆动力学缺失。
# 用法：python _diag_r130r.py [html路径]
import os, sys, math
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 斜 30°：A 锚点(600,345)=A 质心+45 下表面；杆 110 沿 30°；B 质心=端1+45 沿杆向外
S30 = math.sin(math.radians(30)); C30 = math.cos(math.radians(30))
E1X = 600 + 110*S30; E1Y = 345 + 110*C30
BCX = E1X + 45*S30;  BCY = E1Y + 45*C30

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,920);          // 地面放很低，纯悬空摆
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([600+Math.cos(a)*45,300+Math.sin(a)*45]);}
  var A=mkBoundary(ap,{shape:'circle',rad:45,closed:true});
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([%BCX%+Math.cos(a)*45,%BCY%+Math.sin(a)*45]);}
  var B=mkBoundary(bp,{shape:'circle',rad:45,closed:true});
  var rod=makeRod(627,390);
  rodPlaceEnds(rod,600,345,%E1X%,%E1Y%,true);   // 斜 30° 内侧表面点，len=110
  rodTryAnchor(rod);
  Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(B.mb,false);
  window.__A=A;window.__B=B;window.__rod=rod;
  return {ok:1,len:rod.len,a0:rod.anc[0]&&rod.anc[0].B===A,a1:rod.anc[1]&&rod.anc[1].B===B};
}""".replace("%BCX%", repr(BCX)).replace("%BCY%", repr(BCY)).replace("%E1X%", repr(E1X)).replace("%E1Y%", repr(E1Y))

WATCH = r"""()=>{
  var A=window.__A,B=window.__B;
  return {off:+(B.x-A.x).toFixed(1),offy:+(B.y-A.y).toFixed(1),
    vmB:+(B.mb?Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60:0).toFixed(0),
    slA:A.mb?!!A.mb.isSleeping:null,slB:B.mb?!!B.mb.isSleeping:null,
    err:(function(){var r=window.__rod,p0=springAnchoredWorld(r,0),p1=springAnchoredWorld(r,1);return +(Math.hypot(p1.x-p0.x,p1.y-p0.y)-r._rodL).toFixed(2);})()};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        print("setup:", pg.evaluate(SETUP, {}))
        pg.wait_for_timeout(150)
        # 抓住 A 顶部稳住（A 固定不动，B 自由摆）
        gx, gy = 600, 300 - 45
        pg.mouse.move(gx, gy); pg.wait_for_timeout(100)
        pg.mouse.down(); pg.wait_for_timeout(300)
        offs = []; seq = []
        for i in range(45):                      # 4.5s ≈ 3 个理论周期
            w = pg.evaluate(WATCH, {})
            offs.append(w['off']); seq.append(w)
            if i % 5 == 0: print("t+%4dms"%(i*100), w)
            pg.wait_for_timeout(100)
        mn, mx = min(offs), max(offs)
        print("off min=%.1f max=%.1f  PENDULUM=%s" % (mn, mx, "YES" if mn < -5 else "NO(单调蠕行/冻结)"))
        print("seq=", offs)
        br.close()
    print("DONE (%s)" % HTML)

main()
