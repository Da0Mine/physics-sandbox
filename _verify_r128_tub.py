# -*- coding: utf-8 -*-
"""_verify_r128_tub.py —— R128 守卫：小尺寸「凹槽（tub）」的弧端不许伸进顶边平台

## 用户原话（2026-09-24）
「有一个bug，这个全凹槽，如果绘制的过小，会出现这样的穿模，你看这个上面的线都出来了」
（附截图：一个小 tub 坐地面上，弧线两端从耳朵（顶边平台）里伸出来）

## 根因（数值确认，见 `_reg_all.sh` R128 段）
`shapeOutline('tub',…)` 里 R 与平台**各自独立 clamp**：
    R6 = max(10, min(0.92h, 0.43w))；t6 = max(10, w/2−R6)
⇒ 小尺寸时 **R + t > W/2**：弧的半宽加上平台宽放不进包围盒 ⇒ 弧端伸进平台。
   实测侵入量：W=120 → +1.60px；W=70 → **+5.10px**；W=45 → +6.85px；W=24 → +8.32px；
   （默认 W=160 恰好 0.00 ⇒ 平时看不见，画小了才暴露）
修法（R128）：**先给平台留 10px，再把 R 压进剩下的空间**：
    R6 = max(2, min(0.92h, 0.43w, w/2−10))；t6 = max(2, w/2−R6)
⇒ 弧端与平台内沿**逐位衔接**；W≥143 的大形状逐位不变。

## 判据（几何解析式，规范形开口朝上：pts[0]=左外角、pts[1]=平台内沿、pts[2]=弧左端）
  T1 弧端与平台**衔接**（|pts[1].x − pts[2].x| ≤ 0.05px，修后逐位相等）
  T2 弧端**不伸进平台**（pts[1].x ≤ pts[2].x + 0.01；穿的方向就是 +）
  T3 弧**不越出外框**（pts[2].x ≥ pts[0].x − 0.01）
  T4 落地照常贴地（小 tub 从空中落下，墨迹下缘 |gap| < 0.6px —— 防埋地机器没被这次改动破坏）
  ★T1/T2 的牙：`_mut_r128_oldclamp.html`（把 clamp 改回旧版）⇒ W<143 的臂全红。

用法：`_verify_r128_tub.py [基线.html]`；末行 `R128_ALL_OK: True`（守卫，在册）。
⚠ 跨基线说明：这是**产品修复**型守卫 —— `R127_pre` 及更早的备份上 T1/T2 **本来就该红**
（修复前就是穿的），别拿"pre 上红"当回归。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# 对每个尺寸：画 tub（开口朝上）→ 返回 pts[0..2] 的世界坐标 + 弧元数据
ARM = r"""(arg)=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('tub',arg.x0,arg.y0,arg.x1,arg.y1);
  var B=mkBoundary(o.pts,{shape:'tub',closed:true,ell:o.arcs});
  if(!B||!B.mb)return {err:'no-body'};
  var p=bndPts(B);
  return {p0:p[0],p1:p[1],p2:p[2],
          arc:B.arcs&&B.arcs[0]?{cx:B.arcs[0].cx,cy:B.arcs[0].cy,r:B.arcs[0].r}:null,
          nparts:(B.mb.parts?B.mb.parts.length:1)};
}"""

# 落地臂：小 tub 从空中落下，量墨迹下缘
ARM_FALL = r"""(arg)=>{
  clearAll(); GRAV=2600;
  var o=shapeOutline('tub',arg.x0,arg.y0,arg.x1,arg.y1);
  var B=mkBoundary(o.pts,{shape:'tub',closed:true,ell:o.arcs});
  if(!B||!B.mb)return {err:'no-body'};
  var wp=bndPts(B),lo=-1e9,i;
  for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
  Matter.Body.setPosition(B.mb,{x:B.mb.position.x,
    y:B.mb.position.y+((groundY-arg.h)-(lo+BND_INK))});
  B.x=B.mb.position.x;B.y=B.mb.position.y;
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Sleeping.set(B.mb,false);
  window.__T=B;
  return {ok:true};
}"""

DUMP_FALL = r"""()=>{var B=window.__T;if(!B||!B.mb)return {err:'no-body'};
  var wp=bndPts(B),lo=-1e9,i;
  for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
  return {inkBottom:+(lo+BND_INK).toFixed(2),groundY:groundY,
          ang:+B.mb.angle.toFixed(4)};}"""

# (标签, w, h) —— 160 是「默认尺寸、逐位不变」臂；其余是用户会画出来的小尺寸
SIZES = [("W160 默认", 160, 90), ("W120", 120, 70), ("W70", 70, 45),
         ("W45", 45, 30), ("W24", 24, 14)]


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R128 tub 小尺寸弧端衔接 —— 基线 %s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        y0 = 200
        for tag, w, h in SIZES:
            pg.evaluate(A.SETUP, {"scn": "R128-%d" % w})
            pg.wait_for_timeout(120)
            x0 = 200
            d = pg.evaluate(ARM, {"x0": x0, "y0": y0, "x1": x0 + w, "y1": y0 + h})
            if "err" in d:
                chk("%s 构型有效" % tag, False, d["err"])
                continue
            p1x = d["p1"][0]; p2x = d["p2"][0]; p0x = d["p0"][0]
            chk("T1-%s 弧端与平台**衔接**（|平台内沿 − 弧左端| ≤ 0.05px）" % tag,
                abs(p1x - p2x) <= 0.05,
                "平台内沿=%.3f 弧左端=%.3f 差=%.3f" % (p1x, p2x, p1x - p2x))
            chk("T2-%s 弧端**不伸进平台**（旧版 W=70 侵入 5.10px）" % tag,
                p1x <= p2x + 0.01,
                "侵入量=%+.3f px" % (p1x - p2x))
            chk("T3-%s 弧**不越出外框**" % tag,
                p2x >= p0x - 0.01,
                "弧左端=%.3f 左外角=%.3f" % (p2x, p0x))

        # ---- T4 落地贴地 ----
        pg.evaluate(A.SETUP, {"scn": "R128-fall"})
        pg.wait_for_timeout(120)
        pg.evaluate(ARM_FALL, {"x0": 300, "y0": 200, "x1": 370, "y1": 245, "h": 60.0})
        pg.wait_for_timeout(3000)
        d = pg.evaluate(DUMP_FALL)
        if "err" in d:
            chk("T4 小 tub 落地贴地", False, d["err"])
        else:
            chk("T4 小 tub（W70）落地后**贴着地面**（|gap| < 0.6px）",
                abs(d["inkBottom"] - d["groundY"]) < 0.6,
                "墨迹下缘=%s 地面=%s 末态角=%s" % (d["inkBottom"], d["groundY"], d["ang"]))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R128: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R128_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
