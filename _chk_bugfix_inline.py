# -*- coding: utf-8 -*-
"""`_chk_bugfix_inline.py` —— 核对**产品内联 `BUGFIX_LIST`** 与**生成器 `_bugfix_list.js.txt`** 是否逐行一致。

为什么需要它（这个缺口之前是手工核的）：
  `_gen_bugfix.py` 自己会跟 `bug_reports/bug_list.md` 对（`CHECK_OK`），
  `_verify_r132_10o_fixlist.py` 从 **DOM 表 `#fixrows`** 取（= 内联清单渲染出来的那一份），
  但**没有人**把「内联数组」和「生成器输出」直接对起来。
  ⇒ 改一处漏另一处时，两条尺子都还是绿的（历史坑：改清单要动五处：产品内联 / `_gen_bugfix.py` ROWS /
  守卫计数 / 变异体退回 / 备注追加规则）。

判据：① 两侧条数相同；② 逐行 4 元组**逐字段相等**（正则按已知行形状抽，容忍缩进/换行差异）；
      ③ 顺带打印状态分布，便于与守卫里的 U7 常量对照。

用法：  D:/python3.12.1/python.exe _chk_bugfix_inline.py
退出码：0 = 一致；1 = 不一致（并打印前若干处差异）
"""
import io
import re
import sys
from collections import Counter

HERE = "index.html"
GEN = "_bugfix_list.js.txt"

# 行形状 = ['13位毫秒编号','名称','状态','备注']（状态只可能是这四种）
ROW = re.compile(r"\['(\d{13})',\s*'(.*?)',\s*'(未判定|待修复|已修复|待提交)',\s*'(.*?)'\]")


def rows_of(text, anchor):
    """anchor = 从这个子串之后开始找；anchor=None 表示全文找。"""
    k = text.find(anchor) if anchor else 0
    if anchor and k < 0:
        return None
    return ROW.findall(text[k:])


def main():
    try:
        h = io.open(HERE, encoding="utf-8").read()
        g = io.open(GEN, encoding="utf-8").read()
    except Exception as ex:
        print("READ_FAIL: %s" % ex)
        return 2

    arr = rows_of(h, "var BUGFIX_LIST=[")
    gen = rows_of(g, None)
    if arr is None:
        print("ANCHOR_FAIL: 产品里找不到 `var BUGFIX_LIST=[`")
        return 2

    print("inline rows : %d" % len(arr))
    print("gen rows    : %d" % len(gen))
    print("inline st   : %s" % dict(Counter(r[2] for r in arr)))
    print("gen st      : %s" % dict(Counter(r[2] for r in gen)))

    same = (arr == gen)
    print("INLINE_MATCHES_GENERATOR: %s" % same)
    if not same:
        if len(arr) != len(gen):
            # ★必须显式报出来：只用 zip 比会按短的截断 ⇒ 打印出「mismatches 0」这种自相矛盾的读数
            print("LEN_MISMATCH: inline %d ≠ gen %d" % (len(arr), len(gen)))
        diff = [(i, a, b) for i, (a, b) in enumerate(zip(arr, gen)) if a != b]
        print("mismatches  : %d" % len(diff))
        for i, a, b in diff[:5]:
            print(i, "INL", a)
            print(i, "GEN", b)
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
