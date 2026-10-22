# -*- coding: utf-8 -*-
"""_tmp_v7i12_mgdive.py —— 临时探针（不入册）：量 mg **点屏向下砸**之后的竖直速度序列。

用户（2026-10-12）：「mg 往下砸后，**不再往上反弹**」。
要回答：砸到**方块**（塔）之后，`gvy` 到底是"撞方块被 ×SHOT_KEEP 衰减但方向不变"，
还是"被某处清零"。⇒ 全程逐帧记录 `gvy / gy / gvx`，打印序列，人工看形状。
"""
import argparse
import math
import pathlib
import sys

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default=None)
ap.add_argument("--pull", type=float, default=480.0)
ap.add_argument("--ang", type=float, default=18.0, help="发射仰角（度）")
ap.add_argument("--tap", type=int, default=620, help="松手后多久点屏(ms)")
ap.add_argument("--watch", type=int, default=2600, help="点屏后再记录多久(ms)")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""
SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;
  const q=b.children[i].getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""
# 找 mg 的槽位（按 data-gmitem）
MGSLOT_JS = """()=>{const b=document.getElementById('gmitems');
  if(!b)return null;
  for(const c of b.children){ if(c.getAttribute('data-gmitem')==='mg'){
    const q=c.getBoundingClientRect(); return {x:q.left+q.width/2,y:q.top+q.height/2}; } }
  return null;}"""
TR_JS = """()=>{ window.__MG=[]; if(window.__MGI)return 'reset'; window.__MGI=1;
  const g=window.__game;
  const loop=()=>{ try{
      let P=null; const S=g.shots||[];
      for(const Q of S){ if(Q&&Q.gvy!=null){P=Q;break;} }
      window.__MG.push({t:+performance.now().toFixed(1),
                        gy:P?+P.gy.toFixed(1):null, gvy:P?+P.gvy.toFixed(1):null,
                        gvx:P?+P.gvx.toFixed(1):null,
                        gnd:window.groundY, n:S.length});
    }catch(e){ window.__MG.push({err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200)
        t += 200
        if (pg.evaluate(CAM_JS) or {}).get("m") == "play":
            return True
    return False


with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
    pg = ctx.new_page()
    pg.goto(URL)
    if not wait_play(pg):
        print("FAIL: 开不出 play"); br.close(); sys.exit(0)
    pg.wait_for_timeout(1500)
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT_JS, 5)     # 物品栏顺序 = ['m','M','mc2','mv2r','ma','mg'] ⇒ mg 是 index 5
    if not s:
        print("FAIL: 找不到 mg 槽"); br.close(); sys.exit(0)
    print("弹弓锚点(屏幕)=(%.0f,%.0f) ｜ mg 槽=(%.0f,%.0f)" % (SX, SY, s["x"], s["y"]))
    pg.evaluate("()=>{window.__MGI=0;window.__MG=[];}")
    pg.evaluate(TR_JS)
    th = math.radians(A.ang)
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(80)
    pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(300)
    tx = SX - math.cos(th) * A.pull
    ty = SY + math.sin(th) * A.pull
    for i in range(1, 13):
        pg.mouse.move(SX + (tx - SX) * i / 12.0, SY + (ty - SY) * i / 12.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(260)
    pg.mouse.up()
    pg.wait_for_timeout(A.tap)
    pg.mouse.click(700, 297)
    pg.wait_for_timeout(A.watch)
    rec = [r for r in (pg.evaluate("()=>window.__MG||[]") or []) if r.get("gy") is not None]
    print("采样 %d 帧" % len(rec))
    # 找"点屏帧"（gvy 跳变最大）
    best, bi = 0.0, -1
    for i in range(1, len(rec)):
        d = abs((rec[i].get("gvy") or 0) - (rec[i - 1].get("gvy") or 0))
        if d > best:
            best, bi = d, i
    print("点屏帧 = 第 %d 帧（跳变 %.0f）" % (bi, best))
    seg = rec[bi:bi + 90] if bi >= 0 else rec[:90]
    print("--- 点屏后 gy / gvy（每 3 帧取一个）---")
    for k in range(0, len(seg), 3):
        r = seg[k]
        print("  t+%-4.0f gy=%-7.1f gvy=%-9.1f gvx=%-8.1f (地面 %s)"
              % (r["t"] - seg[0]["t"], r["gy"], r["gvy"], r["gvx"], r["gnd"]))
    print("--- 摘要 ---")
    print("  gvy 峰值(向下最大) = %.1f" % max([r["gvy"] for r in seg] or [0]))
    print("  gvy 最小(向上最大) = %.1f" % min([r["gvy"] for r in seg] or [0]))
    print("  gy 最小(最高点)   = %.1f ｜ gy 最大(最低点) = %.1f"
          % (min([r["gy"] for r in seg] or [0]), max([r["gy"] for r in seg] or [0])))
    br.close()
