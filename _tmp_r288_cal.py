# -*- coding: utf-8 -*-
"""A27/A28 阈值标定（先量后改）：在**改前（R132-4）**与**改后（当前）**两个版本上
分别量「爆发脉冲期间」的：
  · 首帧 |分数线 ink 宽 − 字形 ink 宽|
  · 分数线 ink 宽跨度 / 字形 ink 宽跨度
  · 字形并集长宽比的极差

跑法：
  python _tmp_r288_cal.py backups/index_2026-10-01_R132-4_post_portal.html   # 改前（应红）
  python _tmp_r288_cal.py index.html                                         # 改后（应绿）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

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


JT = r"""()=>{
  var cvs=document.getElementById('cv');
  var ctx=cvs.getContext('2d'),Wc=cvs.width,Hc=cvs.height;
  var img;try{img=ctx.getImageData(0,0,Wc,Hc).data;}catch(e){return null;}
  var minx=1e9,maxx=-1,n=0;
  for(var y=0;y<Hc;y+=2){
    for(var x=0;x<Wc;x+=2){
      var o=(y*Wc+x)*4;
      if(img[o+3]>200&&img[o]<60&&img[o+1]<60&&img[o+2]<60){
        n++;if(x<minx)minx=x;if(x>maxx)maxx=x;}}}
  var Ek=window.__Ek,g0=1e9,g1=-1,gh=0,gt=1e9,gb=-1;
  for(var i=0;i<(Ek?Ek.glyphs.length:0);i++){
    var g=Ek.glyphs[i];
    if(!g||g.dead||!g.el)continue;
    if(g.el.style.display==='none')continue;
    var rr=g.el.getBoundingClientRect();
    if(rr.width<0.05)continue;
    if(rr.left<g0)g0=rr.left;if(rr.right>g1)g1=rr.right;
    if(rr.top<gt)gt=rr.top;if(rr.bottom>gb)gb=rr.bottom;
  }
  return {ph:BOSS?BOSS.ph:null,pop:+(Ek?Ek.pop||0:0).toFixed(3),
          inkW:(n?maxx-minx+1:0),inkN:n,
          glyW:(g1>g0?g1-g0:-1),glyH:(gb>gt?gb-gt:-1)};}"""

with Rig(html=HTML, viewport=(1400, 900), headless=True) as r:
    pg = r.page
    r.build(FIX_EK)
    light_on(pg)
    close_panel(pg)
    for _ in range(3):
        p3 = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
        drop_v(pg, p3[0], p3[1])
        r.tick(12)
    r.tick(30)
    for _ in range(300):
        s = r.probe("()=>BOSS?BOSS.ph:null")
        if s != "rise":
            break
        r.tick(1)
    tr = []
    for _ in range(24):
        s = r.probe(JT)
        if not s or s["ph"] != "shake":
            break
        tr.append(s)
        r.tick(1)

print("=" * 100)
print("A27/A28 标定：%s" % HTML)
print("=" * 100)
print("\n 帧  pop   分数线inkW  字形inkW  |Δ|    字形inkH  长宽比")
for i, q in enumerate(tr):
    ar = (q["glyW"] / q["glyH"]) if q["glyH"] and q["glyH"] > 2 else -1
    print(" %2d %.3f  %-10s %-8s %-6s %-8s %.3f"
          % (i, q["pop"], q["inkW"], q["glyW"],
             abs(q["inkW"] - q["glyW"]), q["glyH"], ar))

wid = [q["inkW"] for q in tr if q["inkW"] > 0]
gly = [q["glyW"] for q in tr if q["glyW"] > 1]
ars = [q["glyW"] / q["glyH"] for q in tr if q["glyH"] and q["glyH"] > 2]
print("\n首帧 |Δ|      = %.1f px" % (abs(wid[0] - gly[0]) if wid and gly else -1))
print("分数线宽域跨度 = %d   (%s..%s)" % (max(wid) - min(wid), min(wid), max(wid)) if wid else "n/a")
print("字形宽域跨度   = %d   (%s..%s)" % (max(gly) - min(gly), min(gly), max(gly)) if gly else "n/a")
print("长宽比极差     = %.3f  (min %.3f max %.3f)" % (
    max(ars) - min(ars), min(ars), max(ars)) if ars else "n/a")
