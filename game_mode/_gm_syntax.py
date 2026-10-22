# -*- coding: utf-8 -*-
"""切 <script> 块跑 node --check。用法：D:/python3.12.1/python.exe _gm_syntax.py"""
import io, re, os, subprocess, sys, tempfile
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
src = io.open(P, encoding="utf-8").read()
blocks = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", src, re.S)
print("script blocks:", len(blocks))
tmp = tempfile.mkdtemp()
ok_all = True
for i, b in enumerate(blocks):
    fp = os.path.join(tmp, "b%d.js" % i)
    io.open(fp, "w", encoding="utf-8", newline="\n").write(b)
    r = subprocess.run(["node", "--check", fp], capture_output=True, text=True)
    tag = "OK" if r.returncode == 0 else "FAIL"
    if r.returncode != 0:
        ok_all = False
    print("  block %d @%d len=%d %s" % (i, src.find(b), len(b), tag))
    if r.returncode != 0:
        print(r.stderr[:1500])
print("ALL_OK:", ok_all)
sys.exit(0 if ok_all else 1)
