# -*- coding: utf-8 -*-
"""_mk_mut_r41.py —— R41 主守卫 `_verify_r41.py` 的打靶变异体（四具，红集两两不重叠）

  MA `_mut_r41_mass_dead.html` —— applyParam 的 mass 分支不写 B.mass（面板写值不落物理）
      ⇒ 期望红：M4（滑条）/M5（输入框）/M6（默认按钮）
  MB `_mut_r41_no_inherit.html` —— copyBody 摘参数继承（6561 一带）
      ⇒ 期望红：M10（复制带参）
  MC `_mut_r41_no_gmap.html` —— specIdForLetter 摘 'g'→grav 映射
      ⇒ 期望红：M2（右键 g 单行）/M7（grav 全局）——M3 整体面板走 paramDef 不受影响
  MD `_mut_r41_no_masscap.html` —— applyParam 摘 massCap 写入
      ⇒ 期望红：M8（GMm 右键 M 独立）

★每具锚点自检命中 == 1。变异体不入册但不许删（A/B 证据）。纯 LF 读写。
★变异体也必须验证它真的生效了（M-B 教训：改一半 = 没改）。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("MA", "_mut_r41_mass_dead.html", [
     ("    B.mass=(val>0)?val:0.001;\n  }else if(key==='massM'){",
      "    /* MA：mass 写值链被破坏（面板值不落物理） */\n"
      "  }else if(key==='massM'){")]),
    ("MB", "_mut_r41_no_inherit.html", [
     ("if(src.param)for(var pk2 in src.param)if(src.param.hasOwnProperty(pk2))B.param[pk2]=src.param[pk2];",
      "/* MB：参数继承被摘 */")]),
    ("MC", "_mut_r41_no_gmap.html", [
     ("if(t==='g')return 'grav';",
      "/* MC：g→grav 映射被摘 */")]),
    ("MD", "_mut_r41_no_masscap.html", [
     ("B.massCap=(val>0)?val:0.001;",
      "/* MD：massCap 写入被摘 */")]),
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
    if bad:
        print("\nMUT_R41_ALL_OK: False")
        return 1
    print("\nMUT_R41_ALL_OK: True")
    return 0


if __name__ == "__main__":
    sys.exit(main())
