# -*- coding: utf-8 -*-
"""_diag_r366_bossamp.py —— R132-9t/u 守卫：BOSS 振幅输入框 + 前两次弹开冒 Error。

## 用户原话（2026-10-02 晚）
1. 「这个 boss 左右的振幅还是太小，你告诉我现在他的随机振幅范围是多少，
   然后**给我输入框**，我来输入我要的范围」
2. 「那个调成光速的 v 放到 mv²/2 上不是也会被弹开两次吗，**前两次弹开时也要冒出 error**」

## 判据
  A1 设置面板里有两个 number 输入框 `#bossAmpX`（左右）/`#bossAmpY`（上下），
     且初值 == 当前生效值（`BOSS_AMPX` / `BOSS_AMP`）
  A2 写值 + 触发面板的 click 处理器 ⇒ `BOSS_AMPX/BOSS_AMP` **立刻**变、localStorage 落盘
  A3 `BOSS_PAD_X` 自动跟着抬（否则晃动会让行盒露边，R132-9f 的原约束）
  A4 刷新后仍生效（localStorage 覆盖默认值）
  E1 光速 v **第 1 次**落到 ½mv² 上 ⇒ 落点冒出 `Error`（`window.__errTipN` 增量 ≥1，文案恰好 `Error`）
  E2 **第 2 次**同样冒 Error
  E3 **第 3 次**（融合成功）**不**冒 Error
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&q.mem[0]===HALF&&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}}
  if(!ps)return {found:false};
  window.__Ek=spawnWhole(ps,700,420);
  return {found:true,isEk:bossIsEk(window.__Ek)};}"""


