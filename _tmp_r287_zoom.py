# -*- coding: utf-8 -*-
"""R287 只读诊断：放大截取 rise/shake 交界处的「黑方块」，并逐帧追它的来源。

★已知（R286 实测）：
  · Ek 的字形是**独立 DOM 元素**（m/v/²/2，disp=block），
    而**分数线是 canvas 画的**（`render()` 里 `B.frac && B.st.bar` 分支），
    `Ek.el.querySelectorAll('.mfrac')` == 0 ⇒ Ek **不是** DOM 分数结构。
  · rise 途中 canvas 墨水 = 一条 102px 宽 1px 高的线（就是那条分数线）。
  · rise 结束（ph=shake t=0）墨水塌成 **14x12 的块，中心 (699,198) == Ek 质心 (700,198)**。
  ⇒ 假设：那个块是**画在质心上的某个标记**（中心 tick / slot 标记 / orb 核）。
    本脚本逐帧量「墨水 bbox 的宽高 + 数量」，并放大截图定位。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r287")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)

FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null,name='';
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&!/frac/.test(String(q.tex))&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;name=String(q.name);break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true,preset:name,isEk:bossIsEk(Ek)};
}"""


def light_on(pg):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate(
        """()=>{var it=document.querySelector('#menu [data-act="param"]');
             if(!it||it.classList.contains('hide'))return null;
             var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return False
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate(
        """()=>{for(var i=0;i<paramRows.length;i++){
             if(paramRows[i].spec.key==='vsize'){
               var r=paramRows[i].nu.getBoundingClientRect();
               return [r.x+r.width/2,r.y+r.height/2];}}
           return null;}""")
    if not n:
        return False
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return True


def close_panel(pg):
    pg.mouse.click(420, 800)
    pg.wait_for_timeout(160)


def drop_v(pg, tx, ty):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + tx) / 2, (c[1] + ty) / 2, steps=16)
    pg.mouse.move(tx, ty, steps=16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(140)
    return True


# 逐帧：墨水 bbox + 宽高 + 像素数（按连通块粗聚类：这里只取整体 bbox + 行/列投影）
JF = r"""()=>{
  var cvs=document.getElementById('cv');
  var r2=cvs.getBoundingClientRect();
  var ctx=cvs.getContext('2d'),Wc=cvs.width,Hc=cvs.height;
  var img;try{img=ctx.getImageData(0,0,Wc,Hc).data;}catch(e){return null;}
  var minx=1e9,miny=1e9,maxx=-1,maxy=-1,n=0;
  /* 行/列投影，用来区分「一条线」vs「一个块」 */
  var rows={},cols={};
  for(var y=0;y<Hc;y++){
    for(var x=0;x<Wc;x++){
      var o=(y*Wc+x)*4;
      if(img[o+3]>200&&img[o]<60&&img[o+1]<60&&img[o+2]<60){
        n++;if(x<minx)minx=x;if(x>maxx)maxx=x;
        if(y<miny)miny=y;if(y>maxy)maxy=y;
        rows[y]=(rows[y]||0)+1;cols[x]=(cols[x]||0)+1;}}}
  var Ek=window.__Ek;
  return {ph:BOSS?BOSS.ph:null,tt:BOSS?+BOSS.t.toFixed(3):null,
          pop:+(Ek.pop||0).toFixed(3),
          ek:(Ek?[+Ek.x.toFixed(1),+Ek.y.toFixed(1)]:null),
          EkSc:Ek?Ek.sc:null,
          ink:{n:n,bbox:(n?[minx,miny,maxx,maxy]:null),
               w:(n?maxx-minx+1:0),h:(n?maxy-miny+1:0)},
          rowspan:(n?Object.keys(rows).length:0),
          colspan:(n?Object.keys(cols).length:0),
          frac:!!(Ek&&Ek.frac), hasBar:!!(Ek&&Ek.st&&Ek.st.bar&&!Ek.st.bar.dead),
          barW:Ek&&Ek.st&&Ek.st.bar?+Ek.st.bar.w.toFixed(1):null,
          orbK:Ek&&Ek.orb?+(Ek.orb.k||0).toFixed(3):null};}"""

print("=" * 92)
print("R287 逐帧追「黑方块」")
print("=" * 92)

with Rig(html=HTML, viewport=(1400, 900), headless=True) as r:
    pg = r.page
    r.build(FIX_EK)
    light_on(pg)
    close_panel(pg)
    for n in (1, 2, 3):
        p = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
        drop_v(pg, p[0], p[1])
        r.tick(12)
    r.tick(30)

    print("\n 帧   ph      t      pop   Ek(x,y)          sc   ink(n)   bbox                 w×h   行 列 frac bar")
    rows_n = 0
    for i in range(0, 220):
        s = r.probe(JF)
        if not s:
            break
        if s["ph"] != "rise":
            break
        if i % 6 == 0 or i >= 76:
            print(" %3d  %-6s %-6s %-5s %-16s %-4s %-8s %-20s %-5s %-2d %-2d %-4s %s"
                  % (i, s["ph"], s["tt"], s["pop"],
                     "%s,%s" % (s["ek"][0], s["ek"][1]), s["EkSc"],
                     s["ink"]["n"], s["ink"]["bbox"],
                     "%dx%d" % (s["ink"]["w"], s["ink"]["h"]),
                     s["rowspan"], s["colspan"], s["frac"], s["barW"]))
        r.tick(1)

    print("\n  ---- rise 结束后的 shake 前 20 帧 ----")
    for i in range(20):
        s = r.probe(JF)
        if not s:
            break
        print(" +%-3d %-6s %-6s %-5s %-16s %-4s %-8s %-20s %-5s %-2d %-2d %-4s %s"
              % (i, s["ph"], s["tt"], s["pop"],
                 "%s,%s" % (s["ek"][0], s["ek"][1]), s["EkSc"],
                 s["ink"]["n"], s["ink"]["bbox"],
                 "%dx%d" % (s["ink"]["w"], s["ink"]["h"]),
                 s["rowspan"], s["colspan"], s["frac"], s["barW"]))
        if i == 0:
            pg.screenshot(path=os.path.join(SHOT, "z0_shake0.png"),
                          clip={"x": 600, "y": 140, "width": 220, "height": 130})
        r.tick(1)

    print("\n[errors] %s" % r.errors())
print("\n放大截图: %s" % SHOT)
