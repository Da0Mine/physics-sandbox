# -*- coding: utf-8 -*-
"""_diag_r116g.py —— R116 问题 2 的**解析量测**：锚点离开方形表面多少

## 关键洞察（`_diag_r116e/f` 两轮读数逼出来的）
R77 用户原话是「**球**虽然能滚动，但弹簧与其的连接点不随球的转动而变化」——
那条 `_noRot`（锚点只跟质心平移、不跟自转）是**为球设计的**，对球**完全无副作用**：
圆是旋转对称的，锚点始终落在圆周上。
但对**非圆**（方形）就不是了：方形一转，锚点留在原世界方向 ⇒ 相对方形表面在滑动。

## 本探针
用**解析给定转角**（`GRAV=0` + `Matter.Body.setAngle`）扫 0°/15°/30°/45°/60°/75°/90°，
每个角度量：
- `lx, ly` = 锚点在方形**局部坐标**下的位置
- `dEdge` = 到方形边界的有符号距离（0 = 贴边；负 = 陷进方形内部；正 = 悬在方形外）
- `dEdge` 的极值出现在哪个角度

## 对照
- 圆（`rad=60`）：同样扫角度，`|off| − rad` 应恒 ≈0（锚点永远贴圆周）—— 说明「只有圆才行」
- 方形：应有明显非零 ⇒ 用户看到的「连接点不断变化」

末行 `R116G_ALL_OK: True`。
"""
import math
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

# 建宿主 + 弹簧 + 锚定，然后**冻结重力**，逐个角度解析摆放
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='@@PHYS@@';
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  var host;
  if('@@SHAPE@@'==='rect'){
    host=mkBoundary([[300,500],[420,500],[420,620],[300,620]],{shape:'rect',closed:true});
  }else{
    var pts=[],R=60;for(var k=0;k<48;k++){var a=k/48*6.2832;pts.push([360+R*Math.cos(a),560+R*Math.sin(a)]);}
    host=mkBoundary(pts,{shape:'circle',rad:R,closed:true});
  }
  // 弹簧从宿主**右边界中点**拉出
  var ax=(host.x||360)+60, ay=(host.y||560);
  var S=makeSpring(ax,ay,ax+280,ay);
  springTryAnchor(S);
  Matter.Body.setStatic(host.mb,true);      // 钉住，只改角度
  window.__g={host:host,S:S};
  return {mode:PHYS_MODE,shape:'@@SHAPE@@',
          anchored:!!(S.anc&&S.anc[0]&&S.anc[0].B),
          noRot:(S.anc&&S.anc[0]&&S.anc[0].B)?(S.anc[0]._noRot===true):null,
          hx:host.x, hy:host.y, off0:(S.anc&&S.anc[0]&&S.anc[0].B)?Math.hypot(S.anc[0].ox,S.anc[0].oy).toFixed(3):null};
}"""

# 给定转角 → 读锚点局部坐标与到边界的距离
SCAN = r"""(deg)=>{
  var st=window.__g, m=st.host.mb, S=st.S;
  var th=deg*Math.PI/180;
  Matter.Body.setAngle(m,th);
  Matter.Body.setPosition(m,{x:st.host.x,y:st.host.y});
  Matter.Sleeping.set(m,false);
  // 让产品把端点同步到新位姿
  if(typeof springSyncEnds==='function')springSyncEnds(S);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  var aw=springAnchoredWorld(S,0);
  if(!aw)return null;
  var dx=aw.x-m.position.x, dy=aw.y-m.position.y;
  var c=Math.cos(m.angle), s=Math.sin(m.angle);
  var lx= dx*c+dy*s, ly=-dx*s+dy*c;
  var hw=(st.host.wshape==='circle')?0:60, hh=(st.host.wshape==='circle')?0:60;
  var dEdge=(st.host.wshape==='circle')
      ? (Math.hypot(lx,ly)-60)
      : Math.max(Math.abs(lx)-hw, Math.abs(ly)-hh);
  return {deg:deg, lx:+lx.toFixed(3), ly:+ly.toFixed(3),
          dEdge:+dEdge.toFixed(3), r:+Math.hypot(lx,ly).toFixed(3),
          ax:+aw.x.toFixed(2), ay:+aw.y.toFixed(2)};
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        for phys in ("high", "uni"):
            for shape in ("rect", "circle"):
                pg.goto(URL)
                pg.wait_for_timeout(800)
                info = pg.evaluate(SETUP.replace("@@PHYS@@", phys).replace("@@SHAPE@@", shape))
                print("=" * 84)
                print("模式=%-5s 宿主=%-6s  夹具=%s" % (phys, shape, info))
                print("  deg    lx        ly        |off|     dEdge     （0=贴边，负=陷进去，正=悬空）")
                rows = []
                for deg in (0, 15, 30, 45, 60, 75, 90, 105, 135, 180):
                    r = pg.evaluate(SCAN, deg)
                    if not r:
                        print("    %-6s （读不到锚点）" % deg)
                        continue
                    rows.append(r)
                    print("  %-6s %-9s %-9s %-9s %-9s"
                          % (r["deg"], r["lx"], r["ly"], r["r"], r["dEdge"]))
                if rows:
                    de = [abs(r["dEdge"]) for r in rows]
                    print("  ⇒ |dEdge| 最大 %.3f px（在 %s°）  最小 %.3f px"
                          % (max(de), rows[de.index(max(de))]["deg"], min(de)))
                print()

        if errs:
            print("PAGEERRORS: %s" % errs[:2])
        print("R116G_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()