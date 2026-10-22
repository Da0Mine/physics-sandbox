# -*- coding: utf-8 -*-
"""_tmp_r261_ab.py —— 判定 r261/r265 的红是**产品回归**还是**判据失效**。

问题：core 回归 r261/r265 变红，两条都涉及 rodHingeTorque。
假设 H1（产品回归）：我的符号修复（-rx -> +rx）把行为改坏了。
假设 H2（判据失效）：这两条的判据是「总能量正漂 ≤0.05×KE峰」，
    而 r277/r278 已实测证明：rodSyncAnchors 的位置相位是**纯瞬移**
    （setAngle/setPosition 不碰速度）⇒ PE 每帧变、KE 不变 ⇒ ET 必漂，
    **与物理对不对无关**。τ 一旦生效（ROD_HINGE_TORQUE=1/true）相位就在动
    ⇒ 判据必红；τ=0（全停）时相位不动 ⇒ 判据必绿。

判法：对**同一份产品**扫三档 τ（0 / 1 / true），看 drift 与 Δθ 的走向。
  · 若 τ=0 绿、τ=1 红 / τ=true 更红 ⇒ H2 成立（判据只对 τ=0 有分辨力）。
  · 若 τ=0 也红 ⇒ H1 成立。
另附：用 pre_symbol 备份（上一会话末的 `-rx` 版）跑同样三档做对照。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _diag_r261 as R261
import _diag_r265 as R265

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
BAK = "backups/index_2026-09-30_R131-64b_pre_symbol.html"


def sweep261(html):
    print("\n" + "=" * 120)
    print("r261 · 三档 τ 扫描  html=%s" % html)
    print("=" * 120)
    for deg in (30, 60):
        for tag, tq in (("tau=0 全停", False), ("tau=1 现状", None), ("tau=true 全开", True)):
            info, d, err, tqv = R261.run("__mkP", 1200, arg=str(deg), torque=tq)
            if not d:
                print("  %-16s 空" % tag)
                continue
            a = R261.analyze(d)
            print("  θ0=%-3d %-16s 读回=%-6s drift=%+8.4f  末θ=%+.4f |θ|峰=%.3f 极值=%3d 残差=%.2f"
                  % (deg, tag, str(tqv.get("val")), a["drift"], a["thend"],
                     max(abs(a["thmin"]), abs(a["thmax"])), a["extrema"], a["rdpk"]))


def sweep265(html):
    print("\n" + "=" * 120)
    print("r265 · 三档 τ 扫描  html=%s" % html)
    print("=" * 120)
    for tag, tq in (("tau=0 全停", False), ("tau=1 现状", None), ("tau=true 全开", True)):
        info, d, err, tqv = R265.run(1200, tq)
        if not d:
            print("  %-16s 空" % tag)
            continue
        KE = [q["KE"] for q in d]
        ET = [q["ET"] for q in d]
        th = [q["ath"] for q in d]
        ref = sum(ET[5:10]) / 5.0
        exc = max(e - ref for e in ET[5:])
        kp = max(KE)
        drift = exc / max(1.0, kp)
        rd = max(q["rd"] for q in d)
        print("  %-16s 读回=%-6s drift=%+8.4f  ΔθA=%+.4f  KE峰=%10.1f 残差=%.2f"
              % (tag, str(tqv.get("val")), drift, th[-1] - th[0], kp, rd))


if __name__ == "__main__":
    sweep261(HTML)
    sweep265(HTML)
    if os.path.exists(BAK):
        sweep261(BAK)
        sweep265(BAK)
    print("\nTMP_R261AB_DONE")
