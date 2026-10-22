# -*- coding: utf-8 -*-
"""_diag_r116a.py —— 用户 R116 两条新报的复现（真手势 / 真场景，只量产物）

## 用户原话
1. 「我感觉这个圆还是会有**微小的图变**（突变？），以前都没问题的」
2. 「这个弹簧怎么也出问题了，**高中模式下，弹簧连接正方形后，正方形可以随意旋转**，
   而且弹簧与其的**连接点也不断变化**，不应该固定点吗，**只有圆才能这样啊，其他的器件不行啊**」

## 假设（写下来，用数据否掉或证实 —— 不许先入为主）
- 问题 1 的嫌疑 = `highPureRoll`（R91② 高中纯滚动约束，**R114c 改了方向**）：
  它现在写的是 `ω := sgn(vx)·|v|/R`。只要接触帧的 `|v|` 掉到噪声量级（落地/碰撞/摩擦耗尽），
  它就把**真实自旋覆写成噪声值** ⇒ 「速度/自旋的微小突变」。
  ★这条已被 R115 收尾的 A4 FLAKY 定位证实过一次（`_diag_r115b_a4.py`：high 5/30 红、uni 0/30）。
  本探针要答的是：**在水平滚动（用户日常场景）里它是否也咬人**。
- 问题 2 的嫌疑 = R77 的 `_noRot` 只处理了**锚点存储**（偏移存成世界分量、取用时不加 R(θ)），
  **没有阻止宿主自转**。高中模式「无力矩」只写在 `springForceOn` 的 `px=null` 上 ——
  它管的是**弹簧力**不产生力矩，管不了 Matter 碰撞/其他通道给的力矩。
  ⇒ 预期：方形照样会转；转起来之后，锚点虽固定在**世界**坐标，却**离开了方形表面**
  ⇒ 用户看到的「连接点不断变化」。

## 判据
定位用诊断，末行 `R116A_ALL_OK: True` 只表示跑完拿到可判读数据。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

# ---------------- 问题 1：高中模式水平滚动，逐帧量 v 与 ω（看有没有突变）------------
# 用**画布地面**（全长、不撞墙）＋球从**静止高度**起步（R111f/R111h 两次教训）
ROLL_SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='high';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var ball=mkBoundary((function(){var p=[];for(var k=0;k<40;k++){var a=k/40*6.2832;
      p.push([200+18*Math.cos(a),600+18*Math.sin(a)]);}return p;})(),
      {shape:'circle',rad:18,closed:true});
  Matter.Body.setPosition(ball.mb,{x:200,y:600});
  ball.x=200;ball.y=600;
  Matter.Sleeping.set(ball.mb,false);
  window.__rb={ball:ball,tr:[],done:false};
  var st=window.__rb;
  // 静止高度起步 + 给初速（模拟用户手拖后松手）
  Matter.Body.setVelocity(ball.mb,{x:600/60,y:0});
  var t0=performance.now();
  function s(){
    var m=ball.mb,v=m.velocity;
    st.tr.push([+(performance.now()-t0).toFixed(1),
                +v.x.toFixed(4), +v.y.toFixed(4),
                +m.angularVelocity.toFixed(5),
                +m.position.x.toFixed(2), +m.position.y.toFixed(2),
                (m.isSleeping?1:0)]);
    if(performance.now()-t0<2500)requestAnimationFrame(s);
    else st.done=true;
  }
  requestAnimationFrame(s);
  return {x:ball.mb.position.x,y:ball.mb.position.y,mu:ball.mb.friction,
          mode:PHYS_MODE,wshape:ball.wshape,rad:ball.rad,cr:ball.mb.circleRadius};
}"""
ROLL_READ = r"""()=>{var st=window.__rb;return {done:!!st.done,n:st.tr.length,tr:st.tr};}"""

