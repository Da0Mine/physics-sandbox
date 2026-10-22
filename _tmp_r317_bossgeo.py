# -*- coding: utf-8 -*-
"""_tmp_r317_bossgeo.py —— 量 boss 平台**逐项几何**（"数字高低不平"的硬证据）+ 行/屏边界。

判据（每条都是**可证伪的算式**）：
  · 同一条线上，各 `+` 的水平中线应当**同高**（项是等间隙铺满的，线应当平）；
  · 每一个 `.fracbar`（分数线）在屏幕上的 y 应当**同高**（分数项之间的基准线）；
  · 非分数项（½mv²）与分数项的**分数线基准**是否一致（这就是"高低不平"的来源）。

用法： /d/python3.12.1/python.exe -u _tmp_r317_bossgeo.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&!/frac/.test(String(q.tex))&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  /* 直接进 platform 相位：绕过交互，用产品自己的状态机 */
  BOSS={n:3,ek:Ek,ph:'rise',t:0,live:600};
  BOSS.x0=Ek.x;BOSS.y0=Ek.y;BOSS.x1=Math.round(W/2);BOSS.y1=Math.max(150,Math.round(H*0.22));
  Ek._bossFrozen=true;
  return {found:true,isEk:bossIsEk(Ek)};}"""

MEAS = r"""()=>{
  var B=BOSS;if(!B||!B.rows)return {err:'no rows'};
  var out={ph:B.ph,rows:[]};
  for(var i=0;i<B.rows.length;i++){
    var R=B.rows[i],rr=R.el.getBoundingClientRect();
    var items=[];
    for(var j=0;j<R.items.length;j++){
      var it=R.items[j];
      var b=it.el.getBoundingClientRect();
      var bars=it.el.querySelectorAll('.fracbar');
      var by=null;
      if(bars.length){var br=bars[0].getBoundingClientRect();by=+(br.top+br.height/2).toFixed(2);}
      var plus=it.el.querySelector('.mth');
      var py=null;
      if(plus){var pr=plus.getBoundingClientRect();py=+(pr.top+pr.height/2).toFixed(2);}
      items.push({tex:(it.el.textContent||'').slice(0,16),
                  top:+b.top.toFixed(2),bot:+b.bottom.toFixed(2),
                  mid:+((b.top+b.bottom)/2).toFixed(2),h:+b.height.toFixed(2),
                  barY:by,plusY:py,
                  left:+b.left.toFixed(1),right:+b.right.toFixed(1)});
    }
    out.rows.push({y:+rr.top.toFixed(2),h:+rr.height.toFixed(2),
                   itemsW:+R.itemsW.toFixed(1),gap:+(R.gap||0).toFixed(1),n:items.length,items:items});
  }
  out.W=W;out.H=H;out.chars=(B.chars||[]).length;
  out.totalTerms=B.rows.reduce(function(a,r){return a+r.items.length;},0);
  return out;}"""


def main():
    print("=" * 112)
    print("_tmp_r317_bossgeo —— boss 平台逐项几何（改前）")
    print("=" * 112)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[fix] %s" % r.build(FIX))
        for _ in range(400):
            if pg.evaluate("()=>BOSS?BOSS.ph:null") == "platform":
                break
            r.tick(4)
        pg.wait_for_timeout(1500)      # ★给真实时间：CSS 过渡（.34s）走完再量，排除瞬时位移
        g = pg.evaluate(MEAS)
        if g.get("err"):
            print("量测失败: %s" % g)
            return
        print("视口 %sx%s  相位=%s  总项数=%s  平台字符数=%s"
              % (g["W"], g["H"], g["ph"], g["totalTerms"], g["chars"]))
        for i, R in enumerate(g["rows"]):
            print("\n--- 行%d  行顶 y=%.1f 高=%.1f  项数=%d  Σ项宽=%.1f  间隙 g=%.1f ---"
                  % (i, R["y"], R["h"], R["n"], R["itemsW"], R["gap"]))
            bars = [it["barY"] for it in R["items"] if it["barY"] is not None]
            mids = [it["mid"] for it in R["items"]]
            plusY = [it["plusY"] for it in R["items"] if it["plusY"] is not None]
            for j, it in enumerate(R["items"]):
                print("   #%-2d %-16s mid=%8.2f  h=%6.2f  barY=%8s  plusY=%8s  x=[%7.1f,%7.1f]"
                      % (j, it["tex"], it["mid"], it["h"], it["barY"], it["plusY"],
                         it["left"], it["right"]))
            if bars:
                print("   ⇒ 分数线 y 极差 = %.2f px（同高则应≈0）" % (max(bars) - min(bars)))
            print("   ⇒ 项盒中线极差 = %.2f px" % (max(mids) - min(mids)))
            if plusY:
                print("   ⇒ `+` 中线极差  = %.2f px" % (max(plusY) - min(plusY)))
            x0 = min(it["left"] for it in R["items"])
            x1 = max(it["right"] for it in R["items"])
            print("   ⇒ 项横跨 x=[%.1f, %.1f]（视口宽 %s）" % (x0, x1, g["W"]))
        print("\nTMP_R317_DONE")


main()
