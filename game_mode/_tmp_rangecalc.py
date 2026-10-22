# -*- coding: utf-8 -*-
"""_tmp_rangecalc.py —— scratch：**离线**复刻产品弹道积分，标定「满拉第一落地点 vs 仰角/LAUNCH_K」。

为什么能离线：自由字符弹丸的弹道是 `stepShots` 里那 6 行（半隐式欧拉 + 子步 + 落地线），
与浏览器无关。先用它在**已实测**的那一点（LAUNCH_K=12.86、仰角 18.1°、实测落点 1971）
上自证口径，再扫 LAUNCH_K / 仰角，找「落点 = 2370」的解。

口径（逐行对齐 index.html 的 stepShots）：
  · 出射点 (sl.rx, sl.ry) = (170, 588)，初速 = pull*LAUNCH_K 沿 (-dx,-dy) 单位方向；
  · 每帧：nsub = clamp(ceil(sp*dt/8), 1, 20)；子步里 gvy += GRV*TUNE.gravity*sdt，
          再 gx += gvx*sdt，gy += gvy*sdt；
  · 落地线 = groundY - _gbot = 720 - 17 = 703（首次 gy ≥ 该线即为落点）。
"""
import math

GRV, GRAV = 2600.0, 0.45
GEFF = GRV * GRAV            # 1170
RX, RY = 170.0, 588.0
GROUND = 720.0
GBOT = 17.0
LIMIT = GROUND - GBOT        # 703
DT = 1 / 60.0
MAXP = 132.0


def sim(v, ang_deg, tmax=12.0):
    """返回 (第一落地点 x, 落地用时 s, 峰高 y, 最远 x)。ang 为**出射仰角**（度，向上为正）。"""
    a = math.radians(ang_deg)
    gvx = v * math.cos(a)
    gvy = -v * math.sin(a)          # y 向下为正 ⇒ 向上是负
    gx, gy = RX, RY
    t = 0.0
    peak = gy
    maxx = gx
    while t < tmax:
        sp = math.hypot(gvx, gvy)
        nsub = max(1, min(20, math.ceil(sp * DT / 8)))
        sdt = DT / nsub
        for _ in range(nsub):
            gvy += GEFF * sdt
            gx += gvx * sdt
            gy += gvy * sdt
            if gy < peak:
                peak = gy
            if gx > maxx:
                maxx = gx
            if gy >= LIMIT:
                return gx, t, peak, maxx
        t += DT
    return gx, t, peak, maxx


def v_for(K, pull=MAXP):
    return min(pull, MAXP) * K


print("═══ ① 口径自证：LAUNCH_K=12.86、仰角 18.1°（= _tmp_range2.py 的实测条件）═══")
v = v_for(12.86)
x, t, pk, mx = sim(v, 18.1)
print("  v=%.1f px/s  ⇒ 第一落地点 x=%.1f（实测 1971）｜ t=%.3fs ｜ 峰高 y=%.1f" % (v, x, t, pk))

print()
print("═══ ② 仰角扫描（LAUNCH_K=12.86，即现状）═══")
print("  仰角    v(px/s)   第一落点 x   距 2370")
for ang in (0, 10, 15, 18.1, 20, 25, 27, 30, 35, 40, 45, 50):
    x, t, pk, mx = sim(v, ang)
    print("  %4.1f°   %7.1f   %9.1f   %+8.1f" % (ang, v, x, x - 2370))

print()
print("═══ ③ 找 K：让**20° 仰角**下第一落点 = 2370 ═══")
lo, hi = 8.0, 25.0
for _ in range(60):
    mid = (lo + hi) / 2
    if sim(v_for(mid), 20)[0] < 2370:
        lo = mid
    else:
        hi = mid
K20 = (lo + hi) / 2
print("  K(v@20°→2370) = %.4f  ⇒ 满拉 v = %.1f px/s" % (K20, v_for(K20)))

print()
print("═══ ④ 用该 K 复算各仰角的落点（看覆盖面）═══")
print("  仰角   第一落点 x   距 2370    峰高")
for ang in (0, 10, 15, 18.1, 20, 25, 27, 30, 35, 40, 45):
    x, t, pk, mx = sim(v_for(K20), ang)
    print("  %4.1f°   %9.1f   %+8.1f   %6.1f" % (ang, x, x - 2370, pk))

print()
print("═══ ⑤ 若改用 27° 标定 ═══")
lo, hi = 8.0, 25.0
for _ in range(60):
    mid = (lo + hi) / 2
    if sim(v_for(mid), 27)[0] < 2370:
        lo = mid
    else:
        hi = mid
K27 = (lo + hi) / 2
print("  K(v@27°→2370) = %.4f  ⇒ 满拉 v = %.1f px/s" % (K27, v_for(K27)))
for ang in (18.1, 20, 27, 35, 45):
    x, t, pk, mx = sim(v_for(K27), ang)
    print("     %4.1f°  第一落点 %.1f  距 2370 %+.1f" % (ang, x, x - 2370))

print()
print("═══ ⑥ V_MAX 检查（V_MAX=2200）═══")
for K in (12.86, 14.0, K20, K27):
    print("  K=%.4f ⇒ 满拉 v=%.1f %s" % (K, v_for(K), "OK" if v_for(K) <= 2200 else "★超 V_MAX 会被夹！"))
