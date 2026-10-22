# -*- coding: utf-8 -*-
"""z-order（`1791077178901`）复测：两种创建序各建一次，读 bodies 数组序 = 绘制序。

用户期望（原话）：「将方块悬挂于弹簧下时其上下顺序应为 墙体→弹簧→方块」。
render() 的实体循环是 `for(var i=0;i<bodies.length;i++)` ⇒ **数组序 = 绘制序，后者画在上面**。
★上一版我自己把创建序写成「墙→块→弹簧」⇒ 量出的序当然反了 —— **先审量尺**。
"""
import json, sys
sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig

BUILD = r"""(order)=>{
  clearAll();
  var out={};
  function mkR(x0,y0,x1,y1){ return mkBoundary(shapeOutline('rect',x0,y0,x1,y1).pts,{shape:'rect',closed:true}); }
  var wall,blk,sp,gap;
  if(order==='wall_spring_block'){
    wall=mkR(440,180,560,212);
    sp=makeSpring(500,212,500,540);
    blk=mkR(440,540,560,660);
  }else{
    wall=mkR(440,180,560,212);
    blk=mkR(440,540,560,660);
    sp=makeSpring(500,212,500,540);
  }
  if(sp){ sp.anc[0]=wall; sp.anc[1]=blk; refreshSpringGeom(sp); }
  window.__W=wall;window.__K=blk;window.__S=sp;
  return {wallIdx:bodies.indexOf(wall), springIdx:bodies.indexOf(sp), blockIdx:bodies.indexOf(blk),
          order:bodies.map(function(b,i){return i+':'+(b.kind||'?');}).join(' '),
          n:bodies.length};
}"""

with Rig(html="index.html", viewport=(1400,900)) as r:
    r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
    for order in ("wall_spring_block", "wall_block_spring"):
        print("[%s]" % order, json.dumps(r.probe(BUILD, order), ensure_ascii=False))
        r.tick(30)
        print("   +30帧  ", json.dumps(r.probe("""()=>{
          function r2(x){return (typeof x==='number'&&isFinite(x))?Math.round(x):null;}
          return {order:bodies.map(function(b,i){return i+':'+(b.kind||'?');}).join(' '),
                  wallIdx:bodies.indexOf(window.__W), springIdx:bodies.indexOf(window.__S),
                  blockIdx:bodies.indexOf(window.__K),
                  springAnc:(window.__S&&window.__S.anc)?[!!window.__S.anc[0],!!window.__S.anc[1]]:null,
                  wallY:r2(window.__W&&window.__W.y), blkY:r2(window.__K&&window.__K.y)};}"""),
              ensure_ascii=False))
    print("pageerrors =", [e for e in r.pageerrors if "ResizeObserver" not in e][:4])
print("ZORDER_PROBE_DONE")
