# -*- coding: utf-8 -*-
"""_mk_mut_r128.py —— R128 守卫 `_verify_r128_tub.py` 的打靶变异体

  M-R `_mut_r128_oldclamp.html` —— 把 R128 的**联动 clamp** 改回旧版（R 与 t 各自独立下限 10）
      ⇒ 期望：**T1/T2 在 W120/W70/W45/W24 四个臂全红**（弧端伸进平台 1.6~8.3px），
        而 **W160（默认尺寸）臂仍绿**（旧版在默认尺寸恰好 0 侵入 —— 这正是 bug 长期没被发现的原因）。

★变异必须打对靶：锚点自检命中 == 1。纯 LF 读写。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

OLD = ("    var R6=Math.max(2,Math.min(h6*0.92,w6*0.43,w6/2-10));\n"
       "    var t6=Math.max(2,w6/2-R6);\n")
NEW = ("    /* M-R：还原 R128 之前的旧 clamp（R/t 各自独立下限 10）⇒ 小尺寸弧端穿进平台 */\n"
       "    var R6=Math.max(10,Math.min(h6*0.92,w6*0.43));\n"
       "    var t6=Math.max(10,w6/2-R6);\n")


def main():
    with open(BASE, "r", encoding="utf-8", newline="") as f:
        src = f.read()
    n = src.count(OLD)
    if n != 1:
        print("  !! M-R 锚点命中 %d 次（必须 == 1）⇒ 停" % n)
        print("\nMUT_R128_ALL_OK: False")
        return 1
    out = src.replace(OLD, NEW)
    p = os.path.join(os.path.dirname(BASE), "_mut_r128_oldclamp.html")
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(out)
    print("  OK  %-28s %d 字节（%+d）"
          % ("_mut_r128_oldclamp.html", len(out.encode("utf-8")),
             len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    print("\nMUT_R128_ALL_OK: True")
    return 0


if __name__ == "__main__":
    sys.exit(main())
