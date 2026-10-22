# -*- coding: utf-8 -*-
"""_verify_r132_10p.py —— R132-10p 在册守卫：黑洞终局的三条交互门控。

## 用户原话（2026-10-06，bug 编号 1791079470959）
> 「在黑洞召唤之后，那个删除键就不可以被拖动，只保留双击的交互功能，还有就是此时如果一直
>   抓着字符会导致字符也不被吸过去，所以增加一条，在所有其他字符被吸完后（包括右上角里面的
>   框里的，也就是在垃圾桶图标飞过来之前），用户抓着的字符也会脱离用户的抓握，此时用户也不能
>   再抓握其他字符」

## 改前实测（`_diag_1791079470959_pre.log`，只读取证，产品未动）
  A  拖垃圾桶位移 **+147 / −133 px**、`trashDrag.active=true`
  B  抓着的字符 **dead=true**、fade=**0.1**、速度 **1664px/s**（从手里消失）
  C  抓着字符炸一下 ⇒ **dead=true**（被汽化）
  D  手指按着 **3000 帧（52s）终局都不开始**（nfree=0/docked=0/nbody=1/live=1）；
     **一松手 30 帧内 fin=true** —— 逐字对应录屏里的「最后只要把手指松住才会吞噬」

## 判据（全部量末态 + 绝对量；每条都配「前提门」防空转假绿）
  V0a 前提：洞真的活着（stage 1）—— 否则后面全是空转
  V1  黑洞在场 ⇒ 拖垃圾桶**位移 0px** 且 `trashDrag.active===false`
  V2  黑洞在场 ⇒ **双击仍然清屏**（这条是 V1 的护栏：不许「堵住拖动」顺手把双击也堵了）
  V3  抓着的字符**不被吸走**：dead=false / 仍在 freeL / fade=1 / 速度 ≤5
  V4  对照组：**没被抓住**的那颗必须被吞（证明洞确实在吸 —— 否则 V3 是 vacuous）
  V5  爆炸冲击波同样不汽化手里的字符；对照组必须死
  V6  其余字符（含面板里的）全吃光后，**手指还按着**终局就要开始（`D_fin_at_frame>0`）
  V7  强制脱手之后**不能再抓握**（真实 pointerdown 抓不到字符 + `grabLocked()===true`）
  V8  门控**必须能自动解除**（终局跑完 / 清屏后 `grabLocked()===false`，且能重新抓住字符）
  V9  全程无 pageerror / 无 rig 异常
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402
from _harness import ensure_panel_open  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

R = []
M = {}


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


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
               "return {l:Math.round(q.left),t:Math.round(q.top),act:!!trashDrag.active};}")

CREATE = """(o)=>{
  var a=GD('k'), b=GD('x');
  freeLetter(a, o.hx-o.dA, o.hy, 0, 0, 1);
  freeLetter(b, o.hx+o.dB, o.hy, 0, 0, 1);
  a._x0=a.wx; a._y0=a.wy;
  window.__LA=a; window.__LB=b;
  function ctr(d){var rr=d.el.getBoundingClientRect();
    return {x:Math.round(rr.left+rr.width/2), y:Math.round(rr.top+rr.height/2)};}
  return {a:ctr(a)};}"""

CREATE_C = """(o)=>{
  var a=GD('k'), b=GD('x');
  freeLetter(a, o.x-80, o.y, 0, 0, 1);
  freeLetter(b, o.x+80, o.y, 0, 0, 1);
  window.__LA=a; window.__LB=b;
  var rr=a.el.getBoundingClientRect();
  return {ax:Math.round(rr.left+rr.width/2), ay:Math.round(rr.top+rr.height/2)};}"""

STATE_AB = """()=>{
  function s(d){if(!d)return null;
    return {dead:!!d.dead, inFree:(freeL.indexOf(d)>=0), st:d.state,
            fade:(d.fade==null?1:+d.fade.toFixed(3)),
            sp:Math.round(Math.hypot(d.vx||0,d.vy||0)),
            disp:Math.round(Math.hypot(d.wx-(d._x0||0), d.wy-(d._y0||0)))};}
  return {A:s(window.__LA), B:s(window.__LB)};}"""

GRAB_TRY = """()=>{
  var a=GD('k'); freeLetter(a, 200, 200, 0, 0, 1);
  window.__LG=a;
  var r=a.el.getBoundingClientRect();
  return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof freeLetter==='function' && typeof GD==='function'",
        timeout=30000)
    r.page.wait_for_timeout(250)


