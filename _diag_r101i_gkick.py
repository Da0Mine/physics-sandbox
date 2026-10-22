# -*- coding: utf-8 -*-
"""_tmp_diag_r101_gkick.py —— 定位 G 组弹簧夹具在满载下翻分支的根因。

症状（_diag_r101h_devices.py 组 G，第二版窗口）：
  空闲：A 600→537.2、B 460→397.8（弹簧被压缩、把 B 推开 62px）—— 期望
  满载：A 600→609.9、B 460→470.4（**两者同向 +10、d 恒 139.5**）—— 弹簧全程没被压缩
两者都是**稳定分支**（各 3~4/3 次复现），所以不是噪声，是夹具/环境的确定性问题。

本脚本在**同一夹具**上打印：
  ① kick 的**回读**（`setVelocity` 之后 P 的速度是否真的进了 Matter）；
  ② Matter 世界里**所有体**的 (x,y,isStatic,label) —— 看有没有「残留体」在 P 附近把 P 顶开；
  ③ 弹簧的 `cur/len`、锚点世界坐标、`MW.acc`、引擎更新数。

用法：python _tmp_diag_r101_gkick.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite                                    # noqa: E402
from _diag_r101h_devices import SETUP                          # noqa: E402

HTML = "index.html"

DUMP = r"""()=>{
  var E=window.__E,B=window.__B,P=window.__P;
  var wb=(MW&&MW.engine&&MW.engine.world)?MW.engine.world.bodies:[];
  var out=[];
  for(var i=0;i<wb.length;i++){
    var b=wb[i];
    out.push({id:b.id,lab:b.label||'',st:!!b.isStatic,
              x:+b.position.x.toFixed(2),y:+b.position.y.toFixed(2),
              w:(b.bounds?+(b.bounds.max.x-b.bounds.min.x).toFixed(1):null)});
  }
  return {n:wb.length,bodies:out,
          Pv:P?(+( (P.mb.velocity.x||0)*60 ).toFixed(2)):null,
          Bv:B?(+( (B.mb.velocity.x||0)*60 ).toFixed(2)):null,
          Px:P?+P.x.toFixed(2):null,Bx:+B.x.toFixed(2),
          cur:E?+E.cur.toFixed(2):null,len:E?+E.len.toFixed(2):null,
          d:E?+Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y).toFixed(2):null,
          imP:P?+P.mb.inverseMass.toFixed(5):null,iming:!!(P&&P.mb.invInertiaLocked),
          simT:(MW&&MW.engine&&MW.engine.timing)?+MW.engine.timing.timestamp.toFixed(1):null};}"""

KICK = r"""()=>{
  var E=window.__E,B=window.__B;
  var P=mkBoundary([[582,382],[618,382],[618,418],[582,418]],{shape:'poly',closed:true});
  window.__P=P;
  E.anc[0]={B:P};E.e0.x=600;E.e0.y=400;springAnchorOffset(E,0);
  refreshSpringGeom(E);springSyncEnds(E);
  Matter.Sleeping.set(P.mb,false);
  Matter.Body.setVelocity(P.mb,{x:-300/60,y:0});
  return {PvRead:+( (P.mb.velocity.x||0)*60 ).toFixed(2),
          Pxh:+P.mb.positionPrev.x.toFixed(2),Px:+P.mb.position.x.toFixed(2),
          im:+P.mb.inverseMass.toFixed(5)};}"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        print("\n== 1) 先把 D/E/F 三个组跑过的状态复现出来（G 组前面就是它们）==")
        # 只做一件有副作用的事：造一根**杆**（有 Matter 镜像板），看它是否被 SETUP 清掉
        pg.evaluate("()=>{ensureMatter&&ensureMatter();clearAll();"
                    "var r=placeDevice('rod',700,300);window.__ROD=r;return 1;}")
        pg.wait_for_timeout(400)
        pg.evaluate(SETUP, dict(which="spring", ax=None, bx=460, by=400, bh=18,
                                e0=[600, 400], e1=[460, 400], len=140, grav=0))
        print("  SETUP 之后（**还没**造 P）：")
        print("   %s" % pg.evaluate(DUMP))

        k = pg.evaluate(KICK)
        print("\n== 2) kick 后立刻回读 ==")
        print("   %s" % k)
        print("   %s" % pg.evaluate(DUMP))

        pg.wait_for_timeout(600)
        print("\n== 3) 跑 600ms 之后 ==")
        print("   %s" % pg.evaluate(DUMP))
        print("\nDIAG_GKICK_DONE")


if __name__ == "__main__":
    main()
