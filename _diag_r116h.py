# -*- coding: utf-8 -*-
"""_diag_r116h.py —— 问题 1 的**场景泛化**：撞的不是画布墙，而是**画出来的边界**

`_diag_r116d.py` 已在「球撞画布右墙」那一帧抓到决定性证据：
    idx=108  vx: 10 → 0.02387（真值 600 → 1.4 px/s）
             ω : 0.492005 → 0.007662   ← 真实自旋被抹掉（−98.4%）
本探针把「撞的对象」换成**用户画出来的竖直边界（W 体）**，看同一条通道是否照样咬人
（即：不是画布墙专属，而是「任何接触 + v 掉到噪声」都触发）。

同时量：撞之前 ω 是否一直保持（= 自由滚动没问题），撞之后 ω 是否被抹。

末行 `R116H_ALL_OK: True`（诊断用）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
LABEL = sys.argv[2] if len(sys.argv) > 2 else "cur"
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='@@PHYS@@';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  // 画出来的竖直边界（一根细长闭合矩形，站在地面上）
  var wall=mkBoundary([[560,420],[600,420],[600,720],[560,720]],{shape:'rect',closed:true});
  wall.fixed=true; if(wall.mb)Matter.Body.setStatic(wall.mb,true);
  // 球：贴地高度起步、带匹配自旋（= 用户拖滚后松手）
  var cx=200, r=18, cy=690;
  var pts=[];for(var k=0;k<48;k++){var a=k/48*6.2832;pts.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}
  var ball=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  Matter.Body.setPosition(ball.mb,{x:cx,y:cy}); ball.x=cx;ball.y=cy;
  Matter.Sleeping.set(ball.mb,false);
  var R=ball.mb.circleRadius, vx=10;
  Matter.Body.setVelocity(ball.mb,{x:vx,y:0});
  Matter.Body.setAngularVelocity(ball.mb,vx/R);
  window.__h={ball:ball,wall:wall,tr:[],done:false,R:R,wInit:vx/R};
  var st=window.__h, t0=performance.now();
  function touching(){
    if(!MW)return false;var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){if(!L[k].isActive)continue;
      var a=L[k].bodyA.parent||L[k].bodyA,b2=L[k].bodyB.parent||L[k].bodyB;
      if(a===ball.mb||b2===ball.mb)return true;}
    return false;
  }
  function s(){
    var m=ball.mb,v=m.velocity;
    st.tr.push([+(performance.now()-t0).toFixed(1),+v.x.toFixed(5),+v.y.toFixed(5),
                +m.angularVelocity.toFixed(6),+m.position.x.toFixed(2),+m.position.y.toFixed(2),
                touching()?1:0]);
    if(performance.now()-t0<2500)requestAnimationFrame(s); else st.done=true;
  }
  requestAnimationFrame(s);
  return {mode:PHYS_MODE,wInit:+(vx/R).toFixed(6),wallX:wall.x,cr:R};
}"""
SETUP = SETUP.replace("@@PHYS@@", "%s")

READ = r"""()=>{var st=window.__h;return {done:!!st.done,n:st.tr.length,tr:st.tr,wInit:st.wInit};}"""


def run(pg, label, phys):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP % phys)
    for _ in range(50):
        pg.wait_for_timeout(100)
        if pg.evaluate("()=>!!window.__h.done"):
            break
    r = pg.evaluate(READ)
    tr = r["tr"]
    print()
    print("-" * 82)
    print("%s   夹具=%s" % (label, info))
    print("    起始 ω=%.6f" % r["wInit"])
    print("    idx  t_ms     vx        vy        ω          x        touch")
    for j, row in enumerate(tr[:34]):
        mark = ""
        if j > 0 and abs(row[3] - tr[j - 1][3]) > 0.01:
            mark = "  <<< Δω=%.6f" % (row[3] - tr[j - 1][3])
        print("    %-4d %-8s %-9s %-9s %-10s %-8s %-5s%s"
              % (j, row[0], row[1], row[2], row[3], row[4], row[6], mark))
    # 全段 ω 变化
    ch = [(j, tr[j][0], tr[j][1], tr[j - 1][3], tr[j][3])
          for j in range(1, len(tr)) if abs(tr[j][3] - tr[j - 1][3]) > 0.01]
    print("    ★ω 发生变化的帧：%d 处" % len(ch))
    for c in ch[:8]:
        print("        idx=%d t=%sms vx=%.5f  ω %.6f→%.6f" % c)
    print("    末态 ω=%.6f  保留 %.1f%%" % (tr[-1][3], tr[-1][3] / r["wInit"] * 100))
    return len(ch)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        run(pg, "基线 %s ｜ 高中·球滚入**画出来的竖直边界**" % LABEL, "high")
        run(pg, "基线 %s ｜ 大学·同场景（负对照）" % LABEL, "uni")
        print()
        if errs:
            print("PAGEERRORS: %s" % errs[:2])
        print("R116H_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()