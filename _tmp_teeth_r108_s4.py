# -*- coding: utf-8 -*-
"""一次性验牙：`_diag_r108.py` 的 S4（悬浮旋转 + 45° 吸附）—— 只跑一次，跑完删。

背景：R132-10v 把 S4 夹具从「往 #handle 合成派发 pointerdown」改成「真实鼠标按下 +
读产品 `grab.a0` 反推目标点」。**夹具换了，必须证它还有牙**（判据值 0.7854/0.4363 没动，
但落点算法换了 ⇒ 万一新算法恒落在 45° 上，S4b 就会假绿）。

变异体：把地面的 45° 吸附摘掉 `snapAngleDeg(raw,45)` → `raw`
  ⇒ S4b 必须红（40° 原样保留 ≈0.6981，不是 0.7854）
  ⇒ S4c 必须仍绿（25° 自由角本来就不吸 —— 这条不受影响，红说明判据互相污染）
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r108_s4.html")
LOG = os.path.join(HERE, "_tmp_teeth_r108_s4.log")

OLD = "setGroundAngle(Rb,shortAng(snapAngleDeg(raw,45)));"
NEW = "setGroundAngle(Rb,shortAng(raw));/* MUT:45°吸附已摘 */"

t = io.open(REAL, encoding="utf-8", newline="").read()
assert t.count(OLD) == 1, "锚点命中 %d 处（期望 1）—— 与产品不同版本基线" % t.count(OLD)
io.open(MUT, "w", encoding="utf-8", newline="\n").write(t.replace(OLD, NEW))

p = subprocess.run([PY, os.path.join(HERE, "_diag_r108.py"), MUT],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=HERE, timeout=900)
out = (p.stdout or "") + (p.stderr or "")
io.open(LOG, "w", encoding="utf-8", newline="\n").write(out)
hit = {f.split()[0] for f in re.findall(r"^\s*FAIL\s+(\S+)", out, re.M)}
for ln in out.splitlines():
    if " S4" in ln or "DIAG_R108_ALL_OK" in ln:
        print(ln)

ok = ("S4b" in hit) and ("S4c" not in hit) and ("S4a" not in hit)
try:
    os.remove(MUT)
except Exception:
    pass
print("变异体红 = %s" % sorted(hit))
print("S4 尺子有牙（摘掉 45° 吸附 ⇒ S4b 红、S4a/S4c 不受影响）: %s" % ok)
sys.exit(0 if ok else 1)
