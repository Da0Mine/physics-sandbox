# -*- coding: utf-8 -*-
"""临时：把「新增 20 条」整理成 `_an_bugs.py` 吃的清单 `_buglist5.json`。

格式与 `_buglist3.json` 完全一致：`[{id: 完整id, t: "YYYY-MM-DD HH:MM:SS UTC", s: 大小串, d: 用户原话}]`。
★`t` 用**编号（毫秒 epoch）换算出的 UTC**，与现有 md 各批次的时间列**同一语义**
  （实测：第四批 `1791472362668` 的 md 值 15:12:43 == 该编号的 UTC，不是北京时间）。
  —— 后台管理页 R139 起显示**北京**时间，两者差 8h，别把页面上的时间直接抄进来。
排序 = 编号降序（最新在前），与 md / ROWS 的既有形态一致。
"""
import html
import io
import json
import os
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ADMIN = os.path.join(HERE, "_tmp_admin_now.html")
NEWIDS = os.path.join(HERE, "_tmp_new_ids.json")
OUT = os.path.join(HERE, "_buglist5.json")

ROW = __import__("re").compile(
    r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
    r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>',
    __import__("re").S)

want = set(x.split("_")[0] for x in
           json.load(io.open(NEWIDS, encoding="utf-8")))

h = io.open(ADMIN, encoding="utf-8", errors="replace").read()
rows = []
for m in ROW.finditer(h):
    sid = m.group(1)
    if sid not in want:
        continue
    utc = (datetime.datetime(1970, 1, 1)
           + datetime.timedelta(milliseconds=int(sid))).strftime("%Y-%m-%d %H:%M:%S UTC")
    rows.append({"id": sid + "_" + m.group(2),
                 "t": utc,
                 "s": html.unescape(m.group(5)).strip(),
                 "d": html.unescape(m.group(4)).strip()})

rows.sort(key=lambda r: int(r["id"][:13]), reverse=True)
assert len(rows) == len(want), "解析到 %d 条，期望 %d 条" % (len(rows), len(want))

io.open(OUT, "w", encoding="utf-8", newline="\n").write(
    json.dumps(rows, ensure_ascii=False, indent=1))
print("写出 %s：%d 条（最新在前）" % (os.path.basename(OUT), len(rows)))
for r in rows:
    print("  %s | %-10s | %s" % (r["id"][:13], r["s"], r["d"][:56]))
