# -*- coding: utf-8 -*-
"""_diag_r116b.py —— R116 问题 1「圆有微小突变」的场景扫描

## 为什么需要第二支探针
`_diag_r116a.py` 的场景是「高中模式、球从静止高度、给一个整数值的初速 600px/s」——
读数**全程精确恒定**（vx≡10.0000 prop、ω≡0.49200），零突变。
但那个初速是**整数**，落地帧 `sp = |v|` 恰是干净值 ⇒ 差异被掩盖。
★仪器教训（§0.1-2「改前也绿 = 尺子没覆盖」）：判据必须**跑到差异会现形的地方**。

## 本探针要扫的场景（每个都量 v / ω 的逐帧变化）
- **A 高中·自由落体落地**：vx 只有数值噪声，看落地帧 ω 是否被 `highPureRoll` 覆写
  （A4 FLAKY 定位的正是这条：`ω := sgn(vx)·|v|/R`，v 是噪声时会把真实自旋抹掉）
- **B 高中·斜面上滚下来**：v 连续变化，看 ω 是否有台阶/跳变
- **C 大学·自由落体落地**（`highPureRoll` 第一行就 return）：**负对照**——
  它若也突变 ⇒ 突变不在 highPureRoll 通道，我的归因错了
- **D 高中·球+弹簧**：拖球滚（A4 真实场景）

## 判据（末态 + 绝对量，形态学 §43.5）
- 「突变」= 相邻两帧的 **Δω 与 Δvx 同时**超过该场景的量级门（不是 min/max，不看最好时刻）
- 另外单独报告**落地帧**（第一次 `isActive` 接触出现的帧）前后的 ω/v，人眼可判读

末行 `R116B_ALL_OK: True` 只表示跑完拿到可判读数据。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900


def _setup(mode, kind, vx_prop, vy_prop, y0, ang_deg=0):
    """生成一个 setup 函数体：清场 → 设模式 → 建球 → 逐帧记录。"""
    return r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='%s';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var cx=400, cy=%s, r=18;
  var pts=[];for(var k=0;k<48;k++){var a=k/48*6.2832;pts.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}
  var ball=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  Matter.Body.setPosition(ball.mb,{x:cx,y:cy});
  ball.x=cx;ball.y=cy;
  Matter.Sleeping.set(ball.mb,false);
  %s
  window.__s={ball:ball,tr:[],done:false,contact0:-1};
  var st=window.__s;
  var t0=performance.now();
  function touching(){
    if(!MW)return false;
    var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){
      if(!L[k].isActive)continue;
      var a=L[k].bodyA.parent||L[k].bodyA,b2=L[k].bodyB.parent||L[k].bodyB;
      if(a===ball.mb||b2===ball.mb)return true;
    }
    return false;
  }
  function s(){
    var m=ball.mb,v=m.velocity;
    var tc=touching();
    if(tc&&st.contact0<0)st.contact0=st.tr.length;
    st.tr.push([+(performance.now()-t0).toFixed(1),
                +v.x.toFixed(5), +v.y.toFixed(5),
                +m.angularVelocity.toFixed(6),
                +m.position.x.toFixed(2), +m.position.y.toFixed(2),
                tc?1:0, +m.friction.toFixed(3)]);
    if(performance.now()-t0<2500)requestAnimationFrame(s);
    else st.done=true;
  }
  requestAnimationFrame(s);
  return {mode:PHYS_MODE,cr:ball.mb.circleRadius,mu:ball.mb.friction,
          y0:ball.mb.position.y,vy0:ball.mb.velocity.y};
}""" % (mode, y0, _kick(vx_prop, vy_prop, ang_deg))


