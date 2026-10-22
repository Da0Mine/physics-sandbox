# -*- coding: utf-8 -*-
"""_tmp_todo_detail.py —— 只读：把「待修复」40 条在 `bug_reports/bug_list.md` 里的原始材料并排打印。

用法： python _tmp_todo_detail.py [状态，默认 待修复]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROW = re.compile(r"\['(\d{13})',\s*'(.*?)',\s*'(未判定|待修复|已修复|待提交)',\s*'(.*?)'\]")

want = sys.argv[1] if len(sys.argv) > 1 else "待修复"

rows = ROW.findall(open(os.path.join(HERE, "_bugfix_list.js.txt"), encoding="utf-8").read())
ids = [r[0] for r in rows if r[2] == want]
name = {r[0]: r[1] for r in rows}
note = {r[0]: r[3] for r in rows}
print("待查 %d 条" % len(ids))

md = open(os.path.join(HERE, "bug_reports", "bug_list.md"), encoding="utf-8").read()
lines = md.splitlines()

# bug_list.md 的表行： | # | `id` | 时间 | 原话 | 是什么bug | 如何复现 | 是否存在 | 录屏客观证据 |
tab = {}
for ln in lines:
    if not ln.startswith("|"):
        continue
    cells = [c.strip() for c in ln.strip().strip("|").split("|")]
    if len(cells) < 8:
        continue
    m = re.search(r"(\d{13})", cells[1])
    if not m:
        continue
    tab[m.group(1)] = cells

found = 0
for i, bid in enumerate(ids, 1):
    c = tab.get(bid)
    print("\n" + "=" * 100)
    print("%2d. [%s] 清单名：%s" % (i, bid, name[bid]))
    if note.get(bid):
        print("    清单备注：%s" % note[bid])
    if not c:
        print("    ★ bug_list.md 里查无此行")
        continue
    found += 1
    print("    原话  ：%s" % c[3])
    print("    是什么：%s" % c[4])
    print("    复现  ：%s" % c[5])
    print("    判定  ：%s" % c[6])
    print("    证据  ：%s" % (c[7][:400] if len(c) > 7 else ""))
print("\n(bug_list.md 命中 %d/%d)" % (found, len(ids)))
print("TODO_DETAIL_DONE")
