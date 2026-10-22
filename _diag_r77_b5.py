# -*- coding: utf-8 -*-
"""_diag_r77_b5.py —— 只读诊断：R77 夹具「控制段」到底长什么样，B5 该怎么重建。

背景：B5 现用「30 帧一桶的长窗平均 E，末桶/首桶 ≤ 1.10」，实测比值在 1.01~1.22 乱跳（FLAKY）。
  上一版诊断已查明：**逐帧 E 本身不是守恒量读数**（速度读数与位移不同帧 ⇒ 高速时 PE/KE 配错，
  E 在 4.1e6~6.4e6 之间抖 ±21%），所以「拿 E 做任何比值」都要先想清楚它在抖什么。
  本脚本把三个候选观测量各自摊开，供选型：
    ① E（现判据用的）—— 看它的慢趋势 vs 快抖；
    ② **d 的振幅**（位移极值，完全不碰速度读数 ⇒ 天然免疫读数错配）；
    ③ 半周期内的 E 平均（整周期平均才消相位）。

用法：D:/python3.12.1/python.exe _diag_r77_b5.py [index.html]
"""
import os, sys

VW, VH = 1400, 900
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")

D = open(os.path.join(HERE, "_diag_r77_sprmin.py"), encoding="utf-8").read()
INSTRUMENT = D.split('INSTRUMENT = r"""', 1)[1].split('"""', 1)[0]
SETUP = D.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
READ = D.split('READ = r"""', 1)[1].split('"""', 1)[0]

WARM_CTL = 180

try:
    from playwright.sync_api import sync_playwright
