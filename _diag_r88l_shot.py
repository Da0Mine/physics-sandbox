# -*- coding: utf-8 -*-
"""R88② 视觉证据：给**任意**形状出「改前 / 改后」两图（全图 1:1 + 像素级放大）。

用法： D:/python3.12.1/python.exe _diag_r88l_shot.py <html> <形状> <输出前缀> [R] [放大倍率]
"""
import sys
from _harness import Suite

MAKE = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var R=cfg.R,cx=700,cy=340;
  var r=shapeOutline(cfg.shape,cx-R,cy-R,cx+R,cy+R);
  var opt={shape:r.shape,rad:r.rad,closed:!(r.shape==='arc'||r.open),notch:r.notch,ell:r.ell,arcs:r.arcs};
  var B=mkBoundary(r.pts,opt);
  if(!B)return {err:'no-body'};
  Matter.Body.setStatic(B.mb,true);
  window.__B=B;
  var N=B.pts.length;
  // 弧的**世界**圆心 + 圆弧中点（放大窗口要对着弧，不能对着外接框的底边）
  var ic=null,mid=null;
  if(cfg.shape==='ring'||cfg.shape==='circle'){ic={x:B.x,y:B.y,r:B.rad};mid={x:B.x,y:B.y-B.rad};}
  else if(B.arcs&&B.arcs.length){
    var A=B.arcs[0];
    ic={x:B.x+A.lcx,y:B.y+A.lcy,r:A.r};
    var km=((A.i0+A.i1)/2)|0,p=B.pts[km];
    mid={x:B.x+p[0],y:B.y+p[1]};
  }
  return {shape:cfg.shape,wshape:B.wshape,ptsN:N,kinkDeg:+(360/N).toFixed(2),
          hasArcs:!!(B.arcs&&B.arcs.length),x:B.x,y:B.y,ideal:ic,mid:mid};
}"""

RECT = r"""()=>{var c=document.querySelector('canvas');var r=c.getBoundingClientRect();
  return {x:r.x,y:r.y,w:r.width,h:r.height,cw:c.width,ch:c.height};}"""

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
        pg.goto(s.url); pg.wait_for_timeout(600)
        st = pg.evaluate(MAKE, {"shape": shape, "R": R})
        print("夹具自证：", st)
        if st.get("err"):
            print("FAIL"); return
        pg.wait_for_timeout(500)
        rect = pg.evaluate(RECT); sc = rect["w"] / rect["cw"]
        half = (R + 30) * sc
        cx, cy = rect["x"] + 700 * sc, rect["y"] + 340 * sc
        pg.screenshot(path=prefix + "_full.png",
                      clip={"x": cx - half, "y": cy - half, "width": half * 2, "height": half * 2})
        # 放大一块：**弧的中点**（把它换算到页面像素）
        m = st.get("mid") or {"x": 700, "y": 340 + R}
        px = rect["x"] + m["x"] * sc
        py = rect["y"] + m["y"] * sc
        sx, sy = px - 70, py - 26
        pg.evaluate(ZOOM, {"scale": S, "sw": 140, "sh": 50, "sx": sx, "sy": sy})
        el = pg.query_selector("#__zoom")
        el.screenshot(path=prefix + "_zoom.png")
        print("已保存 %s_full.png / %s_zoom.png（放大 %d×，源区 140x50 @ (%.0f,%.0f)）"
              % (prefix, prefix, S, sx, sy))

if __name__ == "__main__":
    main()
