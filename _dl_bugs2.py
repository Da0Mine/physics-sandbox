# -*- coding: utf-8 -*-
"""下载回收站**第二批 42 条**录屏 JSON ⇒ bug_reports/json/<编号_uuid>.json
（与第一批 44 个文件同目录同命名，便于 `_an_bugs.py` 一次跑完 86 条）。

★ 接口只认**完整 id（含 uuid）**：`/item/<裸13位>` 返回 404（已实测）；
  `/admin` 页面的 `<a href="?k=..&id=<full>">` 里带完整 id。
★ 必须带浏览器 UA + Referer，否则 CF 403。
★ 幂等：目标文件已存在且能 json 解析就跳过（断点续传）。
"""
import io, json, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
K = "1c7de3af43df0615f9ee8a95c3c7467493762ce75b07d0dc"
BASE = "https://sandbox-bug-api.pages.dev/item/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0")
HDR = {"User-Agent": UA, "Referer": "https://sandbox-bug-api.pages.dev/"}
OUT = os.path.join(HERE, "bug_reports", "json")
LOG = io.open(os.path.join(HERE, "_dl_bugs2.log"), "w", encoding="utf-8", newline="\n")

os.makedirs(OUT, exist_ok=True)
L = json.load(io.open(os.path.join(HERE, "bug_reports", "recycle_latest.json"), encoding="utf-8"))
b1 = {x["id"].split("_")[0] for x in
      json.load(io.open(os.path.join(HERE, "_buglist.json"), encoding="utf-8"))}
todo = [x for x in L if x["id"] not in b1]
print("待下载 %d 条" % len(todo))
LOG.write("待下载 %d 条\n" % len(todo))


def say(s):
    LOG.write(s + "\n")
    LOG.flush()


ok = skip = 0
tot = 0
t_all = time.time()
for i, x in enumerate(todo):
    p = os.path.join(OUT, x["full"] + ".json")
    if os.path.exists(p) and os.path.getsize(p) > 0:
        try:
            json.load(io.open(p, encoding="utf-8"))
            skip += 1
            tot += os.path.getsize(p)
            say("[%2d/%d] cached %s %d" % (i + 1, len(todo), x["full"], os.path.getsize(p)))
            continue
        except Exception:
            os.remove(p)
    done = False
    for k in range(4):
        try:
            req = urllib.request.Request(BASE + x["full"] + "?k=" + K, headers=HDR)
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            json.loads(data.decode("utf-8"))
            io.open(p, "wb").write(data)
            ok += 1
            tot += len(data)
            say("[%2d/%d] ok %s %d (表列 %s)" % (i + 1, len(todo), x["full"], len(data), x["size"]))
            done = True
            break
        except Exception as e:
            if k == 3:
                say("[%2d/%d] ERR %s %s" % (i + 1, len(todo), x["full"], str(e)[:120]))
            else:
                time.sleep(3)
    if not done:
        pass
    time.sleep(0.4)
say("TOTAL 新下=%d 跳过=%d 磁盘合计 %.1f MB 用时 %.0fs"
    % (ok, skip, tot / 1048576.0, time.time() - t_all))
LOG.close()
print("新下=%d 跳过=%d 合计 %.1f MB" % (ok, skip, tot / 1048576.0))
