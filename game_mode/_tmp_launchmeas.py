# -*- coding: utf-8 -*-
"""_tmp_launchmeas.py —— 一次性 scratch（不入册）：量清「蓄力 → 松开 → 出射」的**现状**。

要回答四个问题（用户 2026-10-09 22:13 的三条反馈都挂在这里）：
  ① 松开那一刻，弹药**在哪里**、**什么时候拿到速度**？（"直接在原地就赋予速度"？）
  ② 出射速度与拉伸长度是什么关系？（是不是 `v = pull·LAUNCH_K`？线性？有上限吗？）
  ③ 拉伸长度本身**有没有上限**？（拉 300px 与拉 132px 结果一样吗 ⇒ "拉不动"这个手感在不在？）
  ④ 满拉那一发的**最远 x** 是多少？与「建筑物视角右边界」`towerAnchorX + W/2` 差多少？
"""
import json
import pathlib
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()
VW, VH = 1400, 900

CONST_JS = """()=>{const g=window.__game;
  return {LAUNCH_K:g.LAUNCH_K, MAX_PULL:g.MAX_PULL, TUNE:g.TUNE,
          rx:g.sl.rx, ry:g.sl.ry, slx:g.sl.x,
          camx:g.CAM.x, mode:g.CAM.mode,
          towerCx:g.towerCenterX?g.towerCenterX():null,
          towerAnchor:g.towerAnchorX?g.towerAnchorX():null,
          W:window.W, H:window.H, groundY:window.groundY,
          V_MAX:(typeof V_MAX!=='undefined')?V_MAX:null};}"""

# 载荷清单：三种（自由字符 m / 整颗 mc² / 整颗 mv²r）
GEOM_JS = """(which)=>{
  const g=window.__game;
  if(which==='m'||which==='M'){
    const A=g.ammo||[];
    for(const d of A){if(d&&!d.dead&&d.ch===which)return {letter:true,ch:d.ch,
      wx:d.wx,wy:d.wy,gx:d.gx,gy:d.gy,camx:g.CAM.x,rx:g.sl.rx,ry:g.sl.ry};}
    return null;
  }
  let B=null;
  for(const b of bodies){if(!b||b.dead)continue;
    if(which==='mc2'&&b._wholeCtl&&!b._ammoMv2r){B=b;break;}
    if(which==='mv2r'&&b._ammoMv2r){B=b;break;}}
  if(!B)return null;
  return {letter:false,x:B.x,y:B.y,R:(B.orb&&B.orb.R)||0,camx:g.CAM.x,
          rx:g.sl.rx,ry:g.sl.ry,mv2r:!!B._ammoMv2r};}"""

# 逐帧采样（纯读）：抓取对象的位置/速度 + 弹丸表
SAMPLE_JS = """()=>{const g=window.__game;
  const out={t:performance.now(),
    grab:(typeof grab!=='undefined'&&grab&&grab.obj)?
      {kind:grab.kind,dead:!!grab.obj.dead,
       wx:(grab.obj.wx!=null?grab.obj.wx:null),wy:(grab.obj.wy!=null?grab.obj.wy:null),
       bx:(grab.obj.x!=null?grab.obj.x:null),by:(grab.obj.y!=null?grab.obj.y:null)}:null,
    nShots:(g.sl?1:1)&&(g.shots||[]).length,
    shots:(g.shots||[]).map(P=>({gx:P.gx,gy:P.gy,gvx:P.gvx,gvy:P.gvy,ch:P.ch,
      mv2r:!!P.mv2r,band:!!P._band,rest:!!P._rest,_shot:!!P._shot})),
    sl:{pull:g.sl.pull,loadWhole:!!g.sl.loadWhole,load:!!g.sl.load}};
  return out;}"""


def slot_pos(pg, i):
    return pg.evaluate("""(i)=>{const b=document.getElementById('gmitems');
        if(!b||!b.children[i])return null;const q=b.children[i].getBoundingClientRect();
        return {x:q.left+q.width/2,y:q.top+q.height/2};}""", i)

