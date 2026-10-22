# -*- coding: utf-8 -*-
"""_diag_r143u_chain123.py —— 「三条链自由悬挂应该落到 1:2:3」的逐帧量测。

夹具（全部用产品自己的构造器，从零搭）：
  天花板(static) —— 三组，各自 X 相隔 340：
    组A：spring → 圆1                              （1 个）
    组B：spring → 圆1 —hinge— 圆2                   （2 个）
    组C：spring → 圆1 —hinge— 圆2 —hinge— 圆3       （3 个）
  圆 R=26、圆心间距 = 2R（恰好相切，铰链销落在切点 ⇒ 与两个圆心共线 ⇒ 无力矩）。
  弹簧 len=110 / ks=250 默认值。

输出：每 20 帧三组的 (伸长, 最低圆 y, 横向偏移 dx)，末窗统计（收敛判定）。
运行：`python _diag_r143u_chain123.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=3;   /* ★3× 时间倍率：每帧多跑 3 个子帧，物理步长不变 */
  var TOPY=30, TOP=150, R=28, D=60.6, XS=[300,640,980];  /* ★按录屏实测：R=28、圆心距 60.6（互埋≈0） */
  var ceil=mkBoundary([[60,20],[1220,20],[1220,32],[60,32]],{closed:true,shape:'poly'});
  ceil.fixed=true; if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  window.__G=[];
  for(var gi=0;gi<3;gi++){
    var X=XS[gi], n=gi+1, cs=[];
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
    for(var k=1;k<n;k++){
      var h=makeHinge(X,(cs[k-1].y+cs[k].y)/2);
      h.anc[0]={B:cs[k-1]};h.anc[1]={B:cs[k]};
      springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
    }
    window.__DEP=window.__DEP||[];
    for(var q=1;q<n;q++){
      var hh2=null;
      for(var z=0;z<bodies.length;z++){
        var S2=bodies[z];
        if(S2&&S2.kind==='S'&&S2.hinge&&S2.anc&&S2.anc[0]&&S2.anc[0].B===cs[q-1])hh2=S2;
      }
      if(hh2&&typeof hingePairDepth==='function'&&cs[q-1].mb&&cs[q].mb)
        window.__DEP.push(+hingePairDepth(cs[q-1].mb,cs[q].mb).toFixed(2));
    }
    window.__G.push({X:X,n:n,s:s,cs:cs,len:s.len,ks:s.ks});
  }
  window.__TR=[];
  (function rec(){
    var row=[], G=window.__G;
    for(var i=0;i<G.length;i++){
      var g=G[i], S=g.s;
      if(!S||S.dead){row.push(null);continue;}
      var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
      var cls=g.cs[g.n-1];
      row.push([+d.toFixed(2), +(cls.y||0).toFixed(2), +((cls.x||0)-g.X).toFixed(2)]);
    }
    window.__TR.push(row);
    if(window.__TR.length<1200) requestAnimationFrame(rec);
  })();
  return {GRAV:(typeof GRAV!=='undefined')?GRAV:null,
          lens:window.__G.map(function(g){return g.len;}),
          kss:window.__G.map(function(g){return g.ks;}),
          keffs:window.__G.map(function(g){return (typeof springKEff==='function')?springKEff(g.ks):-1;}),
          d0:window.__G.map(function(g){return +Math.hypot(g.s.e1.x-g.s.e0.x,g.s.e1.y-g.s.e0.y).toFixed(2);}),
          topYs:window.__G.map(function(g){return +g.cs[0].y.toFixed(1);}),
          botYs:window.__G.map(function(g){return +g.cs[g.n-1].y.toFixed(1);}),
          bodyN:bodies.length, deps:(window.__DEP||[])};
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 96)
        print(" R143-u 三条链自由悬挂 1:2:3 ｜ 产品=%s" % HTML)
        print("=" * 96)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(200)
        init = pg.evaluate(SETUP)
        print("  GRAV=%s 只数=%s len=%s ks=%s keff=%s 起手 d0=%s" % (
            init["GRAV"], init["bodyN"], init["lens"], init["kss"],
            init["keffs"], init["d0"]))
        print("  起手最低圆 y=%s ｜ 铰链互埋深度=%s" % (init["botYs"], init.get("deps")))
        pg.wait_for_timeout(12000)
        tr = pg.evaluate("()=>window.__TR")
        print("  采样帧数：%d" % len(tr))
        print("  %5s | %-26s | %-26s | %-26s" % ("帧", "A 1个(伸长/最低y/dx)", "B 2个", "C 3个"))
        for i in range(0, len(tr), 20):
            r = tr[i]
            cells = []
            for c in r:
                cells.append("%s" % ("--" if not c else
                                     "%6.2f/%6.1f/%5.1f" % (c[0] - 110, c[1], c[2])))
            print("  %5d | %-26s | %-26s | %-26s" % (i, cells[0], cells[1], cells[2]))
        if tr:
            print("  --- 末 60 帧 ---")
            for gi in range(3):
                ds, ys, dxs = [], [], []
                for r in tr[-60:]:
                    if r[gi]:
                        ds.append(r[gi][0]); ys.append(r[gi][1]); dxs.append(r[gi][2])
                if not ds:
                    continue
                e = [x - 110 for x in ds]
                print("  组%d（%d 个）：伸长 min=%.2f max=%.2f 末=%.2f ｜ 幅度=%.2f ｜ "
                      "最低圆 y=%.1f ｜ 横向 dx min=%.1f max=%.1f" % (
                          gi + 1, gi + 1, min(e), max(e), e[-1], max(e) - min(e),
                          ys[-1], min(dxs), max(dxs)))
            print("  理论 mg/k（按 keff）= %s" %
                  ", ".join("%.2f" % (init["GRAV"] / k) for k in init["keffs"]))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143U_CHAIN123_DIAG_DONE: True")


if __name__ == "__main__":
    main()
