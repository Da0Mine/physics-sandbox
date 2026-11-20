# -*- coding: utf-8 -*-
"""_probe_r143z19_mc2immune.py —— R143-z19：mc² 拼好后免疫「他人爆炸」的碎裂。

用户 2026-11-20（bug `1791377428163`）：
「改成 mc² 拼好后就不会被炸碎了，此时 mc² 平方进入无敌时间了，不能再被其他的爆炸给炸成碎片」

改动位置：index.html `blastAt()` 里给被波及体设 `shatterBlast` 的那一句
⇒ 对 `hasC && cCount>=2 && !isSchwarzschild` 的体不设，保留冲击波推力但不碎裂。

判据：
  I1 正臂：mc² 被 blastAt 覆盖后**仍完整**（cCount 不掉、不 dead）
  I2 负对照：同一发 blastAt 里，普通 mv 体**确实被炸碎**（证明爆心/半径真的覆盖到了，尺子有牙）
  I3 无 JS 异常
"""
import pathlib, sys
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

SETUP = r"""()=>{
  if(typeof clearAll!=='function'||typeof spawnWhole!=='function')return {err:'提前：API 缺失'};
  clearAll(); TIME_SCALE=1; GRAV=0;              /* 关重力：只测爆炸那一刀 */
  var p=null; for(var i=0;i<WHOLE_PRESETS.length;i++){ if(WHOLE_PRESETS[i].name==='mc²'){p=WHOLE_PRESETS[i];break;} }
  if(!p)return {err:'找不到 mc² preset'};
  var mv=null; for(var k=0;k<WHOLE_PRESETS.length;k++){ if(WHOLE_PRESETS[k].name==='mv'){mv=WHOLE_PRESETS[k];break;} }
  var A=spawnWhole(p, 300, 420);                 /* 爆心 */
  var B=spawnWhole(p, 480, 420);                 /* 受测：另一个 mc² */
  var C=spawnWhole(mv, 300, 560);                /* 负对照：普通 mv */
  if(!A||!B||!C)return {err:'spawnWhole 返回空'};
  /* 立刻引爆：以 A 为爆心，半径覆盖 B 与 C */
  blastAt(A.x, A.y, 420);
  var mark={ bShatter:!!B.shatterBlast, cShatter:!!C.shatterBlast,
             bC0:B.cCount, cMem0:(C.mem||[]).length };
  /* ★必须**跑几帧**：shatterBlast 由 stepPhysics 消费，blastAt 当场只置标记。
     只测标记会漏掉「标记没置但后面别处又碎」；只测当场不跑帧则会假绿。 */
  for(var f=0;f<6;f++){ stepPhysics(1/60); }
  return { bShatter:mark.bShatter, cShatter:mark.cShatter,
           bC0:mark.bC0, cMem0:mark.cMem0,
           bCAfter:B.cCount, bDead:!!B.dead, bHasC:!!B.hasC,
           cDead:!!C.dead, cMemAfter:(C.mem||[]).length };
}"""


EXPLODE = r"""()=>{
  /* J 组：复制的 mc² 也必须**自己会炸**（bug `1791377428163` 原描述）。
     0.8s 引爆延迟 + 0.9s 膨胀 = 1.7s ⇒ 跑 115 帧后应已从 bodies 消失。 */
  clearAll(); TIME_SCALE=1; GRAV=0;
  var p=null; for(var i=0;i<WHOLE_PRESETS.length;i++){ if(WHOLE_PRESETS[i].name==='mc²'){p=WHOLE_PRESETS[i];break;} }
  var A=spawnWhole(p, 300, 420);            /* 普通 mc² */
  var Bc=spawnWhole(p, 700, 420);           /* 模拟"复制出来的" */
  if(Bc)Bc.copied=true;
  var normalGone=-1, copyGone=-1;
  for(var f=0;f<140;f++){
    stepPhysics(1/60);
    /* ★stepExplode 在帧循环里（index.html:26784），**不在 stepPhysics 内** ——
       漏了它 exploding 只会停在标记上、永远不推进（第一版就这么假红了两条）。 */
    stepExplode(1/60);
    if(normalGone<0 && bodies.indexOf(A)<0) normalGone=f;
    if(copyGone<0  && bodies.indexOf(Bc)<0) copyGone=f;
    if(normalGone>=0 && copyGone>=0) break;
  }
  return {normalGone:normalGone, copyGone:copyGone,
          normalExplodingAfter60: (bodies.indexOf(A)>=0) ? !!A.exploding : null};
}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri())
    pg.wait_for_timeout(700)
    r = pg.evaluate(SETUP)
    br.close()

if "err" in r:
    chk("I0 夹具就位", False, r["err"])
else:
    print("  实测: %s" % r)
    chk("I1a mc² 没有被置 shatterBlast（blastAt 那一刀对它跳过）",
        r["bShatter"] is False, "B.shatterBlast=%s" % r["bShatter"])
    chk("I1b 跑 6 帧后 mc² 仍完整（cCount 不掉、不 dead）",
        (not r["bDead"]) and r["bHasC"] and (r["bCAfter"] or 0) >= 2,
        "cCount %s→%s B.dead=%s" % (r["bC0"], r["bCAfter"], r["bDead"]))
    chk("I2 负对照：普通 mv 被置 shatterBlast 且**跑帧后真的碎掉**（尺子有牙）",
        r["cShatter"] and (r["cDead"] or r["cMemAfter"] < r["cMem0"]),
        "C.shatterBlast=%s C.dead=%s mem %s→%s" % (r["cShatter"], r["cDead"], r["cMem0"], r["cMemAfter"]))
chk("I3 全程无 JS 异常", not errs, "无" if not errs else errs[:2])

# ---- J 组：mc² 自己必须会炸（含复制出来的）----
with sync_playwright() as pw2:
    br2 = pw2.chromium.launch(); pg2 = br2.new_page(viewport={"width":1200,"height":900})
    errs2 = []; pg2.on("pageerror", lambda e: errs2.append(str(e)))
    pg2.goto(TARGET.as_uri()); pg2.wait_for_timeout(700)
    j = pg2.evaluate(EXPLODE); br2.close()
print("  J 实测: %s" % j)
chk("J1 普通 mc² 拼好后自己会炸（≤70 帧内从 bodies 消失）",
    0 <= j["normalGone"] <= 70, "normalGone=%s 帧" % j["normalGone"])
chk("J2 **复制出来的** mc² 也会炸（≤140 帧；与手拼同一口径）",
    0 <= j["copyGone"] <= 140, "copyGone=%s 帧" % j["copyGone"])
chk("J3 无 JS 异常（J 组）", not errs2, "无" if not errs2 else errs2[:2])

print("================================\nR143Z19: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z19_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)