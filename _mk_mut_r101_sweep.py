# -*- coding: utf-8 -*-
"""mut_r101_sweep_r101.py —— R101⑦ 变异测试扫描（一次性工具）。

为什么要有它：新功能「跑绿」只证明尺子不叫，不证明尺子**抓得住**。
对每个变异体跑一遍尺子，逐条记录「哪些断言红了」，并与**事先写下的期望**对照：
  · 该红的没红   -> 判据平凡（或变异没生效），尺子不合格
  · 不该红的红了 -> 判据过紧 / 变异副作用跑到别的组去了
  · 期望本身落空 -> 说明我对夹具的理解有偏差，先查清楚再改期望（不许直接放宽）

用法：python _mk_mut_r101_sweep.py
"""
import io
import os
import re
import subprocess
import sys

PY = r"D:/python3.12.1/python.exe"
FAIL_RE = re.compile(r"^\s*FAIL\s+(\S+)")
# ★R132-10p：变异体已归档到 mutants/r101/（根目录整理，见 _reorg_manifest.tsv）。
#   下表的名字一律写**裸名**，由这里统一加前缀 —— 以后再搬目录只改这一行。
MUTDIR = os.path.join("mutants", "r101")

CASES = [
    # (变异体, 尺子, 期望红, 期望绿〔抽样〕)
    ("mut_r101_norope.html", "_diag_r101h_devices.py",
     ["D1", "D2", "F1", "F2", "F3"], ["D3", "E1", "G1", "G2", "I1", "J1"]),
    ("mut_r101_nohinge.html", "_diag_r101h_devices.py",
     ["I1", "I6"], ["D1", "D2", "F1", "G1", "J1", "J3"]),
    # ★R132-10o 重建时把 **I7** 从期望红里**移出**（不是放宽，是夹具性质被量清楚了）：
    #   nohinge 实测 I1 末 d=40.000（从不收敛）、I6 max d=382.690（约束全程破）—— 变异体有效；
    #   但 I7 读数 **127.0°**（> 30° 阈值）照绿。根因：I7 的夹具是「偏心销钉 + 重力」，
    #   载荷方块离静止锚只有 4px（y 278 < 282）⇒ 铰链一没，载荷立刻**砸在锚上**，
    #   接触冲量把它转起来 ⇒ 转角跨度与「铰链是否工作」无关。
    #   ⇒ I7 的牙由新变异体 `hingepinned`（角度级真焊接）单独负责（见文件尾）。

    # ★I1 不在期望红里 —— 这是**夹具的构造性质**，不是尺子放水：
    #   I1 的夹具两端初速都是 0（grav=0、静止起摆）⇒ vr≡0 ⇒ conProj 无论符号如何都算 J=0，
    #   该夹具**按构造**就分辨不出符号。符号错的后果由 D/F/I6 这几条（有相对速度的）抓住。
    ("mut_r101_conprojminus.html", "_diag_r101h_devices.py",
     ["D2", "F1", "F3"], ["J1", "J3", "I1", "D1", "I6"]),
    # ★R132-10o 重建时把 **D1 / I6** 从期望红里移出，实测依据：
    #   · D1（绳长不变 max|d−len| ≤ 1.5）实测 0.000 —— 因为绳现在还多两条约束路径
    #     （`springPinHostsToOtherAnchors` 的两端锚定刚性收口 + 节点链），conProj 符号不再是
    #     绳长的唯一决定者 ⇒ 该变异体打不动 D1。**D1 的牙由 `conpullzero` 负责**（实测 D1 红）。
    #   · I6（铰链摆动全程 max d ≤ 1.5）实测 0.000 —— R107-5 起铰链由**真 Matter Constraint**
    #     （`hingeConstraintSync`）托住，conProj 退居次要 ⇒ 符号翻掉也不破约束。
    #     **I6 的牙由 `nohinge` 负责**（实测 max d=382.690）。两处都是「产品演进了」，
    #     不是判据变松 —— 每条判据仍至少有一个能打红它的变异体。

    # ★D2 不在期望红里：实测 Δy=1.220px（末 d=78.785），载荷并没有被「提上去」——
    #   因为绳长守恒被破坏后，ropeSolve 的松弛早退会**反复切断**约束，表现为 d 在 80 附近
    #   抖 11.5px（D1 抓到），而不是整体上移。旧笔记里的「上提 4.56px」是更早一版夹具的读数。
    #   ⇒ 这条变异体的要害是 D1（「绳长不变」正是被违反的那条不变式）。
    # ★D2 既不在期望红也不在期望绿里 —— 它在**这一个变异体**上正好跨 1.5px 阈值
    #   （实测 1.22 绿 / 又一轮红）。基线 D2 是 ~0.000（150× 余量），所以这是
    #   「变异体上的边界读数」，不是判据本身有缺陷；该变异体的主判据是 D1（绳长不变被破坏）。
    ("mut_r101_conpullzero.html", "_diag_r101h_devices.py",
     ["D1"], ["F1", "G1", "G2", "I1", "I6", "J1", "J3"], ["D2"]),
    # 交叉对照：只让 conPull 接受负 over，但松弛早退还在 ⇒ 一条都不该红。
    ("mut_r101_conpullneg.html", "_diag_r101h_devices.py",
     [], ["D1", "D2", "F1", "G1", "G2", "I1", "I6", "J1", "J3"]),
    # G1 的真正变异体：早退 + 负 over 一起去掉 ⇒ 绳变成双边 ⇒ **C1 与 G1 都红**。
    # ★R132-10o 重建时把 **C1** 补进期望红：C1 = 「松弛（d<len）时绳零力、载荷一动不动」，
    #   而这条变异体恰恰让绳在松弛段也推 ⇒ C1 红是它**该打的那条**（旧表漏了它，会被误报成
    #   "期望绿却红了"）。实测两轮均 C1+G1。
    ("mut_r101_ropebilateral.html", "_diag_r101h_devices.py",
     ["C1", "G1"], ["D1", "D2", "F1", "G2", "I1", "I6", "J1", "J3"]),
    # ★★R132-10o 重建：铰链的两条「不传力矩」判据要**两个变异体**才覆盖全 ——
    #   `hingewelded`（ω 归零）打红 I3/I4：那套夹具销钉在**质心**、初速 ω=6rad/s，
    #     ω 一被清零就当场掉到 0%（实测 I3 ω 6.0000→0.0000、I4 转过 5.7°）。
    #   `hingepinned`（锁绝对角＋ω 归零）连 I7 一起打红：I7 那套夹具（偏心销钉＋重力）
    #     的转动是**位置级几何**驱动的（conPull 平移回销 + hingeContactUnfold 直接 rotate），
    #     只清 ω 剩 90°、只断铰链剩 127°（接触驱动）⇒ 旧表里 I7 谁都打不红。
    #     实测真焊接 I7 = 20.9°（< 30）红，而 I1=0.0000 / I5=0.0000 / I6=0.0000 全绿。
    ("mut_r101_hingewelded.html", "_diag_r101h_devices.py",
     ["I3", "I4"], ["D1", "F1", "I1", "I5", "I6", "I7", "J1", "J3"]),
    ("mut_r101_hingepinned.html", "_diag_r101h_devices.py",
     ["I3", "I4", "I7"], ["D1", "D2", "F1", "G1", "I1", "I2", "I5", "I6", "J1", "J3"]),
    ("mut_r101_noropesag.html", "_diag_r101h_devices.py",
     ["J1"], ["J2", "J3", "J4", "D1", "F1", "G1", "I1"]),
    ("mut_r101_nopin.html", "_diag_r101h_devices.py",
     ["J3"], ["J1", "J2", "J4", "D1", "F1", "G1", "I1"]),
    # _probe_r100 C1 的变异（改过判据，必须重新证明它非平凡）
    ("mut_r101_nochip.html", "_probe_r100.py",
     ["C1"], ["C2", "E1", "G5"]),
    ("mut_r101_straychip.html", "_probe_r100.py",
     ["C1"], ["C2", "E1", "G5"]),
    # ★R132-10o 加：D3 的判据形状改过（末点瞬时值 → 1.2s 后**稳态均值**）⇒ 按纪律补一条验牙变异体。
    #   实测（2026-10-05）：**只有 D3 红**（稳态 d=89.248，下垂 9.25px < 20px），其余 39 条全绿。
    #   ★★同一次运行里「末 d=111.901 > 100」—— 也就是说**旧判据抓不住这个变异体**（抽相位抽到了峰），
    #     新判据的相位偏差有界（±0.13×振幅 ≈ ±3.3px）⇒ 85.9~92.5 恒 < 100，必红。两件事一起证了：
    #     旧判据既 flaky（基线 5 次里 4 次假红）又瞎（变异体上照绿）。
    ("mut_r101_stiffspring.html", "_diag_r101h_devices.py",
     ["D3"], ["C2", "D1", "D2", "E1", "F1", "G1", "G2", "I1", "J1"]),
]


