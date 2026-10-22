# -*- coding: utf-8 -*-
"""_mk_mut_r122.py —— R122 变异体生成器（证明 `_diag_r122c.py` / `_diag_r122b.py` 的判据还有牙）

纪律：**改判据之后必须造变异体证明判据还有牙齿**（R105⑧）。
R122 只改一处产品逻辑（`closed` 分支末尾那一行 `setInertia(mb,mb.inertia/4)`），
所以造一个**单点**变异体把它摘掉：

  M-A  `_mut_r122_A_noset.html` —— 删掉闭合笔画的惯量修正（回退 R122）
       ⇒ 期望：`_diag_r122c.py` 的 **Grect / Gtri 红**（lam 从 1.0 退回 4.0），
               `Gcircle` 仍绿（圆走的是另一行，不该被牵连）；
               `_diag_r122b.py` 的 **W1 红**（落地峰值 ω 从 ~12.2 退回 ~5.2）。

★变异必须打对靶：下面每处替换都**自检命中次数 == 1**，否则大声报错并退出 ——
  命中 0 说明锚点写错了（变异体其实没变），命中 ≥2 说明锚点不唯一（会改到别的地方）。
★纯 LF 读写（newline=''），不引入 CRLF。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("_mut_r122_A_noset.html",
     "    if(mb)Matter.Body.setInertia(mb,mb.inertia/4);\n",
     "    /* M-A：删掉「闭合笔画惯量撤掉 4 倍缩放」这一行（回退 R122） */\n"),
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
        print("  OK  %-32s %d 字节（-%d）"
              % (name, len(out.encode("utf-8")),
                 len(src.encode("utf-8")) - len(out.encode("utf-8"))))
    print("\nMUT_R122_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
