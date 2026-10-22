import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig
with Rig(html="boss_tune.html", viewport=(1432,751)) as r:
    pg=r.page
    r.tick(36)   # 进 shrapnel
    for k in range(120):  # 走完 shrapnel → 进 build
        r.tick(1)
        ph=pg.evaluate("()=>BOSS?BOSS.ph:null")
        if ph=='build':
            print("进入 build 的那一帧：")
            # 打印前 5 个有碎片字符的 --dx/--dy
            print(pg.evaluate("""()=>{var out=[];
              for(var i=0;i<BOSS.chars.length&&out.length<5;i++){
                var ce=BOSS.chars[i];
                var dx=ce.style.getPropertyValue('--dx');
                var dy=ce.style.getPropertyValue('--dy');
                var on=ce.classList.contains('on');
                out.push({i:i,ch:ce.textContent, dx:dx, dy:dy, on:on});}
              return out;}"""))
            break
    print("TMP_R395_DONE")
