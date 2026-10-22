# -*- coding: utf-8 -*-
"""R77 触底事件逐次留痕读数（跑 _dbg_r77/index.html 的注入副本）。只打印数据。

目的：查清「触底事件本身是否守恒」。用 dEff 版势能口径，逐次打出
  触底前 (d, dEff, vAm, vBm, 势能)  →  触底后 (dPost, vAmPost, vBmPost)  →  前后总能量。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "_dbg_r77", "index.html").replace("\\", "/")
D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
INSTR = D.split('INSTRUMENT = r"""', 1)[1].split('"""', 1)[0]

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.evaluate(INSTR)
    st = pg.evaluate(SETUP)
    pg.evaluate("()=>{window.__g.trace=[];window.__g.ev=[];}")
    for _ in range(40):
        pg.wait_for_timeout(300)
        if pg.evaluate("()=>!!(window.__d77&&window.__d77.done)"):
            break
    ev = pg.evaluate("()=>window.__g.ev")
    tr = pg.evaluate("()=>window.__g.trace")
    tr = [t for t in tr if t]

    def E(r):
        return (0.25 * ((r["vB"] - r["vA"]) * 60) ** 2 + r["Ep"]) if False else None

    print("夹具:", {k: st[k] for k in ("anchored", "len", "cur", "minLen", "damp", "PH")})
    print("\n触底事件 %d 次（k=第几次；势能用 dEff=max(d,minLen) 口径，与代码真正积分的势一致）\n" % len(ev))
    print("  k |  dPre  | dEff  |cross|  penG | vrelM  |   vAm    vBm   | vAmPost vBmPost | dPost |  E前     E后   | 比值")
    for i, g in enumerate(ev):
        # 找这一帧在 trace 里的前后各一帧（trace 是 stepSprings 入口逐帧快照）
        # 用最接近的 d 值匹配
        best = None; bd = 1e9
        for j, t in enumerate(tr):
            if abs(t["d"] - g["d"]) < bd:
                bd = abs(t["d"] - g["d"]); best = j
        vr = (g["vBm"] - g["vAm"]) * 60 if (g["vAm"] is not None and g["vBm"] is not None) else 0
        PE = 0.5 * st["ks"] * (g["dEff"] - g["len"]) ** 2
        EB = 0.25 * vr * vr + PE
        vrA = (g["vBmPost"] - g["vAmPost"]) * 60 if (g["vAmPost"] is not None and g["vBmPost"] is not None) else 0
        EA = 0.25 * vrA * vrA + PE
        print("  %d | %6.2f | %5.2f |  %s  | %5.2f | %6.1f | %7.4f %7.4f | %7.4f %7.4f | %5.2f | %8.0f %8.0f | %.4f | %s%s"
              % (i + 1, g["d"], g["dEff"], "Y" if g["crossed"] else "-", g["penG"], g["vrelM"],
                 g["vAm"] or 0, g["vBm"] or 0, g["vAmPost"] or 0, g["vBmPost"] or 0, g["dPost"],
                 EB, EA, EA / EB if EB else 0, "h0f" if g["h0f"] else "", "h1f" if g["h1f"] else ""))

    # 全局：把 trace 按「是否有事件落在该帧附近」标出来，看事件的台阶
    print("\n触底事件附近的逐帧 E（事件帧 = 那次触底的 dPost）:")
    for i, g in enumerate(ev):
        best = None; bd = 1e9
        for j, t in enumerate(tr):
            if abs(t["d"] - g["dPost"]) < bd:
                bd = abs(t["d"] - g["dPost"]); best = j
        if best is None:
            continue
        lo = max(0, best - 3); hi = min(len(tr), best + 4)
        print("  事件%d: %s" % (i + 1, " ".join("[d=%.1f E=%.0f]" % (tr[k]["d"], tr[k]["E"]) for k in range(lo, hi))))
    print("\nPAGEERRORS:", errs)
    br.close()
