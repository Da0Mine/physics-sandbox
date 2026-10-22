# -*- coding: utf-8 -*-
"""临时：下载「第四批」新 bug（4 条）的录屏 JSON 到 bug_reports/json/。
沿用与前三批完全相同的口径：文件名 = 完整 id（编号_uuid）+ .json；只是 HTTP 取数与落盘。
id 清单来自线上 /admin 页面解析（_tmp_new4_ids.json）。"""
import io, os, json, time, urllib.request

KEY = "1c7de3af43df0615f9ee8a95c3c7467493762ce75b07d0dc"
BASE = "https://sandbox-bug-api.pages.dev/item/%s?k=" + KEY
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "bug_reports", "json")
ids = json.load(io.open(os.path.join(HERE, "_tmp_new4_ids.json"), encoding="utf-8"))

print("待下载 %d 条" % len(ids), flush=True)
ok = skip = 0
fail = []
for i, fid in enumerate(ids, 1):
    path = os.path.join(OUTDIR, fid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        skip += 1; print("[%d/%d] SKIP %s" % (i, len(ids), fid[:13]), flush=True); continue
    for attempt in (1, 2, 3):
        try:
            req = urllib.request.Request(BASE % fid, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            if not data:
                raise IOError("empty body")
            open(path, "wb").write(data)
            ok += 1
            print("[%d/%d] OK   %s  %d B" % (i, len(ids), fid[:13], len(data)), flush=True)
            break
        except Exception as e:
            if attempt == 3:
                fail.append((fid, repr(e)))
                print("[%d/%d] FAIL %s  %r" % (i, len(ids), fid[:13], e), flush=True)
            else:
                time.sleep(2)
print("\nDONE ok=%d skip=%d fail=%d" % (ok, skip, len(fail)), flush=True)
for f, e in fail:
    print("  FAILED", f, e, flush=True)
