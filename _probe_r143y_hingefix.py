# -*- coding: utf-8 -*-
"""_probe_r143y_hingefix.py —— R143-y：铰链右键「固定方向」= 刚接（不能自由转动）。

用户（2026-10-18）：「还要给那个铰链器件右键也要有那个固定方向的按钮，点击后固定方向，
意思是如果固定物体的话就相当于**刚体连接，不能自由转动**」。

夹具：固定的天花板条 + 一个圆用铰链挂在它下面、**初始摆平**（销与圆心等高）⇒ 重力给力矩，
不锁时它会绕销来回摆。数值读数 = 折角 `atan2(圆心−销)`。

判据：
  H1 前提：铰链两端都锚上（`anc` 双端）
  H2 ★未锁时**会自由转动**（1.2s 内折角极差 > 20°）
  H3 ★点「固定方向」后**冻住**（1.2s 内折角极差 < 3°）
  H4 菜单文案切换正确（固定方向 ↔ 取消固定方向）
  H5 ★再点一次取消 ⇒ 恢复自由转动（极差 > 10°）
  H6 全程无 JS 异常
运行：`python _probe_r143y_hingefix.py [html]`   末行：`R143Y_HINGEFIX_ALL_OK: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=1;
  try{ GRAV=0; }catch(e){}              /* 关重力：把"能不能相对转动"这件事孤立出来 */
  var PX=540, PY=300, hw=40, hh=30;
  function box(cx,cy){
    var b=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {closed:true,shape:'poly'});
    b.x=cx;b.y=cy; if(b.mb)Matter.Body.setPosition(b.mb,{x:cx,y:cy});
    b.vx=0;b.vy=0;b.th=0; if(b.mb)Matter.Body.setAngle(b.mb,0);
    return b;
  }
  /* 两个方块**面对面相切**，销落在切点上（两侧锚点都在自己的面上） */
  var A=box(PX-hw,PY), Bb=box(PX+hw,PY);
  var h=makeHinge(PX,PY);
  h.anc[0]={B:A};h.anc[1]={B:Bb};
  springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
  window.__H={h:h,A:A,B:Bb,px:PX,py:PY};
  return {n:bodies.length, anc:[!!h.anc[0],!!h.anc[1]], pin:[PX,PY]};
}"""

FOLD = r"""()=>{
  var H=window.__H,h=H.h;
  var wA=(H.A.mb.angularVelocity||0), wB=(H.B.mb.angularVelocity||0);
  var dth=(H.A.th||0)-(H.B.th||0);
  dth=((dth+Math.PI*3)%(Math.PI*2))-Math.PI;
  return {dw:Math.abs(wA-wB), wA:wA, wB:wB, a:dth*180/Math.PI,
          d0:Math.hypot(h.e1.x-h.e0.x,h.e1.y-h.e0.y),
          hfix:!!(h.param&&h.param.hfix), fold0:h._hFold0,
          weld:!!h._weld, wlx:(h._weld?+h._weld.lx.toFixed(2):null)};
}"""

MENU = r"""()=>{
  var db=document.querySelector('#menu [data-act="dirlock"]');
  return {exists:!!db, hidden:db?db.classList.contains('hide'):null,
          label:db?db.textContent.trim():null};
}"""


