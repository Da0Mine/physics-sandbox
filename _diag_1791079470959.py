# -*- coding: utf-8 -*-
"""_diag_1791079470959.py —— bug 1791079470959 现场取证（**只读，先量后改**）。

## 用户原话（2026-10-06）
> 「编号1791079470959，这样修复，在黑洞召唤之后，那个删除键就不可以被拖动，只保留双击的
>   交互功能，还有就是此时如果一直抓着字符会导致字符也不被吸过去，所以增加一条，在所有其他
>   字符被吸完后（包括右上角里面的框里的，也就是在垃圾桶图标飞过来之前），用户抓着的字符也会
>   脱离用户的抓握，此时用户也不能再抓握其他字符」

## 录屏 `1791079470959`（`_buganalysis.json`，170.6KB / 1480 帧 / 24.6s）
desc「刚才是先弄了公式最后并关闭了物理字母的，随后那黑洞还是在吞噬那些字母删除键只拖动时就不会
被吞掉。最后只要把手指松住才会吞噬」⇒ **松手才吞** = 终局被 `grab` / `trashDrag` 挡住。

## 代码侧三条指纹（改前实测，见本文末尾读数）
  · `maybeStartFinale()` L11308 `if(grab.kind||trashDrag.active)return;` —— 手上有东西 ⇒ **永不进终局**
  · `maybeStartFinale()` L11332 `if(freeL.length||formulas.length)return;` —— 抓着的字符**本身就在 freeL 里**
    （`gdDown` 只在面板拖出分支写 `state='grab'`，画布上的自由字符被抓起时 `R131-51` 已放宽成 `state='free'`）
  · `stepBlackHole` L11103 `if(L2.state==='grab')continue;` —— 判据用的是**已经不准的 state**，
    于是**画布上抓着的自由字符照样被吸**（攒速度 / 淡出 / 进洞半径就被 `killLetter` = 从手里消失）

## 四条判据（这次只量不改；改后同一条探针应全绿）
  A   黑洞在场时**拖垃圾桶** ⇒ 垃圾桶不该动（`trashDrag.active` 不该被点亮）—— 用户要求「只保留双击」
  A2  黑洞在场时**双击垃圾桶** ⇒ 仍然清屏（这条必须**不受 A 的修改影响**）
  B   **抓着**的自由字符不被黑洞拉走（不淡出、不攒速度、不被就地吞掉）；
      同帧**没被抓住**的那颗**必须**被拉走并吞掉 —— 否则是「洞根本没在吸」的 vacuous 读数
  C   同族第 2 处：`blastAt`（mc² 爆炸冲击波，L10878）里判断「抓着的字符」用的也是同一个
      已经不准的 `state==='grab'` ⇒ 抓着字符时炸一下，手里的字符**当场消失**
  D   其余字符（**含面板里的**）全吃干净后：终局**要在手指还按着的时候**开始，
      且此后**不能再抓握**（门控 `grabLocked()`）；清场后门控必须**自动解除**（不许永久粘住）

★ 纪律：探针不抛异常；每条都量**末态 + 绝对量**；被测值一律走**真实指针事件**（`pg.mouse`）或
  产品自己的函数，不用夹具替产品赋值。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OUT = []
M = {}


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.append(s)


def rec(k, v):
    M[k] = v
    log("    %-22s = %s" % (k, v))


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof freeLetter==='function' && typeof GD==='function'",
        timeout=30000)
    r.page.wait_for_timeout(250)


# ---------------------------------------------------------------- JS 片段
FIND_IX = ("()=>{ for (var i=0;i<WHOLE_PRESETS.length;i++){var p=WHOLE_PRESETS[i];"
           "if(/史瓦西/.test((p.name||'')+(p.note||'')+(p.tex||'')))return i;} return -1; }")
SPAWN = ("(a)=>{ var B=spawnWhole(WHOLE_PRESETS[a], W/2, H/2); "
         "return B?{bh:!!B.bh,x:Math.round(B.x),y:Math.round(B.y)}:null; }")

HOLEST = """()=>{var o={live:0,stage:[],x:null,y:null,r:null,fin:!!BH_FINALE,
  nbody:bodies.length,nfree:freeL.length,
  gk:(typeof grab!=='undefined'&&grab)?grab.kind:null,
  lock:(typeof grabLocked==='function')?grabLocked():'undef',
  age:(function(){for(var i=0;i<bodies.length;i++){var b=bodies[i];
    if(b.bh&&!b.bh.dead)return Math.round(b.bh.age);}return -1;})(),
  docked:(function(){var n=0,c=panel.querySelectorAll('.char');
    for(var j=0;j<c.length;j++){var rf=c[j]._letterRef;if(rf&&rf.state==='dock')n++;}return n;})()};
  for(var i=0;i<bodies.length;i++){var b=bodies[i];
    if(b.bh&&!b.bh.dead){o.live++;o.stage.push(b.bh.stage);
      if(o.x==null){o.x=Math.round(b.x);o.y=Math.round(b.y);o.r=Math.round(b.bh.r);}}}
  return o;}"""

TRASH = ("()=>{var q=trash.getBoundingClientRect();"
         "return {cx:Math.round(q.left+q.width/2),cy:Math.round(q.top+q.height/2),"
         "l:Math.round(q.left),t:Math.round(q.top)};}")

TRASH_AFTER = ("()=>{var q=trash.getBoundingClientRect();"
               "return {l:Math.round(q.left),t:Math.round(q.top),"
               "act:!!trashDrag.active,gk:(grab&&grab.kind)||null};}")

# 造两颗自由字符（夹具构造，不是「替产品填被测值」）：A 离洞 dA、B 离洞 dB，左右对称
CREATE = """(o)=>{
  var a=GD('k'), b=GD('x');
  freeLetter(a, o.hx-o.dA, o.hy, 0, 0, 1);
  freeLetter(b, o.hx+o.dB, o.hy, 0, 0, 1);
  a._x0=a.wx; a._y0=a.wy; b._x0=b.wx; b._y0=b.wy;
  a._dg=o.dA; b._dg=o.dB;
  window.__LA=a; window.__LB=b;
  function ctr(d){var rr=d.el.getBoundingClientRect();
    return {x:Math.round(rr.left+rr.width/2), y:Math.round(rr.top+rr.height/2)};}
  return {a:ctr(a), b:ctr(b), ax:Math.round(a.wx), ay:Math.round(a.wy)};}"""

CREATE1 = """(o)=>{
  var a=GD('k');
  freeLetter(a, o.x, o.y, 0, 0, 1);
  a._x0=a.wx; a._y0=a.wy;
  window.__LA=a;
  var rr=a.el.getBoundingClientRect();
  return {x:Math.round(rr.left+rr.width/2), y:Math.round(rr.top+rr.height/2)};}"""

STATE_AB = """()=>{
  function s(d){if(!d)return null;var r=d.el.getBoundingClientRect();
    return {dead:!!d.dead, inFree:(freeL.indexOf(d)>=0), st:d.state,
            fade:(d.fade==null?1:+d.fade.toFixed(3)),
            op:(function(){var e=d.el,op2=1;
              while(e){op2*=parseFloat(getComputedStyle(e).opacity||'1');e=e.parentElement;}
              return +op2.toFixed(3);})(),
            sp:Math.round(Math.hypot(d.vx||0,d.vy||0)),
            disp:Math.round(Math.hypot(d.wx-(d._x0||0), d.wy-(d._y0||0))),
            w:r.width, h:r.height};}
  return {A:s(window.__LA), B:s(window.__LB),
          grabSame:(grab&&grab.obj===window.__LA),
          gk:(grab&&grab.kind)||null};}"""

GRAB_TRY = """()=>{
  var a=GD('k'); freeLetter(a, 200, 200, 0, 0, 1);
  window.__LG=a;
  var r=a.el.getBoundingClientRect();
  return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}"""

# 同族第 2 处：mc² 爆炸冲击波（blastAt）里「抓着的字符」也写成 `state==='grab'`
CREATE_C = """(o)=>{
  var a=GD('k'), b=GD('x');
  freeLetter(a, o.x-80, o.y, 0, 0, 1);
  freeLetter(b, o.x+80, o.y, 0, 0, 1);
  window.__LA=a; window.__LB=b;
  var rr=a.el.getBoundingClientRect();
  return {ax:Math.round(rr.left+rr.width/2), ay:Math.round(rr.top+rr.height/2),
          cx:o.x, cy:o.y};}"""


# ---------------------------------------------------------------- A：垃圾桶
def arm_A(r):
    log("\n" + "=" * 96)
    log("A / A2 —— 黑洞在场：垃圾桶「只能双击、不能拖」")
    log("=" * 96)
    r.reload()
    ready(r)
    ix = r.probe(FIND_IX)
    log("  史瓦西预设 ix=%s" % ix)
    log("  spawn => %s" % json.dumps(r.build(SPAWN, ix), ensure_ascii=False))
    r.tick(90)
    st = r.probe(HOLEST)
    log("  洞状态 %s" % json.dumps(st, ensure_ascii=False))
    if not st["live"]:
        log("  !! 没造出活黑洞 —— A 项 vacuous，跳过")
        rec("A_vacuous", True)
        return
    rec("A_hole_live", st["live"])
    rec("A_hole_stage", st["stage"])
    if st["fin"]:
        log("  !! 终局已经在跑（垃圾桶会被 trashTo 搬动）—— A 项无法判定，跳过")
        rec("A_vacuous", "finale running")
        return
    rec("A_vacuous", False)

    pg = r.page
    t0 = r.probe(TRASH)
    log("  垃圾桶起点 %s" % json.dumps(t0))
    pg.mouse.move(t0["cx"], t0["cy"])
    pg.wait_for_timeout(80)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    # 真实拖动：往左上 150/130px
    pg.mouse.move(t0["cx"] + 150, t0["cy"] - 130, steps=16)
    pg.wait_for_timeout(120)
    a = r.probe(TRASH_AFTER)
    log("  拖后 %s" % json.dumps(a))
    pg.mouse.up()
    pg.wait_for_timeout(140)
    rec("A_trash_dx", a["l"] - t0["l"])
    rec("A_trash_dy", a["t"] - t0["t"])
    rec("A_trashDrag_active", a["act"])
    rec("A_grab_kind_during_drag", a["gk"])

    # ---- A2：双击仍然清屏（A 的修改不许动它）----
    # ★必须用**当前**位置双击：改前那次拖动会把垃圾桶挪走，用起点坐标会双击到空处（假红）。
    t1 = r.probe(TRASH)
    log("  双击点（当前位置）%s" % json.dumps(t1))
    r.page.mouse.dblclick(t1["cx"], t1["cy"])
    r.page.wait_for_timeout(200)
    r.tick(4)
    c = r.probe("()=>({nbody:bodies.length,nfree:freeL.length,fin:!!BH_FINALE,"
                "live:(function(){for(var i=0;i<bodies.length;i++){var b=bodies[i];"
                "if(b.bh&&!b.bh.dead)return true;}return false;})()})")
    log("  双击后 %s" % json.dumps(c))
    rec("A2_nbody", c["nbody"])
    rec("A2_live_hole", c["live"])
    rec("A2_cleared", (c["nbody"] == 0 and c["nfree"] == 0))


# ---------------------------------------------------------------- B：抓着的字符
def arm_B(r):
    log("\n" + "=" * 96)
    log("B —— 抓着的字符不被吸走（对照组：同帧没被抓住的那颗必须被吞）")
    log("=" * 96)
    r.reload()
    ready(r)
    ix = r.probe(FIND_IX)
    log("  spawn => %s" % json.dumps(r.build(SPAWN, ix), ensure_ascii=False))
    r.tick(90)
    st = r.probe(HOLEST)
    log("  洞状态 %s" % json.dumps(st, ensure_ascii=False))
    if not st["live"]:
        log("  !! 没造出活黑洞 —— B 项 vacuous")
        rec("B_vacuous", True)
        return
    rec("B_vacuous", False)
    rec("B_hole", [st["x"], st["y"], st["r"]])
    if st["fin"]:
        log("  !! 终局已在跑 —— B 项无法判定")
        rec("B_vacuous", "finale running")
        return

    # A：**先造在远处**（免得一出生就落在吞噬半径里被秒杀 —— 第一版就是这么 vacuous 的），
    #    抓住之后再把它**拖进**洞的吞噬半径里；B 留在 450px 处当对照组（必须被吞）。
    pos = r.build(CREATE, {"hx": st["x"], "hy": st["y"], "dA": 450, "dB": 450})
    log("  字符落点 %s" % json.dumps(pos))
    r.tick(2)

    pg = r.page
    pg.mouse.move(pos["a"]["x"], pos["a"]["y"])
    pg.wait_for_timeout(90)
    pg.mouse.down()
    pg.wait_for_timeout(90)
    g = r.probe("()=>({gk:(grab&&grab.kind)||null,same:(grab&&grab.obj===window.__LA),"
                "st:window.__LA.state,inFree:(freeL.indexOf(window.__LA)>=0)})")
    log("  抓取成立? %s" % json.dumps(g, ensure_ascii=False))
    rec("B_grab_kind", g["gk"])
    rec("B_grab_obj_is_A", g["same"])
    rec("B_A_state_at_grab", g["st"])
    if not g["same"]:
        log("  !! 没抓住 A（真实 pointerdown 没落到它身上）—— B 项 vacuous")
        pg.mouse.up()
        rec("B_vacuous", "grab failed")
        return

    # 把它拖到洞的**吞噬半径内**（bh.r=105 ⇒ kill 半径 113；这里放到 60px）
    pg.mouse.move(st["x"] - 60, st["y"], steps=20)
    pg.wait_for_timeout(140)
    dd = r.probe("()=>({d:Math.round(Math.hypot(bodies[0].x-window.__LA.wx,bodies[0].y-window.__LA.wy)),"
                 "wx:Math.round(window.__LA.wx),wy:Math.round(window.__LA.wy)})")
    log("  拖入后 A 离洞 %s" % json.dumps(dd))
    rec("B_A_dist_to_hole", dd["d"])

    r.tick(180)
    s = r.probe(STATE_AB)
    log("  180 帧后 %s" % json.dumps(s, ensure_ascii=False))
    A, B = s["A"] or {}, s["B"] or {}
    rec("B_A_dead", A.get("dead"))
    rec("B_A_inFree", A.get("inFree"))
    rec("B_A_fade", A.get("fade"))
    rec("B_A_elOpacity", A.get("op"))
    rec("B_A_speed", A.get("sp"))
    rec("B_A_disp", A.get("disp"))
    rec("B_B_dead", B.get("dead"))
    rec("B_B_disp", B.get("disp"))
    pg.mouse.up()
    pg.wait_for_timeout(140)


# ---------------------------------------------------------------- D：终局要开始
def arm_D(r):
    log("\n" + "=" * 96)
    log("D —— 其余字符（含面板里的）全吃干净 ⇒ 手指还按着也要进终局 + 此后不能再抓握")
    log("=" * 96)
    r.reload()
    ready(r)
    ix = r.probe(FIND_IX)
    log("  spawn => %s" % json.dumps(r.build(SPAWN, ix), ensure_ascii=False))
    r.tick(90)
    st = r.probe(HOLEST)
    log("  洞状态 %s" % json.dumps(st, ensure_ascii=False))
    if not st["live"]:
        log("  !! 没造出活黑洞 —— D 项 vacuous")
        rec("D_vacuous", True)
        return
    rec("D_vacuous", False)

    pos = r.build(CREATE1, {"x": 150, "y": 300})
    log("  待抓字符落点 %s" % json.dumps(pos))
    r.tick(2)
    pg = r.page
    pg.mouse.move(pos["x"], pos["y"])
    pg.wait_for_timeout(90)
    pg.mouse.down()
    pg.wait_for_timeout(90)
    g = r.probe("()=>({gk:(grab&&grab.kind)||null,same:(grab&&grab.obj===window.__LA),"
                "inFree:(freeL.indexOf(window.__LA)>=0)})")
    log("  抓取成立? %s" % json.dumps(g, ensure_ascii=False))
    rec("D_grab_kind", g["gk"])
    rec("D_grab_obj_is_A", g["same"])
    rec("D_A_inFree", g["inFree"])
    if not g["same"]:
        log("  !! 没抓住 —— D 项 vacuous")
        pg.mouse.up()
        rec("D_vacuous", "grab failed")
        return

    fin_at = -1
    trace = []
    for i in range(1, 31):          # 最多 3000 帧 = 50s 虚拟时间
        r.tick(100)
        s = r.probe(HOLEST)
        trace.append((i * 100, s["fin"], s["nfree"], s["nbody"], s["docked"], s["live"]))
        if i % 3 == 0 or s["fin"]:
            log("   %5d 帧  fin=%-5s nfree=%-2s nbody=%-2s docked=%-2s live=%s age=%s"
                % (i * 100, s["fin"], s["nfree"], s["nbody"], s["docked"], s["live"], s["age"]))
        if s["fin"]:
            fin_at = i * 100
            break
    rec("D_fin_at_frame", fin_at)
    rec("D_trace_tail", trace[-3:])
    s = r.probe(HOLEST)
    rec("D_end_nfree", s["nfree"])
    rec("D_end_nbody", s["nbody"])
    rec("D_end_docked", s["docked"])
    rec("D_end_gk", s["gk"])
    rec("D_end_lock", s["lock"])

    # ---- 终局期间**再试一次抓握**（真实指针事件）----
    if s["fin"]:
        r.build(GRAB_TRY, None)
        r.tick(2)
        pg.mouse.move(200, 200)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        r.tick(3)
        g2 = r.probe("()=>({gk:(grab&&grab.kind)||null, same:(grab&&grab.obj===window.__LG),"
                     "lock:(typeof grabLocked==='function')?grabLocked():'undef', fin:!!BH_FINALE})")
        log("  终局中再抓一次 => %s" % json.dumps(g2, ensure_ascii=False))
        rec("D_regrab_kind", g2["gk"])
        rec("D_regrab_same", g2["same"])
        rec("D_regrab_lock", g2["lock"])
        pg.mouse.up()
        pg.wait_for_timeout(80)
    else:
        log("  !! 手指一直按着 ⇒ 终局始终没开始（这就是录屏里的「松手才吞」）")

    pg.mouse.up()
    pg.wait_for_timeout(150)
    # 松手之后终局是否**立刻**开始（录屏里的「松手才吞」就是这一条）
    r.tick(30)
    s4 = r.probe(HOLEST)
    rec("D_fin_after_release", s4["fin"])
    rec("D_after_release_live", s4["live"])
    rec("D_after_release_nbody", s4["nbody"])

    # ---- 门控必须能自动解除（不许永久粘住）----
    r.tick(400)                      # 让终局自己跑完（fly 段 ~3.5s）
    s2 = r.probe(HOLEST)
    log("  再跑 400 帧 => %s" % json.dumps({k: s2[k] for k in ("fin", "lock", "live", "nbody")}))
    rec("D_after_fin", s2["fin"])
    rec("D_after_lock", s2["lock"])
    r.probe("()=>{clearAll();return 1;}")
    r.tick(6)
    s3 = r.probe(HOLEST)
    rec("D_after_clear_lock", s3["lock"])
    rec("D_after_clear_live", s3["live"])
    # 真实再抓一颗面板字符，证明抓握真的恢复了
    dc = r.probe("""()=>{var c=panel.querySelectorAll('.char');
        for(var i=0;i<c.length;i++){var rf=c[i]._letterRef;
          if(rf&&rf.state==='dock'){var q=c[i].getBoundingClientRect();
            return {x:Math.round(q.left+q.width/2),y:Math.round(q.top+q.height/2),ch:rf.ch};}}
        return null;}""")
    if dc:
        pg.mouse.move(dc["x"], dc["y"])
        pg.wait_for_timeout(70)
        pg.mouse.down()
        pg.wait_for_timeout(70)
        r.tick(2)
        g3 = r.probe("()=>({gk:(grab&&grab.kind)||null})")
        rec("D_after_clear_regrab_kind", g3["gk"])
        pg.mouse.up()
        pg.wait_for_timeout(80)


# ---------------------------------------------------------------- C：爆炸冲击波（同族第 2 处）
def arm_C(r):
    log("\n" + "=" * 96)
    log("C —— 同族第 2 处：mc² 爆炸冲击波 `blastAt`（L10878）里「抓着的字符」判据同样是 state")
    log("=" * 96)
    r.reload()
    ready(r)
    c = r.build(CREATE_C, {"x": 700, "y": 450})
    log("  两颗自由字符：A(抓) / B(不抓)，都在爆心 80px<R=200 内  %s" % json.dumps(c))
    r.tick(2)
    pg = r.page
    pg.mouse.move(c["ax"], c["ay"])
    pg.wait_for_timeout(80)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    g = r.probe("()=>({gk:(grab&&grab.kind)||null,same:(grab&&grab.obj===window.__LA),"
                "st:window.__LA.state})")
    log("  抓取成立? %s" % json.dumps(g, ensure_ascii=False))
    rec("C_grab_kind", g["gk"])
    rec("C_grab_obj_is_A", g["same"])
    rec("C_A_state_at_grab", g["st"])
    if not g["same"]:
        pg.mouse.up()
        rec("C_vacuous", "grab failed")
        return
    r.probe("()=>{blastAt(700,450,200);return 1;}")
    r.tick(3)
    s = r.probe("()=>({adead:!!window.__LA.dead, ainFree:(freeL.indexOf(window.__LA)>=0),"
                "bdead:!!window.__LB.dead, binFree:(freeL.indexOf(window.__LB)>=0),"
                "gk:(grab&&grab.kind)||null})")
    log("  爆炸后 %s" % json.dumps(s))
    rec("C_vacuous", False)
    rec("C_A_dead", s["adead"])
    rec("C_A_inFree", s["ainFree"])
    rec("C_B_dead", s["bdead"])
    pg.mouse.up()
    pg.wait_for_timeout(100)


def main():
    log("=" * 96)
    log("_diag_1791079470959 —— 黑洞终局：垃圾桶门控 / 抓着的字符 / 强制脱手（只读取证）")
    log("html = %s" % HTML)
    log("=" * 96)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        try:
            arm_A(r)
        except Exception as e:
            log("!! arm_A 异常（已吞）：%s" % e)
        try:
            arm_B(r)
        except Exception as e:
            log("!! arm_B 异常（已吞）：%s" % e)
        try:
            arm_C(r)
        except Exception as e:
            log("!! arm_C 异常（已吞）：%s" % e)
        try:
            arm_D(r)
        except Exception as e:
            log("!! arm_D 异常（已吞）：%s" % e)
        err = r.errors()
        rec("rig_err", err.get("err"))
        rec("pageerrors", pg and r.pageerrors[:3])
    log("\n" + "=" * 96)
    log("读数汇总")
    log("=" * 96)
    log(json.dumps(M, ensure_ascii=False, indent=1))
    with open("_diag_1791079470959_out.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(OUT))
    log("DONE")


main()
