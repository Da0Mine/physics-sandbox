# -*- coding: utf-8 -*-
"""临时：解析 `_tmp_admin_now.html`（线上回收站全量列表）⇒ 与**已下载集合**比对，
列出「回收站有、但 bug_reports/json/ 里还没有」的新增条目 ⇒ 写 `_tmp_new_ids.json`。

★与 `_tmp_parse_admin.py` 的区别：那个比的是 `_buglist.json`（旧的 44 条表），
  本脚本比的是**磁盘上真实存在的录屏文件**（`bug_reports/json/<full>.json`）——
  那才是「还没同步」的真源。
★`id` 保留裸 13 位；`full` = `编号_uuid`（下载接口只认这个）。
只读 + 写一个临时 json，不动产品、不动清单。
"""
import io, json, os, re, html, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ADMIN = os.path.join(HERE, "_tmp_admin_now.html")
JSONDIR = os.path.join(HERE, "bug_reports", "json")
OUT = os.path.join(HERE, "_tmp_new_ids.json")

ROW = re.compile(
    r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
    r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>',
    re.S)

h = io.open(ADMIN, encoding="utf-8", errors="replace").read()
rows = []
for m in ROW.finditer(h):
    rows.append({"id": m.group(1), "full": m.group(1) + "_" + m.group(2),
                 "t": html.unescape(m.group(3)).strip(),
                 "d": html.unescape(m.group(4)).strip(),
                 "size": html.unescape(m.group(5)).strip()})
print("回收站解析到 %d 条" % len(rows))
assert rows, "一条都没解析到 —— 正则与页面结构不符（先看 _tmp_admin_now.html 的表体）"
assert len(rows) == len(set(x["id"] for x in rows)), "解析出重复 id —— 正则吃错了"
assert all(len(x["full"]) > 14 for x in rows), "有 full id 缺 uuid"

have = set()
for fn in os.listdir(JSONDIR):
    if fn.endswith(".json"):
        have.add(fn[:-5])
print("本地已下载 %d 个 json 文件" % len(have))

# 用裸 13 位比对（防同一编号换了 uuid 导致误判成新增）
have_bare = {x.split("_")[0] for x in have}
new = [x for x in rows if x["id"] not in have_bare]
gone = sorted(have_bare - {x["id"] for x in rows})
print("新增 %d 条 | 本地有而回收站已无 %d 条" % (len(new), len(gone)))
if gone:
    print("  已不在回收站：", gone[:20])

io.open(OUT, "w", encoding="utf-8", newline="\n").write(
    json.dumps([x["full"] for x in new], ensure_ascii=False, indent=1))
print("⇒ 待下载 id 已写 %s" % os.path.basename(OUT))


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
    print("%2d|%s|%s|%s|%s" % (i + 1, x["id"], bj(int(x["id"])), x["size"],
                              x["d"][:70].replace("\n", " ")))
print("新增合计约 %.0f MB" % tot)
