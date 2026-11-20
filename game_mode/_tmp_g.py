# -*- coding: utf-8 -*-
"""验证 v7i-25：地面随机跳的重力加速度 == 补位跳的 g（1330），并检查竖直轨迹符合公式。"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
here = pathlib.Path(__file__).parent
URL = (here / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
S = """()=>{const G=window.__gmq;
  const w=G.list.filter(d=>d._qState==='wait'&&d._idleA);
  const j=w.find(d=>d._idleA.state==='air'||d._idleA.state==='land');
  const A=j?j._idleA:null;
  return {air:!!(A&&A.state==='air'), st:A?A.state:null,
          g:A?A.g:null, vy0:A?+(A.vy0||0).toFixed(1):null,
          t:A?+A.t.toFixed(3):null, dy:A&&j._idleOff?+j._idleOff.dy.toFixed(1):null,
          jumpH:A?A.jumpH:null, airDur:A&&A.dur?+A.dur.air.toFixed(2):null,
          gq:window.__gmq.hop?window.__gmq.hop.g:null};}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 1000, "height": 640}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
    pg = ctx.new_page()
    pg.goto(URL)
    t = 0
    while t < 30000 and (pg.evaluate(MODE) or "") != "play":
        pg.wait_for_timeout(300); t += 300
    pg.wait_for_timeout(1500)
    got = None
    for _ in range(420):
        s = pg.evaluate(S)
        if s["st"] in ("air", "land"):
            got = s
            break
        pg.wait_for_timeout(90)
    print("抓到一次跳跃:", got)
    br.close()