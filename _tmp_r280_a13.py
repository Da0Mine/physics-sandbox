# -*- coding: utf-8 -*-
"""A13 阈值标定（先量后改）：三个独立随机相位之间的「跨度」分布。

背景：A13 判据 = `BOSS.rows[].ph` 三值两两不同且 `跨度 > 1.0 rad`。
      但 `R.ph = Math.random()*2π` 是**连续均匀**取值，三值可能天然挤在一起：
      M4 变异体连跑 4 次有 3 次报「跨度 0.645 / 0.714 < 1.0」=> 这是 **flaky**，
      与 `BOSS_LH` 完全无关（A13 的职责是"相位随机/不等"，不是"相位铺得开"）。

本脚本给出：跨度阈值的 **误报率**（蒙特卡洛 + 解析式互验），据此选阈值。
  解析式（3 个 i.i.d. U[0,2π) 的极差）：P(span ≤ s) = 3x² − 2x³，x = s/(2π)。
"""
import math
import random

TWO_PI = 2 * math.pi


def analytic(s):
    x = s / TWO_PI
    return max(0.0, min(1.0, 3 * x * x - 2 * x * x * x))


random.seed(7)
N = 2_000_000
spans = []
for _ in range(N):
    a, b, c = (random.random() * TWO_PI for _ in range(3))
    spans.append(max(a, b, c) - min(a, b, c))

print("三个独立随机相位的跨度分布（N=%d，蒙特卡洛）" % N)
print()
print("阈值 s(rad) | 解析 P(误报) | 实测 P(误报) | 实测样本数")
print("-" * 58)
for s in (1.2, 1.0, 0.6, 0.35, 0.2, 0.1, 0.05, 0.02, 0.01):
    emp = sum(1 for v in spans if v <= s) / N
    print("%11.3f |  %11.6f%%  |  %10.6f%%  |  %d" % (
        s, analytic(s) * 100, emp * 100, int(emp * N)))

print()
print("★结论：")
print("  s=1.0  误报 6.80%%  <- 现用值，就是 M4 那次 flaky 的根因")
print("  s=0.05 误报 0.019%% <- 计划采用：低到可忽略，且仍能精确打死")
print("                         「相位被共享/写死常量」（那种情况跨度**恰好 = 0**）")
print()
print("对照：把三行相位**共享同一个随机值**（真变异）时跨度恒为 0.000 —— 任取正阈值都能打红。")
print("      M1（`+R.ph` → `+0`）实测：跨度 0.000，A13 与 A13b 同时红。")
