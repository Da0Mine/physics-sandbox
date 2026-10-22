# -*- coding: utf-8 -*-
"""_diag_r69.py —— R69 守卫首跑 13 红的定位仪器（不入册，末行只报 DONE）
查四件事：
  D1 chip 中心 elementFromPoint 是谁（C 组点击无效根因）+ 页面是否有遮罩
  D2 引擎是否步进（rAF 计数 / afterUpdate 计数 / timing.timestamp 增量）
  D3 q 的运动学（vx 序列，2ms 轮询 1.5s）—— 首跑 maxx=646<670 且 vx 终值 281>0
  D4 S3 弹簧 cur 序列（弹簧通道是否在跑）
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


D1 = r"""(pos)=>{
  var el=document.elementFromPoint(pos[0],pos[1]);
  function desc(e){return e?(e.tagName+(e.id?('#'+e.id):'')+' cls='+(e.className&&e.className.toString?e.className.toString().slice(0,60):'')):'null';}
  var chip=document.querySelector('[data-tool="shape"]');
  var cr=chip?chip.getBoundingClientRect():null;
  return {chipRect:cr?[cr.x,cr.y,cr.width,cr.height]:null,
          atPoint:desc(el),isChip:el===chip,
          overlays:(function(){var r=[];document.querySelectorAll('body>*').forEach(function(e){
            var s=getComputedStyle(e);if(s.position==='fixed'||s.position==='absolute'){
              if((s.zIndex&&s.zIndex!=='auto')||s.display!=='none')r.push(desc(e)+' z='+s.zIndex+' disp='+s.display+' pe='+s.pointerEvents);}});return r;})()};
}"""

D2_SETUP = r"""()=>{
  if(typeof ensureMatter==='function')ensureMatter();
  window.__D2={raf:0,au:0,ts0:null,ts1:null};
  var L=window.__D2;
  (function loop(){L.raf++;requestAnimationFrame(loop);})();
  Matter.Events.on(MW.engine,'afterUpdate',function(){
    L.au++; if(L.ts0===null)L.ts0=MW.engine.timing.timestamp; L.ts1=MW.engine.timing.timestamp;});
  return {ok:true,hasMW:!!MW};
}"""

D2_DUMP = r"""()=>{var L=window.__D2;
  return {raf:L.raf,au:L.au,ts0:L.ts0,ts1:L.ts1,
          bodies:bodies.length,tsNow:MW?MW.engine.timing.timestamp:null};}"""

D3 = r"""(arg)=>{
  if(typeof ensureMatter==='function')ensureMatter();
  var q=spawnField('q',300,460,0,0);
  q.vx=1500;q.vy=0;
  window.__D3={q:q,s:[]};
  window.__d3t=setInterval(function(){
    var F=window.__D3;if(!F)return;
    F.s.push([+(performance.now()/1000).toFixed(3),+F.q.x.toFixed(1),+F.q.vx.toFixed(1)]);
  },100);
  return {ok:true};
}"""

D3_DUMP = r"""()=>{clearInterval(window.__d3t);
  var F=window.__D3;return {s:F?F.s:null};}"""

D4_SETUP = r"""()=>{
  if(typeof ensureMatter==='function')ensureMatter();
  GRAV=2600;
  var S=makeSpring(400,180,400,290);
  var o=shapeOutline('rect',360,290,440,370);
  var Wb=mkBoundary(o.pts,{shape:'rect',closed:true});
  S.anc[1]={B:Wb}; springAnchorOffset(S,1);
  Matter.Sleeping.set(Wb.mb,false);
  window.__D4={S:S,W:Wb,s:[]};
  window.__d4t=setInterval(function(){
    var F=window.__D4;if(!F)return;
    F.s.push([+(performance.now()/1000).toFixed(2),+F.S.cur.toFixed(2),
              +F.W.mb.position.y.toFixed(1),+F.W.mb.velocity.y.toFixed(1)]);
  },500);
  return {ok:true,wmass:Wb.mass,mbMass:Wb.mb.mass};
}"""

D4_DUMP = r"""()=>{clearInterval(window.__d4t);
  var F=window.__D4;
  return {s:F?F.s:null,cur:F.S.cur,ext:F.S.cur-F.S.len};}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R69 首跑 13 红定位 ==  基线 %s" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        pos = pg.evaluate(r"""()=>{var c=document.querySelector('[data-tool="shape"]');
          var r=c.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
        d = pg.evaluate(D1, pos)
        print("\n[D1] chip 中心=%s" % pos)
        print("     chipRect=%s" % d["chipRect"])
        print("     elementFromPoint=%s isChip=%s" % (d["atPoint"], d["isChip"]))
        for o in d["overlays"][:8]:
            print("     overlay: %s" % o)

        pg.evaluate(D2_SETUP)
        pg.wait_for_timeout(1500)
        d = pg.evaluate(D2_DUMP)
        print("\n[D2] 1.5s 内：rAF=%d 次 afterUpdate=%d 次 ts0=%s ts1=%s Δts=%s bodies=%d"
              % (d["raf"], d["au"], d["ts0"], d["ts1"],
                 (d["ts1"] - d["ts0"]) if (d["ts0"] is not None and d["ts1"] is not None) else None,
                 d["bodies"]))

        pg.evaluate(D3)
        pg.wait_for_timeout(1600)
        d = pg.evaluate(D3_DUMP)
        print("\n[D3] q 运动学（t, x, vx）每 100ms：")
        if d["s"]:
            for row in d["s"][::3]:
                print("     t=%s x=%s vx=%s" % tuple(row))
            print("     末行: t=%s x=%s vx=%s" % tuple(d["s"][-1]))

        pg.evaluate(D4_SETUP)
        pg.wait_for_timeout(5200)
        d = pg.evaluate(D4_DUMP)
        print("\n[D4] 弹簧（t, cur, wy, wvy）每 500ms：")
        if d["s"]:
            for row in d["s"]:
                print("     t=%s cur=%s wy=%s vy=%s" % tuple(row))
            print("     末态 ext=%.3f" % d["ext"])

        print("\n[errs] %s" % (errs[:3] if errs else "无"))
        br.close()
    print("DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
