# -*- coding: utf-8 -*-
"""R77 诊断：把「实验段能量的损失」按**事件 vs 飞行**拆开（只打印数据，不改产品）。

背景（本轮收尾续）：`_diag_r77_ev.py` 逐事件报「E_前 == E_后（比值 1.0000）」，也就是**触底块
自己不丢能量**；但 `_diag_r77_sprmin.py` 的逐秒表显示实验段能量从 5.3e5 单调掉到 6.7e4。
两者只能同时成立 ⇒ 损失发生在**触底事件之间的飞行段**。本诊断就按这个拆：
  · 事件帧：用 trace 里 vA 的**符号翻转**识别（反射的指纹）
  · 逐事件给出「飞行段损失」与「事件自身损失」，看是哪一段在漏

跑法：D:/python3.12.1/python.exe _diag_r77_trace.py
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
DBG = os.path.join(HERE, "_dbg_r77", "index.html")
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else DBG).replace("\\", "/")
VW, VH = 1400, 900

D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
READ = D.split('READ = r"""', 1)[1].split('"""', 1)[0]


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        pg.evaluate("()=>{window.__g={ev:[],trace:[]};}")
        for _ in range(60):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"] or r["frames"] >= 900:
                break
        tr = [t for t in pg.evaluate("()=>window.__g.trace||[]")]
        ev = pg.evaluate("()=>window.__g.ev||[]")
        ks = st["ks"]
        PH = st["PH"]
        print("夹具: ks=%s PH=%s  触底帧=%s  d 范围=[%.2f, %.2f]"
              % (ks, PH, r["botFrames"], r["minD"], r["maxD"]))
        print("trace=%d 条  ev=%d 条" % (len(tr), len(ev)))

        def E(i):
            t = tr[i]
            if t is None:
                return None
            return t["E"]

        # 事件帧 = vA 符号翻转（且两侧速度不为 0）
        evf = []
        for i in range(1, len(tr)):
            a, b = tr[i - 1], tr[i]
            if not a or not b:
                continue
            if a["vA"] == 0 or b["vA"] == 0:
                continue
            if (a["vA"] > 0) != (b["vA"] > 0) and abs(abs(b["vA"]) - abs(a["vA"])) < 0.3 * abs(a["vA"]):
                evf.append(i)
        print("\n识别到 %d 个反射帧（索引 = trace 下标）: %s" % (len(evf), evf[:20]))

        print("\n=== 逐事件：飞行段损失 vs 事件损失（只列阶段 2 之后）===")
        print("  事件 |  帧  | 上一事件后 E | 事件前 E | 飞行段 Δ | 事件后 E | 事件 Δ |  d前→d后")
        prev = None
        for k in evf:
            if k <= PH:
                continue
            before = tr[k - 1]
            after = tr[k]
            if not before or not after:
                continue
            dFly = (before["E"] - prev["E"]) if prev else 0
            dEv = after["E"] - before["E"]
            print("  %4d | %4d | %11.0f | %8.0f | %+8.0f | %8.0f | %+7.0f | %.2f→%.2f"
                  % (len([x for x in evf if x <= k]), k, prev["E"] if prev else 0,
                     before["E"], dFly, after["E"], dEv, before["d"], after["d"]))
            prev = after

        print("\n=== 每 60 帧的 E 平均/最大（全段，含阶段 1）===")
        for s in range(0, len(tr) // 60 + 1):
            ss = [t for i, t in enumerate(tr) if s * 60 <= i < (s + 1) * 60 and t]
            if not ss:
                continue
            es = [t["E"] for t in ss]
            print("  第%2d秒 | 段%s | 平均 %9.0f | 最大 %9.0f | d [%.0f, %.0f]"
                  % (s, "控" if ss[0]["len"] == 380 else "实",
                     sum(es) / len(es), max(es), min(t["d"] for t in ss), max(t["d"] for t in ss)))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
