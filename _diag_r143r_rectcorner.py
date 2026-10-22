# -*- coding: utf-8 -*-
"""_diag_r143r_rectcorner.py —— R143-r ②：矩形**拖角点**（对角固定、两条邻边同时变）。

用户原话（第十一批之后）：
> 「还有在矩形的形状调节时，鼠标在**四个点**拖动时**直接改变点的位置**，也就是**两个边一起变**」

改前行为（读码 + 本探针量）：
  · 矩形的尺寸手柄**按边分流**（贴近竖边 → `data-edge='x'` 改宽；贴近横边 → `'y'` 改高）；
  · 角上两条边都近 ⇒ **按距离决胜**只挑一条 ⇒ **一次只动一条边**；
  · 且尺寸是 `|lx−中心|×2` = **绕包围盒中心对称伸缩** ⇒ **对边也跟着动**。
改后行为：
  · 两条边**同时**近 ⇒ 认作**角**（`data-edge='c0'..'c3'`）⇒ `wSetRectCorner`：
    **对角固定**、被拖的角跟到指针、两条邻边同时变、对边不动。
判据（本探针量，期望值由几何自洽推出，不看产品实现）：
  A ★**对角**（被拖角的对角）世界位置 **不动**（≤ 1.5px）——「定点」；
  B ★**被拖角**落到指针上（≤ 1.5px）——「直接改变点的位置」；
  C ★**两条邻边各自的另一个端点**：只沿被拖方向动、另一轴**不动**（≤ 1.5px）
    —— 这正是「**两个边一起变**」而不是「绕中心对称缩」；
  D ★**对边**（另外两个角组成的边）位置不动（由 A 推出，单独量一次更直白）；
  E ★手柄的 `data-edge` 在角上是 `c*`（改前是 `x`/`y`）；
  Z 全程无 JS 异常。
用法：`python _diag_r143r_rectcorner.py [html]`
末行：`R143R_RECTCORNER_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

# 建一个矩形并进「形状调节」态；四角**自己算**（不走 wBoxOf/wWorldOf，保证是独立来源）
SETUP = r"""()=>{
  clearAll();
  if(typeof GRAV!=='undefined')GRAV=2600;
  TIME_SCALE=0;
  var r=shapeDefault('rect',700,350);
  var B=mkBoundary(r.pts,{shape:'rect',closed:true});
  if(!B)return {err:'no-body'};
  B.wedit=true;
  window.__B=B;
  window.__corners=function(bb){
    var c=Math.cos(bb.th||0),s=Math.sin(bb.th||0),i,p;
    var mnx=1e18,mxx=-1e18,mny=1e18,mxy=-1e18;
    for(i=0;i<bb.pts.length;i++){p=bb.pts[i];
      if(p[0]<mnx)mnx=p[0]; if(p[0]>mxx)mxx=p[0];
      if(p[1]<mny)mny=p[1]; if(p[1]>mxy)mxy=p[1];}
    var loc=[[mnx,mny],[mxx,mny],[mxx,mxy],[mnx,mxy]],out=[];
    for(i=0;i<4;i++)out.push({x:bb.x+loc[i][0]*c-loc[i][1]*s,
                              y:bb.y+loc[i][0]*s+loc[i][1]*c});
    return out;
  };
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  B.fixed=true;
  return {err:null,th:B.th||0,corners:window.__corners(B),
          wh:(function(){var q=wRectWH(B);return {w:q.w,h:q.h};})()};
}"""

SNAP = r"""()=>{
  var B=window.__B;
  if(!B||B.dead)return {err:'dead'};
  var h=document.getElementById('wres');
  return {corners:window.__corners(B),
          th:B.th||0,
          wh:(function(){var q=wRectWH(B);return {w:q.w,h:q.h};})(),
          res:{on:h.classList.contains('on'),edge:h.getAttribute('data-edge'),
               left:h.style.left,top:h.style.top}};
}"""


def d(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        if st.get("err"):
            print("!! 建体失败:", st["err"]); print("R143R_RECTCORNER_MEASURED: False"); return
        c0 = st["corners"]
        print("=" * 92)
        print(" R143-r ② 矩形拖角点 ｜ 产品=%s" % HTML)
        print("=" * 92)
        print("  矩形 %s ｜ 四角 LT/RT/RB/LB ="
              % str(st["wh"]))
        for i, nm in enumerate("LT RT RB LB".split()):
            print("     %s = (%.1f, %.1f)" % (nm, c0[i]["x"], c0[i]["y"]))

        # 拖 **LT（索引 0）**，定点应是 **RB（索引 2）**
        DRAGI, PINI = 0, 2
        start = c0[DRAGI]
        target = {"x": start["x"] - 70.0, "y": start["y"] - 45.0}   # 往左上拖

        pg.mouse.move(start["x"], start["y"])
        pg.wait_for_timeout(180)
        hov = pg.evaluate(SNAP)
        print("")
        print("  悬浮在 LT 角：手柄 on=%s data-edge=%r"
              % (hov["res"]["on"], hov["res"]["edge"]))
        s.chk("E ★角上出手柄且 `data-edge` 是 `c*`（改前这里是 x/y）",
              hov["res"]["on"] is True and str(hov["res"]["edge"] or "")[:1] == "c",
              "on=%s edge=%r" % (hov["res"]["on"], hov["res"]["edge"]))

        pg.mouse.down()
        pg.wait_for_timeout(60)
        # 中途：先移一半，量一次（定点必须在**拖动过程中**也不动）
        mid = {"x": (start["x"] + target["x"]) / 2, "y": (start["y"] + target["y"]) / 2}
        pg.mouse.move(mid["x"], mid["y"])
        pg.wait_for_timeout(140)
        mdrag = pg.evaluate(SNAP)
        pin_mid = d(mdrag["corners"][PINI], c0[PINI])
        print("  拖到中途（%.1f,%.1f）：定点 RB 漂移 = %.2f px"
              % (mid["x"], mid["y"], pin_mid))
        pg.mouse.move(target["x"], target["y"])
        pg.wait_for_timeout(140)
        pg.mouse.move(target["x"] + 0.4, target["y"] + 0.4)
        pg.wait_for_timeout(160)
        pg.mouse.up()
        pg.wait_for_timeout(140)
        after = pg.evaluate(SNAP)
        if after.get("err"):
            print("!! 拖完读不到体:", after["err"]); print("R143R_RECTCORNER_MEASURED: False"); return
        c1 = after["corners"]
        print("")
        print("  松手后四角：")
        for i, nm in enumerate("LT RT RB LB".split()):
            print("     %-3s (%.1f, %.1f)  ← 位移 %.2f px"
                  % (nm, c1[i]["x"], c1[i]["y"], d(c1[i], c0[i])))
        print("  新尺寸 %s（旧 %s）" % (after["wh"], st["wh"]))

        pin = d(c1[PINI], c0[PINI])
        drag = d(c1[DRAGI], target)
        pin_mid_ok = pin_mid <= 1.5
        # 邻边另一端：RT 只该在 y 上动（LT 的上边与右边）；LB 只该在 x 上动
        rt_dx = abs(c1[1]["x"] - c0[1]["x"]); rt_dy = abs(c1[1]["y"] - c0[1]["y"])
        lb_dx = abs(c1[3]["x"] - c0[3]["x"]); lb_dy = abs(c1[3]["y"] - c0[3]["y"])
        moved_rt_y = abs(c1[1]["y"] - target["y"])
        moved_lb_x = abs(c1[3]["x"] - target["x"])
        print("")
        print("  A 定点 RB 漂移（松手后）= %.2f px（拖动中途 %.2f）" % (pin, pin_mid))
        print("  B 被拖角 LT ↔ 指针 = %.2f px" % drag)
        print("  C RT：Δx=%.2f（应≈0）Δy=%.2f（应≈|Δ|）｜ y 落在目标 %.2f px"
              % (rt_dx, rt_dy, moved_rt_y))
        print("    LB：Δy=%.2f（应≈0）Δx=%.2f（应≈|Δ|）｜ x 落在目标 %.2f px"
              % (lb_dy, lb_dx, moved_lb_x))
        print("  D 对边（RB–LB 与 RB–RT 那两条）不动 ⇒ 由 A + LB 的 Δy / RT 的 Δx 三条共同钉住")

        s.chk("A ★★对角（RB）**不动**（松手后 ≤1.5px 且拖动中途 ≤1.5px）",
              pin <= 1.5 and pin_mid_ok, "松手 %.2f ｜ 中途 %.2f" % (pin, pin_mid))
        s.chk("B ★★被拖角（LT）落到指针上（≤1.5px）——「直接改变点的位置」",
              drag <= 1.5, "%.2f px" % drag)
        s.chk("C ★★两条**邻边**各自只有被拖方向变：RT 只 Δy、LB 只 Δx（另一轴 ≤1.5px）",
              rt_dx <= 1.5 and lb_dy <= 1.5, "RT Δx=%.2f ｜ LB Δy=%.2f" % (rt_dx, lb_dy))
        s.chk("C2 ★邻边另一个端点也跟到目标的同一条轴上（≤1.5px）——「两个边一起变」",
              moved_rt_y <= 1.5 and moved_lb_x <= 1.5,
              "RT.y↔目标 %.2f ｜ LB.x↔目标 %.2f" % (moved_rt_y, moved_lb_x))
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143R_RECTCORNER_MEASURED: %s" % (not s.failed))


if __name__ == "__main__":
    main()
