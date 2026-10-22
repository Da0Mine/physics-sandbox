# -*- coding: utf-8 -*-
"""_mut_r143_globgrav.py —— R143 守卫里 **S19（全局重力进存档）** 的**牙**。

变异：把刚补的两处一起拿掉 ——
  ① `scnFrame`：`if(f.g!=null)out.g=f.g;`            （**不记**全局重力）
  ② `scnBuild`：`if(frame&&frame.g!=null&&… )GRAV=+frame.g;`（**不还原**全局重力）
⇒ 存档只带物体、不带世界 ⇒ 加载后 `GRAV` 停在加载前的值 ⇒ **S19c / S19d 必红**
（S19d 就是用户视角的那条：「面板显示 5200、世界跑的是 1234」）。

★为什么这是**真**缺口而不是我硬造的：`g` 字符的「重力」参数在**产品里改的就是全局 `GRAV`**
  （`applyParam` 的 `key==='grav'` 分支，R71⑬ 的注释写明「g 的参数不再写进本体的 `B.grav`，
  而是改**全局**」），而面板显示读的是 `B.param.grav`（`paramV` 兜底）⇒ 只存后者必然打架。

判据：真产品全绿 ∧ 变异体**为红且红的正是 S19c/S19d** ⇒ `MUT_R143_GLOBGRAV_ALL_OK: True`
（不是「变异体红就行」—— 要看红在哪一条，否则是打偏的变异体）。
★附带说明：S5b（"整份快照相等"）**也会一起红**，因为它的快照里含 `grav`/`gctl` ——
  那是**同因**的复合判据，属预期，不是归因污染；S19c/S19d 是把这条现象钉成独立红线。
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r143_globgrav.html")
GUARD = os.path.join(HERE, "_verify_r143_scenes.py")
PY = sys.executable

SRC1 = "if(f.g!=null)out.g=f.g;"
DST1 = "/* 变异：不记全局重力 */"
# ★锚点必须跟产品同步：R143 第五轮给这一行补了 `clamp(...,0,1e7)`（导入的是外来 JSON，要钳上界），
#   锚点没跟着改 ⇒ 本牙会自己 `AssertionError` 挂掉（不是产品红，是牙失配）。**改产品必回头查牙的锚点。**
SRC2 = ("if(frame&&frame.g!=null&&typeof GRAV!=='undefined')"
        "GRAV=clamp(+frame.g,0,1e7);")
DST2 = "/* 变异：不还原全局重力 */"

t = io.open(REAL, encoding="utf-8").read()
for src in (SRC1, SRC2):
    assert t.count(src) == 1, "变异锚点不唯一（%d 处）：%s" % (t.count(src), src)
t = t.replace(SRC1, DST1, 1).replace(SRC2, DST2, 1)
io.open(MUT, "w", encoding="utf-8", newline="\n").write(t)
print("变异体已生成：%s（全局重力：不记 + 不还原）" % os.path.basename(MUT))


def run(html):
    r = subprocess.run([PY, "-u", GUARD, html], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


out_real = run("index.html")
out_mut = run(os.path.basename(MUT))

print("\n================ 真产品 ================")
print(out_real.strip()[-400:])
print("\n================ 变异体 ================")
print(out_mut.strip()[-1100:])


def is_red(out, label):
    return any(l.strip().startswith("FAIL") and label in l for l in out.splitlines())


real_green = ("R143SCENES_ALL_OK: True" in out_real)
mut_red = ("R143SCENES_ALL_OK: False" in out_mut)
mut_c = is_red(out_mut, "S19c ")
mut_d = is_red(out_mut, "S19d ")
mut_b_ok = any(l.strip().startswith("OK") and "S19b " in l for l in out_mut.splitlines())

print("\n真产品全绿                : %s" % real_green)
print("变异体整体为红            : %s" % mut_red)
print("变异体的红点含 S19c       : %s" % mut_c)
print("变异体的红点含 S19d       : %s" % mut_d)
print("变异体未误伤 S19b 改脏臂  : %s" % mut_b_ok)

ok = real_green and mut_red and mut_c and mut_d and mut_b_ok
try:
    os.remove(MUT)
except Exception:
    pass
print("MUT_R143_GLOBGRAV_ALL_OK: %s" % ok)
