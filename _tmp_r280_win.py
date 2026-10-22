# -*- coding: utf-8 -*-
"""窗口长度 → 相位反解精度（**带噪声**，先量后改）。

★第一版脚本的教训：无噪声解析信号在**任意**窗口长度上都能精确反解（残差 1e-13、
  振幅误差 0），量出来全是 0 ⇒ 这个实验对"窗口下限该定多少"**毫无分辨力**。
  真实信号里 DOM 位置的取整/亚像素噪声是 0.005px 量级（`_diag_r280.py` A13b 实测残差），
  必须把它注入进去，短窗口的**误差放大**才会显形。

做法：同前（同 ω=1.05、同 amp=11、随机相位），叠加 N(0, σ) 噪声，σ 扫若干量级，
      每组重复 200 次取 **P95** 的 derr（实测相位差 − 声明相位差）。
      判据门槛 = 0.15 rad（`_diag_r280.py` A13b 现值）。
      结论要看：**多大的窗口才能让 P95(derr) 稳在 0.15 以下一个数量级**。
"""
import math
import random
import statistics

OMEGA = 1.05
AMP = 11.0
BASE = 300.0


def fit(col, ts, w=OMEGA):
    n = len(col)
    X = [[1.0, math.sin(w * t), math.cos(w * t)] for t in ts]
    M = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(3)] for a in range(3)]
    V = [sum(X[i][a] * col[i] for i in range(n)) for a in range(3)]
    for a in range(3):
        p = max(range(a, 3), key=lambda q: abs(M[q][a]))
        M[a], M[p] = M[p], M[a]
        V[a], V[p] = V[p], V[a]
        if abs(M[a][a]) < 1e-14:
            return None, 1e9
        for q in range(a + 1, 3):
            f = M[q][a] / M[a][a]
            for c in range(a, 3):
                M[q][c] -= f * M[a][c]
            V[q] -= f * V[a]
    b = [0.0, 0.0, 0.0]
    for a in (2, 1, 0):
        b[a] = (V[a] - sum(M[a][c] * b[c] for c in range(a + 1, 3))) / M[a][a]
    ph = math.atan2(b[2], b[1]) % (2 * math.pi)
    return ph, math.hypot(b[1], b[2])


def dmod(a, b):
    d = abs(a - b) % (2 * math.pi)
    return min(d, 2 * math.pi - d)


random.seed(20261001)
print("噪声σ=%.3f px   门槛=0.15 rad   每组 200 次取 P95" % 0.005)
print()
print("窗口帧数 周期数 |  P95(derr)   P95(|Δamp|)  中位(derr)  超门槛比例")
print("-" * 72)

SIGMA = 0.005
for N in (60, 90, 120, 150, 171, 180, 200, 240, 288, 300, 360):
    derrs, damps = [], []
    for _ in range(200):
        ph0 = [random.random() * 2 * math.pi for _ in range(3)]
        ts = [i / 60.0 for i in range(N)]
        cols = [[BASE + AMP * math.sin(OMEGA * t + p) + random.gauss(0, SIGMA) for t in ts]
                for p in ph0]
        fits = [fit(c, ts) for c in cols]
        if any(f[0] is None for f in fits):
            derrs.append(9.0)
            continue
        fph = [f[0] for f in fits]
        damps.append(max(abs(f[1] - AMP) for f in fits))
        dd = [dmod(fph[0], fph[1]), dmod(fph[1], fph[2]), dmod(fph[0], fph[2])]
        pd = [dmod(ph0[0], ph0[1]), dmod(ph0[1], ph0[2]), dmod(ph0[0], ph0[2])]
        derrs.append(max(abs(a - b) for a, b in zip(dd, pd)))

    derrs.sort()
    damps.sort()
    p95 = derrs[int(len(derrs) * 0.95)]
    print("%7d %6.3f |  %8.4f    %8.4f     %8.4f    %5.1f%%" % (
        N, (N / 60.0) / (2 * math.pi / OMEGA), p95,
        damps[int(len(damps) * 0.95)] if damps else -1,
        statistics.median(derrs),
        100.0 * sum(1 for d in derrs if d > 0.15) / len(derrs)))
