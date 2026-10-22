# -*- coding: utf-8 -*-
"""诊断：形状调节模式下，**鼠标还能不能把物体拖走**（用户："那个弧没有固定"）。

第一支 `_diag_r143o_arcfix.py` 已证明：进编辑态后**所有**形状的 Matter 体都是 `isStatic=true`、
纯跑物理 2s 位移 = 0。⇒ "没固定"只能是指**鼠标能拖走**（拖拽是显式 setPosition，会盖过 static）。

本支做法（真鼠标）：
  ① 建形状 → `wEnterEdit(B,true)`；
  ② 取「包围盒当前可见手柄」（`#wres` 矩形中心）∪「弧两端的黄点手柄」∪「凹槽角手柄」；
  ③ 在 `B` 的墨线上找一个**离所有手柄最远**的点当按下点（保证不会误按到手柄）；
  ④ 按下 → 横拖 150px → 松手；
  ⑤ 量 `dxy`（质心位移）与 `grab.kind`（'body' = 真的抓到了体）。
末行：`R143O_ARCDRAG_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var sh=cfg.shape;
  var r=shapeDefault(sh,700,380);
  var closed=(r.shape!=='arc')&&!r.open;
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:closed,ell:r.ell,arcs:r.arcs});
  if(!B)return {err:'no-body '+sh};
  B.__id=sh;window.__B=B;paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  if(typeof refreshHover==='function')refreshHover();
  if(typeof updateWRes==='function')updateWRes();
  /* 手柄位置集合（画布 CSS 坐标）*/
  var hs=[];
  var we=document.getElementById('wres');
  if(we&&!we.classList.contains('hide')){
    var q=we.getBoundingClientRect();
    var cv0=document.getElementById('cv').getBoundingClientRect();
    hs.push([q.left+q.width/2-cv0.left, q.top+q.height/2-cv0.top]);
  }
  if(B.ell&&typeof arcEndWorld==='function'){
    for(var k2=0;k2<2;k2++){var p2=arcEndWorld(B,k2);hs.push([p2.x,p2.y]);}
  }
  /* 墨线采样点（世界）*/
  var ink=[];
  if(B.pts){
    for(var i3=0;i3<B.pts.length;i3++){
      var w3=wWorldOf(B,B.pts[i3][0],B.pts[i3][1]);ink.push([w3.x,w3.y]);
    }
  }
  var best=null,bd=-1;
  for(var i4=0;i4<ink.length;i4++){
    var mn=1e9;
    for(var j4=0;j4<hs.length;j4++){
      var d4=Math.hypot(ink[i4][0]-hs[j4][0],ink[i4][1]-hs[j4][1]);
      if(d4<mn)mn=d4;
    }
    if(mn>bd){bd=mn;best=ink[i4];}
  }
  TIME_SCALE=1;
  return {ok:true,shape:sh,wshape:B.wshape,handles:hs,press:best,distToHandle:bd,
          pt:best, x:B.x,y:B.y,th:B.th||0};
}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("  %-9s %-9s %-14s %-9s %-11s %s" %
              ("shape", "按下点离手柄", "按下点", "抓到的", "拖动后位移", "结论"))
        for sh in ["rect", "circle", "tri", "tub", "trough", "arc"]:
            st = pg.evaluate(SETUP, {"shape": sh})
            if st.get("err"):
                print("  %-9s 夹具失败：%s" % (sh, st["err"]))
                continue
            px, py = st["press"]
            pg.mouse.move(200, 700)
            pg.wait_for_timeout(80)
            pg.mouse.move(px, py)
            pg.wait_for_timeout(80)
            pg.mouse.down()
            pg.wait_for_timeout(60)
            gk = pg.evaluate("()=>({k:(grab&&grab.kind)||null, ink:!!(grab&&grab.ink)})")
            for k in range(1, 11):
                pg.mouse.move(px + 15 * k, py)
                pg.wait_for_timeout(20)
            pg.wait_for_timeout(60)
            r = pg.evaluate("()=>{var B=window.__B;return {x:B.x,y:B.y};}")
            pg.mouse.up()
            pg.wait_for_timeout(80)
            dxy = math.hypot(r["x"] - st["x"], r["y"] - st["y"])
            verdict = "**被拖走了**" if (dxy > 3 and gk["k"] == "body") else "拖不动（钉住）"
            print("  %-9s %-9s (%-5.0f,%-5.0f) %-14s %-9s %s"
                  % (sh, ("%.0fpx" % st["distToHandle"]), px, py, gk["k"], ("%.1fpx" % dxy), verdict))
        print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143O_ARCDRAG_MEASURED: True")


if __name__ == "__main__":
    main()
