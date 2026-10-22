# -*- coding: utf-8 -*-
"""_verify_r143r_rectcorner.py —— R143-r 守卫①：矩形**拖角点**（对角固定、两条邻边一起变）。

用户原话（R143-q 之后）：
> 「还有在矩形的形状调节时，鼠标在**四个点**拖动时**直接改变点的位置**，也就是**两个边一起变**」

改前（真鼠标量过，见 `_diag_r143r_rectcorner.py`）：
  · 角上两条边都近 ⇒ 按距离决胜只挑一条 ⇒ `data-edge='x'`/`'y'` ⇒ **一次只动一条边**；
  · 尺寸 `|lx−中心|×2` = 绕包围盒中心对称伸缩 ⇒ **对边也跟着动**。
     实测：拖 LT 角 ⇒ **对角 RB 漂 69.60px**。
改后：角上（两条边**同时**近）走 `wSetRectCorner` ⇒ `data-edge='c0'..'c3'`、
      **对角固定**、被拖角跟到指针、两条邻边同时变、对边不动。
判据（期望值全部由几何自洽推出，不看产品实现）：
  A ★★**对角**世界位置不动（松手后 ∧ 拖动中途 都 ≤1.5px）——改前 69.60/35.00 ⇒ 红
  B ★★**被拖角**落到指针上（≤1.5px）
  C ★★两条**邻边**的另一个端点：只沿被拖方向动、另一轴不动（≤1.5px）
  C2 ★该端点也跟到**目标的同一条轴**上（≤1.5px）——「两个边一起变」
  D ★★**转过的矩形**同样成立（th=35°）——「判据只在单一姿态下测 = 瞎的」
  G ★**边手柄不许被角手柄吃掉**（改动的反向自检）：在**边的中点**悬浮仍是 `data-edge='x'`，
     且拖完之后**中心不动**（绕中心对称伸缩的既有语义一个字没变）
  Z 全程无 JS 异常

运行：`python _verify_r143r_rectcorner.py [html]`   末行：`R143R_RECTCORNER_ALL_OK: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""([deg])=>{
  clearAll();
  if(typeof GRAV!=='undefined')GRAV=2600;
  TIME_SCALE=0;
  var r=shapeDefault('rect',700,350);
  var B=mkBoundary(r.pts,{shape:'rect',closed:true});
  if(!B)return {err:'no-body'};
  B.wedit=true;
  if(deg){B.th=deg*Math.PI/180;rebuildWBody(B,B.th);}
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  B.fixed=true;
  window.__B=B;
  /* ★四角**自己算**（不调 wBoxOf/wWorldOf）—— 判据与被测实现是两条独立来源 */
  window.__corners=function(bb){
    var c=Math.cos(bb.th||0),s=Math.sin(bb.th||0),i,p;
    var mnx=1e18,mxx=-1e18,mny=1e18,mxy=-1e18;
    for(i=0;i<bb.pts.length;i++){p=bb.pts[i];
      if(p[0]<mnx)mnx=p[0]; if(p[0]>mxx)mxx=p[0];
      if(p[1]<mny)mny=p[1]; if(p[1]>mxy)mxy=p[1];}
    var loc=[[mnx,mny],[mxx,mny],[mxx,mxy],[mnx,mxy]],out=[];
    for(i=0;i<4;i++)out.push({x:bb.x+loc[i][0]*c-loc[i][1]*s,
                              y:bb.x*0+bb.y+loc[i][0]*s+loc[i][1]*c});
    return out;
  };
  /* 边中点（世界）：本地取「左边中点」= ((mnx+mxx)/2 取 mnx, (mny+mxy)/2) —— 用本地 bbox 现算 */
  window.__edgeMid=function(bb){
    var c=Math.cos(bb.th||0),s=Math.sin(bb.th||0),i,p;
    var mnx=1e18,mxx=-1e18,mny=1e18,mxy=-1e18;
    for(i=0;i<bb.pts.length;i++){p=bb.pts[i];
      if(p[0]<mnx)mnx=p[0]; if(p[0]>mxx)mxx=p[0];
      if(p[1]<mny)mny=p[1]; if(p[1]>mxy)mxy=p[1];}
    var lx=mnx,ly=(mny+mxy)/2;
    return {x:bb.x+lx*c-ly*s, y:bb.y+lx*s+ly*c};
  };
  return {err:null,th:B.th||0,corners:window.__corners(B),edge:window.__edgeMid(B),
          ctr:{x:B.x,y:B.y}};
}"""

