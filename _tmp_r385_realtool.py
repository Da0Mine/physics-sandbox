# -*- coding: utf-8 -*-
"""_tmp_r385_realtool.py —— 用**真实形状工具**画矩形/圆形/三角形，再丢 q（端到端）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center
from _rig import Rig

SHAPES = [("rect", "矩形"), ("circle", "圆形"), ("tri", "三角形"), ("ring", "圆轨")]

def clear(pg):
    pg.evaluate("""()=>{for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
      for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
      TIME_SCALE=1;ensureMatter();return 1;}""")

def draw(pg, r, shape):
    """点形状按钮 → 在画布上拖出一个框。"""
    # ★形状按钮在「预设物体」下拉里，默认隐藏 ⇒ 先展开再点
    pg.evaluate("""()=>{var t=null;var bs=document.querySelectorAll('.tbtn');
      for(var i=0;i<bs.length;i++)if((bs[i].title||'').indexOf('预设物体')>=0)t=bs[i];
      if(t)t.click();return 1;}""")
    pg.wait_for_timeout(260)
    b = pg.evaluate("""(sh)=>{var el=document.querySelector('.tbtn[data-shape="'+sh+'"]');
      if(!el)return null;var q=el.getBoundingClientRect();
      if(q.width<2)return null;
      return [q.x+q.width/2,q.y+q.height/2];}""", shape)
    if not b:
        return {"err": "no visible button " + shape}
    pg.mouse.click(b[0], b[1]); pg.wait_for_timeout(220)
    pg.mouse.move(480, 330); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move(700, 480, steps=16); pg.wait_for_timeout(80)
    pg.mouse.up(); pg.wait_for_timeout(250); r.tick(6)
    return pg.evaluate("""()=>{var B=null;for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='W')B=bodies[i];
      return B?{wshape:B.wshape,cl:B.closed,cx:+B.x.toFixed(1),cy:+B.y.toFixed(1)}:null;}""")

with Rig(html=sys.argv[1] if len(sys.argv)>1 else "index.html", viewport=(1400,900)) as r:
    pg = r.page
    pg.evaluate("()=>1")
    print("="*88)
    print("_tmp_r385_realtool —— 真实形状工具画的器件 + 丢 q")
    print("="*88)
    for sh, cn in SHAPES:
        clear(pg)
        info = draw(pg, r, sh)
        if not info:
            print("  %-4s 没画出来" % cn); continue
        c = dock_center(pg, "q")
        pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60)
        pg.mouse.move((c[0]+info["cx"])/2, (c[1]+info["cy"])/2, steps=14)
        pg.mouse.move(info["cx"], info["cy"], steps=14); pg.wait_for_timeout(90)
        pg.mouse.up(); pg.wait_for_timeout(260); r.tick(12)
        st = pg.evaluate("()=>{var B=null;for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='W')B=bodies[i];"
                         "return {charge:(B&&B.charge!==undefined)?B.charge:'undef',"
                         "kinds:bodies.map(function(b){return b.kind;}).join(',')};}")
        ok = st["charge"] != "undef"
        print("  %-4s wshape=%-7s ⇒ charge=%-6s 物体=[%s]  ⇒ %s"
              % (cn, info["wshape"], st["charge"], st["kinds"],
                 "可赋电荷 ✔" if ok else "不可赋"))
    print("TMP_R385_DONE")
