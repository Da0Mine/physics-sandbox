# -*- coding: utf-8 -*-
# _diag_r130p.py v2 —— 吊起拖拽钟摆感 A/B（速度继承 R130e）
# 尺子 v2（v1 失效教训：产品 vx/vy 是位姿差分速度，被杆 setPosition 平移污染 ⇒ 改前臂也绿）：
#   ① mb.velocity×60 = Matter 真实速度（setPosition 平移不改 position-Prev 差值 ⇒ 不污染）。
#   ② 拖停稳住期 offset=B.x−A.x 的过冲：真摆动 ⇒ offset 过零反号（min<0）；蠕行 ⇒ 单调趋零停住。
# 场景：两圆竖直排列、杆连内侧面；抓上端圆顶部墨线提到空中，横拖 300px/0.6s，稳住 1.2s，再半空松手。
# 用法：python _diag_r130p.py [html路径]（默认 index.html；传 pre 备份=改前臂）
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);          // 地面放很低，排除落地干扰（纯吊起场景）
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([600+Math.cos(a)*45,250+Math.sin(a)*45]);}
  var A=mkBoundary(ap,{shape:'circle',rad:45,closed:true});
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([600+Math.cos(a)*45,450+Math.sin(a)*45]);}
  var B=mkBoundary(bp,{shape:'circle',rad:45,closed:true});
  var rod=makeRod(600,350);
  rodPlaceEnds(rod,600,295,600,405,true);       // 内侧表面点，len=110
  rodTryAnchor(rod);
  Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(B.mb,false);
  window.__A=A;window.__B=B;window.__rod=rod;
  return {ok:1,len:rod.len,a0:rod.anc[0]&&rod.anc[0].B===A,a1:rod.anc[1]&&rod.anc[1].B===B};
}"""

WATCH = r"""()=>{
  var A=window.__A,B=window.__B;
  var vmB=B.mb?Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60:-1;
  var vmA=A.mb?Math.hypot(A.mb.velocity.x,A.mb.velocity.y)*60:-1;
  return {off:+(B.x-A.x).toFixed(1),
    vmB:+vmB.toFixed(0),vmBx:+(B.mb?B.mb.velocity.x*60:0).toFixed(0),
    vmA:+vmA.toFixed(0),
    err:(function(){var r=window.__rod,p0=springAnchoredWorld(r,0),p1=springAnchoredWorld(r,1);return +(Math.hypot(p1.x-p0.x,p1.y-p0.y)-r._rodL).toFixed(2);})()};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 900})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        print("setup:", pg.evaluate(SETUP, {}))
        pg.wait_for_timeout(300)   # 落定（地面在 900，抓取前短暂下落）
        ax, ay = pg.evaluate("""()=>[window.__A.x, window.__A.y]""")
        gx, gy = ax, ay - 45
        pg.mouse.move(gx, gy); pg.wait_for_timeout(120)
        pg.mouse.down(); pg.wait_for_timeout(150)
        # 把 A 提到空中 (600,300) 稳住（B 垂在下方）
        for i in range(8):
            pg.mouse.move(gx, gy - i*10); pg.wait_for_timeout(30)
        gy -= 70; pg.wait_for_timeout(400)
        w = pg.evaluate(WATCH, {}); print("hang     ", w)
        # 横拖 +300px / 0.6s（向左，每步 10px/20ms）
        for i in range(1, 31):
            pg.mouse.move(gx - i*10, gy); pg.wait_for_timeout(20)
            if i % 10 == 0: print("drag+%3d  "%(i*10), pg.evaluate(WATCH, {}))
        # 拖停稳住 2.5s：真摆动 ⇒ off 过冲后回摆（震荡）；蠕行 ⇒ 单调趋零或冻结
        # ★每采样前唤醒两体（排除悬空睡眠冻结干扰，隔离「回复摆动是否存在」）
        offs = []
        for i in range(25):
            pg.evaluate("""()=>{Matter.Sleeping.set(window.__A.mb,false);Matter.Sleeping.set(window.__B.mb,false);}""")
            pg.wait_for_timeout(100)
            w = pg.evaluate(WATCH, {})
            offs.append(w['off'])
            if i % 5 == 0: print("hold+%3dms"%(i*100), w)
        print("HOLD off seq=%s" % offs)
        # 半空松手（持续唤醒，看真实摆动）
        pg.mouse.up()
        offs2 = []
        for i in range(25):
            pg.evaluate("""()=>{Matter.Sleeping.set(window.__A.mb,false);Matter.Sleeping.set(window.__B.mb,false);}""")
            pg.wait_for_timeout(100)
            w = pg.evaluate(WATCH, {})
            offs2.append(w['off'])
            if i % 5 == 0: print("rel +%3dms"%(i*100), w)
        print("REL  off seq=%s" % offs2)
        br.close()
    print("DONE (%s)" % HTML)

main()
