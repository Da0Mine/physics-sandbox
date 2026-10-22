# -*- coding: utf-8 -*-
"""R77b 数值复刻（含候选修法）：1D 上逐字复刻「弹力通道 + 触底块」，试装修法并量守恒。

为什么要有这个：产品里改一次 → 改夹具 → 起浏览器 → 等 15s，一轮几十秒且噪声大。
而 1D 复刻的转折点与真实页面**逐位一致**（orig: 186.22/177.78/164.73/150.63/138.06/129.17
vs 页面 _diag_r77_ab.py 的 186.16/177.66/164.68/150.63/138.07/129.19），
所以候选修法先在这里筛，筛出来的再进产品。

能量口径（**物理势能**：minLen 以下平坦 —— 挡板是刚性的，弹簧压到底就不再储能）：
    Up(d) = ½·ks·(max(d,minLen) − len)²
    E = 900·v² + Up(d)          （v 单位 px/帧；μ=0.5 ⇒ KE = ½μ(60v)² = 900v²）
注意与 `_replica_r77.py` 里的 U() 不同：那个 U 在 minLen 以下**线性外延**（是「代码里那份
被 clamp 的力」的势能），用来拆「力做功」；这里用平坦势能，因为 A/B 探针量的就是它。

为什么会漏能（本脚本要证的结论）：撞墙那一帧物体以 ~21px/帧 冲向 minLen=8 的挡板，
挡板离帧初位置只有 4px ⇒ **一帧走 21px，其中只有 4px 在「该被弹力减速」的区间里**，
但代码按「整帧都贴着挡板」施加了 f=ks(minLen−len)=−2600（Δv=+1.4444px/帧），
灌进去的冲量是实际时长的 5 倍。连续解只该 ΔKE ≈ −10188，代码 ΔKE = −53419。
⇒ 根因是**撞墙那一帧的接触时长被整帧化**（under-resolved wall crossing），
   不是反射系数、也不是位置修正。

候选修法：
  orig     原样
  lamE     反射速度按「帧初总能 E0 − 触底势能 Uc」定标（守恒预算）
  mir      位置**镜像**（s := 2·minLen − s1＝恒定速度下的精确撞击位置）+ 反射
  subN     弹力通道按 N 子步积分（原触底块放帧末）
  toiN     N 子步 + **子步内精确求撞击时刻**：撞击前按 t*·h 施力、反射、撞击后按 (1−t*)·h 继续
  toiNE    toiN + 帧末 λ 定标

用法：D:/python3.12.1/python.exe _replica_r77_scheme.py
"""
import math

KS = 50.0
LEN0 = 60.0
MINLEN0 = 8.0
CLAMPF = 24000.0


def clampf(f):
    return CLAMPF if f > CLAMPF else (-CLAMPF if f < -CLAMPF else f)


class Param:
    len_ = LEN0
    minlen = MINLEN0


def Up(d):
    return 0.5 * KS * (max(abs(d), Param.minlen) - Param.len_) ** 2


def E(d, v):
    return 900.0 * v * v + Up(d)


def step_plain(s, v, h):
    s += v * h
    d = abs(s)
    crossed = s < 0
    dEff = Param.minlen if crossed else max(d, Param.minlen)
    f = clampf(KS * (dEff - Param.len_))
    v += -f * h / 1800.0
    return s, v, d, crossed


def step_toi(s, v, h):
    """一次子步，含**精确撞墙**：按恒定速度求子步内撞击时刻 t*，撞击前按 t*·h 施力，
    弹性反射，撞击后按 (1−t*)·h 继续走。返回 (s, v, hit)。"""
    sa = s
    s += v * h
    d = abs(s)
    crossed = s < 0
    if (crossed or d <= Param.minlen) and v < 0:
        denom = v * h
        tstar = (Param.minlen - abs(sa)) / denom if denom < -1e-12 else 0.0
        tstar = 0.0 if tstar < 0.0 else (1.0 if tstar > 1.0 else tstar)
        fpre = clampf(KS * (max(abs(sa), Param.minlen) - Param.len_))
        v += -fpre * (tstar * h) / 1800.0
        s = Param.minlen
        v = -v
        fpost = clampf(KS * (Param.minlen - Param.len_))
        v += -fpost * ((1.0 - tstar) * h) / 1800.0
        s += v * ((1.0 - tstar) * h)
        return s, v, True
    dEff = Param.minlen if crossed else max(d, Param.minlen)
    f = clampf(KS * (dEff - Param.len_))
    v += -f * h / 1800.0
    return s, v, False


def run(nframes=340, s0=200.0, v0=0.0, mode="orig", N=4, len_=LEN0, minlen=MINLEN0):
    old = (Param.len_, Param.minlen)
    Param.len_, Param.minlen = len_, minlen
    try:
        s, v = s0, v0
        traj, fires = [], []
        h = 1.0 / N
        for n in range(nframes):
            s0f, v0f = s, v
            E0 = 900.0 * v0f * v0f + Up(s0f)
            fired, lam = False, 1.0
            if mode in ("toi", "toiE"):
                for _k in range(N):
                    s, v, hit = step_toi(s, v, h)
                    if hit:
                        fired = True
                        break
                if fired and mode == "toiE":
                    Kc = E0 - Up(s)
                    if Kc > 0 and v * v > 1e-12:
                        lam = math.sqrt(Kc / (900.0 * v * v))
                    v *= lam
            else:
                if mode in ("orig", "lamE", "mir", "mirE"):
                    s, v, d, crossed = step_plain(s, v, 1.0)
                else:
                    for _k in range(N):
                        s, v, d, crossed = step_plain(s, v, h)
                        if (crossed or d <= Param.minlen) and v < 0:
                            break
                d = abs(s)
                crossed = s < 0
                if (crossed or d <= Param.minlen) and v < 0:
                    fired = True
                    s1 = s
                    s = (2 * Param.minlen - s1) if mode in ("mir", "mirE") else Param.minlen
                    if mode in ("lamE", "subE"):
                        Kc = E0 - Up(Param.minlen)
                    elif mode == "mirE":
                        Kc = E0 - Up(s)
                    else:
                        Kc = None
                    if Kc is not None and Kc > 0 and v * v > 1e-12:
                        lam = math.sqrt(Kc / (900.0 * v * v))
                    v = -v * lam
            if fired:
                fires.append((n, s0f, v0f, E0, lam))
            traj.append((n, s, v, E(s, v)))
        return traj, fires
    finally:
        Param.len_, Param.minlen = old


