# -*- coding: utf-8 -*-
"""_tmp_purge_rows.py —— R137D/D④：从 `_gen_bugfix.py` 的 ROWS 里精确删掉 17 行
（名称含「无有效信息」且**不是**已修复的那 17 条）。

为什么写脚本而不是 17 次 Edit：17 个落点分散在 130 行里、且彼此内容不同 —— 脚本用
「整行精确匹配 + 必须命中恰好 1 次」代替肉眼，可断言、可复算、也更好审。
★先备份；跑完必须 diff 复核（脚本会打印前后行数）。
"""
import io, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "_gen_bugfix.py")
BAK = os.path.join(HERE, "backups", "_gen_bugfix_20261008_pre-purge.py")

PURGE = [
    "1791382860938", "1791368905588", "1791299136159",          # 第三批 3
    "1791264904385", "1791261812114", "1791249757474",          # 第二批 7
    "1791180321480", "1791171949271", "1791130089297", "1791129950404",
    "1791112660029", "1791106362343", "1791105732901",          # 第一批 7
    "1791099854237", "1791091207019", "1791045490426", "1791045487342",
]
assert len(PURGE) == 17, len(PURGE)

if not os.path.exists(BAK):
    shutil.copy2(SRC, BAK)
    print("已备份 ->", os.path.basename(BAK))

src = io.open(SRC, encoding="utf-8").read()
lines = src.split("\n")
print("原行数 =", len(lines))

before_ids = []
out = []
removed = {}
for ln in lines:
    hit = None
    for pid in PURGE:
        if ln.startswith('    ("%s", ' % pid):
            hit = pid
            break
    if hit:
        removed[hit] = removed.get(hit, 0) + 1
        continue
    out.append(ln)

bad = [p for p in PURGE if removed.get(p, 0) != 1]
print("命中次数异常的 id =", bad)
if bad:
    print("CHECK_FAILED: True")
    sys.exit(1)

new = "\n".join(out)
io.open(SRC, "w", encoding="utf-8", newline="\n").write(new)
print("新行数 =", len(out), "（减少 %d）" % (len(lines) - len(out)))

# 复核：新 ROWS 里不该再有这 17 个 id，且其余 id 数 = 101
import re
ids = re.findall(r'\("(\d{13})",', new)
print("新 ROWS 条数 =", len(ids))
print("残留被删 id =", sorted(set(ids) & set(PURGE)))
print("未在 ROWS 的 PURGE id =", sorted(set(PURGE) - set(ids)))
print("CHECK_OK: True")
