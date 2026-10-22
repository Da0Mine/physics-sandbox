# -*- coding: utf-8 -*-
"""_diag_r118c.py —— R118 急刹根因因果干预实验（A/B 双臂）

★ ★ RETIRED（2026-09-23 / R119）—— 本文件已退役，**不要再用它下结论** ★ ★
· 本文件头「已确认的机制」整段是**错的**：`postSolvePosition` 的 `positionPrev` 是同步走的
  （源码 `c.positionPrev.x+=d`）⇒ 位置修正**不改**速度；那句「只加在 position 上」是我在
  Python 里假设 positionPrev 不动算出来的假象。真机制见 INVARIANTS §47.3：
  `Resolver.solveVelocity` 静置累加分支**没有分离判定** ⇒ 反弹被冲量追回（clawback）。
· 本文件的「修法原型」（把 positionImpulse 补偿进 positionPrev）**没有**进产品；
  R119 落地的是 `circleRestitutionFix`（collisionStart 自施冲量 + 本步 restitution=0）。
· 判据仍是「bug 仍存在」形态 ⇒ 对着修好的产品跑必然红，红不出任何信息。
· 它在 R118 就没进 QUICK/CORE，所以不影响回归；留档只为保留当年的量测口径与踩坑记录。
═══════════════════════════════════════════════════════════════════════════════
（以下为 R118 原始文档，仅作留档，未经更正）

## 已确认的机制（_diag_r118b.py A 组，产品页 Resolver 钩子实测）
- 撞击子步 #1140：postSolvePosition 把穿透修正 pi=(-0.286,-0.048) **只加在 position 上**
  （positionPrev 不动）。Matter 速度 = (position-positionPrev)·归一化
  ⇒ 一次位置修正 = 瞬间改写速度：80→11.28 px/s（0.286×240=68.6 精确吻合）。
- 随后 solveVelocity 拿到的接近速度只剩 ~0.05px/子步（<120px/s 走静置累加分支）
  ⇒ e=0.52 的反弹语义完全没兑现；solveVelocity 内部 v0==v1（速度属性未即时重算，
  但 positionPrev 变更已证实不是它干的）。
- 80px/s @240Hz = 0.333px/子步穿透；位置解算当步推出 ~0.286px ⇒ 接近速度被吃掉 ~86%。

## 本实验（因果干预）
  同一 S2b 场景、同一球、同一 kick（240px/s→安定 80px/s 撞框），唯一变量 = window.__L.fix：
  fix=true：postSolvePosition 对球把 positionImpulse 同步补偿进 positionPrev
            （=「位置修正不改写速度」语义）；
  fix=false：产品现状（急刹对照）。
  判据（末态+绝对量，§0.1）：
  - false 臂：必须复现单子步 vx 80→<15 的急刹（负对照有效）。
  - true 臂：同一子步位置不得出现 >30px/s 的骤降；撞击后 0.3s 内 |vx| ≥ 25px/s
    （e=0.52 理论回弹 ~40px/s，量纲按 ball mass/惯量留余量）。

末行 `R118C_ALL_OK: True` = 两臂判据都成立（机制实锤 + 修法原型有效）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
FLOOR_Y = 720

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  window.__L={fix:!!arg.fix,frames:[],trace:false};
  if(!window.__fixPatched&&typeof MW!=='undefined'&&MW){
    window.__fixPatched=true;
    var R=Matter.Resolver;
    function ballFind(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(B.kind==='W'&&B.wshape==='circle')return B;}return null;}
    var oPp=R.postSolvePosition;
    R.postSolvePosition=function(bds){
      var L=window.__L,b=L&&L.trace?ballFind():null;
      var mb=b&&b.mb;
      var pix=0,piy=0;
      if(mb){pix=mb.positionImpulse.x||0;piy=mb.positionImpulse.y||0;}
      var r=oPp.apply(this,arguments);
      // ★因果干预：位置修正「不改写速度」——把 positionImpulse 同步补偿进 positionPrev。
      //   position 已被 oPp 推出 pi，positionPrev 同加 pi ⇒ (position-positionPrev) 差值不变。
      //   只对球开（实验单变量，不引入全场副作用）。
      if(mb&&L.fix&&(pix||piy)){
        mb.positionPrev.x+=pix;mb.positionPrev.y+=piy;
        mb.positionImpulse.x=0;mb.positionImpulse.y=0;
      }
      return r;};
  }
  var bx=mkBoundary([[700,650],[820,650],[820,706],[700,706]],{shape:'rect',closed:true});
  if(bx&&bx.mb)Matter.Body.setStatic(bx.mb,true);
  return {fix:!!arg.fix,mw:!!MW};
}"""

