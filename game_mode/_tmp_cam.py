# -*- coding: utf-8 -*-
"""验证 v7i-23：镜头跟随发射体时，地面队列成员应"跟着世界走"（屏幕位变化），
不应该是"粘在画面上"（屏幕位不变）。"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
here = pathlib.Path(__file__).parent
URL = (here / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
S = """()=>{const g=window.__game,G=window.__gmq;
  const w=G.list.filter(d=>d._qState==='wait');
  return {camx:Math.round(g.CAM.x), mode:g.CAM.mode,
          wx:w.map(d=>Math.round(d.wx)), home:w.map(d=>Math.round(d._qHome?d._qHome.x:0)),
          world:g.CAM.x};}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 1000, "height": 640}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
    pg = ctx.new_page()
    pg.goto(URL)
    t = 0
    while t < 30000 and (pg.evaluate(MODE) or "") != "play":
        pg.wait_for_timeout(300); t += 300
    pg.wait_for_timeout(1600)
    print("发射前:", pg.evaluate(S))
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    pg.mouse.move(SX, SY); pg.wait_for_timeout(120)
    pg.mouse.down(); pg.wait_for_timeout(150)
    for i in range(1, 9):
        pg.mouse.move(SX - 13 * i, SY + 6 * i); pg.wait_for_timeout(40)
    pg.wait_for_timeout(120)
    pg.mouse.up()
    for i in range(8):
        pg.wait_for_timeout(320)
        print("跟飞%d:" % i, pg.evaluate(S))
    br.close()