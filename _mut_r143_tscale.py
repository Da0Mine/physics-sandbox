# -*- coding: utf-8 -*-
"""_mut_r143_tscale.py —— R143 守卫里 **S19f（Δt 进存档）** 的**牙**。

变异：把 Δt 的两处一起拿掉 ——
  ① `scnFrame`：`try{ if(typeof TIME_SCALE!=='undefined')out.ts=+TIME_SCALE; }catch(e){}`（**不记**）
  ② `scnBuild`：`if(frame&&frame.ts!=null&&typeof TIME_SCALE!=='undefined')TIME_SCALE=clamp(+frame.ts,0,20);`（**不还原**）
⇒ 存档带不动世界时钟 ⇒ 把 `t` 调到暂停的那一瞬间存下来、加载后**又跑起来了**
⇒ **S19f 必红**（用户原话：「**要啊，有的时候就是要保存暂停的那一瞬间啊**」）。

★归因干净：这一条**只会**打红 S19f —— S5b（整份快照相等）**不受影响**，
  因为 S5 那次加载发生在我"改脏"之前（那时 Δt 两边都是 0）。
  （对比 `_mut_r143_globgrav.py`：它会让 S5b **同因**一起红，因为快照里的 `grav` 真的不同。）

判据：真产品全绿 ∧ 变异体**为红且红的正是 S19f** ⇒ `MUT_R143_TSCALE_ALL_OK: True`
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r143_tscale.html")
GUARD = os.path.join(HERE, "_verify_r143_scenes.py")
PY = sys.executable

SRC1 = "try{ if(typeof TIME_SCALE!=='undefined')out.ts=+TIME_SCALE; }catch(e){}"
DST1 = "/* 变异：不记 Δt */"
SRC2 = ("if(frame&&frame.ts!=null&&typeof TIME_SCALE!=='undefined')"
        "TIME_SCALE=clamp(+frame.ts,0,20);")
DST2 = "/* 变异：不还原 Δt */"

t = io.open(REAL, encoding="utf-8").read()
for src in (SRC1, SRC2):
    assert t.count(src) == 1, "变异锚点不唯一（%d 处）：%s" % (t.count(src), src)
t = t.replace(SRC1, DST1, 1).replace(SRC2, DST2, 1)
io.open(MUT, "w", encoding="utf-8", newline="\n").write(t)
print("变异体已生成：%s（Δt：不记 + 不还原）" % os.path.basename(MUT))


def run(html):
    r = subprocess.run([PY, "-u", GUARD, html], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


out_real = run("index.html")
out_mut = run(os.path.basename(MUT))

print("\n================ 真产品 ================")
print(out_real.strip()[-300:])
print("\n================ 变异体 ================")
print(out_mut.strip()[-900:])


def is_red(out, label):
    return any(l.strip().startswith("FAIL") and label in l for l in out.splitlines())


real_green = ("R143SCENES_ALL_OK: True" in out_real)
mut_red = ("R143SCENES_ALL_OK: False" in out_mut)
mut_f = is_red(out_mut, "S19f ")
mut_e_ok = any(l.strip().startswith("OK") and "S19e " in l for l in out_mut.splitlines())
mut_5b_ok = any(l.strip().startswith("OK") and "S5b " in l for l in out_mut.splitlines())

print("\n真产品全绿                  : %s" % real_green)
print("变异体整体为红              : %s" % mut_red)
print("变异体的红点含 S19f         : %s" % mut_f)
print("变异体未误伤 S19e 改脏臂    : %s" % mut_e_ok)
print("变异体未误伤 S5b（归因干净）: %s" % mut_5b_ok)

ok = real_green and mut_red and mut_f and mut_e_ok and mut_5b_ok
try:
    os.remove(MUT)
except Exception:
    pass
print("MUT_R143_TSCALE_ALL_OK: %s" % ok)
