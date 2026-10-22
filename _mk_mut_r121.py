# -*- coding: utf-8 -*-
"""_mk_mut_r121.py —— R121 变异体生成器（证明 `_diag_r121a.py` 的判据还有牙）

纪律：**改判据之后必须造变异体证明判据还有牙齿**（R105⑧）。R121 改动两处产品逻辑，
所以造两个**单点**变异体，各自只打掉一处，用来验证判据「分开红」：

  M-A  `_mut_r121_A_nospin.html`   —— 删掉松手补自旋那一行（回退修 A）
       ⇒ 期望：D1/D2/D6/D7b 红（松手又变纯滑动、又急刹、分离臂消失），D7/D8 仍绿。
  M-B  `_mut_r121_B_noinertia.html` —— 删掉圆惯量那一行（回退修 B）
       ⇒ 期望：D7/D8 红（S1 从 2/3 退回 1/3、λ' 从 0.5 退回 2.0），D1/D2/D6 仍绿。

★变异必须打对靶（通则）：下面每处替换都**自检命中次数 == 1**，否则大声报错并退出 ——
  命中 0 说明锚点写错了（变异体其实没变），命中 ≥2 说明锚点不唯一（会改到别的地方）。
★纯 LF 读写（newline=''），不引入 CRLF，避免把整个文件的行尾改掉。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("_mut_r121_A_nospin.html",
     "            Matter.Body.setAngularVelocity(B.mb,B.vx/60/_Rv);\n",
     "            /* M-A：删掉松手补自旋（回退修 A） */\n"),
    ("_mut_r121_B_noinertia.html",
     "    if(mb){Matter.Body.setInertia(mb,0.5*mb.mass*_R*_R);}\n",
     "    /* M-B：删掉圆惯量修（回退修 B） */\n"),
]


def main():
    with open(BASE, "r", encoding="utf-8", newline="") as f:
        src = f.read()
    ok = True
    for name, old, new in MUTS:
        n = src.count(old)
        if n != 1:
            print("  !! %s 锚点命中 %d 次（必须 == 1）⇒ 变异体没造对，停" % (name, n))
            ok = False
            continue
        out = src.replace(old, new)
        assert out != src
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-32s %d 字节（- %d）" % (name, len(out.encode("utf-8")),
                                              len(src.encode("utf-8")) - len(out.encode("utf-8"))))
    print("\nMUT_R121_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
