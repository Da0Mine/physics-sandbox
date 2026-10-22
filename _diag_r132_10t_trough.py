# -*- coding: utf-8 -*-
"""_diag_r132_10t_trough.py —— R132-10t 取证：`shapeOutline('trough')` 在极窄包围盒下
弧半径变负 ⇒ 渲染 `ctx.arc(...,负半径,...)` 抛 `IndexSizeError`，那一帧画不完。

## 来源
GitHub `shiheishan/physics-sandbox` PR#6 最后一个 commit
`7d71674b fix: 拖出很小的半凹槽时弧半径为负导致绘制异常`（作者自己写的 bug 说明）。
本探针独立复核它到底是不是真 bug、在当前 `index.html` 上还成不成立。

## 机理（读源码）
  index.html L14975 `var t5=Math.max(12,wT-hT),R5=Math.min(hT,wT-t5);`
  包围盒宽 `wT=bx-ax < 12` ⇒ `t5=12` ⇒ `wT-t5<0` ⇒ `R5=min(hT,负数)=负数`；
  该值经 L14886 附近 `r:R5` 存进 `B.arcs[i].r`，渲染在 `traceWPath` L17657
  `c.arc(acx,acy,A.r,a0,a1,ccw)` 以负半径调用 ⇒ canvas 抛 IndexSizeError。
  ★对照：**同一个文件里的 `tub`（全凹槽）L15024 已经写了 `Math.max(2,…)`** ⇒ trough 是漏网。

## 只读取证，不改产品
"""
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 真实 UI 路径：与 L17505 `toolTap('shape:'+sh,'shape',function(){TOOL.shape=sh;})` 同款
ARM = """()=>{
  toolTap('shape:trough','shape',function(){TOOL.shape='trough';});
  return {mode:TOOL.mode,shape:TOOL.shape};
}"""

# 纯函数读数：对给定包围盒直接算 R5（不经 UI）
def r5(x0, y0, x1, y1):
    return ("()=>{var o=shapeOutline('trough',%d,%d,%d,%d);"
            "return {r:o.arcs[0].r,npts:o.pts.length,"
            " minx:Math.min.apply(null,o.pts.map(function(p){return p[0];})),"
            " maxx:Math.max.apply(null,o.pts.map(function(p){return p[0];}))};}" % (x0, y0, x1, y1))

LASTW = """()=>{var B=null;
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(b&&!b.dead&&b.kind==='W'){B=b;break;}}
  if(!B)return {none:true,nbody:bodies.length};
  return {none:false,ws:B.wshape,hw:Math.round(B.hw*100)/100,hh:Math.round(B.hh*100)/100,
          arcs:(B.arcs||[]).map(function(a){return {r:Math.round(a.r*1000)/1000,
            i0:a.i0,i1:a.i1};}),
          arcsL:(B.arcsL||[]).length, npt:(B.pts||[]).length};}"""


def main():
    print("== _diag_r132_10t_trough  html=%s ==" % HTML)
    with Rig(HTML, viewport=(1400, 900)) as r:
        # ---- Q1 纯函数：各种宽度的 R5
        print("\n-- Q1 shapeOutline('trough') 的弧半径 vs 包围盒宽 --")
        rows = []
        for w in (4, 8, 11, 12, 13, 40, 140):
            d = r.probe(r5(300, 200, 300 + w, 400))
            rows.append((w, d))
            print("   wT=%-4d  R5=%-10s  pts=%-4d  bboxX=[%.1f, %.1f]"
                  % (w, d["r"], d["npts"], d["minx"], d["maxx"]))
        neg = [w for w, d in rows if d["r"] < 0]
        print("   ⇒ R5<0 的宽度：%s" % (neg if neg else "无"))

        # ---- Q2 真实用户路径：真鼠标拖一个极窄的半凹槽，然后看渲染是否抛异常
        print("\n-- Q2 真鼠标拖出 5px 宽的半凹槽 ⇒ 渲染 --")
        arm = r.build(ARM)
        print("   arm = %s" % json.dumps(arm, ensure_ascii=False))
        r.tick(2)
        err_before = list(r.pageerrors)
        pg = r.page
        # 在画布中部竖直方向拖：x 只动 5px（触发 wT<12）
        pg.mouse.move(400, 250)
        pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(400 + 5 * i / 8.0, 250 + 190 * i / 8.0)
            pg.wait_for_timeout(16)
        pg.mouse.up()
        pg.wait_for_timeout(120)
        r.tick(4)
        last = r.probe(LASTW)
        print("   落体 = %s" % json.dumps(last, ensure_ascii=False))
        newerr = [e for e in r.pageerrors if e not in err_before]
        print("   新增 pageerror(%d) = %s" % (len(newerr), json.dumps(newerr[:3], ensure_ascii=False)))
        gerr = r.errors()
        print("   rig err = %s" % json.dumps(gerr.get("err"), ensure_ascii=False))

        # ---- Q3 负半径下渲染到底会不会抛（直接调 traceWPath 的等价路径）
        print("\n-- Q3 负半径直接喂 canvas --")
        d3 = r.probe("""()=>{
          var c=cv.getContext('2d');
          var out={};
          try{c.beginPath();c.arc(100,100,-7,0,Math.PI/2,false);out.neg='no-throw';}
          catch(e){out.neg=e.name+': '+e.message;}
          try{c.beginPath();c.arc(100,100,0,0,Math.PI/2,false);out.zero='no-throw';}
          catch(e){out.zero=e.name+': '+e.message;}
          try{c.beginPath();c.arc(100,100,2,0,Math.PI/2,false);out.two='no-throw';}
          catch(e){out.two=e.name+': '+e.message;}
          return out;}""")
        print("   canvas 行为 = %s" % json.dumps(d3, ensure_ascii=False))

    print("\n== DONE ==")


main()