def _kick(vx_prop, vy_prop, ang_deg):
    if vx_prop is None and vy_prop is None and not ang_deg:
        return ""
    out = []
    if vx_prop is not None or vy_prop is not None:
        out.append("Matter.Body.setVelocity(ball.mb,{x:%r,y:%r});" % (
            vx_prop if vx_prop is not None else 0,
            vy_prop if vy_prop is not None else 0))
    if ang_deg:
        out.append("Matter.Body.setAngle(ball.mb,%r);" % (ang_deg * 3.14159265358979 / 180.0))
    return " ".join(out)


READ = r"""()=>{var st=window.__s;return {done:!!st.done,n:st.tr.length,tr:st.tr,c0:st.contact0};}"""


def run(pg, label, setup):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(setup)
    for _ in range(50):
        pg.wait_for_timeout(100)
        if pg.evaluate("()=>!!window.__s.done"):
            break
    r = pg.evaluate(READ)
    tr = r["tr"]
    print()
    print("-" * 78)
    print("%s   夹具=%s" % (label, info))
    print("  帧数 %d   首次接触于第 %s 帧" % (r["n"], r["c0"]))
    c0 = r["c0"]
    # ---- 逐帧找「同时突变」
    print("  ★落地前后 6 帧（接触帧 = 第 %s 帧）" % c0)
    print("    idx  t_ms     vx         vy          ω           x        y     touch  mu")
    if c0 >= 0:
        for j in range(max(0, c0 - 3), min(len(tr), c0 + 7)):
            row = tr[j]
            mark = "  <== 接触帧" if j == c0 else ""
            print("    %-4d %-8s %-10s %-11s %-11s %-8s %-8s %-6s %s%s"
                  % (j, row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], mark))
    # ---- 全段突变扫描（Δω 与 Δvx 同时大）
    jumps = []
    for j in range(1, len(tr)):
        p, q = tr[j - 1], tr[j]
        dw = q[3] - p[3]
        dvx = q[1] - p[1]
        if abs(dw) > 0.05 and abs(dvx) > 0.5:
            jumps.append((j, p[0], dvx, dw, p[3], q[3]))
    # ---- 单独的 ω 突变（v 没动但 ω 被改写 = highPureRoll 覆写的指纹）
    wjumps = []
    for j in range(1, len(tr)):
        p, q = tr[j - 1], tr[j]
        dw = q[3] - p[3]
        dvx = q[1] - p[1]
        if abs(dw) > 0.05 and abs(dvx) <= 0.5:
            wjumps.append((j, p[0], q[1], p[3], q[3], dw))
    print("  --- 同时突变（Δv 与 Δω 都大）：%d 处 ---" % len(jumps))
    for x in jumps[:8]:
        print("      idx=%d t=%sms Δvx=%.4f Δω=%.6f  (ω %.6f→%.6f)" % x)
    print("  --- ★仅 ω 突变（v 没动）= highPureRoll 覆写指纹：%d 处 ---" % len(wjumps))
    for x in wjumps[:12]:
        print("      idx=%d t=%sms vx=%.5f  ω %.6f→%.6f (Δ=%.6f)" % x)
    return {"n": len(tr), "c0": c0, "jumps": len(jumps), "wjumps": len(wjumps)}


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # A：高中，自由落体（vx 只有噪声），落地看 ω
        run(pg, "A 高中·自由落体落地（vx≈噪声）",
            _setup('high', 'circle', 2.0, 0, 500, 0))
        # B：高中，斜面上滚下来（给一点水平初速 + 从高处落）
        run(pg, "B 高中·大初速落地（vx=600px/s）",
            _setup('high', 'circle', 10.0, 0, 600, 0))
        # C：大学（负对照！highPureRoll 第一行 return）
        run(pg, "C 大学·自由落体落地（负对照）",
            _setup('uni', 'circle', 2.0, 0, 500, 0))
        # D：高中，缓慢水平滚（vx 更小，落地帧残余更靠近噪声）
        run(pg, "D 高中·慢速水平滚（vx=120px/s）",
            _setup('high', 'circle', 2.0, 0, 660, 0))

        print()
        print("PAGEERRORS: %s" % (errs[:3] if errs else []))
        print("R116B_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()