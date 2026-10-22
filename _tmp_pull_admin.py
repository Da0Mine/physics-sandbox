# -*- coding: utf-8 -*-
"""临时：拉线上回收站 /admin 页面 ⇒ _tmp_admin_now.html，并解析出条目摘要。
只读 + 写两个临时文件，不动产品、不动清单。"""
import io, os, re, html, json, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = "1c7de3af43df0615f9ee8a95c3c7467493762ce75b07d0dc"
URL = "https://sandbox-bug-api.pages.dev/admin?k=" + TOKEN
OUT = os.path.join(HERE, "_tmp_admin_now.html")

req = urllib.request.Request(URL, headers={
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Referer": "https://sandbox-bug-api.pages.dev/",
    "Accept": "text/html,application/xhtml+xml",
})
raw = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
io.open(OUT, "w", encoding="utf-8", newline="\n").write(raw)
print("got %d bytes -> %s" % (len(raw), os.path.basename(OUT)))

ROW = re.compile(
    r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
    r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>', re.S)
rows = [{"id": m.group(1), "full": m.group(1) + "_" + m.group(2),
         "t": html.unescape(m.group(3)).strip(),
         "d": html.unescape(m.group(4)).strip(),
         "size": html.unescape(m.group(5)).strip()} for m in ROW.finditer(raw)]
print("解析到 %d 条" % len(rows))
for r in rows[:12]:
    print("  %s | %s | %s | %s" % (r["id"], r["t"], r["size"], r["d"][:60].replace("\n", " ")))