SNAP = r"""()=>{
  var B=window.__B;
  if(!B||B.dead)return {err:'dead'};
  var h=document.getElementById('wres');
  /* ★物理体那一侧（照 `_verify_r143e_sizeedit.py` 的 E13/E14 口径）：
     Matter 顶点的**世界 x 跨度** + `mb.position`。
     ★为什么必须量它：只量 `B.pts` 的话，「只改 pts 不重建物理体」的实现**也能全绿**
       —— 那正是历史 bug `1791344698852`（看着大了、碰撞还是旧尺寸）。
     ★x 跨度只在 th=0 时等于「宽 + 墨厚」；转过的姿态下世界跨度会把宽高混起来 ⇒
       这一条只在轴对齐那支断言（另行说明）。 */
  var m=B.mb,v=(m&&m.vertices)||[],i,mxx=-1e18,mnx=1e18;
  for(i=0;i<v.length;i++){if(v[i].x>mxx)mxx=v[i].x;if(v[i].x<mnx)mnx=v[i].x;}
  var q=wRectWH(B);
  return {corners:window.__corners(B),ctr:{x:B.x,y:B.y},th:B.th||0,
          wh:{w:q.w,h:q.h},
          ink:(typeof BND_INK!=='undefined')?BND_INK:null,
          mbW:v.length?(mxx-mnx):null,
          mbPos:m?{x:m.position.x,y:m.position.y}:null,
          res:{on:h.classList.contains('on'),edge:h.getAttribute('data-edge')}};
}"""


