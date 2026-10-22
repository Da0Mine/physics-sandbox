# -*- coding: utf-8 -*-
"""_tmp_r368_tune_check.py —— 验证 boss_tune.html：打开就有 BOSS + 调参面板，且能实时改。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "boss_tune.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_r368_bosstune"

with Rig(html=HTML, viewport=(1400, 900)) as r:
    pg = r.page
    r.tick(90)                                   # 让它自己跑起来（面板是 DOM，不依赖手泵）
    st = pg.evaluate("()=>({ph:(BOSS?BOSS.ph:null),rows:document.querySelectorAll('.bossline').length,"
                     "panel:!!document.getElementById('btune'),"
                     "sliders:(document.getElementById('btune')||{querySelectorAll:function(){return[];}})"
                     ".querySelectorAll('input[type=range]').length,"
                     "ampx:BOSS_AMPX,afx:window.BOSS_FX,amp:BOSS_AMP,afy:window.BOSS_FY,"
                     "err:window.__btuneErr||null})")
    print("初始：", st)
    # 拖「左右振幅」滑块 ⇒ BOSS_AMPX 立刻变、行轨真的动了
    x0 = pg.evaluate("()=>{var e=document.querySelectorAll('#btune input[type=range]')[0];"
                     "e.value=90;e.dispatchEvent(new Event('input',{bubbles:true}));return BOSS_AMPX;}")
    fx0 = pg.evaluate("()=>{var e=document.querySelectorAll('#btune input[type=range]')[1];"
                      "var a=[];for(var i=0;i<8;i++){a.push(document.querySelectorAll('.bossline')[0]"
                      "?document.querySelectorAll('.bossline')[0].style.transform:'');}"
                      "e.value=1.2;e.dispatchEvent(new Event('input',{bubbles:true}));"
                      "return {afx:window.BOSS_FX,ampx:BOSS_AMPX};}")
    print("拖滑块后：左振幅=%s 频率=%s" % (fx0["ampx"], fx0["afx"]))
    t0 = pg.evaluate("()=>{var L=document.querySelectorAll('.bossline')[0];return L?L.style.transform:'';}")
    r.tick(30)
    pg.wait_for_timeout(200)
    t1 = pg.evaluate("()=>{var L=document.querySelectorAll('.bossline')[0];return L?L.style.transform:'';}")
    print("行轨 transform：%s  →  %s  （动了=%s）" % (t0, t1, t0 != t1))
    print("复制片段预览：", (pg.evaluate("()=>window.__btuneOut?window.__btuneOut():''") or "")[:150].replace("\n", " | "))
    pg.screenshot(path=OUT + ".png")
    print("shot ->", OUT + ".png")
    errs = pg.evaluate("()=>(window.__rig&&window.__rig.errs)?window.__rig.errs.slice(0,3):[]")
    print("errs:", errs)
    print("TMP_R368_DONE")
