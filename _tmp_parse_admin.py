# -*- coding: utf-8 -*-
"""临时：解析回收站 /admin 页面（HTML 内嵌全量列表）⇒ bug_reports/recycle_latest.json，
并打印「不在现有 44 条表里」的新增条目。只读+写一个 json，不动产品。"""
import io, json, os, re, html, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ADMIN = os.path.join(HERE, "_tmp_admin.html")
OUT = os.path.join(HERE, "bug_reports", "recycle_latest.json")

ROW = re.compile(
    r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
    r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>',
    re.S)

h = io.open(ADMIN, encoding="utf-8", errors="replace").read()
rows = []
for m in ROW.finditer(h):
    # ★`id` 保留裸 13 位编号（清单/面板/生成器都按它对齐，且与第一批口径一致）；
    #   `full` = 完整 `编号_uuid` —— **下载接口 /item/<full> 只认这个**（裸编号返回 404，实测过）。
    rows.append({"id": m.group(1), "full": m.group(1) + "_" + m.group(2),
                 "t": html.unescape(m.group(3)).strip(),
                 "d": html.unescape(m.group(4)).strip(),
                 "size": html.unescape(m.group(5)).strip()})
print("解析到 %d 条" % len(rows))
assert len(rows) == len(set(x["id"] for x in rows)), "解析出重复 id —— 正则吃错了"
assert all(len(x["full"]) > 14 for x in rows), "有 full id 缺 uuid"

io.open(OUT, "w", encoding="utf-8", newline="\n").write(
    json.dumps(rows, ensure_ascii=False, indent=1))

cur = json.load(io.open(os.path.join(HERE, "_buglist.json"), encoding="utf-8"))
curids = {x["id"].split("_")[0] for x in cur}
new = [x for x in rows if x["id"] not in curids]
gone = sorted(curids - {x["id"] for x in rows})
print("回收站 %d | 现有表 %d | 新增 %d | 表里有而回收站没有 %d" % (len(rows), len(cur), len(new), len(gone)))
if gone:
    print("  !! 表里有而回收站没有：", gone)


def bj(ms):
    d = datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=ms) + datetime.timedelta(hours=8)
    return d.strftime("%m-%d %H:%M")


tot = 0.0
for i, x in enumerate(new):
    v = x["size"].replace("MB", "").replace("KB", "").strip()
    try:
        tot += float(v) / (1024 if "KB" in x["size"] else 1)
    except Exception:
        pass
    print("%2d|%s|%s|%s|%s" % (i + 1, x["id"], bj(int(x["id"])), x["size"], x["d"][:70]))
print("新增条目合计约 %.0f MB" % tot)
