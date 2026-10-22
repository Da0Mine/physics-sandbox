# -*- coding: utf-8 -*-
"""_diag_r122c.py —— R122 的**修后守卫**：闭合笔画（方块/三角）的惯量是**物理值**

## 与 `_diag_r122a.py` 的关系（按 R121 定下的纪律）
`_diag_r122a.py` 是**定位仪器**：它的判据期望 `lam=4.0`（缺陷在位），修好后必然红 ⇒ **不入册**
（但也**不删** —— 删掉等于丢掉 A/B 证据）。
本文件是它的**极性翻转版**（重建出来的守卫）：期望 `lam=1.0`（物理值）⇒ 入册。
两者共用同一份 `PROBE`（`_diag_r122a.PROBE`，单一真源）⇒ 尺子只有一把，口径不可能漂。

## 守的是什么
R122 的产品改动（`index.html` 的 `closed` 分支末尾一行）：
    if(mb)Matter.Body.setInertia(mb,mb.inertia/4);
即把「闭合笔画」的转动惯量撤掉 Matter `Body._inertiaScale=4` 的缩放，写回纯几何物理值。
依据 = `_diag_r122a.py` 的实测基线：方块 **4.0000**、三角 **4.0000**、圆 **1.0029**（R121 已改，
作**对照臂**）；改后前两者分别为 **1.0000 / 1.0000**。

## ★R127 起本文件**也判复合体**（那句「有意未动」的文档已过期，别照旧念）
  R122 当时对 `trough/tub/ring/arc`（`segCompound` 复合体）**有意不动**：它们的根 `inertia` **额外
  漏掉平行轴项** `Σ m·d²`（环的平行轴占完整物理惯量的 **99.7%** ⇒ 偏小 **77 倍**），那里若跟着
  `/4` 只会让「偏小」更偏小 ⇒ 本文件当时**只打印、不判**。
  **R127 已按 INVARIANTS §50.5 的四步补齐**（`index.html` 的 `segCompoundInertia`）⇒ 现在真判：
    · `H<shape>`  根 `lam ≈ 1.0`（改前：trough **0.8108** / tub **0.6087** / ring **0.013**）
    · `P<shape>`  逐 part `lam ≈ 1.0`（改前**恒为 4.0**）
      ★R127 源码实测**纠正了一处旧断言**：这一条**不是**「求解器那一侧」的证据 ——
      `Detector` 交给 `Collision` 的确实是 part，但 `Pair.update` 立刻折回根
      （`var a=t.parentA,s=t.parentB; e.inverseMass=a.inverseMass+s.inverseMass`），
      `Resolver.solveVelocity` 也只取 `g=collision.parentA / x=collision.parentB`
      ⇒ **求解器读的是【根】的 `inverseInertia`、只改根就能跑对**。
      `P*` 守的是**逐 part 口径一致性**（part 若留着 4 倍，任何读者/重组成员拿到的就是 4 倍值）。
      §50.5 / R79 / R82 里「求解器读 part 的 `inverseInertia`」的说法**已作废**。
  · 圆：R121 已显式写成 `½mR²`，走的是另一行；这里作为**对照臂**确认它没被本轮带偏。

## 用法
    python _diag_r122c.py [基线.html]
`基线.html` 缺省 `index.html`。跨基线跑 A/B（例如 `_mut_r127_H_nocall.html`）时**必须**透传，
否则量的是产品、却以为自己量了变异体。
末行 `R122C_ALL_OK: <bool>`。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A
import _diag_r122a as R          # ★单一真源：SPAWN / SELFCHECK / PROBE / spawn()

HERE = os.path.dirname(os.path.abspath(__file__))

PLAN = [("rect", 260, 300), ("tri", 520, 300), ("circle", 1000, 560)]


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


def main():
    # ★argv[1] = 基线 html（缺省 index.html）—— 纪律：探针必须能跨基线跑 A/B。
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    url = make_url(html)
    tag = os.path.basename(html)
    print("== R122C 惯量口径守卫 —— 基线：%s ==" % tag)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        pg.wait_for_timeout(1000)
        pg.evaluate(A.SETUP, {"scn": "R122C"})
        pg.wait_for_timeout(300)

        print("== D0 尺子自证（同一把尺子：Vertices.inertia 必须先减质心）==")
        sc = pg.evaluate(R.SELFCHECK, {"x": 200, "y": 200, "w": 120, "h": 80})
        print("   解析 m(w²+h²)/12=%s  对读法(减质心)=%s ⇒ 比值 %.6f  ★必须 ≈1"
              % (sc["analytic"], sc["IpCm"], sc["ratioCm"]))
        d0 = abs(sc["ratioCm"] - 1.0) <= 0.02

        res = {}
        for t, x, y in PLAN:
            sp, added = R.spawn(pg, t, x, y)
            res[t] = added
            print("\n== 形状 %s（臂：%s）==" % (t, sp))
            if not added:
                print("   !! 点画布后没有新增体 —— 该臂作废（夹具没造出体，不是产品行为）")
                continue
            for r in added:
                print("   kind=%-5s wshape=%-7s parts=%d m=%-9s I=%-10s physI=%-10s ★lam=%s"
                      % (r["kind"], r["wshape"], r["nparts"], r["m"], r["I"], r["physI"], r["lam"]))

        # 复合体：★R127 起**真判**（根 lam + 逐 part lam；改前 0.81/0.61/0.013 与恒 4.0）
        print("\n== 复合体（R127 已补齐平行轴 + 逐 part 撤 scale ⇒ 期望根与逐 part 全 ≈1.0）==")
        for t, x, y in (("trough", 780, 300), ("tub", 300, 560),
                        ("ring", 700, 560), ("arc", 1150, 300)):
            sp, added = R.spawn(pg, t, x, y)
            res["cmp_" + t] = added
            for r in added:
                print("   %-7s parts=%-3d 根 lam=%-8s 逐 part lam=%s  Σpart纯几何=%-10s "
                      "（平行轴占完整物理惯量 %.1f%%）"
                      % (r["wshape"], r["nparts"], r["lam"], r["partLam"],
                         r["physNoPar"], (r["parShare"] or 0) * 100))
        br.close()

    print("\n== 判据（守物理值：lam ≈ 1.0）==")
    ok = True

    def chk(tag, cond, msg):
        nonlocal ok
        ok = ok and bool(cond)
        print("  [%s] %-4s %s" % ("OK" if cond else "FAIL", tag, msg))

    chk("D0", d0, "尺子自证：减质心后的 Vertices.inertia == m(w²+h²)/12（比值 %.6f）" % sc["ratioCm"])

    def row(key):
        rows = [r for r in res.get(key, []) if r["lam"] is not None]
        return rows[0] if rows else None

    for key, label in (("rect", "方块/矩形"), ("tri", "三角形")):
        r = row(key)
        if r is None:
            print("  [SKIP] %-5s %s —— 该臂没造出体" % ("G" + key, label))
            continue
        chk("G" + key, 0.9 <= r["lam"] <= 1.1,
            "★%s 的惯量是**物理值**：lam=I/物理=%.4f（期望 ≈1.0；未修时 Matter 给 4.0）"
            % (label, r["lam"]))

    rc = row("circle")
    if rc is not None:
        chk("Gcircle", 0.9 <= rc["lam"] <= 1.1,
            "★对照臂 圆 lam=%.4f（R121 已改 ⇒ 必须仍是 ≈1.0：确认本轮没把圆带偏）" % rc["lam"])

    # ★复合体（R127）：**根 + 逐 part 两把刀，缺一不可** —— 理由见文件头。
    for key, label in (("trough", "半凹槽"), ("tub", "全凹槽"),
                       ("ring", "圆轨"), ("arc", "圆弧")):
        rows = [r for r in res.get("cmp_" + key, []) if r["lam"] is not None]
        r = rows[0] if rows else None
        if r is None:
            print("  [SKIP] %-6s %s —— 该臂没造出体（夹具问题，不是产品行为 ⇒ 不得据此判 PASS/FAIL）"
                  % ("H" + key, label))
            continue
        if r["nparts"] <= 1:
            print("  [SKIP] %-6s %s —— 不是复合体（parts=%d）⇒ 本组判据对它不适用"
                  % ("H" + key, label, r["nparts"]))
            continue
        chk("H" + key, 0.9 <= r["lam"] <= 1.1,
            "★%s（%d parts）**根**惯量是物理值：lam=%.4f（期望 ≈1.0；改前 0.8108 / 0.6087 / 0.013）"
            % (label, r["nparts"], r["lam"]))
        pl = r["partLam"] or []
        if len(pl) < 3:
            print("  [SKIP] %-6s %s —— 逐 part 只有 %d 个读数（<3），不足以下判"
                  % ("P" + key, label, len(pl)))
            continue
        chk("P" + key, all(0.9 <= v <= 1.1 for v in pl),
            "★%s 逐 part 惯量是物理值：lam=%s（期望全 ≈1.0；改前**恒为 4.0**）"
            " —— 守**逐 part 口径一致性**；★R127 源码纠正：`Resolver` 取 `collision.parentA/parentB`"
            "（=根）、**不是 part** ⇒ 这一步非行为必需，但 part 留着 4 倍则任何重组成员都会拿到 4 倍值"
            % (label, pl))

    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR122C_ALL_OK: %s" % (ok and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
