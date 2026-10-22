# -*- coding: utf-8 -*-
"""_diag_r127e.py —— **定位仪器（不入册）**：手绘开链笔画的惯量口径 A/B（R127 最可见的那一类）

## 为什么单独量这一类
R127 改的 `segCompound` 同时服务**两条**产品路径：
  ① 形状工具的 `trough / tub / ring / arc` —— `_diag_r122c.py` 已覆盖；
  ② **手绘开链笔画**（`index.html:12357` 的提交路径 `mkBoundary(keep,{shape:'poly',closed:false})`）
     —— 这才是用户每天在用的那一类。
② 的偏差**最大**：一条长直线的 parts 全都远离质心 ⇒ 旧口径（`4·ΣI_cm`、**漏平行轴**）
可以把惯量压到物理值的**百分之几**，而且笔画越长压得越狠（∝ 段数²）。

本文件只量**口径**（读数 = 根 `lam` / 逐 part `lam`），**不做动力学** ——
弧的动力学落点见 `_diag_r127d.py`。

## 口径
尺子 = `_diag_r122a.PROBE`（**单一真源**，与 `_diag_r122c.py` 同一把）：
`lam = 根 inertia / 完整物理惯量`（`Σ I_cm + Σ m·d²`，逐 part 用 `Vertices.inertia` 按顶点算）。
`lam = 1.0` ⇒ 物理值；`lam < 1` ⇒ 偏小（旧口径）。

★不入册：末行只报 `R127E_DONE`（**不带** `ALL_OK`，避免被 `_reg_all.sh` 的 `verdict()` 当守卫）。
  按纪律：定位仪器不入册但**不许删**。

用法：D:/python3.12.1/python.exe _diag_r127e.py [基线.html]
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A
import _diag_r122a as R          # ★单一真源：PROBE

# 三种笔形：长直线 / V 形（两臂）/ 短笔画（对照：跨度小 ⇒ 平行轴占比低 ⇒ 旧的偏差也小）
MAKE = r"""(arg)=>{
  clearAll(); GRAV=2600;
  var pts=[],i;
  if(arg.kind==='line'){
    for(i=0;i<21;i++)pts.push([arg.x-210+i*21, arg.y]);            // 21 点、跨度 420px
  }else if(arg.kind==='V'){
    for(i=0;i<11;i++)pts.push([arg.x-200+i*40, arg.y+i*12]);        // 下斜臂
    for(i=1;i<11;i++)pts.push([arg.x-200+i*40, arg.y+(11-i)*12]);   // 上斜臂 ⇒ V
  }else{
    for(i=0;i<5;i++)pts.push([arg.x-30+i*15, arg.y]);              // 短笔画：5 点、跨度 60px
  }
  // ★与手绘笔画**逐字同款**的提交路径（index.html:12357）
  var B=mkBoundary(pts,{shape:'poly',closed:false});
  if(!B||!B.mb)return {err:'no-body'};
  return {ok:true,n:pts.length,parts:(B.mb.parts?B.mb.parts.length:1)};
}"""

PLAN = [("line", 400, 260), ("V", 900, 260), ("short", 400, 620)]


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    url = "file:///" + os.path.abspath(html).replace("\\", "/")
    print("== R127E 手绘开链笔画惯量口径 —— 基线：%s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        pg.wait_for_timeout(1000)
        pg.evaluate(A.SETUP, {"scn": "R127E"})
        pg.wait_for_timeout(300)
        for kind, x, y in PLAN:
            # ★不能用「下标差集」定位新体：`MAKE` 内部先 `clearAll()`（每臂独立台面），
            #   而 PROBE 的 `i` 是**数组下标** ⇒ 清场后新体必然复用旧下标，差集会把新体自己滤掉
            #   （首版就这么踩了：V / short 两臂全 SKIP，而夹具其实 `ok:True, parts:21`）。
            #   清场后场上只有这一个 W 体，直接取全部带 `mb` 的行即可。
            info = pg.evaluate(MAKE, {"kind": kind, "x": x, "y": y})
            pg.wait_for_timeout(500)
            added = pg.evaluate(R.PROBE)["list"]
            if not added:
                print("  [SKIP] %-6s 夹具没造出体（%s）—— 该臂作废" % (kind, info))
                continue
            for r in added:
                lam = r["lam"]
                print("  %-6s 点=%s parts=%-4s m=%-9s 根 I=%-11s physI=%-11s "
                      "★lam=%-8s 逐part[0:3]=%s 平行轴占比 %.1f%%"
                      % (kind, info.get("n"), r["nparts"], r["m"], r["I"], r["physI"],
                         lam, (r["partLam"] or [])[:3], (r["parShare"] or 0) * 100))
        br.close()
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR127E_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
