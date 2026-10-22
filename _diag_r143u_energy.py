# -*- coding: utf-8 -*-
"""_diag_r143u_energy.py —— 能量账：n=2 链条在 GRAV=0 下机械能守恒吗？

保守系统（GRAV=0、damp=0）里总机械能必须恒定：
    E = ½·Σ m_i·|v_i|² + ½·k·(d−len)²
只要 E 上涨 ⇒ 有通道在注入能量。再按帧打印「哪一帧涨、当时铰链处在什么状态」：
    折叠偏差 |fold−_hFold0|、两宿主角速度、铰链互埋深度、弹簧伸长
⇒ 涨幅与哪个量同步，就是它。
运行：`python _diag_r143u_energy.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""([n, damp])=>{
  clearAll(); TIME_SCALE=1;
  try{ GRAV=0; }catch(e){}
  var TOPY=30, TOP=150, R=26, D=2*R, X=420;
  var ceil=mkBoundary([[X-200,20],[X+200,20],[X+200,32],[X-200,32]],{closed:true,shape:'poly'});
  ceil.fixed=true; if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  var cs=[];
  for(var i=0;i<n;i++){
    var cy=TOP+i*D;
    var o=shapeOutline('circle', X-R, cy-R, X+R, cy+R);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
    c.x=X;c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:X,y:cy});
    c.vx=0;c.vy=0; cs.push(c);
  }
  var s=makeSpring(X,TOPY,X,TOP-R);
  s.e0.x=X;s.e0.y=TOPY;s.e1.x=X;s.e1.y=TOP-R;
  s.anc[0]={B:ceil};s.anc[1]={B:cs[0]};
  springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
  if(damp!=null)s.damp=damp;
  var hs=[];
  for(var k=1;k<n;k++){
    var h=makeHinge(X,(cs[k-1].y+cs[k].y)/2);
    h.anc[0]={B:cs[k-1]};h.anc[1]={B:cs[k]};
    springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
    hs.push(h);
  }
  var ke=(typeof springKEff==='function')?springKEff(s.ks):s.ks;
  window.__S=s; window.__CS=cs; window.__HS=hs; window.__KE=ke;
  window.__TR=[];
  (function rec(){
    var S=window.__S,C=window.__CS,H=window.__HS,ke2=window.__KE;
    if(S&&!S.dead){
      var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
      var KE=0,AV=[];
      for(var i=0;i<C.length;i++){
        var v=C[i].mb&&C[i].mb.velocity?C[i].mb.velocity:{x:0,y:0};
        KE+=0.5*((C[i].mass&&C[i].mass>0)?C[i].mass:1)*((v.x*60)*(v.x*60)+(v.y*60)*(v.y*60));
        AV.push(C[i].mb&&C[i].mb.angularVelocity?+C[i].mb.angularVelocity.toFixed(4):0);
      }
      var PE=0.5*ke2*(d-S.len)*(d-S.len);
      var foldD=null,dep=null;
      if(H.length){
        var h=H[0];
        var px=(h.e0.x+h.e1.x)/2,py=(h.e0.y+h.e1.y)/2;
        var fold=Math.atan2(C[1].y-py,C[1].x-px)-Math.atan2(C[0].y-py,C[0].x-px);
        foldD=(h._hFold0==null)?null:+(fold-h._hFold0).toFixed(4);
        if(typeof hingePairDepth==='function'&&C[0].mb&&C[1].mb)
          dep=+hingePairDepth(C[0].mb,C[1].mb).toFixed(2);
      }
      window.__TR.push([+KE.toFixed(1),+PE.toFixed(1),+(KE+PE).toFixed(1),
                        +(d-S.len).toFixed(2),foldD,dep,AV]);
    }
    if(window.__TR.length<900) requestAnimationFrame(rec);
  })();
  return {n:n, keff:ke, damp:(s.damp!=null?s.damp:'def'), GRAV:GRAV, len:s.len};
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 104)
        print(" 能量账（GRAV=0 / damp=0）：n=2 链条 ｜ 产品=%s" % HTML)
        print("=" * 104)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(150)
        info = pg.evaluate(SETUP, [2, 0])
        print("  keff=%s damp=%s GRAV=%s" % (info["keff"], info["damp"], info["GRAV"]))
        pg.wait_for_timeout(8000)
        tr = pg.evaluate("()=>window.__TR")
        print("  采样 %d 帧" % len(tr))
        print("  %5s %10s %10s %10s %9s %9s %8s %s" % (
            "帧", "KE", "PE", "E=KE+PE", "伸长", "fold偏差", "互埋", "角速度"))
        for i in range(0, len(tr), 15):
            r = tr[i]
            print("  %5d %10.1f %10.1f %10.1f %9.2f %9s %8s %s" % (
                i, r[0], r[1], r[2], r[3],
                "%.4f" % r[4] if r[4] is not None else "-",
                "%.2f" % r[5] if r[5] is not None else "-",
                str(r[6])))
        if tr:
            es = [r[2] for r in tr]
            print("  E：起=%.1f 末=%.1f 最小=%.1f 最大=%.1f ⇒ 净变化 %+.1f%%" % (
                es[0], es[-1], min(es), max(es),
                (es[-1] - es[0]) / max(1.0, abs(es[0])) * 100))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143U_ENERGY_DIAG_DONE: True")


if __name__ == "__main__":
    main()