def windows(traj, w=60, nw=6):
    out = []
    for k in range(nw):
        seg = [x for x in traj if k * w <= x[0] < (k + 1) * w]
        if seg:
            out.append(sum(x[3] for x in seg) / len(seg))
    return out


CASES = [
    ("orig 原样",               dict(mode="orig")),
    ("lamE λ定标",              dict(mode="lamE")),
    ("mir 位置镜像",             dict(mode="mir")),
    ("sub4 4子步",              dict(mode="sub", N=4)),
    ("sub4E 4子步+λ",           dict(mode="subE", N=4)),
    ("sub16E 16子步+λ",         dict(mode="subE", N=16)),
    ("toi1 精确撞墙",            dict(mode="toi", N=1)),
    ("toi4 4子步+精确撞墙",       dict(mode="toi", N=4)),
    ("toi16 16子步+精确撞墙",     dict(mode="toi", N=16)),
    ("toi4E 精确撞墙+λ",         dict(mode="toiE", N=4)),
    ("---对照 P3 不碰挡板",       dict(mode="orig", s0=335.35, len_=200.0)),
]


def main():
    print("口径: E = 900v² + ½ks(max(d,minLen)−len)²   ks=%.0f  主用例 len=%.0f minLen=%.0f"
          % (KS, LEN0, MINLEN0))
    print("\n%-24s | %4s |%s | %s" % ("方案", "触底",
          "".join(" %9s" % ("@%ds" % k) for k in range(6)), "末窗/次窗"))
    for name, kw in CASES:
        traj, fires = run(340, **kw)
        ws = windows(traj)
        ratio = ws[-1] / ws[1] if len(ws) > 1 and ws[1] else 0
        print("%-24s | %4d |%s | %8.4f"
              % (name, len(fires), "".join(" %9.0f" % x for x in ws), ratio))

    print("\n=== 撞墙帧索引（前 8 次） ===")
    for nm, kw in (("orig", dict(mode="orig")), ("toi16", dict(mode="toi", N=16))):
        _, fires = run(340, **kw)
        print("  [%s] %s" % (nm, [f[0] for f in fires[:8]]))

    print("\n=== 子步数收敛扫描（末窗/次窗） ===")
    print("%6s | %10s | %10s | %10s" % ("M", "sub", "subE", "toi"))
    for M in (1, 2, 4, 8, 16, 32, 64, 128):
        row = []
        for md in ("sub", "subE", "toi"):
            traj, _ = run(340, mode=md, N=M)
            ws = windows(traj)
            row.append(ws[-1] / ws[1] if ws[1] else 0)
        print("%6d | %10.4f | %10.4f | %10.4f" % (M, row[0], row[1], row[2]))

    print("\n=== ΔE 按帧分类归因（把总漏能拆成「撞墙帧」与「其余帧」）===")
    print("%10s %5s | %14s %14s | %10s %10s | %10s" %
          ("模式", "M", "ΣΔE 撞墙帧", "ΣΔE 其余帧", "首窗", "末窗", "末/首"))
    for md, M in (("orig", 1), ("sub", 4), ("sub", 16), ("toi", 16), ("toi", 64)):
        traj, fires = run(340, mode=md, N=M)
        fset = set(f[0] for f in fires)
        tb = sum(traj[i][3] - traj[i - 1][3] for i in range(1, len(traj)) if traj[i][0] in fset)
        to = sum(traj[i][3] - traj[i - 1][3] for i in range(1, len(traj)) if traj[i][0] not in fset)
        ws = windows(traj)
        print("%10s %5d | %14.0f %14.0f | %10.0f %10.0f | %10.4f"
              % (md, M, tb, to, ws[1], ws[-1], ws[-1] / ws[1]))

    print("\n=== 逐帧明细（第 1 次撞墙附近；ΔE 与「是否撞墙帧」）===")
    for md, M in (("orig", 1), ("toi", 16), ("toi", 64)):
        traj, fires = run(30, mode=md, N=M)
        fset = set(f[0] for f in fires)
        print("  [%s M=%d]  撞墙帧=%s" % (md, M, sorted(fset)))
        print("      帧 |         s |         v |            E |        ΔE | 撞墙")
        for i in range(1, len(traj)):
            n, s, v, En = traj[i]
            dE = En - traj[i - 1][3]
            if abs(dE) < 1.0 and n not in fset:
                continue
            print("   %5d | %9.3f | %9.3f | %12.0f | %9.0f | %s"
                  % (n, s, v, En, dE, "★" if n in fset else ""))


if __name__ == "__main__":
    main()
