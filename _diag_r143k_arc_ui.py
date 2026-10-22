# -*- coding: utf-8 -*-
"""诊断（不入册）：弧半径手柄的**目视**截图（判据全绿挡不住「换行/归属」这类画面级错误）。

用户逐字（2026-10-15 第五批）：
> 「鼠标放到弧上要能显示**拖动调节半径的按钮**（**除了端点处**，哪里是调节角度的）」

拍三张（各自裁到弧附近，便于放大看手柄有没有压在墨迹上、有没有和黄色端点圆点重叠）：
  S1 悬停**弧身中点**   —— 期望：金色 `.wres` 圆点压在弧线上；两个黄点 `.arknob` 在两端
  S2 悬停**端点**       —— 期望：只有黄点，**没有**金点
  S3 悬停**过渡带**(距端点 30px) —— 期望：金点 + 两个黄点，彼此不相交

末行：`R143K_ARCUI_SHOT: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  var r=shapeArcPts(600,300,90,90,Math.PI*0.75,Math.PI*1.75);   // 上半圈 180°（视觉更像「弧」）
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  B._nm='ARCUI';
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  window.__A=B;
  var e=B.ell,wc=arcWorldCenter(B);
  function ptW(a){var ex=e.lcx+Math.cos(a)*e.rx,ey=e.lcy+Math.sin(a)*e.ry;
    return [B.x+ex*wc.c-ey*wc.s, B.y+ex*wc.s+ey*wc.c];}
  var mid=ptW((e.a0+e.a1)/2), aC=e.a0+(30/90);
  return {ok:true,mid:[+mid[0].toFixed(2),+mid[1].toFixed(2)],
          e0:ptW(e.a0).map(function(v){return +v.toFixed(2);}),
          band:ptW(aC).map(function(v){return +v.toFixed(2);}),
          ctr:[+wc.x.toFixed(2),+wc.y.toFixed(2)]};
}"""

JS_UI = r"""()=>{
  var w=document.getElementById('wres'),a0=document.getElementById('ark0'),a1=document.getElementById('ark1');
  function rc(e){var r=e.getBoundingClientRect();return {on:e.classList.contains('on'),
    x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)};}
  return {wres:rc(w),edge:w.getAttribute('data-edge'),ark0:rc(a0),ark1:rc(a1)};
}"""


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(JS_SETUP)
        if not st.get("ok"):
            print("建弧失败: %s" % st)
            print("R143K_ARCUI_SHOT:", False)
            return
        print("上半圈 r=90：弧心=%s 中点=%s 端点0=%s 过渡带=%s"
              % (st["ctr"], st["mid"], st["e0"], st["band"]))
        cx, cy = st["ctr"]
        clip = {"x": cx - 150, "y": cy - 150, "width": 300, "height": 300}
        for tag, pt in (("S1_mid", st["mid"]), ("S2_end", st["e0"]), ("S3_band", st["band"])):
            pg.mouse.move(round(pt[0]), round(pt[1]))
            pg.wait_for_timeout(200)
            u = pg.evaluate(JS_UI)
            pg.screenshot(path="_diag_r143k_arc_%s.png" % tag, clip=clip)
            pg.screenshot(path="_diag_r143k_arc_%s_full.png" % tag)
            print("%s 指针=%s ⇒ wres on=%s edge=%s rect=%s | ark0 on=%s rect=%s | ark1 on=%s rect=%s"
                  % (tag, (round(pt[0]), round(pt[1])), u["wres"]["on"], u["edge"], u["wres"],
                     u["ark0"]["on"], u["ark0"], u["ark1"]["on"], u["ark1"]))
        print("R143K_ARCUI_SHOT:", True)


if __name__ == "__main__":
    main()
