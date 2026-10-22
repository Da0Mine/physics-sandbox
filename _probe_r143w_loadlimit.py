# -*- coding: utf-8 -*-
"""_probe_r143w_loadlimit.py —— R143-w：弹簧的**载荷上限**必须按「质量」算。

用户（2026-10-18）：「那个弹簧还是没有修好，只要底下的**重物超过一定限度**，
就会发生直直往下坠落」。

病根（实测，`_diag_r143w_loadlimit.py`）：R143-u 把竖直限幅写成了 `(1.35 + N − 1)·g`，
其中 N 是**体数**。某个体被调重（面板 `wmass`）后，链条需要 `Σm·g`，而限幅只给 `N·g`：
  m3=3 → 伸长 110.86（理论 52.00）｜**m3=4 → 382.80，直接压到地面**（需要 15600 的力，上限 14517）。
改法：限幅与力上限都按**载荷总质量** M 算（等质量时与 R143-u 逐位相同）。

夹具：天花板 + N 个圆（间距 36.6、R=16），圆之间用铰链；圆心的质量**两边一起改**
（`B.mass` 给弹簧力通道、`mb.mass` 给 Matter 重力 —— 只改一边会量出「加质伸长不动」的假结论）。

判据（每档都要求末窗**均值** ≈ `Σm·g/k`，且最下面的圆**没落到地面**）：
  L1 (3 个, 1/1/1) → 31.20px      L2 (3 个, 1/1/2) → 41.60px
  L3 (3 个, 1/1/4) → 62.40px ★改前必红（382.80）
  L4 (5 个, 全 1)  → 52.00px      L5 (3 个, 1/1/5) → 72.80px ★改前必红
  L6 全程无 JS 异常
运行：`python _probe_r143w_loadlimit.py [html]`   末行：`R143W_LOADLIMIT_ALL_OK: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""([n, mList])=>{
  clearAll(); TIME_SCALE=3;
  var TOPY=30, TOP=100, R=16, D=36.6, X=420;
  var ceil=mkBoundary([[X-260,20],[X+260,20],[X+260,32],[X-260,32]],{closed:true,shape:'poly'});
  ceil.fixed=true;
  if(ceil.mb){Matter.Body.setStatic(ceil.mb,true);Matter.Sleeping.set(ceil.mb,false);}
  var cs=[];
  for(var i=0;i<n;i++){
    var cy=TOP+i*D;
    var o=shapeOutline('circle', X-R, cy-R, X+R, cy+R);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
    c.x=X;c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:X,y:cy});
    c.vx=0;c.vy=0;
    var mm=(mList&&mList[i]!=null)?mList[i]:1;
    c.mass=mm;
    if(c.mb)Matter.Body.setMass(c.mb,c.mb.mass*mm);
    cs.push(c);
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
  window.__S=s; window.__C=cs; window.__TR=[];
  (function rec(){
    var S=window.__S;
    if(S&&!S.dead){
      var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
      var bot=window.__C[window.__C.length-1];
      window.__TR.push([+(d-(S.len||0)).toFixed(2), +(bot.y||0).toFixed(1)]);
    }
    if(window.__TR.length<2600) requestAnimationFrame(rec);
  })();
  var M=0; for(var q=0;q<cs.length;q++)M+=(cs[q].mass||1);
  return {n:n, M:+M.toFixed(2),
          keff:(typeof springKEff==='function')?springKEff(s.ks):s.ks,
          GRAV:(typeof GRAV!=='undefined')?GRAV:0,
          groundY:(typeof groundY!=='undefined')?groundY:null};
}"""


def run(s, n, mList, secs=7.0):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(150)
    info = pg.evaluate(SETUP, [n, mList])
    pg.wait_for_timeout(int(secs * 1000))
    tr = pg.evaluate("()=>window.__TR")
    win = tr[-40:] if len(tr) > 60 else tr
    ext = sum(r[0] for r in win) / max(1, len(win))
    need = info["M"] * info["GRAV"] / info["keff"]
    bot = win[-1][1] if win else 0
    bottomEdge = bot + 16
    print("    伸长 %7.2f ｜ 理论 %7.2f ｜ 比 %5.3f ｜ 最低圆底边 %6.1f ｜ 地面 %s" % (
        ext, need, (ext / need if need else 0), bottomEdge, info["groundY"]))
    return ext, need, bottomEdge, info["groundY"]


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        print("=" * 96)
        print(" R143-w 弹簧载荷（按质量）｜ 产品=%s" % HTML)
        print("=" * 96)
        cases = [
            ("L1 (3 个, 1/1/1)", 3, None),
            ("L2 (3 个, 1/1/2)", 3, [1, 1, 2]),
            ("L3 (3 个, 1/1/4) ★", 3, [1, 1, 4]),
            ("L4 (5 个, 全 1)", 5, None),
            ("L5 (3 个, 1/1/5) ★", 3, [1, 1, 5]),
        ]
        res = {}
        for name, n, ml in cases:
            print("  %s" % name)
            res[name] = run(s, n, ml)
            print("")

        def ok(key, tol=0.10):
            ext, need, be, gy = res[key]
            ratio = ext / need if need else 0
            return abs(ratio - 1) <= tol and (gy is None or be < gy - 10), ratio

        for key, tag in (("L1 (3 个, 1/1/1)", "L1"),
                         ("L2 (3 个, 1/1/2)", "L2"),
                         ("L3 (3 个, 1/1/4) ★", "L3"),
                         ("L4 (5 个, 全 1)", "L4"),
                         ("L5 (3 个, 1/1/5) ★", "L5")):
            good, ratio = ok(key)
            ext, need, be, gy = res[key]
            s.chk(tag + " 伸长 = Σm·g/k（±10%）且没掉到地面", good,
                  "比 %.3f ｜ 底边 %.1f / 地面 %s" % (ratio, be, gy))
        s.chk("L6 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("R143W_LOADLIMIT_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
