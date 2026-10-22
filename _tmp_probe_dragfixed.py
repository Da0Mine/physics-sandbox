# -*- coding: utf-8 -*-
"""探针：固定（static）的 W 体被拖动时，角度到底变不变、在哪一步变。

用户：「那个矩形还有其他之类的，固定后拖动怎么还保持着根据力矩旋转角度？
       改成固定后拖动就是保持角度来拖动」

量：拖动前/中/后的 B.th、mb.angle、mb.isStatic、以及 stepMatter 里那处「每帧摆放」的写法。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_MAKE = r"""(shape)=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault(shape,600,300);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true,notch:r.notch,ell:r.ell,arcs:r.arcs});
  window.__B=B;
  B.fixed=true;
  if(B.mb){Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
  return {ok:!!B.mb, shape:B.wshape, th:B.th, isStatic:B.mb.isStatic};
}
"""

JS_ST = r"""
()=>({
  th: __B.th, mbAng: __B.mb?__B.mb.angle:null,
  isStatic: __B.mb?!!__B.mb.isStatic:null,
  fixed: !!__B.fixed,
  x: __B.x, y: __B.y,
  mbx: __B.mb?__B.mb.position.x:null, mby: __B.mb?__B.mb.position.y:null,
  om: __B.om, av: __B.mb?__B.mb.angularVelocity:null,
  /* ★W 体**只在墨线上**可抓（中心是空的）⇒ 必须扫出一个真正命中的抓取点，
     否则拖动不生效、量到的位移恒为 0（本探针第一版就是这么白跑的）。 */
  inkPt: (function(){
    var d,lim=Math.max(__B.hw||0,__B.hh||0)+24;
    for(d=0;d<lim;d+=1){ if(nearInk(__B,__B.x+d,__B.y))return [__B.x+d,__B.y]; }
    for(d=0;d<lim;d+=1){ if(nearInk(__B,__B.x,__B.y-d))return [__B.x,__B.y-d]; }
    return null;
  })()
})
"""

with Suite(viewport=(1400, 1200), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof mkBoundary === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    for shape in ("rect", "circle", "tri", "ring"):
        o = pg.evaluate(JS_MAKE, shape)
        pg.wait_for_timeout(400)
        a = pg.evaluate(JS_ST)
        if not a["inkPt"]:
            print("%-7s 找不到墨线抓取点，跳过" % shape)
            continue
        gx, gy = a["inkPt"]
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(120)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        for i in range(1, 9):
            pg.mouse.move(gx + 140 * i / 8.0, gy - 60 * i / 8.0)
            pg.wait_for_timeout(25)
        mid = pg.evaluate(JS_ST)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        b = pg.evaluate(JS_ST)
        print("%-7s 抓点(%d,%d) 拖前 th=%.4f 拖中 th=%.4f 拖后 th=%.4f | mbAngle 前=%.4f 后=%.4f | static=%s"
              % (shape, gx, gy, a["th"], mid["th"], b["th"], a["mbAng"], b["mbAng"], b["isStatic"]))
        print("        位移 dx=%.1f dy=%.1f  mb 位移 dx=%.1f dy=%.1f  av=%.4f"
              % (b["x"] - a["x"], b["y"] - a["y"], b["mbx"] - a["mbx"], b["mby"] - a["mby"], b["av"]))

    # ---- 场景二：**尺寸编辑态**（wedit）下拖本体 —— 用户报的很可能就是这条 ----
    # `wEnterEdit` 只把体设成 static、**不动 B.fixed** ⇒ 自动旋转判据里的 `!G.fixed` 看不见它。
    print()
    print("== 尺寸编辑态（wedit，B.fixed 仍为 false）下拖本体 ==")
    for shape in ("rect", "circle", "tri"):
        pg.evaluate(JS_MAKE, shape)
        pg.wait_for_timeout(250)
        # ★隔离：先把「固定」清掉，只留「编辑态」这一个变量（否则测不出 editLock 的作用）
        pg.evaluate("()=>{__B.fixed=false;Matter.Body.setStatic(__B.mb,false);"
                    "Matter.Sleeping.set(__B.mb,false);wEnterEdit(__B,true);}")
        pg.wait_for_timeout(250)
        a = pg.evaluate(JS_ST)
        if not a["inkPt"]:
            print("%-7s 找不到墨线抓取点，跳过" % shape)
            continue
        gx, gy = a["inkPt"]
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(120)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        for i in range(1, 9):
            pg.mouse.move(gx + 140 * i / 8.0, gy - 90 * i / 8.0)   # 往上拖（air66 为真才有自动旋转）
            pg.wait_for_timeout(25)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        b = pg.evaluate(JS_ST)
        print("%-7s fixed=%s static=%s 拖前 th=%.4f 拖后 th=%.4f（应相等）| 位移 dy=%.1f"
              % (shape, b["fixed"], b["isStatic"], a["th"], b["th"], b["y"] - a["y"]))
        pg.evaluate("()=>{wEnterEdit(__B,false);}")
