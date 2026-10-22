# -*- coding: utf-8 -*-
"""_diag_r50a.py —— **定位仪器（不入册）**：为重建 `_verify_r50_blocks.py` 先量当前基线

## 为什么必须先量（不能照抄 2026-09-11 的旧期望值）
R50（2026-09-11）修的是用户报的三个 bug：
  ① 形状里那个**黄色圆+竖线**（重心标记「金点」）→ 删掉
  ② 「要有重量分布来旋转」→ `stepTopple` 每帧力矩增量小于休眠阈值 ⇒ 永远清零 ⇒ 微偏体不会倒；
     修法 = 休眠判据改用**稳态值** `|alpha|*dt*damp/(1-damp)`，阈值 1e-4 rad/s
  ③ 两物体叠加不断抖动（极限环）→ W–W 碰撞改用**凸包 + 笔宽半厚**的实心 SAT
但 **R51 之后 W 体整体搬进了内嵌的 Matter.js 世界**（`index.html:8782-8792` 的文档写明）：
  · `stepTopple` **整条没了**（grep `stepTopple` = 0 命中）⇒ ② 现由 Matter 真实刚体承担
  · `bndSolidHit` 唯一调用点 `index.html:5484` 注释自认 **"(no longer reachable; kept as a guard)"**
    （W–W 那条在 `5472` 就 `continue` 交给 Matter 了）⇒ ③ 现在也由 Matter 承担
⇒ **三条里两条的实现换了**。旧期望值（L 形 `+1.1764 rad`、抖动 `≤0.02px`）是手搓时代的产物，
  直接写进判据 = 拿旧物理当期望 ⇒ 必然假红。★**先量后改**。

## 本文件量什么（三条臂，在「现产品」与「R127_pre」两条基线上各跑一遍）
  A 金点 ：画 4 种形状（方块/圆/三角/L 形），截图 → PIL 统计**形状内部**的金色像素数
  B 倾倒 ：L 形（重心偏出支撑 ~6.9px）自由落下 → 跑 8s → 末态角；**镜像体**同样处理
           ⇒ 看「倒不倒」+「镜像对称（th_A ≈ −th_B）」
  C 叠堆 ：两个方块叠放 → 跑 8s → 后 40% 窗口内各自位置的极差（抖动量）

★不入册：末行只报 `R50A_DONE`。用法：`_diag_r50a.py [基线.html]`
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_testout")


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# ---- A：画 4 种形状（居中放置、互不遮挡） -----------------------------------------------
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
  put(box(560,300,700,440),{shape:'poly',closed:true},'方框2');
  var c=shapeArcPts(880,370,70,70,0,6.283185307179586);
  put(c.pts,{shape:'arc',closed:true,ell:c.ell},'圆');
  put([[1120,440],[1200,300],[1280,440]],{shape:'poly',closed:true},'三角');
  return {made:made};
}"""

# ---- B：L 形（重心偏出底边支撑）落下；side=+1 向右伸、side=-1 向左伸（镜像） -------------
# ★★为什么**不能**用 L 形（本轮实测，2026-09-23）：L 形是**凹**的，而 `buildMatterBody` 造出来的是
#   **凸包**（实测 L 形 6 个顶点 → 碰撞体只有 5 个，凹点 (530,580) 被去掉，底边被填成满宽 104px）
#   ⇒ 质心落回支撑区内 ⇒ 物理上**就不该倒**。用凹形状测「微偏体倾倒」= 拿一个不可能倒的形状当夹具。
#   ⇒ 改用**凸的偏心体**：平行四边形（凸包 = 自身），顶边相对底边右移 60px ⇒ 质心 x=50 偏出底边
#     [0,40] 右侧 **10px** ⇒ 会向右倒；镜像体向左倒。
ARM_B = r"""(arg)=>{
  clearAll(); GRAV=2600;
  var s=arg.side;
  var raw=[[60,0],[100,0],[40,70],[0,70]];        // 顶边 x∈[60,100]、底边 x∈[0,40] ⇒ 质心 x=50
  var pts=[],i;
  for(i=0;i<raw.length;i++)pts.push([500+s*raw[i][0], 520+raw[i][1]]);
  if(s<0)pts.reverse();                            // 镜像会翻转绕向，反转回来保持顺时针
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
      // ★clearAll 会把旧体的 mb 置 null ⇒ 必须判空，否则抛异常会**中断同事件里后注册的
      //   其它监听器**（本轮 C 组的 rows 就是这么变成 0 的）。
      if(!S||!S.B||S.B.dead||!S.B.mb)return;
      S.rows.push(+S.B.mb.angle.toFixed(4));
    };
    Matter.Events.on(MW.engine,'afterUpdate',window.__B50h);
  }
  return {ok:true,cx:+B.mb.position.x.toFixed(2),parts:(B.mb.parts?B.mb.parts.length:1),
          isStatic:!!B.mb.isStatic,isSleeping:!!B.mb.isSleeping,fixed:!!B.fixed,
          mass:+(+B.mb.mass).toFixed(3),I:+(+B.mb.inertia).toFixed(1)};
}"""

