# -*- coding: utf-8 -*-
"""_probe_r99.py —— R99（传送带器件）的回归入口。

尺子只有一把：本体实现在 `_diag_r99a_belt.py`（不复制第二份）。
本文件只负责给它套回归认得的名字 —— 末行打印 `R99_ALL_OK: True/False`。
`sys.argv[1]` 是基线 html（变异测试靠它把尺子跑在被改坏的副本上）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _diag_r99a_belt import main

BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("R99 probe baseline: %s" % BASE)

ok = main(html=BASE)
print("R99_ALL_OK:", ok)
