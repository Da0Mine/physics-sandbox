# -*- coding: utf-8 -*-
"""_tmp_chargemeas.py —— scratch：量需求⑰「松手后必须**先加速到平衡位置**，不是原地赋速」。

三个观测量（全部取自产品自己的推进量 `P.gx/gy` 与 `P.gvx/gvy`，逐帧 rAF 采样）：
  · 首帧位置：必须 ≈ **拉点**（不是叉口）—— 改前实测 `m`/`mc²` 首帧 = `rx + pull*0.95`；
  · 到平衡位置的距离序列：必须**单调递减**，且起点 ≈ pull、终点 ≈ 0；
  · 速率序列：必须**单调递增**，且终点 ≈ `pull*LAUNCH_K`。

用法：D:/python3.12.1/python.exe _tmp_chargemeas.py [--slot 0|2|3] [--pull 110]
"""
import argparse
import math
import pathlib
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default=None)
ap.add_argument("--slots", default="0,2,3", help="物品栏槽位：0=m 2=mc² 3=mv²/r")
ap.add_argument("--pull", type=float, default=110.0, help="拉开距离（屏幕 px）")
ap.add_argument("--dirx", type=float, default=-0.95)
ap.add_argument("--diry", type=float, default=0.31)
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()
U = math.hypot(A.dirx, A.diry)

SAMPLER = """()=>{ window.__Q=[];
  if(window.__QI)return 'reset';
  window.__QI=1;
  const g=window.__game;
  const loop=()=>{ try{
      const P=(g.shots||[])[0];
      window.__Q.push({t:+performance.now().toFixed(1),
        gx:P?+P.gx.toFixed(2):null, gy:P?+P.gy.toFixed(2):null,
        v:P?+Math.hypot(P.gvx||0,P.gvy||0).toFixed(2):null,
        chg:P?!!P._charge:null, n:(g.shots||[]).length,
        ex:+(g.sl.rx||0).toFixed(2), ey:+(g.sl.ry||0).toFixed(2),
        dest:P?+Math.hypot(P.gx-g.sl.rx,P.gy-g.sl.ry).toFixed(2):null,
        k:g.LAUNCH_K, maxp:g.MAX_PULL});
    }catch(e){ window.__Q.push({err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""

SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;
  const q=b.children[i].getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>window.__game&&__game.CAM.mode") == "play":
            return True
    return False


def run(pg, slot, pull):
    pg.goto(URL)
    if not wait_play(pg):
        return None
    pg.wait_for_timeout(400)
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT_JS, slot)
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(80)
    pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(320)
    tx = SX + A.dirx * pull / U
    ty = SY + A.diry * pull / U
    pg.mouse.move(tx, ty, steps=10); pg.wait_for_timeout(260)
    st = pg.evaluate("()=>({pull:+__game.sl.pull.toFixed(2),"
                     "loadWhole:!!__game.sl.loadWhole,loadCh:(__game.sl.load||{}).ch||null})")
    pg.evaluate(SAMPLER)
    pg.wait_for_timeout(60)
    pg.mouse.up()
    pg.wait_for_timeout(900)
    rec = [r for r in pg.evaluate("()=>window.__Q||[]") if r.get("gx") is not None]
    return st, rec


def main():
    print("URL:", URL)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for slot in [int(x) for x in A.slots.split(",")]:
            r = run(pg, slot, A.pull)
            print()
            print("════════ 槽 %d ｜ 拉开 %.0fpx ════════" % (slot, A.pull))
            if not r:
                print("  ERR 等不到 play"); continue
            st, rec = r
            print("  松手前：pull=%s loadWhole=%s loadCh=%s" % (st["pull"], st["loadWhole"], st["loadCh"]))
            if not rec:
                print("  ERR 没采到弹丸"); continue
            head = rec[:12]
            print("   帧  t(ms)   gx      gy      dist(→平衡)  |v|      _charge")
            for i, f in enumerate(head):
                print("   %2d  %7.1f  %7.2f %7.2f  %8.2f   %8.2f  %s"
                      % (i, f["t"], f["gx"], f["gy"], f["dest"], f["v"], f["chg"]))
            # 统计加速段
            seg = []
            for f in rec:
                if f["chg"]:
                    seg.append(f)
                else:
                    break
            if not seg and rec:
                print("  ★没有一帧 `_charge=true` ⇒ 加速段不存在（改前行为）")
            else:
                ds = [f["dest"] for f in seg]
                vs = [f["v"] for f in seg]
                print("  ⇒ 蓄能段帧数 = %d（末帧后第一帧已入弹道）" % len(seg))
                print("  ⇒ 到平衡位置的距离：首=%.2f 末=%.2f ｜ 单调递减=%s"
                      % (ds[0], ds[-1], all(ds[i] >= ds[i + 1] - 0.6 for i in range(len(ds) - 1))))
                print("  ⇒ 速率：首=%.2f 末=%.2f ｜ 单调递增=%s"
                      % (vs[0], vs[-1], all(vs[i] <= vs[i + 1] + 0.6 for i in range(len(vs) - 1))))
                k = seg[0]["k"]
                print("  ⇒ 期望末速 = pull×K = %.2f ｜ 蓄能段末帧速率 = %.2f（差 %.2f）"
                      % (A.pull * k, vs[-1], abs(A.pull * k - vs[-1])))
                # 首帧位置是否 = 拉点
                print("  ⇒ 首帧距平衡位置 = %.2f（应 ≈ 拉开量 %.0f）" % (ds[0], A.pull))
            # 入弹道后第一帧速率
            nxt = [f for f in rec if not f["chg"]]
            if nxt:
                print("  ⇒ 入弹道首帧：dist=%.2f |v|=%.2f" % (nxt[0]["dest"], nxt[0]["v"]))
        print()
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
