# -*- coding: utf-8 -*-
"""临时：下载第三批（32 条）新 bug 的录屏 JSON 到 bug_reports/json/。
不自造夹具：只做 HTTP 取数与落盘，沿用与上一批相同的存放口径（文件名 = 完整 id + .json）。
"""
import io, os, json, sys, time, urllib.request

KEY = "1c7de3af43df0615f9ee8a95c3c7467493762ce75b07d0dc"
BASE = "https://sandbox-bug-api.pages.dev/item/%s?k=" + KEY
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "bug_reports", "json")

items = json.load(io.open(os.path.join(HERE, "_tmp_api_list.json"), encoding="utf-8"))
old = json.load(io.open(os.path.join(HERE, "bug_reports", "recycle_latest.json"), encoding="utf-8"))
oldn = {str(b["id"])[:13] for b in old}
todo = [b for b in items if b["full"][:13] not in oldn]

print("待下载 %d 条" % len(todo), flush=True)
ok = 0; skip = 0; fail = []
for i, b in enumerate(todo, 1):
    fid = b["full"]
    path = os.path.join(OUTDIR, fid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        skip += 1
        print("[%d/%d] SKIP %s (%d B)" % (i, len(todo), fid[:13], os.path.getsize(path)), flush=True)
        continue
    url = BASE % fid
    for attempt in (1, 2, 3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if not data:
                raise IOError("empty body")
            with open(path, "wb") as f:
                f.write(data)
            ok += 1
            print("[%d/%d] OK   %s  %d B (声明 %s)" % (i, len(todo), fid[:13], len(data), b["size"]), flush=True)
            break
        except Exception as e:
            if attempt == 3:
                fail.append((fid, repr(e)))
                print("[%d/%d] FAIL %s  %r" % (i, len(todo), fid[:13], e), flush=True)
            else:
                print("[%d/%d] retry%d %s %r" % (i, len(todo), attempt, fid[:13], e), flush=True)
                time.sleep(2)

print("\nDONE ok=%d skip=%d fail=%d" % (ok, skip, len(fail)), flush=True)
for f, e in fail:
    print("  FAILED", f, e, flush=True)
