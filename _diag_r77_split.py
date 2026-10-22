# -*- coding: utf-8 -*-
"""R77 诊断支撑：生成两个**单通道**变体，把「触底帧掉能量」的责任在
「位置修正」与「速度反射」之间分清（只改一处，判据才单变量）。

· varA（只关位置修正）：把触底块的 setPosition 修正段跳过 ⇒ 只剩速度反射。
· varB（只关速度反射）：把两个 setVelocity 跳过 ⇒ 只剩位置修正（纯非弹性之外的位置动作）。

跑法：D:/python3.12.1/python.exe _diag_r77_split.py
然后对两个变体各跑一次 _diag_r77_sprmin.py 比对「实验段后半/前半」。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()

# --- 锚点：位置修正段（4 处 setPosition）与速度反射段（2 处 setVelocity）
POS_ANCHOR = "      if(penG>0.01){"
VEL_ANCHOR_A = "        if(v0g>0){"
assert SRC.count(POS_ANCHOR) == 1, "位置修正锚点命中 %d 次" % SRC.count(POS_ANCHOR)
assert SRC.count(VEL_ANCHOR_A) == 1, "速度反射锚点(v0g)命中 %d 次" % SRC.count(VEL_ANCHOR_A)

# varA：位置修正关掉（penG 门恒假）
varA = SRC.replace(POS_ANCHOR, "      if(false&&penG>0.01){", 1)
assert varA != SRC

# varB：速度反射关掉（两个 if 恒假）
varB = SRC.replace(VEL_ANCHOR_A, "        if(false&&v0g>0){", 1)
assert varB.count("        if(v1g<0){") == 1
varB = varB.replace("        if(v1g<0){", "        if(false&&v1g<0){", 1)
assert varB != varA

for name, txt in (("varA_corronly_off", varA), ("varB_veloff", varB)):
    d = os.path.join(HERE, "_dbg_r77", name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(txt)
    print("写出", d, len(txt))
print("ok")
