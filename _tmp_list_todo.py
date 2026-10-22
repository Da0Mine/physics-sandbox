# -*- coding: utf-8 -*-
"""_tmp_list_todo.py —— 只读：把 `_gen_bugfix.py` ROWS 里「待修复」的行打印出来（扫 40 条用）。"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROW = re.compile(r"\['(\d{13})',\s*'(.*?)',\s*'(未判定|待修复|已修复|待提交)',\s*'(.*?)'\]")

want = sys.argv[1] if len(sys.argv) > 1 else "待修复"

for fn in ("_bugfix_list.js.txt",):
    p = os.path.join(HERE, fn)
    h = open(p, encoding="utf-8", errors="replace").read()
    if fn == "index.html":
        i = h.find("var BUGFIX_LIST=[")
        h = h[i:] if i >= 0 else h
    rows = ROW.findall(h)
    print("=== %s : %d rows ===" % (fn, len(rows)))
    if fn == "_bugfix_list.js.txt":
        from collections import Counter
        print(Counter(r[2] for r in rows))
        n = 0
        for r in rows:
            if r[2] == want:
                n += 1
                print("%3d. %s | %s | 备注: %s" % (n, r[0], r[1], r[3]))
        print("count(%s) = %d" % (want, n))
print("LIST_TODO_DONE")
