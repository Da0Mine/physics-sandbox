# -*- coding: utf-8 -*-
"""诊断：形状调节模式（`wEnterEdit`）下各形状**是否真的被钉住**。

用户第九批原话：
> 「不是说了那个形状调节模式时这些形状要固定吗，怎么**那个弧没有固定**」

口径：`wEnterEdit(B,true)` 后把 `TIME_SCALE` 开起来跑 2s，量三件事：
  · `dxy`  = 质心总位移（相对刚进编辑态那一刻）
  · `dth`  = 转过的角
  · `mbStatic` = `B.mb&&B.mb.isStatic`
逐形状（rect / circle / tri / poly / tub / trough / arc / arcOpen / pen）各来一遍。
末行：`R143O_ARCFIX_MEASURED: True`
"""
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
  var info={shape:sh,wshape:B.wshape,hasMb:!!B.mb,
            mbStatic:(B.mb?!!B.mb.isStatic:null),
            nParts:(B.mb&&B.mb.parts)?B.mb.parts.length:0,
            closed:closed, npts:(B.pts||[]).length};
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  info.wedit=!!B.wedit;
  info.editLock=!!B.editLock;
  info.mbStaticAfter=(B.mb?!!B.mb.isStatic:null);
  info.x=B.x;info.y=B.y;info.th=B.th||0;
  TIME_SCALE=1;
  return info;
}"""

READ = r"""()=>{var B=window.__B;
  return {x:B.x,y:B.y,th:B.th||0,dead:!!B.dead,
          mbStatic:(B.mb?!!B.mb.isStatic:null),
          wedit:!!B.wedit,editLock:!!B.editLock,
          vx:B.vx,vy:B.vy,om:B.om};}"""

SHAPES = ["rect", "circle", "tri", "poly", "tub", "trough", "arc", "arcOpen", "pen"]


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("  %-9s %-7s %-6s %-9s %-9s %-8s %s" %
              ("shape", "wshape", "有体", "体内static", "编辑后static", "wedit", "跑了 2s 的位移"))
        for sh in SHAPES:
            st = pg.evaluate(SETUP, {"shape": sh})
            if st.get("err"):
                print("  %-9s 夹具失败：%s" % (sh, st["err"]))
                continue
            pg.wait_for_timeout(2000)
            r = pg.evaluate(READ)
            import math
            dxy = math.hypot(r["x"] - st["x"], r["y"] - st["y"])
            dth = abs(r["th"] - st["th"])
            flag = "**没钉住**" if (dxy > 2 or dth > 0.02) else "钉住"
            print("  %-9s %-7s %-6s %-9s %-9s %-8s dxy=%7.2fpx dth=%.4frad  %s"
                  % (sh, st["wshape"], st["hasMb"], st["mbStatic"], r["mbStatic"],
                     r["wedit"], dxy, dth, flag))
        print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143O_ARCFIX_MEASURED: True")


if __name__ == "__main__":
    main()
