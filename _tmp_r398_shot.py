import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig
with Rig(html="boss_tune.html", viewport=(1432,751)) as r:
    pg=r.page
    r.tick(36)
    for k in range(80):
        r.tick(2)
    pg.screenshot(path="_r398_fly.png")
    print("飞行截图:", pg.evaluate("()=>({ph:BOSS?BOSS.ph:null,n:document.querySelectorAll('.bossfrag:not(.gone)').length,on:document.querySelectorAll('.bcharg.on').length})"))
    for k in range(120):
        r.tick(1)
    pg.screenshot(path="_r398_build.png")
    print("组装中:", pg.evaluate("()=>({ph:BOSS?BOSS.ph:null,n:document.querySelectorAll('.bossfrag:not(.gone)').length,on:document.querySelectorAll('.bcharg.on').length})"))
    print("TMP_R398_DONE")
