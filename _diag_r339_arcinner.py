# -*- coding: utf-8 -*-
"""_diag_r339_arcinner.py —— 只量不改：把 buildMatterBody 一轮内的所有中间量抠出来。

纸面推导到最后一环出现矛盾（几何质心该「只旋转不增长」，实测却乘性增长到 1.8895×/轮），
矛盾只能靠产品内部真值来裁决。本支在 `buildMatterBody` 外面套一层探针（缓存**原始引用**，
避免 r336 踩过的自噬坑），逐轮抠出：

  pre  : B.x / B.th / B.pts 等权质心 / ell.lc / a1 / hw
  mid  : dxw=B.x−mb.position  px 前、mb.parts 质量加权质心、parts[0] 与 Σm
  post : B.x / B.pts 质心 / ell.lc / mb.position / mb.angle / 物理 bbox（parts 顶点并集）

裁决三个具体问题：
  Q1 `mb.position` 是否等于 parts[1..] 的质量加权质心？（若否，重定位基准就不是「几何质心」）
  Q2 parts[0]（根）的质量占多少？（若根也参与质心、「质心」与几何脱节，就是乘性源）
  Q3 每轮几何实际位移 Δpts 是否等于 `δ_local = R(−θ)(B.x − mb.position)`？
"""
import math
import os
import sys

from _harness import Suite

TARGET = os.environ.get("R339_HTML", "index.html")

JS_SETUP = r"""(thDeg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B;B.vx=0;B.vy=0;B.om=0;B.fixed=true;B.editLock=true;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=thDeg*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);

  window.__log=[];
  if(!window.__bm_orig)window.__bm_orig=buildMatterBody;
  window.__bm=window.__bm_orig;
  function ctr(bb,mw){                     /* 质量加权质心（mw=true）/ 等权（false） */
    var sm=0,cx=0,cy=0,n=0,from=mw?1:1;
    for(var k=from;k<bb.parts.length;k++){
      var p=bb.parts[k],m=mw?p.mass:1;
      sm+=m;cx+=m*p.position.x;cy+=m*p.position.y;n++;
    }
    return {x:n?cx/sm:0,y:n?cy/sm:0,m:sm,n:n,
            p0m:bb.parts[0]?bb.parts[0].mass:null,
            p0x:bb.parts[0]?bb.parts[0].position.x:null};
  }
  function ptsCtr(BB){var x=0,y=0;for(var j=0;j<BB.pts.length;j++){x+=BB.pts[j][0];y+=BB.pts[j][1];}
    return {x:x/BB.pts.length,y:y/BB.pts.length};}
  function vbbox(bb){                      /* 物理真值：全部 part 顶点并集 */
    var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9,np=0;
    for(var k=1;k<bb.parts.length;k++){
      var vs=bb.parts[k].vertices;
      for(var v=0;v<vs.length;v++){
        if(vs[v].x<x0)x0=vs[v].x;if(vs[v].x>x1)x1=vs[v].x;
        if(vs[v].y<y0)y0=vs[v].y;if(vs[v].y>y1)y1=vs[v].y;
        np++;
      }
    }
    return {cx:(x0+x1)/2,cy:(y0+y1)/2,w:x1-x0,h:y1-y0,nv:np};
  }
  window.buildMatterBody=function(BB){
    var pc=ptsCtr(BB);
    var pre={x:BB.x,y:BB.y,th:BB.th||0,rt:(BB._rebuildTh!=null?BB._rebuildTh:(BB.th||0)),
             pcx:pc.x,pcy:pc.y,lcx:BB.ell?BB.ell.lcx:null,lcy:BB.ell?BB.ell.lcy:null,
             a1:BB.ell?BB.ell.a1:null,hw:BB.hw};
    window.__bm(BB);
    var c1=ctr(BB.mb,true), c0=ctr(BB.mb,false), vb=vbbox(BB.mb), pc2=ptsCtr(BB);
    window.__log.push({pre:pre,mbpx:BB.mb.position.x,mbpy:BB.mb.position.y,
      mang:BB.mb.angle,mass:BB.mb.mass,
      cmx:c1.x,cmy:c1.y,cmm:c1.m,p0m:c1.p0m,
      cex:c0.x,cey:c0.y,cem:c0.m,
      vbx:vb.cx,vby:vb.cy,vbw:vb.w,vbh:vb.h,nv:vb.nv,
      post:{x:BB.x,y:BB.y,th:BB.th||0,pcx:pc2.x,pcy:pc2.y,
            lcx:BB.ell?BB.ell.lcx:null,lcy:BB.ell?BB.ell.lcy:null}});
  };
  return {x:B.x,y:B.y,a1:B.ell.a1};
}"""

