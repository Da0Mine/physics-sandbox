# -*- coding: utf-8 -*-
"""_mk_mut_r41_phys.py —— `_verify_r41_phys.py` 的打靶变异体（三具，红集两两不重叠）

  MP-A `_mut_r41p_grav_dead.html` —— applyParam 摘 GRAV 写入（面板 g 不再落全局）
      ⇒ 期望红：P1a（GRAV 断言）/ P1b（两次跑同为 2600 ⇒ 比值退化 1）
  MP-B `_mut_r41p_bounc_dead.html` —— walls 摘 `if(B.bounc!=null)e=B.bounc`
      ⇒ 期望红：P2a（arm 0.2 仍按 hasV 默认 0.92 反弹，e_est≈0.92）；P2b 恒绿（0.92==0.92）
  MP-C `_mut_r41p_scale_dead.html` —— refresh 摘 scaleParam 的 hw/hh 几何乘法
      ⇒ 期望红：P3b（hh 不变）/ P3c（静止位不抬升）；P3a 基线恒绿（无 scale 时行为不变）

★每具锚点自检命中 == 1。变异体不入册但不许删（A/B 证据）。纯 LF 读写。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("MP-A", "_mut_r41p_grav_dead.html", [
     ("    GRAV=clamp(val,0,1e7);    // R72：上限只是防 NaN 的护栏，物理上 g 不设上限",
      "    /* MP-A：grav 全局写值链被破坏（面板 g 不落物理） */")]),
    ("MP-B", "_mut_r41p_bounc_dead.html", [
     ("  if(B.bounc!=null)e=B.bounc;",
      "  /* MP-B：bounc 参数对 walls 恢复系数的覆盖被摘 */")]),
    ("MP-C", "_mut_r41p_scale_dead.html", [
     ("    if(!B.isWell){B.hw=(B.hw||20)*B.scaleParam;B.hh=(B.hh||18)*B.scaleParam;}",
      "    if(!B.isWell){/* MP-C：scaleParam 几何乘法被摘 */}")]),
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
        print("  OK  %-28s %d 字节（%+d）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
