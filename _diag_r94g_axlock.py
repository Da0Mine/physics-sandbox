# -*- coding: utf-8 -*-
"""_diag_r94g_axlock.py —— 只打印：为什么 A1/A4 的轴向锁没生效。

对照 _probe_r94.py 的 A 组夹具（kind='h', aFix=True, dragB=True），在页内直接问
dragAxisLock(B) 返回什么、S.anc 长什么样、dirLock 有没有、以及 pointerdown 之后
grab.axis 到底有没有被写进去。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 110)
print("R94g 诊断：dragAxisLock 为何不生效   基线 = %s" % HTML)
print("=" * 110)

SETUP = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=(cfg.mode||'high');
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;MW.engine.gravity.y=GRAV/1000;
  var hA=45,hB=45,L=250,R=cfg.R,X0=cfg.X0;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S=makeSpring(X0,R,X0+L,R);
  var A=box(X0,R+hA+8,hA),B=box(X0+L,R-hB-8,hB);
  springTryAnchor(S);
  if(cfg.aFix){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  window.__A=A;window.__B=B;window.__S=S;
  window.__DRAG=B;
  return {err:null};}"""

PROBE = r"""()=>{
  var S=window.__S,B=window.__B,A=window.__A;
  var anc=(S.anc||[]).map(function(a){return a?{hasB:!!a.B,sameAsA:a.B===A,sameAsB:a.B===B,kind:a.B?('kind:'+a.B.kind):null,fixed:a.B?!!a.B.fixed:null,static:a.B&&a.B.mb?!!a.B.mb.isStatic:null}:null;});
  var r=null,err=null;
  try{r=dragAxisLock(B);}catch(e){err=String(e);}
  return {hasFn:typeof dragAxisLock==='function',
          r:r, err:err,
          dirLock:S.dirLock?{ux:S.dirLock.ux,uy:S.dirLock.uy,mx:S.dirLock.mx,my:S.dirLock.my}:(S.dirLock===null?'null':'undefined'),
          anc:anc,
          bodiesKinds:bodies.map(function(b){return b.kind+(b.dead?'(dead)':'');}),
          supA:(typeof railHostSupported==='function')?railHostSupported(A):'nofn',
          supB:(typeof railHostSupported==='function')?railHostSupported(B):'nofn'};}"""

GRABSTATE = r"""()=>({grab:window.grab?{kind:window.grab.kind,axis:window.grab.axis,ax0:window.grab.ax0,ay0:window.grab.ay0,gx:window.grab.gx,gy:window.grab.gy,objIsB:window.grab.obj===window.__B}:null})"""


def main():
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        pg.evaluate(SETUP, {"kind": "h", "X0": 420, "R": 702, "aFix": True})
        pg.wait_for_timeout(1200)
        d = pg.evaluate(PROBE)
        print("\n[静态探问] dragAxisLock(B) →")
        for k in ("hasFn", "err", "r"):
            print("   %-8s = %s" % (k, d.get(k)))
        print("   dirLock  = %s" % (d.get("dirLock"),))
        print("   anc      = %s" % (d.get("anc"),))
        print("   supA=%s supB=%s" % (d.get("supA"), d.get("supB")))
        print("   bodies   = %s" % (d.get("bodiesKinds"),))

        # 真鼠标按下（不移动）后看 grab.axis
        gx, gy = pg.evaluate("()=>{var B=window.__B;return [B.mb.position.x-B.hw,B.mb.position.y];}")
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(120)
        gs = pg.evaluate(GRABSTATE)
        print("\n[按下后] grab 状态 → %s" % (gs,))
        pg.mouse.up()
        print("\n完成")
    print("=" * 110)


if __name__ == "__main__":
    main()
