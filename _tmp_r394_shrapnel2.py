# -*- coding: utf-8 -*-
"""_tmp_r394_shrapnel2.py —— 验证碎片动画（修正版：**每个等待都泵 tick**）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig

HTML = sys.argv[1] if len(sys.argv) > 1 else "boss_tune.html"

def snap(pg):
    return pg.evaluate("""()=>{var fr=document.querySelectorAll('.bossfrag:not(.gone)');
      var on=document.querySelectorAll('.bcharg.on').length;
      var st={n:fr.length,on:on,tot:document.querySelectorAll('.bcharg').length,
              ph:(window.BOSS?BOSS.ph:null)};
      if(fr.length){
        var ys=[],rs=[];
        for(var i=0;i<Math.min(fr.length,60);i++){
          ys.push(parseFloat(fr[i].style.top||'0'));
          rs.push(Math.abs(parseFloat(fr[i].style.getPropertyValue('--r')||'0')));}
        st.fragY=[Math.round(Math.min.apply(null,ys)),Math.round(Math.max.apply(null,ys))];
        st.rot=[Math.round(Math.min.apply(null,rs)),Math.round(Math.max.apply(null,rs))];}
      return st;}""")

with Rig(html=HTML, viewport=(1432, 751)) as r:
    pg = r.page
    r.tick(36)                       # 刚进 build ⇒ 触发 shrapnel
    print("shrapnel 前：", snap(pg))
    mid = None
    for k in range(80):                # 碎片飞行中（每帧都泵）
        r.tick(2)
        st = snap(pg)
        if st.get("ph") == "shrapnel" and mid is None and k > 3:
            mid = st
    print("飞行中：", mid)
    pg.screenshot(path="_r394_fly.png")
    for k in range(80):                # 等落定 + 进 build
        r.tick(1)
        st = snap(pg)
        if st.get("ph") == "build":
            break
    landed = st
    print("落定/进 build：", landed)
    pg.screenshot(path="_r394_landed.png")
    for k in range(60):
        r.tick(1)
        if snap(pg).get("ph") == "platform":
            break
    for k in range(30):
        r.tick(1)
    for k in range(120):               # 组装中
        r.tick(1)
    asm = snap(pg)
    print("组装中：", asm)
    pg.screenshot(path="_r394_assemble.png")
    for k in range(300):               # 组装完
        r.tick(1)
        st = snap(pg)
        if st.get("n") == 0 or st.get("ph") in ("platform", "fade"):
            break
    end = snap(pg)
    print("组装完：", end)
    pg.screenshot(path="_r394_done.png")
    ok1 = mid and mid.get("n", 0) > 100
    ok2 = landed.get("fragY") and landed["fragY"][1] >= 560
    ok3 = landed.get("rot") and landed["rot"][0] >= 15
    ok4 = end.get("n", 999) <= 2   # 允许 0~2 个已在淡出但 DOM 未移除的
    print("\n判定：碎片出现 %s / 落到地面 %s / 落定带≥15°倾倒角 %s / 全部吸走 %s"
          % (bool(ok1), bool(ok2), bool(ok3), bool(ok4)))
    print("TMP_R394_DONE")
