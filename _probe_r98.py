# -*- coding: utf-8 -*-
"""_probe_r98.py —— R98（轻质杆器件 + 两端长度手柄）的回归入口。

尺子只有一把：本体实现在 `_diag_r98a_rodhandle.py`（不复制第二份，改判据只改那一处）。
本文件只负责给它套一个回归认得的名字 —— 末行打印 `R98_ALL_OK: True/False`，
`_reg_all.sh` 的 verdict 正则认这一行。

被 _reg_all.sh 调用时会带上基线名（sys.argv[1]），Suite 用同一个参数决定加载哪个 html，
所以变异测试能真正跑在被改坏的副本上（透传 + 打印实际基线名，见 §2 重建纪律）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _diag_r98a_rodhandle import main

BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("R98 probe baseline: %s" % BASE)

ok = main(html=BASE)
print("R98_ALL_OK:", ok)