except Exception as ex:
    print("IMPORT_FAIL: %s" % ex)
    sys.exit(2)


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(800)
    pg.evaluate(INSTRUMENT)
    st = pg.evaluate(SETUP)
    print("夹具: %s" % {k: st[k] for k in ("anchored", "len", "cur", "ks", "damp", "PH")})
    for _ in range(40):
        pg.wait_for_timeout(300)
        r = pg.evaluate(READ)
        if r["done"] or r["frames"] >= 900:
            break
    r = pg.evaluate(READ)
    sm = r["samples"]
    warm = [s for s in sm if s[1] == 1 and s[0] > WARM_CTL]
    print("控制段 WARM 后 = %d 帧（帧 %s ~ %s）" % (len(warm), warm[0][0], warm[-1][0]))

    # ---- ① d 的极值与周期（免疫速度读数错配）
    ds = [(s[0], s[2]) for s in warm]
    print("\n① 位移 d：min=%.2f max=%.2f 幅值=%.2f" % (min(v for _, v in ds), max(v for _, v in ds),
                                              (max(v for _, v in ds) - min(v for _, v in ds)) / 2))
    # 找局部极值（3 点窗口）估周期：max→max 间距
    ex = []
    for i in range(1, len(ds) - 1):
        if (ds[i][1] - ds[i - 1][1]) * (ds[i + 1][1] - ds[i][1]) < 0:
            ex.append((ds[i][0], ds[i][1], "max" if ds[i][1] > ds[i - 1][1] else "min"))
    print("   极值点 %d 个：%s" % (len(ex), ["%d%s" % (f, "M" if k == "max" else "m") for f, _, k in ex[:12]]))
    mm = [f for f, _, k in ex if k == "max"]
    if len(mm) >= 2:
        gaps = [mm[i + 1] - mm[i] for i in range(len(mm) - 1)]
        print("   max→max 间距 = %s ⇒ 周期≈%.1f 帧（%.2f s）" % (gaps, mean(gaps), mean(gaps) / 60.0))
    # 振幅趋势：按「相邻 max/min 的差」看前后半段
    if len(ex) >= 4:
        amps = [(ex[i + 1][1] - ex[i][1]) for i in range(len(ex) - 1)]
        h = len(amps) // 2 or 1
        print("   相邻极值差（=2×半振幅）前半 %s" % [round(a, 1) for a in amps[:h]])
        print("   相邻极值差（=2×半振幅）后半 %s" % [round(a, 1) for a in amps[h:]])

    # ---- ② E 的快抖 vs 慢趋势
    Es = [s[4] for s in warm]
    print("\n② E：min=%.0f max=%.0f mean=%.0f  (max-min)/mean=%.2f%%"
          % (min(Es), max(Es), mean(Es), 100 * (max(Es) - min(Es)) / mean(Es)))
    print("   E 与 |v| 的关系（验证「读数错配」假说）：取 |v| 最大的 8 帧和最接近 0 的 8 帧")
    byv = sorted(warm, key=lambda s: -abs(s[3]))
    print("     |v| 最大 8 帧：E/mean = %s" % [round(s[4] / mean(Es), 3) for s in byv[:8]])
    print("     |v| 最小 8 帧：E/mean = %s" % [round(s[4] / mean(Es), 3) for s in byv[-8:]])

    # ---- ③ 整周期平均：滑窗 = 一个周期（用上面估的周期），看首尾
    if len(mm) >= 2:
        T = int(round(mean([mm[i + 1] - mm[i] for i in range(len(mm) - 1)])))
        if T >= 4:
            # 以 2T 为窗做「相位平均」，比较第一个窗与最后一个窗
            W = 2 * T
            wins = [mean([s[4] for s in warm[i:i + W]]) for i in range(0, max(1, len(warm) - W + 1), T)]
            print("\n③ 整周期平均（窗=%d 帧=%.1f 周期）：%s" % (W, W / float(T), [round(v) for v in wins]))
            if len(wins) >= 2 and wins[0]:
                print("   末/首 = %.4f  离散度 = %.2f%%" % (wins[-1] / wins[0], 100 * (max(wins) - min(wins)) / mean(wins)))

    # ---- ⑤ 候选新判据：**位移振幅**（只用 d ⇒ 免疫「速度读数与位移错帧」）
    # 简谐：E ∝ A² ⇒ 振幅不增长 ⇔ 能量不增长。且极值检测对「整体延迟一帧」完全免疫。
    def amp(seg):
        v = [s[2] for s in seg]
        return (max(v) - min(v)) / 2.0 if len(v) >= 4 else 0.0

    print("\n⑤ 位移振幅（候选新判据）")
    h = len(warm) // 2 or 1
    A1, A2 = amp(warm[:h]), amp(warm[h:])
    print("   前半 %d 帧 A=%.2f | 后半 %d 帧 A=%.2f ⇒ 末/前 = %.4f（等效 E 比 = %.4f）"
          % (h, A1, len(warm) - h, A2, (A2 / A1 if A1 else 9.9), (A2 / A1) ** 2 if A1 else 9.9))
    q = len(warm) // 4 or 1
    qs = [amp(warm[i * q:(i + 1) * q]) for i in range(4)]
    print("   四分段 A = %s ⇒ 末/首 = %.4f；极差/均值 = %.2f%%"
          % ([round(v, 2) for v in qs], (qs[3] / qs[0] if qs[0] else 9.9),
             100 * (max(qs) - min(qs)) / mean(qs) if mean(qs) else 0))
    e = len(warm) // 8 or 1
    es = [amp(warm[i * e:(i + 1) * e]) for i in range(8)]
    print("   八分段 A = %s ⇒ 末/首 = %.4f；极差/均值 = %.2f%%"
          % ([round(v, 2) for v in es], (es[7] / es[0] if es[0] else 9.9),
             100 * (max(es) - min(es)) / mean(es) if mean(es) else 0))
    # 逐极值振幅序列（相邻极值差 / 2），看慢调制成什么样
    if len(ex) >= 4:
        aa = [(abs(ex[i + 1][1] - ex[i][1])) / 2.0 for i in range(len(ex) - 1)]
        print("   逐极值 A 序列（%d 个）= %s" % (len(aa), [round(v, 1) for v in aa]))

    # ---- ⑥ 候选新判据 B：ε 记账自检 ⟨KE⟩ / ⟨PE⟩（简谐 ⇒ 均值相等；相位无关 + **振幅无关**）
    #     E = ¼v² + ½k(d−len)²  ⇒  ⟨KE⟩/⟨PE⟩ 与 A 无关 ⇒ 免疫「控制段初态跨 run 漂 2 倍」。
    #     ★判别力有历史锚：夹具注释记的第一版 bug 就是拿 mb.mass(4.18) 记 KE ⇒ 比值 4.18（假 1.00）。
    KS, LEN, MINL = 250.0, 380.0, 45.6
    KE = [0.25 * s[3] * s[3] for s in warm]
    PE = [0.5 * KS * (max(s[2], MINL) - LEN) ** 2 for s in warm]
    mKE, mPE = mean(KE), mean(PE)
    print("\n⑥ 记账自检 ⟨KE⟩/⟨PE⟩（简谐恒等式 = 1；与振幅无关）")
    print("   ⟨KE⟩=%.0f  ⟨PE⟩=%.0f ⇒ 比 = %.4f" % (mKE, mPE, mKE / mPE if mPE else 9.9))
    dev = [abs(s[4] - (k + p)) / s[4] for s, k, p in zip(warm, KE, PE) if s[4]]
    print("   记录 E vs (KE+PE) 逐帧相对偏差：max=%.2f%% mean=%.3f%%" % (100 * max(dev), 100 * mean(dev)))
    # 滑窗（整周期）比值的极差 —— 看它被判据化之后的稳定性
    if len(mm) >= 2:
        T6 = int(round(mean([mm[i + 1] - mm[i] for i in range(len(mm) - 1)])))
        W6 = 2 * T6
        rr = []
        for i in range(0, max(1, len(warm) - W6), T6):
            ke = mean([0.25 * s[3] * s[3] for s in warm[i:i + W6]])
            pe = mean([0.5 * KS * (max(s[2], MINL) - LEN) ** 2 for s in warm[i:i + W6]])
            rr.append(ke / pe if pe else 9.9)
        if rr:
            print("   整周期滑窗比（窗=%d 帧）：%s" % (W6, [round(v, 4) for v in rr]))
            print("   ⇒ 末/首=%.4f  极差/均值=%.2f%%" % (rr[-1] / rr[0], 100 * (max(rr) - min(rr)) / mean(rr)))

    # ---- ④ 逐帧 d（每 5 帧）
    print("\n④ d 逐帧（每 5 帧）：")
    print("   " + "  ".join("%d:%.1f" % (f, v) for f, v in ds if f % 5 == 0))
    print("\nPAGEERRORS:", errs)
    try:
        br.close()
    except Exception:
        pass
print("DONE")