def reds(out):
    got = []
    for ln in out.splitlines():
        m = FAIL_RE.match(ln)
        if m:
            got.append(m.group(1))
    return got


def hit(token, names):
    return any(n == token or n.startswith(token) for n in names)


bad = 0
for case in CASES:
    mut, probe, want_red, want_green = case[0], case[1], case[2], case[3]
    either = case[4] if len(case) > 4 else []
    mut = os.path.join(MUTDIR, mut)
    if not os.path.exists(mut):
        print("== %-34s !! 变异体不存在，跳过（这条判据**没被验到**）" % mut)
        bad += 1
        continue
    p = subprocess.run([PY, probe, mut], cwd=".", stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    out = p.stdout.decode("utf-8", "replace")
    got = reds(out)
    miss = [t for t in want_red if not hit(t, got)]
    leak = [t for t in want_green if hit(t, got)]
    ok = (not miss) and (not leak)
    print("== %-34s %-24s %s" % (mut, probe, "OK" if ok else "PROBLEM"))
    print("   实测红: %s" % (got if got else "（无）"))
    if either:
        print("   （可红可绿、仅记录: %s -> %s）"
              % (either, [t for t in either if hit(t, got)] or "本次全绿"))
    if miss:
        print("   !! 期望红却没红: %s" % miss)
    if leak:
        print("   !! 期望绿却红了: %s" % leak)
    if not ok:
        bad += 1

print("\nSWEEP_DONE 有问题 %d 条" % bad)
sys.exit(1 if bad else 0)
