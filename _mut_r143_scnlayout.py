# -*- coding: utf-8 -*-
"""_mut_r143_scnlayout.py —— R143 守卫 **S20 / S21** 的**牙**（用户：「这个界面好像排版不是很美观，
你再截图检查一遍」那一轮点出来的两处）。

变异（两处，各自独立归因）：
  ① `if(q)bindQBtn('scnhelpq',true);` → 去掉 `true`
     ⇒ 气泡回到"从按钮右侧展开"⇒ **压住右上角的 ✕** ⇒ **S20 必红**（实测 `?`=[846,350,26,26]、
       `✕`=[872,353,27,21]，气泡 320 宽从 882 起 ⇒ 正好盖住 ✕；✕ 是深墨色字 + 深色气泡底 = 看不见）。
     ★不会把 S3 带红：S3 只查"气泡在屏幕内 + 文案逐字相等"，旧位置（882..1202）同样在屏内。
  ② `scnlst.classList.toggle('scnmore',over&&!atEnd);` → 去掉 `&&!atEnd`
     ⇒ 滚到最底仍挂着底部渐隐（`mask` 挂在容器盒子上、不随内容滚动）⇒ **S21 必红**。

判据：真产品全绿 ∧ 变异体**为红且红的正是 S20 与 S21** ⇒ `MUT_R143_SCNLAYOUT_ALL_OK: True`
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r143_scnlayout.html")
GUARD = os.path.join(HERE, "_verify_r143_scenes.py")
PY = sys.executable

SRC1 = "if(q)bindQBtn('scnhelpq',true);"
DST1 = "if(q)bindQBtn('scnhelpq');"
SRC2 = "scnlst.classList.toggle('scnmore',over&&!atEnd);"
DST2 = "scnlst.classList.toggle('scnmore',over);"

t = io.open(REAL, encoding="utf-8").read()
for src in (SRC1, SRC2):
    assert t.count(src) == 1, "变异锚点不唯一（%d 处）：%s" % (t.count(src), src)
t = t.replace(SRC1, DST1, 1).replace(SRC2, DST2, 1)
io.open(MUT, "w", encoding="utf-8", newline="\n").write(t)
print("变异体已生成：%s（气泡不贴外沿 + 滚到底不摘渐隐）" % os.path.basename(MUT))


def run(html):
    r = subprocess.run([PY, "-u", GUARD, html], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


out_real = run("index.html")
out_mut = run(os.path.basename(MUT))

print("\n================ 真产品 ================")
print(out_real.strip()[-260:])
print("\n================ 变异体 ================")
print(out_mut.strip()[-800:])


def is_red(out, label):
    return any(l.strip().startswith("FAIL") and label in l for l in out.splitlines())


real_green = ("R143SCENES_ALL_OK: True" in out_real)
mut_red = ("R143SCENES_ALL_OK: False" in out_mut)
mut_20 = is_red(out_mut, "S20 ")
mut_21 = is_red(out_mut, "S21 ")
mut_3_ok = any(l.strip().startswith("OK") and "S3 " in l for l in out_mut.splitlines())

print("\n真产品全绿                 : %s" % real_green)
print("变异体整体为红             : %s" % mut_red)
print("变异体的红点含 S20         : %s" % mut_20)
print("变异体的红点含 S21         : %s" % mut_21)
print("变异体未误伤 S3（归因干净）: %s" % mut_3_ok)

ok = real_green and mut_red and mut_20 and mut_21 and mut_3_ok
try:
    os.remove(MUT)
except Exception:
    pass
print("MUT_R143_SCNLAYOUT_ALL_OK: %s" % ok)