# ---------------- 问题 2：高中模式，弹簧连方形，量「方形自转」与「锚点 vs 表面」---------
# 真场景：画一个方形 + 一根弹簧连它，然后**拖方形**（模拟用户日常操作）
SQ_SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='high';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  // 方形（闭合四边形，与用户画出来的一致）
  var sq=mkBoundary([[300,500],[420,500],[420,620],[300,620]],
                    {shape:'rect',closed:true});
  sq.fixed=true; if(sq.mb)Matter.Body.setStatic(sq.mb,true);
  // 弹簧：从方形右边界中点附近拉出
  var S=makeSpring(420,560,700,560);
  springTryAnchor(S);
  window.__sq={sq:sq,S:S,tr:[],done:false};
  var st=window.__sq;
  var t0=performance.now();
  function s(){
    var m=sq.mb;
    var anc=(S.anc[0]&&S.anc[0].B)?S.anc[0]:null;
    var aw=(typeof springAnchoredWorld==='function')?springAnchoredWorld(S,0):null;
    st.tr.push([+(performance.now()-t0).toFixed(1),
                +((m.angle||0)).toFixed(5),          // 方形自转角
                +m.angularVelocity.toFixed(5),
                aw?+aw.x.toFixed(2):-1, aw?+aw.y.toFixed(2):-1,   // 锚点世界坐标
                +m.position.x.toFixed(2), +m.position.y.toFixed(2),
                anc?(anc._noRot?1:0):-1,             // 是否打了不随自转标
                (m.isSleeping?1:0)]);
    if(performance.now()-t0<2500)requestAnimationFrame(s);
    else st.done=true;
  }
  requestAnimationFrame(s);
  return {anchored:(S.anc[0]&&S.anc[0].B)?true:false,
          noRot:(S.anc[0]&&S.anc[0].B)?(S.anc[0]._noRot===true):null,
          mode:PHYS_MODE, sqKind:sq.kind, sqShape:sq.wshape};
}"""
SQ_READ = r"""()=>{var st=window.__sq;return {done:!!st.done,n:st.tr.length,tr:st.tr};}"""

# 让方形转起来：直接给自转（模拟「用户拖它/被弹簧拧」）
SQ_SPIN = r"""()=>{
  var st=window.__sq,m=st.sq.mb;
  Matter.Body.setStatic(m,false); st.sq.fixed=false;
  Matter.Body.setAngularVelocity(m,0.06);
  Matter.Sleeping.set(m,false);
  return {w0:m.angularVelocity,angle0:m.angle};
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        # ---------------- 问题 1 ----------------
        print("=" * 70)
        print("问题 1：高中模式水平滚动 —— 逐帧看 v / ω 有没有「微小突变」")
        print("=" * 70)
        info = pg.evaluate(ROLL_SETUP)
        print("  夹具：%s" % info)
        for _ in range(50):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__rb.done"):
                break
        r = pg.evaluate(ROLL_READ)
        tr = r["tr"]
        print("  帧数 %d" % r["n"])
        print("  t_ms      vx        vy       ω        x        y     sleep")
        prev_vx = None
        drops = []
        for row in tr:
            mark = ""
            if prev_vx is not None and abs(prev_vx) > 30:
                d = row[1] - prev_vx
                if abs(d) > 60:            # 单帧 >60px/s = 60/60=1px/帧 的跳变
                    mark = "   <<< vx 跳变 %.1f" % d
                    drops.append((row[0], prev_vx, row[1], d, row[3]))
            print("  %-8s %-9s %-8s %-8s %-8s %-6s %s%s"
                  % (row[0], row[1], row[2], row[3], row[4], row[5], row[6], mark))
            prev_vx = row[1]
        print("  --- vx 跳变点：%d 个 ---" % len(drops))
        for d in drops:
            print("      t=%sms  %.2f → %.2f (Δ=%.2f px/s)  ω=%.5f" % d)

        # ---------------- 问题 2 ----------------
        print()
        print("=" * 70)
        print("问题 2：高中模式弹簧连方形 —— 方形会不会自转？锚点跟不跟转？")
        print("=" * 70)
        pg.goto(URL)
        pg.wait_for_timeout(900)
        info2 = pg.evaluate(SQ_SETUP)
        print("  夹具：%s" % info2)
        sp = pg.evaluate(SQ_SPIN)
        print("  给方形一个初自转：%s" % sp)
        for _ in range(50):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__sq.done"):
                break
        r2 = pg.evaluate(SQ_READ)
        tr2 = r2["tr"]
        print("  帧数 %d" % r2["n"])
        print("  t_ms     angle     ω       锚点x    锚点y   质心x   质心y  noRot sleep")
        for row in tr2[::max(1, len(tr2) // 25)]:
            print("  %-8s %-9s %-8s %-8s %-8s %-7s %-7s %-5s %s"
                  % (row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8]))
        if tr2:
            a0, a1 = tr2[0], tr2[-1]
            print("  --- 首末对比 ---")
            print("      方形自转 Δθ = %.4f rad（%.1f°）" % (a1[1] - a0[1], (a1[1] - a0[1]) * 57.3))
            print("      锚点位移     Δ = (%.2f, %.2f)" % (a1[3] - a0[3], a1[4] - a0[4]))
            print("      质心位移     Δ = (%.2f, %.2f)" % (a1[5] - a0[5], a1[6] - a0[6]))
            xs = [row[3] for row in tr2 if row[3] >= 0]
            ys = [row[4] for row in tr2 if row[4] >= 0]
            if xs:
                print("      锚点 x 范围 [%.2f, %.2f]  峰峰 %.2f" % (min(xs), max(xs), max(xs) - min(xs)))
                print("      锚点 y 范围 [%.2f, %.2f]  峰峰 %.2f" % (min(ys), max(ys), max(ys) - min(ys)))

        print("\nPAGEERRORS: %s" % (errs[:3] if errs else []))
        print("R116A_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()