def d(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def arm(s, pg, deg, dragi=0, tag=""):
    """一条臂：建体 → 悬角 → 拖角 → 量四条。返回断言用的一组数（不做断言，交给调用方）。"""
    st = pg.evaluate(SETUP, [deg])
    if st.get("err"):
        return {"err": st["err"]}
    c0 = st["corners"]
    start = c0[dragi]
    pin_i = (dragi + 2) % 4
    target = {"x": start["x"] - 70.0, "y": start["y"] - 45.0}

    pg.mouse.move(start["x"], start["y"])
    pg.wait_for_timeout(180)
    hov = pg.evaluate(SNAP)
    edge = str((hov.get("res") or {}).get("edge") or "")

    pg.mouse.down()
    pg.wait_for_timeout(60)
    mid = {"x": (start["x"] + target["x"]) / 2, "y": (start["y"] + target["y"]) / 2}
    pg.mouse.move(mid["x"], mid["y"])
    pg.wait_for_timeout(140)
    pin_mid = d(pg.evaluate(SNAP)["corners"][pin_i], c0[pin_i])
    pg.mouse.move(target["x"], target["y"])
    pg.wait_for_timeout(140)
    pg.mouse.move(target["x"] + 0.4, target["y"] + 0.4)
    pg.wait_for_timeout(160)
    pg.mouse.up()
    pg.wait_for_timeout(140)
    af = pg.evaluate(SNAP)
    if af.get("err"):
        return {"err": af["err"]}
    c1 = af["corners"]
    order = ["LT", "RT", "RB", "LB"]
    print("  ── %s（th=%s）──" % (tag, deg))
    print("     手柄 data-edge=%r ｜ 定点 %s 漂移：中途 %.2f / 松手后 %.2f px"
          % (edge, order[pin_i], pin_mid, d(c1[pin_i], c0[pin_i])))
    print("     被拖角 %s ↔ 指针 = %.2f px ｜ 邻边另一端：%s Δx=%.2f Δy=%.2f ｜ %s Δx=%.2f Δy=%.2f"
          % (order[dragi], d(c1[dragi], target),
             order[(dragi + 1) % 4], abs(c1[(dragi + 1) % 4]["x"] - c0[(dragi + 1) % 4]["x"]),
             abs(c1[(dragi + 1) % 4]["y"] - c0[(dragi + 1) % 4]["y"]),
             order[(dragi + 3) % 4], abs(c1[(dragi + 3) % 4]["x"] - c0[(dragi + 3) % 4]["x"]),
             abs(c1[(dragi + 3) % 4]["y"] - c0[(dragi + 3) % 4]["y"])))
    return {"err": None, "edge": edge, "c0": c0, "c1": c1, "pin_i": pin_i, "dragi": dragi,
            "pin": d(c1[pin_i], c0[pin_i]), "pin_mid": pin_mid,
            "drag": d(c1[dragi], target), "target": target, "th": st["th"],
            "wh": af.get("wh"), "ink": af.get("ink"), "mbW": af.get("mbW"),
            "mbPos": af.get("mbPos"), "B": af.get("ctr")}


def loc(p, origin, th):
    """世界点 -> **以 `origin` 为原点、按体姿态转回本地**的坐标。
    ★★为什么必须有这一步（第一版判据的错就在这）：矩形的「邻边」在**体本地系**里恒为
      x 轴/y 轴方向，但体被转过 θ 之后，它在**世界系**里两个轴都有分量
      ⇒ 拿世界 Δx/Δy 去断言「只有被拖方向变」在 th≠0 时**必然假红**
      （实测 th=35°：LB 的世界 Δx=67.66 Δy=47.37，看着像"两个轴都变了"，其实本地只有 Δx）。
      转到本地系再看 ⇒ 判据在任意姿态下同一个形式，且 th=0 时与原式**逐字等价**。"""
    c, s = math.cos(th), math.sin(th)
    dx, dy = p["x"] - origin["x"], p["y"] - origin["y"]
    return {"x": c * dx + s * dy, "y": -s * dx + c * dy}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        print("=" * 92)
        print(" R143-r ① 矩形拖角点（对角固定 / 两个边一起变）｜ 产品=%s" % HTML)
        print("=" * 92)

        # ── 臂 1 / 臂 2：不转 / 转 35° ────────────────────────────────
        for deg, tag in ((0, "轴对齐"), (35, "转过 35°")):
            a = arm(s, pg, deg, 0, tag)
            if a.get("err"):
                s.chk("%s 建体/拖动失败" % tag, False, str(a["err"]))
                continue
            s.chk("%s E ★角上 `data-edge` 是 `c*`（改前是 x/y）" % tag,
                  a["edge"][:1] == "c", "edge=%r" % a["edge"])
            s.chk("%s A ★★**对角不动**（松手后 ≤1.5px ∧ 拖动中途 ≤1.5px）——改前 69.60/35.00"
                  % tag, a["pin"] <= 1.5 and a["pin_mid"] <= 1.5,
                  "松手 %.2f ｜ 中途 %.2f" % (a["pin"], a["pin_mid"]))
            s.chk("%s B ★★被拖角落到指针上（≤1.5px）" % tag, a["drag"] <= 1.5,
                  "%.2f px" % a["drag"])
            # 邻边另一端：拖 LT ⇒ 在**体本地系**里 RT 只该 Δy、LB 只该 Δx
            #   （原点取被钉住的那个角 —— 它在世界系里**不动**，是最好的公共基准）
            org = a["c0"][a["pin_i"]]
            th = a["th"]
            l0rt, l1rt = loc(a["c0"][1], org, th), loc(a["c1"][1], org, th)
            l0lb, l1lb = loc(a["c0"][3], org, th), loc(a["c1"][3], org, th)
            ltgt = loc(a["target"], org, th)
            rt_dx = abs(l1rt["x"] - l0rt["x"])
            lb_dy = abs(l1lb["y"] - l0lb["y"])
            s.chk("%s C ★★两条邻边各只沿被拖方向变（**体本地系**里另一轴 ≤1.5px）" % tag,
                  rt_dx <= 1.5 and lb_dy <= 1.5,
                  "RT 本地Δx=%.2f ｜ LB 本地Δy=%.2f（该姿态 th=%.0f°）" % (rt_dx, lb_dy, math.degrees(th)))
            s.chk("%s C2 ★★邻边端点也跟到目标的同一轴（≤1.5px）——「两个边一起变」" % tag,
                  abs(l1rt["y"] - ltgt["y"]) <= 1.5 and abs(l1lb["x"] - ltgt["x"]) <= 1.5,
                  "RT 本地y↔目标 %.2f ｜ LB 本地x↔目标 %.2f"
                  % (abs(l1rt["y"] - ltgt["y"]), abs(l1lb["x"] - ltgt["x"])))
            # ★F：**物理体必须跟着走**（照 E13/E14 口径）—— 只量 B.pts 的话，
            #   「只改 pts 不重建」的历史实现（bug 1791344698852）也能全绿。
            mpos = a["mbPos"] or {}
            posgap = math.hypot((mpos.get("x") or 0) - a["B"]["x"],
                                (mpos.get("y") or 0) - a["B"]["y"]) if mpos else 1e9
            s.chk("%s F1 ★★物理体质心 == 体原点 `B.x/y`（≤1.5px）—— 拖角把它搬过，物理体必须跟上" % tag,
                  posgap <= 1.5, "%.2f px（mb=%s B=%s）" % (posgap, a["mbPos"], a["B"]))
            if deg == 0 and a["mbW"] is not None and a["ink"] is not None:
                want = a["wh"]["w"] + 2 * a["ink"]
                s.chk("%s F2 ★★物理体顶点 x 跨度 == 宽 + 2×墨厚（±3px）—— 「看着大了、碰撞还是旧尺寸」"
                      "那条 bug 的同类" % tag,
                      abs(a["mbW"] - want) <= 3.0,
                      "mbW=%.2f 期望=%.2f（宽 %.2f 墨 %.2f）"
                      % (a["mbW"], want, a["wh"]["w"], a["ink"]))

        # ── 臂 3：**边中点**仍走边手柄、且中心不动（反向自检）────────────
        st = pg.evaluate(SETUP, [0])
        e0 = st["edge"]
        ctr0 = st["ctr"]
        pg.mouse.move(e0["x"], e0["y"])
        pg.wait_for_timeout(180)
        hov = pg.evaluate(SNAP)
        edge = str((hov.get("res") or {}).get("edge") or "")
        print("  ── 边中点（反向自检）──")
        print("     data-edge=%r（应为 'x'）" % edge)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        pg.mouse.move(e0["x"] - 40, e0["y"])
        pg.wait_for_timeout(140)
        pg.mouse.move(e0["x"] - 60, e0["y"])
        pg.wait_for_timeout(160)
        pg.mouse.up()
        pg.wait_for_timeout(140)
        af = pg.evaluate(SNAP)
        ctr1 = af["ctr"]
        cshift = d(ctr0, ctr1)
        print("     拖完中心位移 = %.2f px（既有的「绕中心对称伸缩」语义 ⇒ 应 ≈0）" % cshift)
        s.chk("G ★边手柄**不许被角手柄吃掉**：边中点仍是 `data-edge='x'` 且拖完中心不动（≤1.5px）",
              edge == "x" and cshift <= 1.5, "edge=%r 中心位移=%.2f" % (edge, cshift))

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143R_RECTCORNER_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
