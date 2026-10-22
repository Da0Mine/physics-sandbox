# -*- coding: utf-8 -*-
"""_diag_r104q.py —— H7（边中点吸附）与 I2（杆端锚定）为什么没生效？

H7 的现象：夹具把弹簧端点放在「字母宿主下边中点右侧 27.55px、下方 6px」，
  产品锚定后 e0 **一个像素都没动**（727.55 = 端点自己的 x），而期望是下边中点 (700, 730.54)。
  三种可能：① hostMidSnapPoint 返回 null；② hostClosestPoint 恰好返回端点自身；
  ③ springTryAnchor 根本没走到吸附那一行（host 不是字母 / 被别的门挡掉）。
I2 的现象：杆端落在 88px 宽的空心方框**内部**时锚不上 —— 怀疑是「空心框内部离墨线 44px」
  这个几何事实，而不是产品缺陷（夹具假设「框内 11px ⇒ 可锚」是错的）。
用法： D:/python3.12.1/python.exe _diag_r104q.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(900)

        # ---------- H7 ----------
        h = pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          var W=spawnWhole(WHOLE_PRESETS[0],700,400);
          return {ok:!!W,kind:W===null?null:String(W.kind),hw:W&&W.hw,hh:W&&W.hh,x:W&&W.x,y:W&&W.y};}""")
        print("宿主：", h)
        pg.wait_for_timeout(500)
        r = pg.evaluate(r"""()=>{
          var L=window.__L7v||null;
          var list=[];for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
            if(!b.dead&&!b.kind&&b.hw>0&&b.hh>0)list.push(b);}
          var L2=list[0];window.__L7v=L2;
          if(!L2)return {err:'no-host'};
          L2.th=0;if(L2.mb){Matter.Body.setAngle(L2.mb,0);Matter.Sleeping.set(L2.mb,false);}
          L2.fixed=true;if(L2.mb)Matter.Body.setStatic(L2.mb,true);
          var hw=L2.hw,hh=L2.hh,lx=Math.max(2,Math.min(hw-2,0.7*hw)),g=6;
          var ex=L2.x+lx,ey=L2.y+hh+g;
          var ms=hostMidSnapPoint(L2,ex,ey), cp=hostClosestPoint(L2,ex,ey);
          var S=makeSpring(0,0,0,0);
          S.e0={x:ex,y:ey};S.e1={x:ex+300,y:ey};refreshSpringGeom(S);
          window.__S7=S;
          var before={x:+S.e0.x.toFixed(2),y:+S.e0.y.toFixed(2)};
          springTryAnchor(S);
          var a=S.anc[0];
          return {host:{x:+L2.x.toFixed(2),y:+L2.y.toFixed(2),hw:+hw.toFixed(2),hh:+hh.toFixed(2),
                        th:+(L2.th||0).toFixed(3),fixed:!!L2.fixed,st:!!(L2.mb&&L2.mb.isStatic)},
                  ex:+ex.toFixed(2),ey:+ey.toFixed(2),lx:+lx.toFixed(2),
                  midSnap:(ms?[+ms.x.toFixed(2),+ms.y.toFixed(2),!!ms.mid]:null),
                  closest:(cp?[+cp.x.toFixed(2),+cp.y.toFixed(2)]:null),
                  zone:(typeof SPR_MID_ZONE!=='undefined'?SPR_MID_ZONE:null),
                  before:before,
                  after:{x:+S.e0.x.toFixed(2),y:+S.e0.y.toFixed(2)},
                  anc0:(a&&a.B===L2)?'HOST':(a?(String(a.B.kind)):'null'),
                  anc1:(S.anc[1]?String(S.anc[1].B.kind):'null'),
                  offsets:[a?[+a.ox.toFixed(2),+a.oy.toFixed(2)]:null,
                           S.anc[1]?[+S.anc[1].ox.toFixed(2),+S.anc[1].oy.toFixed(2)]:null]};}""")
        for k in ("host", "ex", "ey", "lx", "midSnap", "closest", "zone", "before", "after",
                  "anc0", "anc1", "offsets"):
            print("  H7 %-9s = %s" % (k, r.get(k)))

        # ---------- I2：杆端落在空心方框内部 ----------
        i = pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          var H=mkBoundary([[556,256],[644,256],[644,344],[556,344]],{shape:'poly',closed:true});
          var out=[];
          [[605,300],[548,300],[652,300],[600,300]].forEach(function(p){
            out.push([p[0],+distToHost(H,p[0],p[1]).toFixed(2)]);});
          return {kind:H.kind,out:out,rodSnap:ROD_SNAP};}""")
        print("  I2 空心方框 distToHost = %s (ROD_SNAP=%s)" % (i["out"], i["rodSnap"]))

        i2 = pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          // 竖直笔画当宿主（开链）：墨线就是那一段，端点靠近它 5px 必锚
          var H=mkBoundary([[600,200],[600,400]],{shape:'line'});
          window.__HOST=H;
          var R=placeDevice('rod',520,300);
          return {rod:!!R,x:R&&+R.x.toFixed(1),
                  anc:[R.anc[0]?(R.anc[0].B===H?'HOST':'other'):null,
                       R.anc[1]?(R.anc[1].B===H?'HOST':'other'):null],
                  dEnds:[+distToHost(H,rodEndWorld(R,0).x,rodEndWorld(R,0).y).toFixed(2),
                         +distToHost(H,rodEndWorld(R,1).x,rodEndWorld(R,1).y).toFixed(2)]};}""")
        print("  I2 竖直笔画宿主 + placeDevice('rod',520,300) = %s" % i2)

        print("pageerror: %s" % (s.pageerrors[:3] if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
