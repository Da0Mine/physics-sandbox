# -*- coding: utf-8 -*-
"""_tmp_launchmeas2.py —— scratch：用**物品栏**出弹药，逐帧看「松开前后」。

（首版用弹弓旁的弹药堆，前几发就把 m 消耗光了 ⇒ 120 以后的扫描全 ERR。）
"""
import json
import pathlib
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()
VW, VH = 1400, 900

CONST_JS = """()=>{const g=window.__game;
  return {LAUNCH_K:g.LAUNCH_K, MAX_PULL:g.MAX_PULL, rx:g.sl.rx, ry:g.sl.ry,
          camx:g.CAM.x, mode:g.CAM.mode, towerAnchor:g.towerAnchorX?g.towerAnchorX():null,
          W:window.W, H:window.H, groundY:window.groundY};}"""

# 采样器：**同时**记 grab 对象与 shots[0]，看清"松手那一刻"的交接
SAMPLER = """()=>{
  if(window.__LM){window.__LM.length=0;return 'reset';}
  window.__LM=[];
  const loop=()=>{ try{
      const g=window.__game;
      let go=null;
      if(typeof grab!=='undefined'&&grab&&grab.obj&&!grab.obj.dead){
        const o=grab.obj;
        go={kind:grab.kind,
            wx:(o.wx!=null?o.wx+CAM.x:null), wy:(o.wy!=null?o.wy:null),
            bx:(o.x!=null?o.x:null), by:(o.y!=null?o.y:null)};
      }
      const P=(g.shots||[])[0];
      window.__LM.push({t:Math.round(performance.now()),
        pull:+(g.sl.pull||0).toFixed(2),
        grab:go,
        shot:P?{x:+P.gx.toFixed(1),y:+P.gy.toFixed(1),
                v:Math.hypot(P.gvx||0,P.gvy||0).toFixed(1),
                band:!!P._band,rest:!!P._rest,mv2r:!!P.mv2r,ch:P.ch}:null});
    }catch(e){window.__LM.push({err:String(e)});}
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
  return 'wrapped';}"""


def wait_play(pg, ms=22000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>__game.CAM.mode") == "play":
            return True
    return False


def slot(pg, i):
    return pg.evaluate("""(i)=>{const b=document.getElementById('gmitems');
        const q=b.children[i].getBoundingClientRect();
        return {x:q.left+q.width/2,y:q.top+q.height/2};}""", i)


def launch(pg, slot_idx, pull, dirx=-0.95, diry=0.31, watch=2400):
    """从槽 slot_idx 拖出、挂上弹弓、按 pull 拉开、松手；返回逐帧记录。"""
    c = pg.evaluate(CONST_JS)
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = slot(pg, slot_idx)
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(50)
    pg.mouse.down(); pg.wait_for_timeout(70)
    for i in range(1, 16):
        pg.mouse.move(s["x"] + (SX - s["x"]) * i / 15.0, s["y"] + (SY - s["y"]) * i / 15.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(260)
    lk = pg.evaluate("()=>window.__game.loadKind()")
    tx, ty = SX + pull * dirx, SY + pull * diry
    for i in range(1, 13):
        pg.mouse.move(SX + (tx - SX) * i / 12.0, SY + (ty - SY) * i / 12.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(200)
    pr = pg.evaluate("()=>+(window.__game.sl.pull||0).toFixed(2)")
    pg.evaluate(SAMPLER)
    pg.wait_for_timeout(140)
    pg.mouse.up()
    pg.wait_for_timeout(watch)
    rec = pg.evaluate("()=>window.__LM||[]")
    return {"load": lk, "pull_at_release": pr, "rec": rec}


def summarise(r, label):
    rec = r["rec"]
    ok = [x for x in rec if x.get("err") is None]
    # 松手那一帧 = 最后一个 grab 非空且 shot 为空的帧
    idx = None
    for i, x in enumerate(ok):
        if x.get("grab") and x.get("shot"):
            idx = i; break
    pre = []
    for i in range(len(ok)):
        if ok[i].get("grab") and not ok[i].get("shot"):
            pre.append(i)
    last_pre = pre[-1] if pre else None
    shot0 = next((x for x in ok if x.get("shot")), None)
    maxx = max([(x["shot"]["x"]) for x in ok if x.get("shot")] or [-1e9])
    print("%-14s 挂载=%-6s 松手时pull=%-8s ｜ 松手前最后一帧 grab 世界位=%s"
          % (label, r["load"], r["pull_at_release"],
             (("%.1f,%.1f" % (ok[last_pre]["grab"]["wx"], ok[last_pre]["grab"]["wy"]))
              if last_pre is not None and ok[last_pre]["grab"].get("wx") is not None
              else (("%.1f,%.1f" % (ok[last_pre]["grab"]["bx"], ok[last_pre]["grab"]["by"]))
                    if last_pre is not None else "None"))))
    if shot0:
        print("%-14s   ↳ 弹丸**首帧** = (%.1f, %.1f)  速度=%.1f  ｜ 最远 x=%.1f"
              % ("", shot0["shot"]["x"], shot0["shot"]["y"], float(shot0["shot"]["v"]), maxx))
        head = [x["shot"] for x in ok if x.get("shot")][:7]
        print("%-14s   ↳ 前 7 帧 x = %s" % ("", [h["x"] for h in head]))
        print("%-14s   ↳ 前 7 帧 v = %s" % ("", [h["v"] for h in head]))
    return {"pull": r["pull_at_release"], "maxx": maxx,
            "first_x": shot0["shot"]["x"] if shot0 else None,
            "first_v": float(shot0["shot"]["v"]) if shot0 else None}


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        wait_play(pg)
        c = pg.evaluate(CONST_JS)
        print("LAUNCH_K=%s  MAX_PULL=%s  锚点(世界)=(%s,%s)  锚点(屏幕)=(%.1f,%.1f)"
              % (c["LAUNCH_K"], c["MAX_PULL"], c["rx"], c["ry"], c["rx"] - c["camx"], c["ry"]))
        print("★建筑物视角世界区间 = [%.0f, %.0f]  ⇒ **右边界 x=%.0f**"
              % (c["towerAnchor"] - c["W"] / 2.0, c["towerAnchor"] + c["W"] / 2.0,
                 c["towerAnchor"] + c["W"] / 2.0))
        print()
        print("──── ① m 字符：拉伸长度 → 出射速度 / 射程（每次从物品栏新拖一颗） ────")
        rows = []
        for pull in (20, 40, 80, 120, 132, 170, 240, 340):
            wait_play(pg)
            r = launch(pg, 0, pull)
            rows.append((pull, summarise(r, "m pull=%d" % pull)))
        print()
        print("──── ① 换成 mv²/r 整颗体（看它松手时在哪） ────")
        for pull in (132,):
            wait_play(pg)
            summarise(launch(pg, 3, pull), "mv2r pull=%d" % pull)
        print()
        print("──── ① 换成 mc² 整颗体 ────")
        for pull in (132,):
            wait_play(pg)
            summarise(launch(pg, 2, pull), "mc2 pull=%d" % pull)
        print()
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
