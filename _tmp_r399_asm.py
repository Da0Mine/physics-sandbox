import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig
with Rig(html="boss_tune.html", viewport=(1432,751)) as r:
    pg=r.page
    r.tick(36)
    for k in range(120): r.tick(2)  # shrapnel
    for k in range(60): r.tick(1)   # early assemble
    pg.screenshot(path="_r399_asm_early.png")
    st=pg.evaluate("()=>({ph:BOSS.ph,n:document.querySelectorAll('.bossfrag:not(.gone)').length,on:document.querySelectorAll('.bcharg.on').length})")
    print("组装早期:", st)
    for k in range(180): r.tick(1)  # mid assemble
    pg.screenshot(path="_r399_asm_mid.png")
    st=pg.evaluate("()=>({ph:BOSS.ph,n:document.querySelectorAll('.bossfrag:not(.gone)').length,on:document.querySelectorAll('.bcharg.on').length})")
    print("组装中期:", st)
    print("TMP_R399_DONE")
