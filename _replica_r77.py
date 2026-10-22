# -*- coding: utf-8 -*-
"""R77 数值复刻：把「弹簧 + 触底块」的积分方案按代码逐字复刻成 1D，用来解剖漏能（不碰产品）。

复刻依据（index.html 实际执行顺序，见 frame() L8468-8472 与 stepSprings L1159-1315）：
  每帧（dt=1/60，Matter 在主循环里按 240Hz 子步积分位置，但**弹力与触底块每帧只算一次**）：
    ① 位置先走：s += v             （Matter 用上一帧设好的速度推进位置）
    ② 由新几何算力： d=|s|; dEff = (s<0) ? minLen : max(d,minLen);  f = ks·(dEff−len)
    ③ 速度后改：   v += f/1800     （px/帧 口径；μ=0.5 ⇒ 相对加速度 = f/μ，见下）
    ④ 触底块： (s<0 || d<=minLen) && v<0  ⇒  s := minLen;  v := −v
       （`_diag_r77c.py` 打点实测：位置修正把 s 精确搬到 +minLen，反射 |v| 不变、只翻号）
  能量口径：E = 900·v² + U(s)，  U(s)=½ks(s−len)² (s≥minLen)；
                                  U(s)=½ks(minLen−len)²+ks(minLen−len)(s−minLen) (s<minLen)
  （U 是 C¹ 连续的：U'(8⁻)=ks(8−60)=−2600=U'(8⁺)。）

单位换算：v_px/s = 60·v（v 是 Matter 存储速度 = px/帧）；
  相对加速度 a_rel = f/μ（μ=0.5），Δv_rel_px/s = a_rel·dt ⇒ Δv = (f/0.5)/60/60 = f/1800 px/帧。

用法：D:/python3.12.1/python.exe _replica_r77.py           # 复刻 vs 观测
      D:/python3.12.1/python.exe _replica_r77.py --fix deC # 试装候选修法
"""
import sys

KS, LEN, MINLEN = 50.0, 60.0, 8.0
MU = 0.5
DT = 1.0 / 60.0


def U(s):
    if s >= MINLEN:
        return 0.5 * KS * (s - LEN) ** 2
    return 0.5 * KS * (MINLEN - LEN) ** 2 + KS * (MINLEN - LEN) * (s - MINLEN)


def energy(s, v):
    return 900.0 * v * v + U(s)


def run(nframes=340, s0=200.0, v0=0.0, mode="orig", verbose=False):
    s, v = s0, v0
    out = []
    fires = []
    for n in range(nframes):
        # ① 位置先走
        s += v
        # ② 力
        d = abs(s)
        crossed = s < 0
        dEff = MINLEN if crossed else max(d, MINLEN)
        f = KS * (dEff - LEN)
        s_before_block = s
        # ③ 速度后改（μ s̈ = −f ⇒ a_rel = −f/μ）
        v += -f / 1800.0
        # ④ 触底块
        if (crossed or d <= MINLEN) and v < 0:
            penG = MINLEN - s_before_block          # = 修正施加的位移（signed s 口径）
            deC = -KS * (MINLEN - LEN) * penG       # 被 skip 掉的势能
            lam = 1.0
            if mode == "deC" and deC > 0 and v * v > 0:
                lam = (1.0 + deC / (1800.0 * MU * v * v)) ** 0.5
            elif mode == "wallv" and deC > 0 and v * v > 0:
                # 用**帧初**速度反射：v_start = v − f/1800
                vstart = v - f / 1800.0
                lam = abs(vstart) / abs(v) if abs(v) > 1e-9 else 1.0
            elif mode == "both" and deC > 0 and v * v > 0:
                vstart = v - f / 1800.0
                lam0 = abs(vstart) / abs(v) if abs(v) > 1e-9 else 1.0
                lam = lam0 * (1.0 + deC / (1800.0 * MU * (v * lam0) ** 2)) ** 0.5
            s = MINLEN
            v = -v * lam
            fires.append((n, s_before_block, penG, v))
        out.append((n, s, v, energy(s, v)))
    return out, fires


def turning_points(traj):
    tp = []
    for i in range(1, len(traj) - 1):
        a, b, c = traj[i - 1][1], traj[i][1], traj[i + 1][1]
        if (b >= a and b >= c) or (b <= a and b <= c):
            tp.append(traj[i])
    return tp


def main():
    mode = "orig"
    if "--fix" in sys.argv:
        mode = sys.argv[sys.argv.index("--fix") + 1]
    traj, fires = run(340, mode=mode)
    print("模式=%s   触底次数=%d" % (mode, len(fires)))
    print("\n=== 每次触底前的 s / 撞击相对速度（px/帧）===")
    print("    帧 |  s(触底前) |   penG  | |v_rel| px/帧")
    for n, sb, pen, v in fires[:12]:
        print("  %4d | %9.3f | %7.3f | %8.4f" % (n, sb, pen, abs(v)))

    tp = turning_points(traj)
    print("\n=== 转折点能量（全段）===")
    print("    帧 |     s     |   E       | E/E首")
    e0 = tp[0][3] if tp else 1
    for n, s, v, E in tp[:16]:
        print("  %4d | %9.3f | %9.1f | %.4f" % (n, s, E, E / e0))

    print("\n=== 每 60 帧 E 平均 ===")
    for k in range(len(traj) // 60 + 1):
        w = [x for x in traj if k * 60 <= x[0] < (k + 1) * 60]
        if not w:
            continue
        print("  第%2d帧段 | 平均 %10.1f | 最大 %10.1f | s 范围 [%.1f, %.1f]"
              % (k, sum(x[3] for x in w) / len(w), max(x[3] for x in w),
                 min(x[1] for x in w), max(x[1] for x in w)))
    print("\n  首 E=%.1f（理论 25·140²=490000）  末 E=%.1f" % (traj[0][3], traj[-1][3]))


if __name__ == "__main__":
    main()
