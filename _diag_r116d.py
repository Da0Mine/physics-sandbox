# -*- coding: utf-8 -*-
"""_diag_r116d.py —— 定位「高中模式球的真实自旋在哪一帧被抹掉」

## 背景
`_diag_r116c.py` 实测（同一夹具，只换模式）：
| 模式 | 起始 ω | 2s 后 ω | 保留 |
|---|---|---|---|
| 高中 high | 0.492005 | 0.001171 | **0.2%** |
| 大学 uni  | 0.492005 | 0.451604 | 91.8% |
⇒ **高中模式球的真实自旋被整条抹掉**，大学不会。这就是用户说的「圆有微小突变」。
但 25 帧窗口里 ω 一直稳在 0.492 ⇒ 掉掉发生在**更晚**（球滚到画布右墙 / 入睡）。

## 本探针要分离的三个候选通道
- **通道 1：撞画布右墙**（`MW.wr` 内侧面在 x=W=1400）—— 物理应有，不是 bug。
  做法：把速度降到 300px/s、只跑 1.2s ⇒ 行程 360px，**碰不到墙**。
- **通道 2：产品的「20 帧静置即睡眠」**（index.html:10205-10215）—— 球停下后
  `Matter.Sleeping.set(true)` 会把 velocity 与 **angularVelocity 一起清零**（Matter 行为）。
  做法：逐帧记 `isSleeping`，看 ω 归零的那一帧是不是就是入睡帧。
- **通道 3：`highPureRoll` 的 `sp*60<1` 门**——球几乎停下时门放行，`ω:=sgn(vx)·|v|/R`
  会把真实自旋改写成噪声值。做法：记 `touching`，看 ω 被改写时 v 是多少。

## 判据
诊断用，不下 PASS/FAIL。末行 `R116D_ALL_OK: True`。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='%PHYS%';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var cx=300, r=18, cy=690;
  var pts=[];for(var k=0;k<48;k++){var a=k/48*6.2832;pts.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}
  var ball=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  Matter.Body.setPosition(ball.mb,{x:cx,y:cy});
  ball.x=cx;ball.y=cy;
  Matter.Sleeping.set(ball.mb,false);
  var R=ball.mb.circleRadius, vx=%VX%;
  Matter.Body.setVelocity(ball.mb,{x:vx,y:0});
  Matter.Body.setAngularVelocity(ball.mb,vx/R);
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
                touching()?1:0, m.isSleeping?1:0]);
    if(performance.now()-t0<%MS%)requestAnimationFrame(s);
    else st.done=true;
  }
  requestAnimationFrame(s);
  return {mode:PHYS_MODE,cr:R,mu:ball.mb.friction,wInit:+(vx/R).toFixed(6),vx0:vx};
}"""
SETUP = SETUP.replace("%PHYS%", "%s").replace("%VX%", "%s").replace("%MS%", "%s")

READ = r"""()=>{var st=window.__s;return {done:!!st.done,n:st.tr.length,tr:st.tr,wInit:st.wInit,R:st.R};}"""


def run(pg, label, mode, vx_prop, ms):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP % (mode, vx_prop, ms))
    for _ in range(60):
        pg.wait_for_timeout(100)
        if pg.evaluate("()=>!!window.__s.done"):
            break
    r = pg.evaluate(READ)
    tr = r["tr"]
    print()
    print("-" * 82)
    print("%s\n  夹具=%s" % (label, info))
    print("    共 %d 帧   起始 ω=%.6f   末态 ω=%.6f   保留 %.1f%%"
          % (r["n"], r["wInit"], tr[-1][3] if tr else float("nan"),
             (tr[-1][3] / r["wInit"] * 100) if tr and r["wInit"] else float("nan")))
    print("  --- ★ω 发生变化的所有帧（Δω > 0.002）---")
    print("     idx  t_ms     vx        vy        ω(前)      ω(后)      Δω        x       touch sleep")
    hits = 0
    for j in range(1, len(tr)):
        p, q = tr[j - 1], tr[j]
        dw = q[3] - p[3]
        if abs(dw) > 0.002:
            hits += 1
            print("     %-4d %-8s %-9s %-9s %-10s %-10s %-9s %-8s %-5s %s"
                  % (j, q[0], q[1], q[2], p[3], q[3], ("%+.6f" % dw), q[4], q[6], q[7]))
            if hits > 40:
                print("     ... 省略")
                break
    print("  （共 %d 帧有 ω 变化）" % hits)
    # 入睡帧
    sl = [j for j in range(len(tr)) if tr[j][7] == 1]
    print("  首次入睡帧：%s" % (sl[0] if sl else "从未入睡"))
    if sl:
        j = sl[0]
        print("    入睡帧读数 vx=%.5f ω=%.6f x=%.2f" % (tr[j][1], tr[j][3], tr[j][4]))
        if j > 0:
            print("    前一帧     vx=%.5f ω=%.6f x=%.2f" % (tr[j - 1][1], tr[j - 1][3], tr[j - 1][4]))
    return hits


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # ① 高中，慢速 300px/s 只跑 1.2s ⇒ 行程 360px，**碰不到右墙**（x 最多 660）
        run(pg, "① 高中·慢滚 300px/s，1.2s（碰不到墙）", 'high', 5.0, 1200)
        # ② 大学，同夹具（负对照）
        run(pg, "② 大学·慢滚 300px/s，1.2s（负对照）", 'uni', 5.0, 1200)
        # ③ 高中，600px/s 跑满 2s（会撞墙 + 会入睡）
        run(pg, "③ 高中·600px/s，2s（会撞墙/入睡）", 'high', 10.0, 2000)

        print()
        print("PAGEERRORS: %s" % (errs[:3] if errs else []))
        print("R116D_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()