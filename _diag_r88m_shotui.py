# -*- coding: utf-8 -*-
"""R88② 视觉证据（走**产品自己的提交路径**）：用真鼠标拖出形状，再截图。

⚠ 为什么不能沿用 `_diag_r88l_shot.py`：那支自己调 `mkBoundary(r.pts,{...arcs:r.arcs})`
—— **显式传了 `arcs`**，等于替产品补上了 R68 漏传的那个字段，把被测的 bug 自己绕过去了
（症状：改前基线的凹槽截图**逐位等于**改后基线，看起来「没事」）。仪器必须走产品的提交代码。

本脚本：`TOOL.mode='shape'` + `TOOL.shape=<形状>`，然后真鼠标按下—拖动—松手，
让产品自己的 `startShapeDrag`/提交处跑一遍（那里才是 R68 的漏传点）。

用法： D:/python3.12.1/python.exe _diag_r88m_shotui.py <html> <形状> <输出前缀> [R] [放大倍率]
"""
import sys

from _harness import Suite

RECT = r"""()=>{var c=document.querySelector('canvas');var r=c.getBoundingClientRect();
  return {x:r.x,y:r.y,w:r.width,h:r.height,cw:c.width,ch:c.height};}"""

INFO = r"""(cfg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'){B=bodies[i];break;}}
  if(!B)return {err:'no-W',n:bodies.length};
  var N=B.pts.length,A=(B.arcs&&B.arcs.length)?B.arcs[0]:null;
  var mid=null,ic=null;
  if(A){ic={x:B.x+A.lcx,y:B.y+A.lcy,r:A.r};var p=B.pts[((A.i0+A.i1)/2)|0];mid={x:B.x+p[0],y:B.y+p[1]};}
  return {wshape:B.wshape,ptsN:N,kinkDeg:+(360/N).toFixed(2),hasArcs:!!A,
          arcsN:A?B.arcs.length:0,x:B.x,y:B.y,ideal:ic,mid:mid};
}"""

ZOOM = r"""(cfg)=>{
  var src=document.querySelector('canvas');
  var old=document.getElementById('__zoom');if(old)old.parentNode.removeChild(old);
  var z=document.createElement('canvas');z.id='__zoom';
  z.width=cfg.sw*cfg.scale;z.height=cfg.sh*cfg.scale;
  z.style.cssText='position:fixed;left:0;top:0;z-index:99999;background:#fff;';
  var c=z.getContext('2d');c.imageSmoothingEnabled=false;
  c.drawImage(src,cfg.sx,cfg.sy,cfg.sw,cfg.sh,0,0,cfg.sw*cfg.scale,cfg.sh*cfg.scale);
  document.body.appendChild(z);return {w:z.width,h:z.height};
}"""


def main():
    html, shape, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
    R = float(sys.argv[4]) if len(sys.argv) > 4 else 300.0
    S = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(600)
        pg.evaluate(r"""()=>{for(var i=bodies.length-1;i>=0;i--){
            var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
            TOOL.mode='shape';TOOL.shape='%s';return TOOL.shape;}""" % shape)
        pg.wait_for_timeout(150)
        x0, y0 = 700 - R, 340 - R
        x1, y1 = 700 + R, 340 + R
        pg.mouse.move(x0, y0)
        pg.mouse.down()
        for k in range(1, 13):
            pg.mouse.move(x0 + (x1 - x0) * k / 12.0, y0 + (y1 - y0) * k / 12.0)
        pg.mouse.up()
        pg.wait_for_timeout(700)
        st = pg.evaluate(INFO)
        print("产品路径产出：", st)
        if st.get("err"):
            print("FAIL 没生成 W 体"); return
        rect = pg.evaluate(RECT); sc = rect["w"] / rect["cw"]
        cx, cy = rect["x"] + 700 * sc, rect["y"] + 340 * sc
        half = (R + 30) * sc
        pg.screenshot(path=prefix + "_full.png",
                      clip={"x": cx - half, "y": cy - half, "width": half * 2, "height": half * 2})
        m = st.get("mid") or {"x": 700.0, "y": 340.0 + R}
        px = rect["x"] + m["x"] * sc
        py = rect["y"] + m["y"] * sc
        pg.evaluate(ZOOM, {"scale": S, "sw": 140, "sh": 50, "sx": px - 70, "sy": py - 26})
        pg.query_selector("#__zoom").screenshot(path=prefix + "_zoom.png")
        print("已保存 %s_full.png / %s_zoom.png（放大 %d×，窗口对齐弧中点 (%.0f,%.0f)）"
              % (prefix, prefix, S, px, py))


if __name__ == "__main__":
    main()