def light_on(pg):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(200)
    p = pg.evaluate("""()=>{var it=document.querySelector('#menu [data-act="param"]');
        if(!it||it.classList.contains('hide'))return null;
        var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return False
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate("""()=>{for(var i=0;i<paramRows.length;i++){
        if(paramRows[i].spec.key==='vsize'){var r=paramRows[i].nu.getBoundingClientRect();
        return [r.x+r.width/2,r.y+r.height/2];}} return null;}""")
    if not n:
        return False
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return bool(pg.evaluate("()=>!!(vO&&vO.vLight)"))


def drop_light_v(pg, r):
    p2 = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
    c = dock_center(pg, "v")
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + p2[0]) / 2, (c[1] + p2[1]) / 2, steps=16)
    pg.mouse.move(p2[0], p2[1], steps=16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(160)
    r.tick(6)
    return pg.evaluate("()=>({ph:BOSS?BOSS.ph:null,n:BOSS?BOSS.n:0,err:window.__errTipN||0})")


def main():
    print("=" * 100)
    print("_diag_r366_bossamp —— R132-9t/u：BOSS 振幅输入框 + 前两次弹开冒 Error")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX_EK))
        cur = pg.evaluate("()=>({ax:BOSS_AMPX,ay:BOSS_AMP,pad:BOSS_PAD_X})")
        print("  当前生效：左右 ±%.0fpx、上下 ±%.0fpx（BOSS_PAD_X=%.0f）" % (cur["ax"], cur["ay"], cur["pad"]))
        # 打开设置面板
        pg.evaluate("()=>{try{localStorage.removeItem('sandbox_boss_ampx');"
                    "localStorage.removeItem('sandbox_boss_ampy');}catch(e){}}")
        pg.evaluate("()=>{openSettings();return 1;}")
        pg.wait_for_timeout(200)
        info = pg.evaluate(
            "()=>{var ax=document.getElementById('bossAmpX'),ay=document.getElementById('bossAmpY');"
            "return {has:!!(ax&&ay),type:(ax&&ax.type),"
            "vx:ax?ax.value:null,vy:ay?ay.value:null};}")
        chk("A1 设置面板里有 `#bossAmpX`（左右）/`#bossAmpY`（上下）两个 number 输入框，初值=当前生效值",
            info["has"] and info["type"] == "number"
            and abs(float(info["vx"]) - cur["ax"]) < 0.51 and abs(float(info["vy"]) - cur["ay"]) < 0.51,
            "实测 %s" % info)
        # A2 写值 → 立刻生效 + 落盘
        pg.evaluate("()=>{var ax=document.getElementById('bossAmpX');ax.value='88';"
                    "ax.dispatchEvent(new MouseEvent('click',{bubbles:true}));return 1;}")
        pg.wait_for_timeout(120)
        after = pg.evaluate("()=>({ax:BOSS_AMPX,ay:BOSS_AMP,pad:BOSS_PAD_X,"
                            "ls:(function(){try{return localStorage.getItem('sandbox_boss_ampx');}catch(e){return null;}})()})")
        chk("A2 写 88 ⇒ `BOSS_AMPX` 立刻变 + localStorage 落盘",
            abs(after["ax"] - 88) < 0.01 and after["ls"] == "88",
            "BOSS_AMPX=%s  localStorage=%s" % (after["ax"], after["ls"]))
        chk("A3 `BOSS_PAD_X` 自动跟着抬（防晃动露边）",
            after["pad"] > after["ax"], "PAD_X=%.0f > AMPX=%.0f" % (after["pad"], after["ax"]))
        pg.evaluate("()=>{document.getElementById('bossAmpY').value='40';"
                    "document.getElementById('bossAmpY').dispatchEvent(new MouseEvent('click',{bubbles:true}));return 1;}")
        pg.wait_for_timeout(100)
        ay2 = pg.evaluate("()=>BOSS_AMP")
        chk("A2b 上下振幅输入框同样生效", abs(ay2 - 40) < 0.01, "BOSS_AMP=%s" % ay2)
        pg.evaluate("()=>{closeSettings&&closeSettings();return 1;}")
        r.reload()
        pg = r.page
        st2 = pg.evaluate("()=>({ax:BOSS_AMPX,ay:BOSS_AMP})")
        chk("A4 刷新后仍生效（localStorage 覆盖默认值）",
            abs(st2["ax"] - 88) < 0.01 and abs(st2["ay"] - 40) < 0.01,
            "BOSS_AMPX=%s  BOSS_AMP=%s" % (st2["ax"], st2["ay"]))
        # 复位，别影响后面的 BOSS 流程
        pg.evaluate("()=>{try{localStorage.removeItem('sandbox_boss_ampx');"
                    "localStorage.removeItem('sandbox_boss_ampy');}catch(e){}return 1;}")
        r.reload()
        pg = r.page
        # ---- E1/E2/E3 ----
        print("[setup] %s" % r.build(FIX_EK))
        chk_l = light_on(pg)
        pg.mouse.click(420, 800)
        pg.wait_for_timeout(160)
        if not chk_l:
            chk("E* 光速 v 链路可用（BOSS 触发前提）", False, "未能把面板 v 调成光速态")
        else:
            pg.evaluate("()=>{window.__errTipN=0;return 1;}")
            s1 = drop_light_v(pg, r)
            chk("E1 第 1 次被弹开 ⇒ 落点冒出 `Error`（errTip 计数 0→%d）" % s1["err"],
                s1["err"] >= 1 and s1["n"] == 1 and s1["ph"] != "platform",
                "BOSS.n=%s ph=%s" % (s1["n"], s1["ph"]))
            s2 = drop_light_v(pg, r)
            chk("E2 第 2 次被弹开 ⇒ 也冒出 `Error`（计数 %d）" % s2["err"],
                s2["err"] > s1["err"] and s2["n"] == 2, "BOSS.n=%s" % s2["n"])
            s3 = drop_light_v(pg, r)
            chk("E3 第 3 次（融合）⇒ **不**冒 Error（计数应停在第 2 次的值 %d）" % s2["err"],
                s3["err"] == s2["err"], "计数=%s  ph=%s" % (s3["err"], s3["ph"]))
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R366_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R366_DONE")


main()
