# -*- coding: utf-8 -*-
"""验证 v7i-22：①地面字符静止、隔几秒跳一次（3 身位 + 翻滚）②hop 是逐帧移动不是瞬移。"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
here = pathlib.Path(__file__).parent
URL = (here / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
S = """()=>{const G=window.__gmq;
  const w=G.list.filter(d=>d._qState==='wait');
  return {n:G.list.length,
    st:w.map(d=>d._idleA?d._idleA.state:'?'),
    dy:w.map(d=>d._idleOff?+d._idleOff.dy.toFixed(0):0),
    th:w.map(d=>d._idleOff?+d._idleOff.th.toFixed(2):0),
    pos:w.map(d=>[Math.round(d.wx),Math.round(d.wy),d._qState])};}"""
HOP = """()=>{const G=window.__gmq;
  return {hop:!!G.hop, x:G.hop?Math.round(G.hop.d.wx):null, y:G.hop?Math.round(G.hop.d.wy):null,
          t:G.hop?+G.hop.t.toFixed(2):null};}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 1000, "height": 640}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
    pg = ctx.new_page()
    pg.goto(URL)
    t = 0
    while t < 30000 and (pg.evaluate(MODE) or "") != "play":
        pg.wait_for_timeout(300); t += 300
    pg.wait_for_timeout(1800)
    print("--- 地面成员状态（8 次采样，看是否静止 + 偶发跳）---")
    for i in range(8):
        print(i, pg.evaluate(S))
        pg.wait_for_timeout(500)
    # 发射，看 hop 轨迹
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    pg.mouse.move(SX, SY); pg.wait_for_timeout(120)
    pg.mouse.down(); pg.wait_for_timeout(150)
    for i in range(1, 9):
        pg.mouse.move(SX - 13 * i, SY + 6 * i); pg.wait_for_timeout(40)
    pg.wait_for_timeout(120)
    pg.mouse.up()
    print("--- hop 轨迹（每 70ms）---")
    for i in range(12):
        print(i, pg.evaluate(HOP))
        pg.wait_for_timeout(70)
    br.close()