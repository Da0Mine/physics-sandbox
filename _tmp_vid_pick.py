# -*- coding: utf-8 -*-
"""临时：取「最近 N 条」的录屏编号，直接喂给 `_mk_bug_video.py`。

★R140：复现台退役 ⇒ 不再读 `_repro_data.js`，改读**一手来源** `bug_reports/json/`
  （口径 = 有录屏的条，**排除**清单里已「已修复」的）。
排序真源 = 编号本身（13 位毫秒时间戳 UTC）升序，**不读手抄时间列**。
只读，不改任何文件。用完即弃。

用法：python _tmp_vid_pick.py [N]      # 默认 30
"""
import ast
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
JDIR = os.path.join(ROOT, "bug_reports", "json")
FIXL = os.path.join(ROOT, "_bugfix_list.js.txt")

fixed = set()
if os.path.isfile(FIXL):
    _s = io.open(FIXL, encoding="utf-8").read()
    _a = _s.index("var BUGFIX_LIST=[") + len("var BUGFIX_LIST=")
    _rows = ast.literal_eval(_s[_a:_s.rindex("];") + 1])
    fixed = set(r[0] for r in _rows if r[2] == "已修复")

rows = []
for fn in os.listdir(JDIR):
    if not fn.endswith(".json"):
        continue
    short = fn.split("_")[0]
    if short in fixed:
        continue
    d = json.load(io.open(os.path.join(JDIR, fn), encoding="utf-8"))
    fr = ((d.get("rec") or {}).get("frames")) or []
    ts = [f.get("t") or 0 for f in fr]
    dur = ((ts[-1] - ts[0]) / 1000.0) if len(ts) > 1 else 0.0
    rows.append((short, len(fr), dur, d.get("desc") or ""))
rows.sort(key=lambda r: int(r[0]))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 30

print("有录屏且未「已修复」共 %d 条（跳过已修复 %d 条）" % (len(rows), len(fixed)))
print("最早 %s  最晚 %s" % (rows[0][0], rows[-1][0]))
pick = rows[-N:]
print("取最近 %d 条：" % len(pick))
for short, nf, dur, desc in pick:
    print("  %-16s 帧%-6d %5.1fs  %s" % (short, nf, dur, desc[:38]))
print("PICK=" + ",".join(r[0] for r in pick))