def wait_play(pg, ms=20000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>__game.CAM.mode") == "play":
            return True
    return False


def run(pg, label, which, pull, drag_via="pile", out=None):
    """把 `which` 挂上弹弓 → 按 `pull` 拉开 → 松手；返回逐帧记录。"""
    g = pg.evaluate(GEOM_JS, which)
    if not g:
        return {"label": label, "err": "找不到载荷 %s" % which}
    if g.get("letter"):
        px, py = g["wx"], g["wy"]
    else:
        px, py = g["x"] - g["camx"], g["y"] - g["R"]
    SX, SY = g["rx"] - g["camx"], g["ry"]
    pg.mouse.move(px, py); pg.wait_for_timeout(60); pg.mouse.down(); pg.wait_for_timeout(80)
    for i in range(1, 16):
        pg.mouse.move(px + (SX - px) * i / 15.0, py + (SY - py) * i / 15.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(260)
    st = pg.evaluate(GEOM_JS, which)
    # 拉开：方向固定往左下（dx<0 才发射）
    tgt = (SX - pull * 0.95, SY + pull * 0.31)      # 与 (dx,dy)≈(-132,48) 同向
    for i in range(1, 13):
        pg.mouse.move(SX + (tgt[0] - SX) * i / 12.0, SY + (tgt[1] - SY) * i / 12.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(200)
    stPull = pg.evaluate(SAMPLE_JS)
    # 松手前先起采样器（rAF 自循环）
    pg.evaluate("""()=>{ if(window.__LM){window.__LM.length=0;return;}
        window.__LM=[];
        const loop=()=>{ try{
            const g=window.__game;
            const P=(g.shots||[])[0];
            window.__LM.push({t:performance.now(),
              pull:g.sl.pull,
              sx:P?P.gx:null, sy:P?P.gy:null, vx:P?P.gvx:null, vy:P?P.gvy:null,
              band:P?!!P._band:null, rest:P?!!P._rest:null, dead:P?!!P.dead:null});
          }catch(e){window.__LM.push({err:String(e)});}
          requestAnimationFrame(loop); };
        requestAnimationFrame(loop); }""")
    pg.wait_for_timeout(120)
    pg.mouse.up()
    pg.wait_for_timeout(2600)
    rec = pg.evaluate("()=>window.__LM||[]")
    maxx = max([r.get("sx") or -1e9 for r in rec] or [-1e9])
    return {"label": label, "which": which, "pull_req": pull,
            "pull_at_release": stPull["sl"]["pull"],
            "load_ok": (stPull["sl"]["loadWhole"] or stPull["sl"]["load"]),
            "n": len(rec), "maxx": round(maxx, 1),
            "first": rec[:1], "head": rec[:8]}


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
        print("常量:", json.dumps(c, ensure_ascii=False))
        print("弹弓锚点(屏幕) = (%.1f, %.1f)" % (c["rx"] - c["camx"], c["ry"]))
        print("★建筑物视角世界区间 = [%.1f, %.1f]  ⇒ 右边界 x=%.1f"
              % (c["towerAnchor"] - c["W"] / 2.0, c["towerAnchor"] + c["W"] / 2.0,
                 c["towerAnchor"] + c["W"] / 2.0))
        print()
        # ②③ 拉伸长度扫描（用 m 字符）
        for pull in (20, 40, 80, 120, 132, 170, 240, 340):
            wait_play(pg)
            r = run(pg, "m@%d" % pull, "m", pull)
            if r.get("err"):
                print("%-10s ERR %s" % (r["label"], r["err"])); continue
            head = r["head"]
            v = None
            if head:
                h0 = head[0]
                v = (h0["vx"] ** 2 + h0["vy"] ** 2) ** 0.5 if h0.get("vx") is not None else None
            print("%-10s 松手时 sl.pull=%-7s 载荷已挂=%-5s 首帧位置=(%s,%s) 首帧速度=%s 最远x=%s"
                  % (r["label"], r["pull_at_release"], r["load_ok"],
                     round(head[0]["sx"], 1) if head and head[0].get("sx") is not None else None,
                     round(head[0]["sy"], 1) if head and head[0].get("sy") is not None else None,
                     ("%.1f" % v) if v else None, r["maxx"]))
        print()
        # ① 三种载荷"松开那一刻在哪里"
        for which in ("m", "mc2", "mv2r"):
            wait_play(pg)
            r = run(pg, "start@" + which, which, 132)
            if r.get("err"):
                print("%-14s ERR %s" % (r["label"], r["err"])); continue
            print("%-14s 首帧=(%s,%s) 首帧速度=%s  lift=%.1f"
                  % (r["label"],
                     round(r["first"][0]["sx"], 1) if r["first"] and r["first"][0].get("sx") is not None else None,
                     round(r["first"][0]["sy"], 1) if r["first"] and r["first"][0].get("sy") is not None else None,
                     ("%.1f" % ((r["first"][0]["vx"] ** 2 + r["first"][0]["vy"] ** 2) ** 0.5))
                     if r["first"] and r["first"][0].get("vx") is not None else None,
                     (c["ry"] - r["first"][0]["sy"]) if r["first"] and r["first"][0].get("sy") is not None else -1))
        print()
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
