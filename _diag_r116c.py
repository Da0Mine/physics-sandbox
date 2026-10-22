# -*- coding: utf-8 -*-
"""_diag_r116c.py —— R116 问题 1 的**定向复现**：高中模式「带自转的球落地」

## 为什么是这支
`_diag_r116a/b` 两个探针里，球都是**滑**着落地的（ω 恒 0），所以落地那一帧 ω 从 0 跳到
`|v|/R` 只是「纯滚动约束开始工作」，**看着像跳变、其实是正确行为**。
用户说的「微小突变」按 A4 FLAKY 的定位应当发生在**球已经有自转**的场景：
`highPureRoll` 的 `if(sp*60<1)return` 门在**落地残余速度**（几十 px/s 的噪声）下会放行，
于是 `ω := sgn(vx)·|v|/R` 把**真实自旋**覆写成一个和噪声同量级的小数 —— 用户看到圆
「抖了一下、转着转着突然不转了」。

## 夹具（真场景，只量产物）
- 高中模式、画布地面、球从静止高度 `y0` 起步，**同时给 vx 与匹配的自旋 ω=vx/R**
  （= 纯滚动状态，等价于「用户拖着球滚起来后松手」）
- 量：落地帧前后的 vx / vy / ω，以及全段「仅 ω 突变」次数（v 没动而 ω 被改写 = 覆写指纹）

## 判据（末态 + 绝对量；这里只做诊断，不下 PASS/FAIL）
末行 `R116C_ALL_OK: True` 只表示跑完拿到可判读数据。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

# 球**带自转**从静止高度（贴地高度附近）起步 → 立即接触 → 看 ω 是否被改写
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='%PHYS%';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var cx=300, r=18, cy=%Y0%;
  var pts=[];for(var k=0;k<48;k++){var a=k/48*6.2832;pts.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}
  var ball=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  Matter.Body.setPosition(ball.mb,{x:cx,y:cy});
  ball.x=cx;ball.y=cy;
  Matter.Sleeping.set(ball.mb,false);
  var R=ball.mb.circleRadius;
  var vx=%VX%;                       // prop
  Matter.Body.setVelocity(ball.mb,{x:vx,y:0});
  Matter.Body.setAngularVelocity(ball.mb,vx/R);   // 匹配自旋 = 纯滚动
  window.__s={ball:ball,tr:[],done:false,R:R,wInit:vx/R};
  var st=window.__s;
  var t0=performance.now();
  function touching(){
    if(!MW)return false;var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){if(!L[k].isActive)continue;
      var a=L[k].bodyA.parent||L[k].bodyA,b2=L[k].bodyB.parent||L[k].bodyB;
      if(a===ball.mb||b2===ball.mb)return true;}
    return false;
  }
  function s(){
    var m=ball.mb,v=m.velocity;
    st.tr.push([+(performance.now()-t0).toFixed(1),
                +v.x.toFixed(5), +v.y.toFixed(5),
                +m.angularVelocity.toFixed(6),
                +m.position.x.toFixed(2), +m.position.y.toFixed(2),
                touching()?1:0]);
    if(performance.now()-t0<2000)requestAnimationFrame(s);
    else st.done=true;
  }
  requestAnimationFrame(s);
  return {mode:PHYS_MODE,cr:R,mu:ball.mb.friction,wInitR:+(vx/R).toFixed(6),y0:ball.mb.position.y};
}"""
SETUP = SETUP.replace("%PHYS%", "%s").replace("%Y0%", "%s").replace("%VX%", "%s")

READ = r"""()=>{var st=window.__s;return {done:!!st.done,n:st.tr.length,tr:st.tr,wInit:st.wInit,R:st.R};}"""


def run(pg, label, mode, y0, vx_prop):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP % (mode, y0, vx_prop))
    for _ in range(40):
        pg.wait_for_timeout(100)
        if pg.evaluate("()=>!!window.__s.done"):
            break
    r = pg.evaluate(READ)
    tr = r["tr"]
    print()
    print("-" * 78)
    print("%s\n  夹具=%s" % (label, info))
    print("    起始：vx=%.3f prop（%.0f px/s） ω=%.6f（ωR=%.3f prop）"
          % (vx_prop, vx_prop * 60, r["wInit"], r["wInit"] * r["R"]))
    print("    idx  t_ms     vx        vy        ω          x        y    touch   ω*R/vx")
    for j, row in enumerate(tr[:26]):
        omr = row[3] * r["R"]
        ratio = (omr / row[1]) if abs(row[1]) > 1e-6 else float("nan")
        mark = ""
        if j > 0:
            p = tr[j - 1]
            if abs(row[3] - p[3]) > 0.02:
                mark = "  <<< Δω=%.5f" % (row[3] - p[3])
        print("    %-4d %-8s %-9s %-9s %-10s %-8s %-7s %-7s %.3f%s"
              % (j, row[0], row[1], row[2], row[3], row[4], row[5], row[6], ratio, mark))
    # 全段：仅 ω 突变（v 基本没动）
    wj = []
    for j in range(1, len(tr)):
        p, q = tr[j - 1], tr[j]
        if abs(q[3] - p[3]) > 0.02 and abs(q[1] - p[1]) < 0.2:
            wj.append((j, p[0], q[1], p[3], q[3]))
    print("  --- ★仅 ω 突变（v 没动）：%d 处 ---" % len(wj))
    for x in wj[:10]:
        print("      idx=%d t=%sms vx=%.5f  ω %.6f→%.6f" % x)
    # 末态自旋还剩多少
    if tr:
        wl = tr[-1][3]
        print("  末态 ω=%.6f   起始 ω=%.6f   保留 %.1f%%"
              % (wl, r["wInit"], (wl / r["wInit"] * 100) if r["wInit"] else float("nan")))
    return len(wj)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # 高中：贴着地面高度起步、带匹配自旋（= 用户拖滚后松手）
        run(pg, "① 高中·带自转贴地起步（y0=690，vx=600px/s）", 'high', 690, 10.0)
        # 高中：从稍高处落下、带自旋
        run(pg, "② 高中·带自转下落（y0=500，vx=600px/s）", 'high', 500, 10.0)
        # 大学（负对照：highPureRoll 第一行 return）
        run(pg, "③ 大学·带自转贴地起步（负对照）", 'uni', 690, 10.0)
        # 高中：慢滚带自转（更接近用户日常轻推一下）
        run(pg, "④ 高中·带自转慢滚（y0=690，vx=180px/s）", 'high', 690, 3.0)

        print()
        print("PAGEERRORS: %s" % (errs[:3] if errs else []))
        print("R116C_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()