JS_STEP = r"""(pt)=>{
  var Ab=window.__ARC;
  var wcA=arcWorldCenter(Ab);
  var waA=Math.atan2(pt[1]-wcA.y, pt[0]-wcA.x);
  arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(waA)));
  return 1;
}"""

JS_READ = r"""()=>{
  var B=window.__ARC,e=B.ell,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  return {x:B.x,y:B.y,th:B.th||0,a0:e.a0,a1:e.a1,lcx:e.lcx,axy:e.lcy,
          wcx:B.x+e.lcx*c-e.lcy*s,wcy:B.y+e.lcx*s+e.lcy*c};
}"""

JS_DRAIN = r"""(from)=>{var L=window.__log,out=[];
  for(var i=from;i<L.length;i++){var o=L[i];
    out.push([o.pre.x,o.pre.y,o.pre.rt,o.pre.pcx,o.pre.pcy,o.pre.lcx,o.pre.lcy,o.pre.a1,o.pre.hw,
              o.mbpx,o.mbpy,o.mang,o.mass,o.cmx,o.cmy,o.cmm,o.p0m,o.cex,o.cey,
              o.vbx,o.vby,o.vbw,o.vbh,o.nv,
              o.post.x,o.post.y,o.post.pcx,o.post.pcy,o.post.lcx,o.post.lcy]);}
  return out;}"""


def main():
    with Suite(viewport=(1400, 900), html=TARGET) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(JS_SETUP, 141.73)
        pg.wait_for_timeout(60)
        r0 = pg.evaluate(JS_READ)
        tgt_param = r0["a0"] + math.radians(40)
        tgt_world = tgt_param + r0["th"]
        px = r0["wcx"] + math.cos(tgt_world) * 150.0
        py = r0["wcy"] + math.sin(tgt_world) * 150.0
        th = math.radians(141.73)
        print("指针=(%.2f,%.2f)  θ=141.73°  R(−θ)=[[%.4f,%.4f],[%.4f,%.4f]]"
              % (px, py, math.cos(th), math.sin(th), -math.sin(th), math.cos(th)))
        seen = pg.evaluate("()=>window.__log.length")
        for k in range(4):
            pg.evaluate(JS_STEP, [px, py])
            rows = pg.evaluate(JS_DRAIN, seen)
            seen += len(rows)
            for o in rows:
                (prex, prey, rt, pcx, pcy, plc_x, plc_y, pa1, phw,
                 mbpx, mbpy, mang, mass, cmx, cmy, cmm, p0m, cex, cey,
                 vbx, vby, vbw, vbh, nv,
                 pox, poy, po2x, po2y, polc_x, polc_y) = o
                # code: dxw = pre.x − mb.position(前)；本支拿不到「前」，用 mb.position（后）等同
                qx, qy = mbpx - prex, mbpy - prey
                dlx, dly = polc_x - plc_x, polc_y - plc_y
                # 世界系位移 δ_world = R(θ)·δ_local
                dwx = math.cos(th) * dlx - math.sin(th) * dly
                dwy = math.sin(th) * dlx + math.cos(th) * dly
                print("\n--- 第 %d 轮 build ---" % k)
                print("  pre : B.x=%10.3f B.th=%8.3f° pts质心(本地)=(%9.3f,%9.3f) lc=(%9.3f,%9.3f) a1=%7.3f° hw=%.3f"
                      % (prex, math.degrees(rt), pcx, pcy, plc_x, plc_y, math.degrees(pa1), phw))
                print("  mb  : position=(%10.3f,%10.3f) angle=%8.3f° mass=%.4f" % (mbpx, mbpy, math.degrees(mang), mass))
                print("  质心: parts[1..] 质量加权=(%9.3f,%9.3f) Σm=%.4f | 等权=(%9.3f,%9.3f) | parts[0].mass=%s"
                      % (cmx, cmy, cmm, cex, cey, ("%.4f" % p0m) if p0m is not None else "None"))
                print("  物理: 顶点并集 bbox 中心=(%9.3f,%9.3f) %.1fx%.1f  nv=%d" % (vbx, vby, vbw, vbh, nv))
                print("  post: B.x=%10.3f pts质心(本地)=(%9.3f,%9.3f) lc=(%9.3f,%9.3f)" % (pox, po2x, po2y, polc_x, polc_y))
                print("  ΔB.x=%10.3f   (mb.position−pre.x)=%10.3f   Δlc(本地)=(%9.3f,%9.3f)  R(θ)Δlc=(%9.3f,%9.3f)  Δpts质心=(%9.3f,%9.3f)"
                      % (pox - prex, qx, dlx, dly, dwx, dwy, po2x - pcx, po2y - pcy))
        print("\npageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
        print("R339_DIAG_DONE")
        return 0


if __name__ == "__main__":
    sys.exit(main())