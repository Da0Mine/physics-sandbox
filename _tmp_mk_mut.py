# -*- coding: utf-8 -*-
"""_tmp_mk_mut.py —— 快速造 E③ 的两个负对照（用完即弃）。"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")

M_DIRLOCK_OLD = "    freeEndOnly=((h0||h1)&&!(h0&&h1));"
M_DIRLOCK_NEW = "    freeEndOnly=(!B.dirLock&&(h0||h1)&&!(h0&&h1));"

M_GUIDE_OLD = ("  var _na=0;\n"
               "  for(var _nk=0;_nk<2;_nk++){var _nx=B.anc[_nk];if(_nx&&_nx.B&&!_nx.B.dead)_na++;}\n"
               "  if(_na<2)return;\n")
M_GUIDE_NEW = ""

src = io.open(SRC, "r", encoding="utf-8", newline="").read()
for tag, old, new in (("dirlock", M_DIRLOCK_OLD, M_DIRLOCK_NEW),
                      ("guide", M_GUIDE_OLD, M_GUIDE_NEW)):
    n = src.count(old)
    print("%s: count=%d" % (tag, n))
    if n != 1:
        continue
    out = os.path.join(HERE, "_tmp_mut_e3_%s.html" % tag)
    io.open(out, "w", encoding="utf-8", newline="\n").write(src.replace(old, new))
    print("  -> %s" % os.path.basename(out))
