# -*- coding: utf-8 -*-
"""只读：把线上回收站（_tmp_admin_now.html）与产品清单 ROWS 做交叉比对，
量化「同步清除」的候选范围。不删任何东西、不写产品。"""
import io, os, re, html, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ROW = re.compile(
    r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
    r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>', re.S)
raw = io.open(os.path.join(HERE, "_tmp_admin_now.html"), encoding="utf-8").read()
rec = [{"id": m.group(1), "full": m.group(1) + "_" + m.group(2),
        "t": html.unescape(m.group(3)).strip(),
        "d": html.unescape(m.group(4)).strip(),
        "size": html.unescape(m.group(5)).strip()} for m in ROW.finditer(raw)]
print("回收站条目 = %d" % len(rec))
io.open(os.path.join(HERE, "_tmp_recycle_now.json"), "w", encoding="utf-8", newline="\n").write(
    json.dumps(rec, ensure_ascii=False, indent=1))

# --- 读产品清单 ROWS（唯一真源）---
import importlib.util
spec = importlib.util.spec_from_file_location("gbf", os.path.join(HERE, "_gen_bugfix.py"))
gbf = importlib.util.module_from_spec(spec)
_stdout = sys.stdout
sys.stdout = io.StringIO()          # 吞掉生成器的打印
try:
    spec.loader.exec_module(gbf)
finally:
    sys.stdout = _stdout
ROWS = gbf.ROWS
print("产品清单 = %d 行" % len(ROWS))
st = {}
for r in ROWS:
    st[r[2]] = st.get(r[2], 0) + 1
print("当前状态分布 =", st)

rid = set(r["id"] for r in rec)
lid = set(r[0] for r in ROWS)
print("回收站 ∩ 清单 = %d" % len(rid & lid))
print("回收站独有（不在清单）=%d -> %s" % (len(rid - lid), sorted(rid - lid)))
print("清单独有（不在回收站）=%d" % len(lid - rid))

# 按状态统计「清单里这些状态、且仍在回收站」的条数
for k in sorted(st):
    ids = set(r[0] for r in ROWS if r[2] == k)
    print("  状态 %-4s 清单 %3d 条；其中仍在回收站 = %d" % (k, len(ids), len(ids & rid)))

FIXED_IDS = sorted(set(r[0] for r in ROWS if r[2] == "已修复"))
print("\n清单里『已修复』共 %d 条，仍在回收站的：" % len(FIXED_IDS))
infx = [i for i in FIXED_IDS if i in rid]
print("  %d 条" % len(infx))
for i in infx:
    row = [r for r in ROWS if r[0] == i][0]
    print("   %s  %s" % (i, row[1][:40]))