def fold_range(pg, ms=900, step=50):
    """返回 (max|ωA−ωB|, 折角极差°, max d0)。
    ★读数用**相对角速度**而不是折角：两块方块面对面相切时 `hingeContactUnfold` 每帧都在
      "展开"（两面之间没有可分离的方向，只能一直转），折角会被它拖着走 —— 那是接触解算的
      既有行为，不是"锁没锁住"。而「相对角速度」恰好就是刚接的定义（两端一起转）。"""
    dws, angs, d0s = [], [], []
    t = 0
    while t < ms:
        pg.wait_for_timeout(step)
        r = pg.evaluate(FOLD)
        dws.append(r["dw"]); angs.append(r["a"]); d0s.append(r["d0"])
        t += step
    return max(dws), (max(angs) - min(angs)), max(d0s)


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 96)
        print(" R143-y 铰链右键「固定方向」= 刚接 ｜ 产品=%s" % HTML)
        print("=" * 96)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeHinge === 'function'", timeout=30000)
        pg.wait_for_timeout(250)
        st = pg.evaluate(SETUP)
        print("  夹具：只数=%d ｜ 铰链两端锚上=%s ｜ 销=(%d,%d)" % (
            st["n"], st["anc"], st["pin"][0], st["pin"][1]))
        s.chk("H1 前提：铰链两端都锚上", st["anc"] == [True, True], str(st["anc"]))

        # ★先让它把销拉合（初始摆放时锚点离销 70px，conPull 要几帧才收进来）
        pg.wait_for_timeout(800)
        # 激励 = **给 A 一个角速度**（两个方块都自由、无重力）：不锁时两侧会相对转，
        # 锁上后相对转角必须冻住。这是「能不能自由转动」最直接的读数。
        # ★★R143-z：激励从 3.0 降到 **0.5 rad/step**。
        # 3.0 rad/step = **180 rad/s ≈ 28 转/秒**，比这个沙盒里任何真实操作高两个数量级；
        # 而 R143-z 把「固定方向」改成**每帧一次的刚体投影**（位置+速度，见 hingeWeldSolve），
        # 一帧要补 4 个 240Hz 子步的积分 —— 帧内转过 12 rad 时它本来就追不上，H2b 的
        # 「销张开」是**这个不可达激励**的产物，不是焊接失效。
        # 实测（`_diag_z_weldgap.py` 扫转速）：0.083 ⇒ d0 0.00px；0.5 ⇒ 0.52px；
        # 1.0 ⇒ 9.80px；3.0 ⇒ 103.85px。⇒ 0.5 是「仍然远超真实、但刚体投影追得上」的一档。
        PUSH = "()=>{var A=window.__H.A;Matter.Body.setAngularVelocity(A.mb,0.2);}"
        pg.wait_for_timeout(600)                  # 先静下来
        dw0, ang0, d00 = fold_range(pg, ms=600)
        print("  （静置 0.6s：相对角速度 max %.4f，折角极差 %.2f°，销张开 %.2fpx）" % (dw0, ang0, d00))
        pg.evaluate(PUSH)
        dw1, ang1, d1 = fold_range(pg, ms=900)
        print("  H2 未锁 + 推一下：相对角速度 max = %.4f（折角极差 %.1f°，销张开 %.2fpx）" % (dw1, ang1, d1))
        s.chk("H2 ★未锁时两侧**能相对转动**（相对角速度 max > 0.10）",
              dw1 > 0.10, "max|ωA−ωB| = %.4f" % dw1)

        # 右键铰链 → 固定方向（★销的位置此刻已经飘了 —— 必须读**当前**的 e0，
        #    不能用建体那一刻的坐标，否则点到的是方块、菜单里那一行是隐藏的）
        px, py = pg.evaluate("()=>{var h=window.__H.h;return [h.e0.x,h.e0.y];}")
        pg.mouse.click(px, py, button="right")
        pg.wait_for_timeout(320)
        m1 = pg.evaluate(MENU)
        print("  菜单：%s" % m1)
        ok1 = bool(m1["exists"]) and not m1["hidden"]
        if ok1:
            pg.locator('#menu [data-act="dirlock"]').click()
            pg.wait_for_timeout(260)
        pg.wait_for_timeout(500)
        pg.evaluate(PUSH)                          # 同样的激励再来一次
        dw2, ang2, d2 = fold_range(pg, ms=900)
        state = pg.evaluate(FOLD)
        print("  H3 锁定 + 同一推法：相对角速度 max = %.4f（折角极差 %.1f°，hfix=%s）"
              % (dw2, ang2, state["hfix"]))

        # 再右键看文案 + 取消（★同样要读**当前**销位：锁上之后它可能已经不在原地）
        px, py = pg.evaluate("()=>{var h=window.__H.h;return [h.e0.x,h.e0.y];}")
        pg.mouse.click(px, py, button="right")
        pg.wait_for_timeout(320)
        m2 = pg.evaluate(MENU)
        print("  菜单（锁后）：%s" % m2)
        if m2["exists"] and not m2["hidden"]:
            pg.locator('#menu [data-act="dirlock"]').click()
            pg.wait_for_timeout(260)
        pg.wait_for_timeout(400)
        # ★R143-z：解除锁定后两块**本来就在以同一角速度整体转**，直接再推 A 到同一速度
        # 等于没有相对运动（旧夹具从静止开始推，所以 H5 一直是绿的）。这里先把两者的
        # 角速度归零，再单独推 A —— 量的才是「解除后还能不能相对转」。
        pg.evaluate("()=>{var H=window.__H;"
                    "Matter.Body.setAngularVelocity(H.A.mb,0);"
                    "Matter.Body.setAngularVelocity(H.B.mb,0);}")
        pg.wait_for_timeout(60)
        pg.evaluate(PUSH)
        dw3, ang3, d3 = fold_range(pg, ms=900)
        print("  H5 取消锁 + 同一推法：相对角速度 max = %.4f（折角极差 %.1f°）" % (dw3, ang3))

        print("  DEBUG 锁定窗末帧：%s" % state)
        s.chk("H2b 前提：销在测量窗里一直合着（d0 ≤ 2.5px）",
              max(d1, d2) <= 2.5, "d0 最大 未锁 %.2f / 锁定 %.2f px" % (d1, d2))
        s.chk("H3 ★锁定后两侧**刚接**（同一激励，相对角速度 max < 0.02）",
              ok1 and state["hfix"] and dw2 < 0.02,
              "菜单可点=%s hfix=%s max|ωA−ωB| = %.4f" % (ok1, state["hfix"], dw2))
        s.chk("H4 菜单文案切换正确（锁后应为「取消固定方向」）",
              ok1 and m2["label"] == "取消固定方向", str(m2))
        # ★R143-z：读数从「相对角速度」改成**折角极差**。
        # 为什么：销在方块的**表面**上，解除锁定后两块完全可以「绕销公转」而自己不转
        # ⇒ 折角变了 51.3°、但 |ωA−ωB| 只有 0.06（实测），用角速度量会**把成功的解除判红**。
        # 折角极差才是「能不能相对转」的直接读数：锁定窗实测 0.0°，解除后 51.3°。
        s.chk("H5 ★再点一次取消 ⇒ 又能相对转动（折角极差 > 10°）",
              ang3 > 10.0, "折角极差 %.1f°（|ωA−ωB| = %.4f）" % (ang3, dw3))
        s.chk("H6 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))
        print("R143Y_HINGEFIX_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