DUMP_B = r"""()=>{var S=window.__B50;if(!S)return {err:'no-diag'};
  var r=S.rows,n=r.length,i,mx=0;
  for(i=0;i<n;i++)if(Math.abs(r[i])>mx)mx=Math.abs(r[i]);
  return {peak:+mx.toFixed(4),n:n,
          th:S.B?+S.B.th.toFixed(4):null,ang:S.B&&S.B.mb?+S.B.mb.angle.toFixed(4):null,
          y:S.B&&S.B.mb?+S.B.mb.position.y.toFixed(2):null,
          isStatic:S.B&&S.B.mb?!!S.B.mb.isStatic:null,
          isSleeping:S.B&&S.B.mb?!!S.B.mb.isSleeping:null,
          fixed:S.B?!!S.B.fixed:null,parts:S.B&&S.B.mb&&S.B.mb.parts?S.B.mb.parts.length:1,
          // ★碰撞体到底长什么样？L 形是**凹**的 —— 若 mb 只有 1 个 part，那它多半是**凸包**
          //   （凹口被填平 ⇒ 底边变满宽 ⇒ 重心落在支撑内 ⇒ 物理上就不该倒）
          verts:(function(){
            var B=S.B; if(!B||!B.mb||!B.mb.vertices)return [];
            return B.mb.vertices.map(function(v){return [Math.round(v.x),Math.round(v.y)];});
          })(),
          inkBottom:(function(){
            var B=S.B; if(!B)return null;
            var wp=bndPts(B),lo=-1e9,i;
            for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
            return +(lo+BND_INK).toFixed(2);
          })(), groundY:groundY};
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
  return {n:n, tailN:tail.length,
          dyA:rng(tail,0), dyB:rng(tail,1), dxA:rng(tail,2), dxB:rng(tail,3),
          yA:+(tail.length?tail[tail.length-1][0]:0).toFixed(2),
          yB:+(tail.length?tail[tail.length-1][1]:0).toFixed(2)};
}"""


def gold_count(png, rect):
    """统计 rect=(x0,y0,x1,y1) 内的「金色」像素数。金 = R 高、G 中高、B 明显低。"""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    x0, y0, x1, y1 = [int(v) for v in rect]
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(im.width, x1); y1 = min(im.height, y1)
    if x1 <= x0 or y1 <= y0:
        return 0, 0
    px = im.load()
    g = 0
    tot = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, gg, b = px[x, y]
            tot += 1
            if r > 200 and 170 <= gg <= 245 and b < 130 and (r - b) > 90:
                g += 1
    return g, tot


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    os.makedirs(OUT, exist_ok=True)
    print("== R50A 重建前基线 —— %s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        print("\n[A] 金点（形状内部金色像素数；期望 0）")
        pg.evaluate(A.SETUP, {"scn": "R50A-gold"})
        pg.wait_for_timeout(200)
        made = pg.evaluate(ARM_A)
        pg.wait_for_timeout(1200)
        shot = os.path.join(OUT, "_r50a_gold.png")
        pg.screenshot(path=shot)
        for m in made["made"]:
            r = (m["x0"] + 8, m["y0"] + 8, m["x1"] - 8, m["y1"] - 8)
            g, tot = gold_count(shot, r)
            print("  %-8s bbox=(%.0f,%.0f)-(%.0f,%.0f)  金像素 %d / %d" %
                  (m["tag"], m["x0"], m["y0"], m["x1"], m["y1"], g, tot))

        print("\n[B] 微偏体倾倒（L 形，重心偏出底边支撑 6.875px）—— 末态角/镜像对称")
        res = {}
        for side in (+1, -1):
            pg.evaluate(A.SETUP, {"scn": "R50B-topple%d" % side})
            pg.wait_for_timeout(150)
            pg.evaluate(ARM_B, {"side": side, "h": 12.0})
            pg.wait_for_timeout(8000)
            d = pg.evaluate(DUMP_B)
            res[side] = d
            print("  side=%+d  末态角=%s rad  峰值|角|=%s  静态=%s 睡眠=%s fixed=%s parts=%d  质心y=%s  采样=%d"
                  % (side, d.get("ang"), d.get("peak"), d.get("isStatic"), d.get("isSleeping"),
                     d.get("fixed"), d.get("parts", 0), d.get("y"), d.get("n", 0)))
            print("       墨迹下缘=%s 地面=%s  质心=(%s,%s)" %
                  (d.get("inkBottom"), d.get("groundY"), d.get("cx"), d.get("y")))
            vs = d.get("verts") or []
            print("       碰撞体顶点(%d)：%s" % (len(vs), vs[:10]))
        a1 = res[+1].get("ang"); a2 = res[-1].get("ang")
        if a1 is not None and a2 is not None:
            print("  镜像对称：th(+1)=%+.4f  th(-1)=%+.4f  和=%+.4f（≈0 才叫对称）" % (a1, a2, a1 + a2))
            print("  判读：|th|=%s ⇒ %s" % (abs(a1), ("**倒了**" if abs(a1) > 0.05 else "**没倒（仍立着）**")))

        print("\n[C] 两个方块叠放（后 40% 窗口的位置极差 = 抖动量）")
        pg.evaluate(A.SETUP, {"scn": "R50C-stack"})
        pg.wait_for_timeout(150)
        pg.evaluate(ARM_C, {})
        pg.wait_for_timeout(8000)
        d = pg.evaluate(DUMP_C)
        print("  采样 %d 点（后段 %d）  dy下=%.3f  dy上=%.3f  dx下=%.3f  dx上=%.3f  末 y=(%.2f, %.2f)"
              % (d["n"], d["tailN"], d["dyA"], d["dyB"], d["dxA"], d["dxB"], d["yA"], d["yB"]))
        print("  最大抖动 = %.3f px" % max(d["dyA"], d["dyB"], d["dxA"], d["dxB"]))

        br.close()
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR50A_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
