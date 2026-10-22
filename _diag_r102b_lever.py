# -*- coding: utf-8 -*-
"""_diag_r102b_lever.py —— 量：杆去重力后杠杆的铰接接触是怎么丢的（R80 C4 变红的根因）。

只打印不判。预期：杆被支撑解算推出初始互穿后与支点呈**零穿透** ⇒
Matter.Collision.collides 不给接触 ⇒ pivotLock/_hinge 只在最初几帧为真 ⇒
重物到达时冲击通道被 `if(!rod._hinge)continue;` 掐断 ⇒ Δθ=0。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
BS = chr(92)
URL = "file:///" + os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "index.html") \
    .replace(BS, "/")

SETUP = r"""()=>{
  clearAll();
  var rod=makeRod(700,430,0,0);
  var sup=mkBoundary([[662,431],[738,431],[738,486],[662,486]],{shape:'poly',closed:true});
  sup.fixed=true;Matter.Body.setStatic(sup.mb,true);Matter.Sleeping.set(sup.mb,false);
  var hm=mkBoundary([[750,250],[810,250],[810,310],[750,310]],{shape:'poly',closed:true});
  window.__D={rod:rod,sup:sup,hm:hm,n:0,rows:[],hz:0,coll:0,gapMin:1e9};
  return {ok:true,rodY:rod.y};}"""

RUN = r"""(ms)=>{
  var c=window.__D;
  return new Promise(function(res){
    var t0=performance.now();
    (function loop(){
      var rod=c.rod,sup=c.sup;
      c.n++;
      if(!rod.mb||!sup.mb){if(performance.now()-t0<ms)requestAnimationFrame(loop);else res(null);return;}
      var col=Matter.Collision.collides(rod.mb,sup.mb);
      var bb=Matter.Bounds.create(rod.mb.vertices),ob=Matter.Bounds.create(sup.mb.vertices);
      var gap=(col&&col.collided)?-(bb.max.y-ob.min.y):(ob.min.y-bb.max.y);
      if(gap<c.gapMin)c.gapMin=gap;
      if(rod._hinge)c.hz++;
      if(col&&col.collided)c.coll++;
      if(c.n%10===0)c.rows.push([c.n,+gap.toFixed(3),rod._hinge?1:0,
                                 +(rod.th||0).toFixed(4),+rod.y.toFixed(1)]);
      if(performance.now()-t0<ms)requestAnimationFrame(loop);
      else res({n:c.n,hingeFrames:c.hz,collFrames:c.coll,
                gapMin:+c.gapMin.toFixed(3),th:+(rod.th||0).toFixed(4),
                y:+rod.y.toFixed(1),rows:c.rows});
    })();
  });}"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)
        print("夹具 %s" % pg.evaluate(SETUP))
        r = pg.evaluate(RUN, 4200)
        print("汇总: %s" % {k: v for k, v in r.items() if k != "rows"})
        print("采样行 [帧, 间隙px(负=穿透), _hinge, th, y]（每 10 帧一条）:")
        for row in r["rows"]:
            print("   %s" % row)
        print("pageerrors:", errs[:2])
        br.close()


if __name__ == "__main__":
    main()
