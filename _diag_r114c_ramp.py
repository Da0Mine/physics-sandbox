# -*- coding: utf-8 -*-
"""_diag_r114c_ramp.py —— R114c「高中斜面」守卫（薄壳，套件用）。

## 为什么必须单独一个文件
`_diag_r114_roll.py` 的物理模式（`PHYS_MODE`）是**页面级全局**：一个进程只能测一个模式。
而 R114c 修的 `highPureRoll` **只在高中模式存在**（`if(PHYS_MODE!=='high')return;` 是它的
第一行），大学模式里那个函数根本不执行 ⇒ 「高中 + 斜面」必须独占一次浏览器启动。
薄壳只负责把 `R114_PHYS=high / R114_MODES=ramp` 钉死并转交，夹具与判据全在主文件里。

## 它守的 bug（用户两轮原话）
  ·「高中模式下像是黏在地上一样，用鼠标拖动给他一个初速度，结果在地上直接黏住，
     只有向上抛才行」
  ·「高中也是那个问题，哪怕我把球从高处斜面释放，他也会被减速」
根因：`highPureRoll` 旧实现 `setVelocity(vx := sgn(vx)·ωR)` 是"由自旋定平动"。高中
μ=0 且 air=0 ⇒ ω 既不增也不衰减 ⇒ ωR 是常数 ⇒ 每子步把常数写进 vx ⇒
  (a) vx≡0（静止释放）时 sgn=0 ⇒ vx 被**永久钉在 0**；「向上抛才行」= vy 没有这条锁；
  (b) 斜面上 vx 被钉死后重力的功进不了水平分量 ⇒ 球"被减速"。
修法：反过来 —— 由平动驱动自旋（`ω := |v|/R`，方向取水平分量符号）。

## 负对照（改前基线 backups/index_20260922_R114c_pre.html，实测值）
  末次触斜面速率 **2 px/s**、Δx **−22.4px**（球根本没滑下去）；
  改后：**1327 px/s**、Δx **−774.2px**。分离度 ≈ 660×，两条判据都有牙。

## 为什么阈值取 300px/s
不是"贴着实测值定"：高中 μ=0/air=0 ⇒ 球沿 30° 斜面**自由加速**，3s 内必然远超 300
（实测 1327）。300 只是"球真的滑下去了"的下界，离两侧实测（2 / 1327）都很远。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ)
env["R114_PHYS"] = "high"
env["R114_MODES"] = "ramp"
env["R114_WAIT"] = "3000"
env.setdefault("R114_VW", "1400")

args = [sys.executable, os.path.join(HERE, "_diag_r114_roll.py")] + sys.argv[1:]
p = subprocess.run(args, env=env, cwd=HERE, stdout=subprocess.PIPE,
                   stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                   errors="replace")
out = p.stdout or ""
print(out)
fails = [l for l in out.splitlines() if l.strip().startswith("FAIL")]
oks = out.count("  OK ")
print("----------------------------------------")
print("R114C_RAMP  判据 %d 条：OK=%d FAIL=%d" % (oks + len(fails), oks, len(fails)))
for f in fails:
    print(f)
print("R114C_RAMP_ALL_OK:", len(fails) == 0)
