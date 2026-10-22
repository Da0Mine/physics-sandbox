# -*- coding: utf-8 -*-
"""只读：把产品内 BUGFIX_LIST 逐条列出来（供挑「待修复」里简单的）。"""
import io
import re
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
s = io.open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
i = s.find("var BUGFIX_LIST=[")
j = s.find("\n];", i)
blk = s[i:j]

PAT = re.compile(r"\[\s*'(\d+)'\s*,\s*'([^']*)'\s*,\s*'([^']*)'\s*,\s*'([^']*)'\s*\]")
rows = PAT.findall(blk)
print("parsed rows:", len(rows))
print(Counter(r[2] for r in rows))

want = sys.argv[1] if len(sys.argv) > 1 else "待修复"
for n, r in enumerate(rows):
    if r[2] == want:
        print("%-3d %-16s %-40s | %s" % (n, r[0], r[1][:40], r[3][:130]))
print("DONE")
