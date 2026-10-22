# -*- coding: utf-8 -*-
"""_tmp_mkmutant.py —— scratch：生成"**关掉蓄能段**"的变异体（把起点退回叉口 + `_charge=null`）。

用途：定位 `_gm_probe.py` 的 `okNoTunnel`（maxPen 34）到底是不是"⑰ 蓄能段"引起的。
  · 若变异体绿（maxPen 回到个位数）⇒ 蓄能段是原因 ⇒ 修蓄能段；
  · 若变异体仍红 ⇒ 与蓄能段无关 ⇒ 是"⑲ 拉距封顶"的必然 ⇒ 改探针夹具。

只改**字符路径**（E 臂用 m）与 **mc² 体路径**（F 臂）；mv²/r 不动（改前它本来就在拉点出发）。
"""
import hashlib
import io
import pathlib
import re
import sys

SRC = pathlib.Path("index.html")
raw = io.open(SRC, encoding="utf-8").read()
md5 = hashlib.md5(raw.encode("utf-8")).hexdigest()

subs = [
    # ① 字符路径：起点退回叉口
    ("    var _lx=p.x+CAM.x, _ly=p.y;\n"
     "    freeLetter(L,_lx,_ly,0,0,1);",
     "    var _lx=sl.rx, _ly=sl.ry;\n"
     "    freeLetter(L,_lx,_ly,0,0,1);"),
    # ② 字符路径：不打蓄能段
    ("    L._charge=chargeInit(p,pull);                   // ★蓄能段状态（末速仍 = pull·LAUNCH_K）",
     "    L._charge=null;                                 // MUTANT：关掉蓄能段"),
    # ③ mc² 体路径：起点退回叉口
    ("        var _sx=WB.x, _sy=WB.y;",
     "        var _sx=sl.rx, _sy=sl.ry;                   // MUTANT"),
    # ④ mc² 体路径：不打蓄能段
    ("              mv2r:_isMv2r, _charge:chargeInit(p,pull)};",
     "              mv2r:_isMv2r, _charge:null};          // MUTANT"),
]

out = raw
for a, b in subs:
    if a not in out:
        print("★ 找不到锚点：%s" % a[:60].replace("\n", "\\n"))
        sys.exit(1)
    out = out.replace(a, b, 1)

dst = pathlib.Path("_backups/_mutant_nocharge_%s.html" % md5[:8])
io.open(dst, "w", encoding="utf-8", newline="").write(out)
print("变异体 → %s" % dst)
print("原 md5 = %s（%d B）" % (md5, len(raw.encode('utf-8'))))
print("新 md5 = %s（%d B）" % (hashlib.md5(out.encode("utf-8")).hexdigest(),
                                len(out.encode('utf-8'))))
print("替换 %d 处" % len(subs))