def main():
    total = 0
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        ix = r.probe(FIND_IX)

        # ---------------------------------------------------------- V0a/V1/V2
        r.reload()
        ready(r)
        r.build(SPAWN, ix)
        r.tick(90)
        st = r.probe(HOLEST)
        M["A_hole_live"] = st["live"]
        M["A_hole_stage"] = st["stage"]
        chk("V0a 前提：黑洞活着（stage 1）", st["live"] == 1 and st["stage"] == [1],
            "live=%s stage=%s fin=%s" % (st["live"], st["stage"], st["fin"]))
        if st["live"] and not st["fin"]:
            t0 = r.probe(TRASH)
            pg.mouse.move(t0["cx"], t0["cy"])
            pg.wait_for_timeout(80)
            pg.mouse.down()
            pg.wait_for_timeout(80)
            pg.mouse.move(t0["cx"] + 150, t0["cy"] - 130, steps=16)
            pg.wait_for_timeout(120)
            a = r.probe(TRASH_AFTER)
            pg.mouse.up()
            pg.wait_for_timeout(140)
            M["A_dx"] = a["l"] - t0["l"]
            M["A_dy"] = a["t"] - t0["t"]
            M["A_active"] = a["act"]
            chk("V1 黑洞在场 ⇒ 垃圾桶**拖不动**（位移 0px、trashDrag.active=false）",
                M["A_dx"] == 0 and M["A_dy"] == 0 and a["act"] is False,
                "dx=%s dy=%s active=%s（改前 +147/−133 / true）"
                % (M["A_dx"], M["A_dy"], a["act"]))
            # V2：双击仍清屏（用**当前位置**双击）—— 防「堵拖动顺手堵了双击」
            t1 = r.probe(TRASH)
            pg.mouse.dblclick(t1["cx"], t1["cy"])
            pg.wait_for_timeout(200)
            r.tick(4)
            c = r.probe("()=>({nbody:bodies.length,nfree:freeL.length})")
            M["A2_nbody"] = c["nbody"]
            chk("V2 黑洞在场 ⇒ **双击仍然清屏**（V1 的护栏）",
                c["nbody"] == 0 and c["nfree"] == 0,
                "nbody=%s nfree=%s" % (c["nbody"], c["nfree"]))
        else:
            chk("V1 黑洞在场 ⇒ 垃圾桶拖不动", False, "前提不成立（没洞/终局已跑）")

        # ---------------------------------------------------------- V3/V4
        r.reload()
        ready(r)
        r.build(SPAWN, ix)
        r.tick(90)
        st = r.probe(HOLEST)
        if st["live"] and not st["fin"]:
            pos = r.build(CREATE, {"hx": st["x"], "hy": st["y"], "dA": 450, "dB": 450})
            r.tick(2)
            pg.mouse.move(pos["a"]["x"], pos["a"]["y"])
            pg.wait_for_timeout(90)
            pg.mouse.down()
            pg.wait_for_timeout(90)
            g = r.probe("()=>({gk:(grab&&grab.kind)||null,same:(grab&&grab.obj===window.__LA)})")
            ok_grab = (g["same"] is True)
            if not ok_grab:
                chk("V3 抓着的字符不被吸走", False, "前提不成立：真实 pointerdown 没抓住 A %s" % g)
                chk("V4 对照组被吞", False, "同上")
            else:
                pg.mouse.move(st["x"] - 60, st["y"], steps=20)   # 拖进吞噬半径内（bh.r=105）
                pg.wait_for_timeout(140)
                dd = r.probe("()=>Math.round(Math.hypot(bodies[0].x-window.__LA.wx,"
                             "bodies[0].y-window.__LA.wy))")
                r.tick(180)
                s = r.probe(STATE_AB)
                A, B = s["A"] or {}, s["B"] or {}
                m = "dist=%s dead=%s inFree=%s fade=%s speed=%s" % (
                    dd, A.get("dead"), A.get("inFree"), A.get("fade"), A.get("sp"))
                M["B_A"] = [dd, A.get("dead"), A.get("fade"), A.get("sp")]
                chk("V3 抓着的字符**不被吸走**（没死/还在 freeL/不淡出/不攒速度）",
                    dd < 113 and A.get("dead") is False and A.get("inFree") is True
                    and abs((A.get("fade") or 0) - 1) < 0.02 and (A.get("sp") or 0) <= 5,
                    m + "（改前 dead=True fade=0.1 speed=1664）")
                chk("V4 对照组：**没被抓住**的那颗必须被吞（证明洞确实在吸，防 vacuous）",
                    B.get("dead") is True,
                    "B.dead=%s disp=%s px" % (B.get("dead"), B.get("disp")))
            pg.mouse.up()
            pg.wait_for_timeout(140)
        else:
            chk("V3 抓着的字符不被吸走", False, "前提不成立（没洞/终局已跑）")
            chk("V4 对照组被吞", False, "同上")

        # ---------------------------------------------------------- V5
        r.reload()
        ready(r)
        c = r.build(CREATE_C, {"x": 700, "y": 450})
        r.tick(2)
        pg.mouse.move(c["ax"], c["ay"])
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        g = r.probe("()=>({same:(grab&&grab.obj===window.__LA)})")
        if g["same"]:
            r.probe("()=>{blastAt(700,450,200);return 1;}")
            r.tick(3)
            s = r.probe("()=>({adead:!!window.__LA.dead,bdead:!!window.__LB.dead})")
            M["C"] = [s["adead"], s["bdead"]]
            chk("V5 爆炸冲击波**不汽化**手里的字符；对照组必须死（同族第 2 处 blastAt）",
                s["adead"] is False and s["bdead"] is True,
                "held.dead=%s ctrl.dead=%s（改前 True/True）" % (s["adead"], s["bdead"]))
        else:
            chk("V5 爆炸冲击波不汽化手里的字符", False, "前提不成立：没抓住 A")
        pg.mouse.up()
        pg.wait_for_timeout(100)

        # ---------------------------------------------------------- V6/V7/V8
        r.reload()
        ready(r)
        r.build(SPAWN, ix)
        r.tick(90)
        st = r.probe(HOLEST)
        if st["live"]:
            pos = r.build(CREATE, {"hx": st["x"], "hy": st["y"], "dA": 550, "dB": 550})
            r.tick(2)
            pg.mouse.move(pos["a"]["x"], pos["a"]["y"])
            pg.wait_for_timeout(90)
            pg.mouse.down()
            pg.wait_for_timeout(90)
            g = r.probe("()=>({same:(grab&&grab.obj===window.__LA),inFree:(freeL.indexOf(window.__LA)>=0)})")
            if not g["same"]:
                chk("V6 手指按着也要进终局", False, "前提不成立：没抓住 A %s" % g)
                chk("V7 强制脱手后不能再抓握", False, "同上")
                chk("V8 门控能自动解除", False, "同上")
            else:
                fin_at = -1
                for i in range(1, 31):
                    r.tick(100)
                    s = r.probe(HOLEST)
                    if s["fin"]:
                        fin_at = i * 100
                        break
                M["D_fin_at"] = fin_at
                chk("V6 其余字符（含面板里的）全吃光后，**手指还按着**终局就要开始",
                    fin_at > 0, "fin_at=第%s帧（改前 3000 帧都没有 / -1）" % fin_at)
                s2 = r.probe(HOLEST)
                M["D_lock"] = s2["lock"]
                M["D_gk"] = s2["gk"]
                # V7：终局中再抓一次（真实指针事件 + 新造一颗可抓字符）
                if fin_at > 0:
                    r.build(GRAB_TRY, None)
                    r.tick(2)
                    pg.mouse.move(200, 200)
                    pg.wait_for_timeout(60)
                    pg.mouse.down()
                    pg.wait_for_timeout(60)
                    r.tick(3)
                    g2 = r.probe("()=>({gk:(grab&&grab.kind)||null,same:(grab&&grab.obj===window.__LG),"
                                 "lock:(typeof grabLocked==='function')?grabLocked():'undef'})")
                    M["D_regrab"] = g2
                    chk("V7 强制脱手后**不能再抓握**（真实 pointerdown 抓不到 + grabLocked()===true）",
                        g2["gk"] is None and g2["same"] is False and g2["lock"] is True,
                        "gk=%s same=%s lock=%s（改前：手指按着时终局根本不来）"
                        % (g2["gk"], g2["same"], g2["lock"]))
                    pg.mouse.up()
                    pg.wait_for_timeout(80)
                else:
                    chk("V7 强制脱手后不能再抓握", False, "V6 不成立，V7 无法判定")
        else:
            chk("V6 手指按着也要进终局", False, "前提不成立：没造出活黑洞")
            chk("V7 强制脱手后不能再抓握", False, "同上")
            chk("V8 门控能自动解除", False, "同上")
        pg.mouse.up()
        pg.wait_for_timeout(150)
        r.tick(400)                                  # 让终局自己跑完（fly 段 ~3.5s）
        s3 = r.probe(HOLEST)
        M["D_after_lock"] = s3["lock"]
        r.probe("()=>{clearAll();return 1;}")
        r.tick(6)
        s4 = r.probe(HOLEST)
        # ★★R136：面板**两版初始都收起**（用户拍板「电脑版也默认收起」）⇒ 折叠态下
        #   `#panel .char` 的 rect 在视口上方（y<0），下面用真实鼠标按坐标抓会抓空 ⇒
        #   V8 假红。量之前先把面板展开（夹具前提，不是产品行为）。
        ensure_panel_open(pg)
        dc = r.probe("""()=>{var c=panel.querySelectorAll('.char');
            for(var i=0;i<c.length;i++){var rf=c[i]._letterRef;
              if(rf&&rf.state==='dock'){var q=c[i].getBoundingClientRect();
                return {x:Math.round(q.left+q.width/2),y:Math.round(q.top+q.height/2)};}}
            return null;}""")
        reg = None
        if dc:
            pg.mouse.move(dc["x"], dc["y"])
            pg.wait_for_timeout(70)
            pg.mouse.down()
            pg.wait_for_timeout(70)
            r.tick(2)
            reg = r.probe("()=>(grab&&grab.kind)||null")
            pg.mouse.up()
            pg.wait_for_timeout(80)
        M["D_after_clear_lock"] = s4["lock"]
        M["D_after_clear_regrab"] = reg
        chk("V8 门控**必须能自动解除**（终局跑完 + 清屏后 lock=false，且能重新抓住字符）",
            s3["lock"] is False and s4["lock"] is False and reg == "letter",
            "终局后 lock=%s / 清屏后 lock=%s / 重新抓=%s（防「永久粘住」）"
            % (s3["lock"], s4["lock"], reg))

        # ---------------------------------------------------------- V9
        err = r.errors()
        chk("V9 全程无 pageerror / 无 rig 异常", not r.pageerrors and not err.get("err"),
            "pageerrors=%s rig_err=%s" % (r.pageerrors[:2], err.get("err")))

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-6s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("M <- %s" % json.dumps(M, ensure_ascii=False))
    print("R132_10P_ALL_OK: %s" % (len(nf) == 0))


main()
