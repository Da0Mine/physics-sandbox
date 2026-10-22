# -*- coding: utf-8 -*-
"""_mut_r142_pmdrag.py —— R142 守卫 `_verify_r142_pmdrag.py` 的**牙**。

变异：把 `#pbox` 拖动启动判别里的排除表 `input` 拿掉
      （`'input,button,select,textarea,svg,.pcontacts'` → `'button,select,textarea,svg,.pcontacts'`）。
      ⇒ 从**滑杆**上按下也会被当成「空白区」而开始拖面板 ⇒ **P3 必红**（面板跟着滑杆一起动）。

★为什么偏偏挑 `input`：P1（空白能拖）在**改前备份**上就是红的，所以它不是这条判据的"牙"；
  真正需要被钉住的是「**别把控件当空白**」这一半 —— 少了它，用户拖滑杆时面板会乱跑。
  ⇒ 变异体打在**排除表**上，红线只能归因到 P3，不会顺带把 P1/P9 打红（归因干净）。

判据：真产品全绿 ∧ 变异体**为红且红的正是 P3** ⇒ `MUT_R142_PMDRAG_ALL_OK: True`
（不是「变异体红就行」—— 要看红在哪一条，否则是打偏的变异体）。
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r142_pmdrag.html")
GUARD = os.path.join(HERE, "_verify_r142_pmdrag.py")
PY = sys.executable

SRC = "if(e.target.closest('input,button,select,textarea,svg,.pcontacts'))return;"
DST = "if(e.target.closest('button,select,textarea,svg,.pcontacts'))return;"

t = io.open(REAL, encoding="utf-8").read()
assert t.count(SRC) == 1, "变异锚点不唯一（%d 处）—— 先看产品里那句还在不在" % t.count(SRC)
io.open(MUT, "w", encoding="utf-8", newline="\n").write(t.replace(SRC, DST, 1))
print("变异体已生成：%s（排除表去掉 input）" % os.path.basename(MUT))


def run(html):
    r = subprocess.run([PY, "-u", GUARD, html], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


out_real = run("index.html")
out_mut = run(os.path.basename(MUT))

print("\n================ 真产品 ================")
print(out_real.strip()[-600:])
print("\n================ 变异体 ================")
print(out_mut.strip()[-900:])

real_green = ("R142PMDRAG_ALL_OK: True" in out_real)
mut_p3_red = any(l.strip().startswith("FAIL") and "P3 " in l for l in out_mut.splitlines())
mut_red = ("R142PMDRAG_ALL_OK: False" in out_mut)
# ★变异体**不许**把 P1 一起打红（P1 是「空白能拖」，与本变异无关）——否则说明变异打偏了
mut_p1_ok = any(l.strip().startswith("OK") and "P1 " in l for l in out_mut.splitlines())

print("\n真产品全绿            : %s" % real_green)
print("变异体整体为红        : %s" % mut_red)
print("变异体的红点恰是 P3   : %s" % mut_p3_red)
print("变异体未误伤 P1（归因干净）: %s" % mut_p1_ok)

ok = real_green and mut_red and mut_p3_red and mut_p1_ok
try:
    os.remove(MUT)
except Exception:
    pass
print("MUT_R142_PMDRAG_ALL_OK: %s" % ok)
