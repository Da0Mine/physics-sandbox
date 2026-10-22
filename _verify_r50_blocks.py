# -*- coding: utf-8 -*-
"""_verify_r50_blocks.py —— R50 重建（2026-09-23）：用户报的三个 bug 的守卫

## 为什么要"重建"而不是照抄 2026-09-11 的旧期望值
R50 修的三条：
  ① 形状里那个**黄色圆+竖线**（重心标记「金点」）→ 删掉
  ② 「要有重量分布来旋转」→ 手搓 `stepTopple` 每帧力矩增量小于休眠阈值 ⇒ 永远清零 ⇒ 微偏体不会倒
  ③ 两物体叠加不断抖动（极限环）→ W–W 碰撞改用**凸包 + 笔宽半厚**的实心 SAT
**但 R51 之后 W 体整体搬进了内嵌的 Matter.js 世界**（`index.html:8782-8792`）：
  · `stepTopple` 整条没了（grep 0 命中）⇒ ② 现由 Matter 真实刚体承担
  · `bndSolidHit` 唯一调用点 `index.html:5484` 注释自认 "no longer reachable; kept as a guard"
    ⇒ ③ 现在也由 Matter 承担
⇒ 旧期望值（L 形 `+1.1764 rad`、抖动 `≤0.02px`）是**手搓时代**的产物，直接写进判据 = 拿旧物理
  当期望 ⇒ 必然假红。本文件的期望值全部由 `_diag_r50a.py` **实测**（两条基线逐位一致）。

## ★夹具设计里最大的一个坑（本轮实测，别再踩）
**不能用凹形状（L 形）当"微偏体"**：`buildMatterBody` 造的是**凸包**（实测 L 形 6 顶点 → 碰撞体
只剩 5 个，凹点被去掉、底边被填成满宽 104px）⇒ 质心落回支撑区内 ⇒ **物理上就不该倒**。
⇒ 改用**凸的偏心体**：平行四边形（凸包 = 自身），顶边相对底边右移 60px ⇒ 质心 x=50 偏出
  底边 [0,40] 右侧 **10px** ⇒ 实测倒到 **±0.8627 rad**，镜像和 **+0.0005**。

## 判据（末态 + 绝对量；跨现产品 / `R127_pre` 两条基线一致）
  A 无金点  ：4 种形状（方块/方框/圆/三角）内部的金色像素 = 0（+ 取样区非空的夹具自证）
  B 微偏体倾倒 + 镜像对称：|末态角| > 0.05（实测 0.8627）· 镜像和 |th+ + th-| < 0.02（实测 0.0005）
              · 倒完仍贴地（|墨迹下缘 − 地面| < 0.6px）· 碰撞体 4 顶点（夹具自证：凸包没退化）
  C 叠堆不抖：后 40% 窗口内 Δx/Δy 全部 < 1.0px（实测 0.000）· 仍是上下两个体（没穿透/没分离）

用法：`_verify_r50_blocks.py [基线.html]`；末行 `R50BLOCKS_ALL_OK: True`（守卫，在册 QUICK+CORE）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_testout")
OK, FAILED = 0, []

# 判据阈值（实测值见 `_diag_r50a.py`；★不写默认值兜底，缺读数就是 FAIL）
GOLD_ZERO = 0            # 金点必须一个都没有
TOPPLE_MIN = 0.05        # rad；实测 0.8627 —— 「倒了」的下限（约 3°）
MIRROR_MAX = 0.02        # rad；实测 0.0005 —— 镜像两臂末态角之和
FLAT_GAP = 0.6           # px；实测 0.01 —— 倒完之后墨迹下缘仍贴地
JITTER_MAX = 1.0         # px；实测 0.000 —— 叠堆稳态抖动


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# ---- A：4 种形状（互不遮挡），返回每个形状的 bbox ---------------------------------------
ARM_A = r"""(arg)=>{
  clearAll(); GRAV=2600;
  function box(x0,y0,x1,y1){return [[x0,y0],[x1,y0],[x1,y1],[x0,y1]];}
  var made=[];
  function put(pts,opt,tag){
    var B=mkBoundary(pts,opt);
    if(!B||!B.mb)return null;
    var wp=bndPts(B),i,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
    for(i=0;i<wp.length;i++){
      if(wp[i][0]<x0)x0=wp[i][0]; if(wp[i][0]>x1)x1=wp[i][0];
      if(wp[i][1]<y0)y0=wp[i][1]; if(wp[i][1]>y1)y1=wp[i][1];
    }
    made.push({tag:tag,x0:x0,y0:y0,x1:x1,y1:y1});
    return B;
  }
  put(box(200,300,340,440),{shape:'poly',closed:true},'方块');
  put(box(560,300,700,440),{shape:'poly',closed:true},'方框');
  var c=shapeArcPts(880,370,70,70,0,6.283185307179586);
  put(c.pts,{shape:'arc',closed:true,ell:c.ell},'圆');
  put([[1120,440],[1200,300],[1280,440]],{shape:'poly',closed:true},'三角');
  return {made:made,n:bodies.length};
}"""

# ---- B：凸的偏心体（平行四边形）落下；side=+1 向右倒、side=-1 向左倒 ---------------------
ARM_B = r"""(arg)=>{
  clearAll(); GRAV=2600;
  var s=arg.side;
  var raw=[[60,0],[100,0],[40,70],[0,70]];        // 顶边 x∈[60,100]、底边 x∈[0,40] ⇒ 质心 x=50
  var pts=[],i;
  for(i=0;i<raw.length;i++)pts.push([500+s*raw[i][0], 520+raw[i][1]]);
  if(s<0)pts.reverse();
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  if(!B||!B.mb)return {err:'no-body'};
  var wp=bndPts(B),lo=-1e9;
  for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
  Matter.Body.setPosition(B.mb,{x:B.mb.position.x,
    y:B.mb.position.y+((groundY-arg.h)-(lo+BND_INK))});
  B.x=B.mb.position.x;B.y=B.mb.position.y;
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,0);
  Matter.Sleeping.set(B.mb,false);
  window.__B50={B:B,rows:[]};
  if(!window.__B50h){
    window.__B50h=function(){
      var S=window.__B50;
      // ★clearAll 会把旧体的 mb 置 null ⇒ 必须判空：抛异常会**中断同事件里后注册的监听器**。
      if(!S||!S.B||S.B.dead||!S.B.mb)return;
      S.rows.push(+S.B.mb.angle.toFixed(4));
    };
    Matter.Events.on(MW.engine,'afterUpdate',window.__B50h);
  }
  return {ok:true};
}"""

DUMP_B = r"""()=>{var S=window.__B50;if(!S)return {err:'no-diag'};
  var r=S.rows,n=r.length,i,mx=0;
  for(i=0;i<n;i++)if(Math.abs(r[i])>mx)mx=Math.abs(r[i]);
  var B=S.B;
  var wp=bndPts(B),lo=-1e9;
  for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
  return {peak:+mx.toFixed(4),n:n,
          ang:B&&B.mb?+B.mb.angle.toFixed(4):null,
          inkBottom:+(lo+BND_INK).toFixed(2), groundY:groundY,
          nvert:(B&&B.mb&&B.mb.vertices)?B.mb.vertices.length:0,
          parts:(B&&B.mb&&B.mb.parts)?B.mb.parts.length:0};
}"""

# ---- C：两个方块叠放，采样后段抖动 ------------------------------------------------------
ARM_C = r"""(arg)=>{
  clearAll(); GRAV=2600;
  function box(x0,y0,x1,y1){return [[x0,y0],[x1,y0],[x1,y1],[x0,y1]];}
  var A1=mkBoundary(box(600,660,700,716),{shape:'poly',closed:true});
  var B1=mkBoundary(box(610,600,690,656),{shape:'poly',closed:true});
  window.__C50={A:A1,B:B1,rows:[]};
  if(!window.__C50h){
    window.__C50h=function(){
      var S=window.__C50; if(!S||!S.A||!S.A.mb||!S.B||!S.B.mb)return;
      S.rows.push([+S.A.mb.position.y.toFixed(3),+S.B.mb.position.y.toFixed(3),
                   +S.A.mb.position.x.toFixed(3),+S.B.mb.position.x.toFixed(3)]);
    };
    Matter.Events.on(MW.engine,'afterUpdate',window.__C50h);
  }
  return {ok:true};
}"""

DUMP_C = r"""()=>{var S=window.__C50;if(!S)return {err:'no-diag'};
  var r=S.rows,n=r.length;
  function rng(arr,k){var mx=-1e9,mn=1e9,i;for(i=0;i<arr.length;i++){if(arr[i][k]>mx)mx=arr[i][k];if(arr[i][k]<mn)mn=arr[i][k];}
    return +(mx-mn).toFixed(3);}
  var tail=r.slice(Math.floor(n*0.6));
  function inkBottom(X){
    var wp=bndPts(X),lo=-1e9,i;
    for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
    return +(lo+BND_INK).toFixed(2);
  }
  return {n:n, tailN:tail.length,
          dyA:rng(tail,0), dyB:rng(tail,1), dxA:rng(tail,2), dxB:rng(tail,3),
          yA:+(tail.length?tail[tail.length-1][0]:0).toFixed(2),
          yB:+(tail.length?tail[tail.length-1][1]:0).toFixed(2),
          inkBottomA:inkBottom(S.A), groundY:groundY};
}"""


def gold_count(png):
    """★判据量的是**整张截图**（不是 bbox 内）。

    为什么不能用 `bndPts` 的 bbox 当屏幕坐标（本轮实测的坑，2026-09-23）：
    `bndPts` 返回的是**世界坐标**，而截图是**屏幕坐标** —— 实测同一个方块世界 bbox
    y∈[300,440]，金点却画在屏幕 y=638（差 **268px**）⇒ 拿世界坐标框取样区 = **框到了空白**
    ⇒ 产品 0、变异体（把金点画回来）也是 0 ⇒ **改前改后都绿 = 尺子失效**（§43.5 的老坑）。
    ⇒ 改成全画布统计：产品实测 **0**、把金点画回来的变异体 **1214** ⇒ 牙回来了。
    金 = R 高、G 中高、B 明显低（正是那颗重心标记的颜色）。
    """
    from PIL import Image
    im = Image.open(png).convert("RGB")
    px = im.load()
    g = ink = 0
    for y in range(im.height):
        for x in range(im.width):
            r, gg, b = px[x, y]
            if r > 200 and 170 <= gg <= 245 and b < 130 and (r - b) > 90:
                g += 1
            elif r < 90 and gg < 90 and b < 90:
                ink += 1          # 深色墨迹像素（自证：形状真的画出来了）
    return g, ink


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    os.makedirs(OUT, exist_ok=True)
    print("== R50 blocks —— 基线 %s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        # ------------------------------------------------------------ A
        print("组 A 形状内部没有「金点」（R50 ①：重心标记已删）")
        pg.evaluate(A.SETUP, {"scn": "R50A-gold"})
        pg.wait_for_timeout(200)
        made = pg.evaluate(ARM_A)
        pg.wait_for_timeout(1200)
        shot = os.path.join(OUT, "_r50a_gold.png")
        pg.screenshot(path=shot)
        chk("A0 夹具自证：4 个 W 体都建出来了（否则「0 金像素」可能是啥都没画的假绿）",
            made.get("n") == 4 and len(made["made"]) == 4,
            "bodies=%s 形状数=%d" % (made.get("n"), len(made["made"])))
        g, ink = gold_count(shot)
        chk("A1 **整张截图**金像素 == 0（R50 ①：旧版在每个形状的重心画一颗金点 + 11px 竖线）",
            g == GOLD_ZERO,
            "全画布金像素 %d（把金点画回来的变异体实测 1214）" % g)
        chk("A2 形状**真的画出来了**（深色墨迹像素足够多，避免「空白截图也算 0 金像素」）",
            ink > 3000, "深色墨迹像素 %d" % ink)

        # ------------------------------------------------------------ B
        print("组 B 微偏体倾倒 + 镜像对称（R50 ②：「要有重量分布来旋转」）")
        res = {}
        for side in (+1, -1):
            pg.evaluate(A.SETUP, {"scn": "R50B-topple%d" % side})
            pg.wait_for_timeout(150)
            pg.evaluate(ARM_B, {"side": side, "h": 12.0})
            pg.wait_for_timeout(8000)
            res[side] = pg.evaluate(DUMP_B)
        a1 = res[+1].get("ang"); a2 = res[-1].get("ang")
        chk("B0 夹具自证：碰撞体是**凸包未退化**的 4 顶点（凹形状会被填平 ⇒ 质心落回支撑 ⇒ 不该倒）",
            res[+1].get("nvert") == 4 and res[-1].get("nvert") == 4,
            "顶点数 +1臂=%s / −1臂=%s" % (res[+1].get("nvert"), res[-1].get("nvert")))
        chk("B1 微偏体**倒了**（末态 |倾角| > %.2f rad ≈ 3°）" % TOPPLE_MIN,
            a1 is not None and abs(a1) > TOPPLE_MIN,
            "末态角 (+1臂)=%s rad（放下时是 0；实测峰值 %s）" % (a1, res[+1].get("peak")))
        chk("B2 **镜像对称**：两臂末态角之和 |th+ + th−| < %.2f rad" % MIRROR_MAX,
            (a1 is not None and a2 is not None) and abs(a1 + a2) < MIRROR_MAX,
            "th(+1)=%s  th(−1)=%s  和=%s" % (a1, a2,
                                             None if (a1 is None or a2 is None) else round(a1 + a2, 4)))
        chk("B3 倒完之后仍**贴着地面**（|墨迹下缘 − 地面| < %.1fpx）" % FLAT_GAP,
            abs(res[+1].get("inkBottom", 1e9) - res[+1].get("groundY", 0)) < FLAT_GAP,
            "墨迹下缘=%s 地面=%s" % (res[+1].get("inkBottom"), res[+1].get("groundY")))

        # ------------------------------------------------------------ C
        print("组 C 两个方块叠放不抖（R50 ③：叠加抖动 < 1px 且真的叠成堆）")
        pg.evaluate(A.SETUP, {"scn": "R50C-stack"})
        pg.wait_for_timeout(150)
        pg.evaluate(ARM_C, {})
        pg.wait_for_timeout(8000)
        d = pg.evaluate(DUMP_C)
        chk("C0 夹具自证：采到足够多的子步（后段 > 50 点）",
            d["tailN"] > 50, "总采样 %d，后段 %d" % (d["n"], d["tailN"]))
        chk("C1 稳态**不抖**：后段 Δx/Δy 全部 < %.1fpx（旧版是 3.50px 的极限环）" % JITTER_MAX,
            max(d["dyA"], d["dyB"], d["dxA"], d["dxB"]) < JITTER_MAX,
            "Δy下=%.3f Δy上=%.3f Δx下=%.3f Δx上=%.3f" % (d["dyA"], d["dyB"], d["dxA"], d["dxB"]))
        chk("C2 真的**叠成堆**（上体仍在上、没穿透也没分离）",
            d["yB"] < d["yA"] and (d["yA"] - d["yB"]) < 120,
            "上体 y=%.2f < 下体 y=%.2f（相差 %.2fpx）" % (d["yB"], d["yA"], d["yA"] - d["yB"]))
        chk("C3 下体不**陷进地面**（|墨迹下缘 − 地面| < %.1fpx）"
            " —— 位置求解器被砍掉时会陷 46px（M-C 变异体实测）" % FLAT_GAP,
            abs(d.get("inkBottomA", 1e9) - d.get("groundY", 0)) < FLAT_GAP,
            "下体墨迹下缘=%s 地面=%s" % (d.get("inkBottomA"), d.get("groundY")))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R50BLOCKS: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R50BLOCKS_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
