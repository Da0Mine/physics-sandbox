# -*- coding: utf-8 -*-
"""_mk_mut_r129.py —— `_verify_r129.py` 的打靶变异体（三具，红集两两不重叠）

  M-A `_mut_r129_all_exempt.html` —— 摘掉 continue 的模式条件（回到 R129 前的无条件豁免）
      ⇒ 期望红：A1（物块旋转复发）
  M-B `_mut_r129_ball_frozen.html` —— 摘掉球豁免行
      ⇒ 期望红：A2（球连弹簧不能滚，R83 契约被破）
  M-C `_mut_r129_always_freeze.html` —— continue 整行删掉
      ⇒ 期望红：A3（大学 auto 锁也冻，大学自由自转被破）

★每具锚点自检命中 == 1。变异体不入册但不许删（A/B 证据）。纯 LF 读写。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("M-A", "_mut_r129_all_exempt.html", [
     ("    if(B.dirLock.auto&&PHYS_MODE!=='high')continue;",
      "    if(B.dirLock.auto)continue;")]),
    ("M-B", "_mut_r129_ball_frozen.html", [
     ("      if(B.dirLock.auto&&a.B.wshape==='circle'&&a.B.rad)continue;",
      "      /* M-B：球豁免被摘 */")]),
    ("M-C", "_mut_r129_always_freeze.html", [
     ("    if(B.dirLock.auto&&PHYS_MODE!=='high')continue;",
      "    /* M-C：大学豁免被摘 */")]),
]


def main():
    with open(BASE, "r", encoding="utf-8", newline="") as f:
        src = f.read()
    bad = False
    for tag, name, reps in MUTS:
        out = src
        ok = True
        for old, new in reps:
            n = out.count(old)
            if n != 1:
                print("  !! %s 锚点命中 %d 次（必须 == 1）：%r… ⇒ 该具不生成" % (tag, n, old[:60]))
                ok = False
                break
            out = out.replace(old, new)
        if not ok:
            bad = True
            continue
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-32s %d 字节（%+d）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
