# -*- coding: utf-8 -*-
"""_shot_r97_icons.py —— 把图标候选页截成 PNG（外观判断交给眼睛，见 INVARIANTS §30.2）。

用法： D:/python3.12.1/python.exe _shot_r97_icons.py
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "_r97b_icon_candidates.html")
OUT = os.path.join(HERE, "_r97b_icon_candidates.png")

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1020, "height": 1400}, device_scale_factor=2)
    pg.goto("file:///" + SRC.replace("\\", "/"))
    pg.wait_for_timeout(500)
    pg.screenshot(path=OUT, full_page=True)
    print("wrote", os.path.basename(OUT))
    br.close()