KICK = r"""(arg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.vx/60,y:0});
  window.__L.trace=true;
  var gen=(window.__L.SG=(window.__L.SG||0)+1);
  var t0=performance.now();
  (function tick(){
    if(window.__L.SG!==gen)return;
    var mb=B.mb; if(!mb||mb.dead)return;
    window.__L.frames.push({t:+(performance.now()-t0).toFixed(1),
      x:+mb.position.x.toFixed(1),
      vx:+(mb.velocity.x*60).toFixed(1), vy:+(mb.velocity.y*60).toFixed(1),
      om:+(mb.angularVelocity*60).toFixed(2), sl:!!mb.isSleeping});
    if(performance.now()-t0<(arg.ms||6000))requestAnimationFrame(tick);
  })();
  return {kicked:true,pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)]};
}"""


def analyze(frames, fix):
    if len(frames) < 100:
        print("  !! 帧数不足 %d" % len(frames))
        return False
    # 稳态巡航 vx（撞击前中位数）
    pre = [f["vx"] for f in frames if f["x"] < 660 and f["t"] > 1000]
    pre.sort()
    cruise = pre[len(pre)//2] if pre else 0
    # 撞击帧：x 首次 ≥ 685（球心距框左面 700-12.32≈687.7）
    hi = None
    for i, f in enumerate(frames):
        if f["x"] >= 685:
            hi = i
            break
    print("  [fix=%s] 巡航vx中位=%.1f  采样%d帧 末帧t=%.0f" % (fix, cruise, len(frames), frames[-1]["t"]))
    if hi is None:
        print("      !! 未到达框（末x=%.1f）" % frames[-1]["x"])
        return False
    print("      撞击邻域（±8帧）：")
    for i in range(max(0, hi - 4), min(len(frames), hi + 9)):
        f = frames[i]
        mark = " <<<接触" if i == hi else ""
        print("       t=%6.0f x=%6.1f vx=%7.2f om=%6.2f sl=%s%s"
              % (f["t"], f["x"], f["vx"], f["om"], f["sl"], mark))
    # 末态：最后 30 帧中位 |vx|
    tail = sorted(abs(f["vx"]) for f in frames[-30:])
    tailmed = tail[len(tail)//2]
    print("      末态|vx|中位=%.2f  sleeping=%s" % (tailmed, frames[-1]["sl"]))
    if not fix:
        # 负对照：必须复现急刹（接触后 vx 掉到 <15）
        postmin = min(abs(f["vx"]) for f in frames[hi:hi + 60])
        ok = postmin < 15
        print("      判据(负对照): 接触后|vx|min=%.2f <15 → %s" % (postmin, "成立" if ok else "未复现"))
        return ok
    # fix 臂：接触邻域无 >30px/s 单帧跳水 + 0.3s 内回弹 ≥25
    plunge = False
    for i in range(max(1, hi - 5), min(len(frames), hi + 30)):
        if abs(frames[i-1]["vx"]) > 30 and abs(frames[i]["vx"]) < 0.5 * abs(frames[i-1]["vx"]):
            plunge = True
            print("      !! 单帧跳水: %.2f→%.2f @t=%.0f" % (frames[i-1]["vx"], frames[i]["vx"], frames[i]["t"]))
            break
    win = [abs(f["vx"]) for f in frames[hi:min(len(frames), hi + 20)]]
    rebound = max(win) if win else 0
    ok = (not plunge) and rebound >= 25
    print("      判据(fix臂): 无>30px/s单帧跳水=%s；接触后0.3s内|vx|max=%.2f ≥25 → %s"
          % (not plunge, rebound, "成立" if ok else "不成立"))
    return ok


def run_arm(pg, fix):
    pg.reload()
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"fix": fix})
    pg.evaluate("()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}")
    pg.mouse.move(300, FLOOR_Y - 42)
    pg.mouse.down()
    pg.mouse.move(300, FLOOR_Y - 18, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(1200)
    k = pg.evaluate(KICK, {"vx": 240, "ms": 6000})
    if k.get("err"):
        print("  !! kick 失败 %s" % k)
        return False
    pg.wait_for_timeout(6400)
    frames = pg.evaluate("()=>window.__L.frames")
    print("  setup=%s kick=%s" % (info, k))
    return analyze(frames, fix)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1000)
        print("== 臂1 fix=false（产品现状对照）==")
        ok1 = run_arm(pg, False)
        print("\n== 臂2 fix=true（位置修正不改写速度）==")
        ok2 = run_arm(pg, True)
        br.close()
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    ok = ok1 and ok2 and not errs
    print("\nR118C_ALL_OK: %s（负对照复现=%s，fix臂反弹=%s）" % (ok, ok1, ok2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
