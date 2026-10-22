# -*- coding: utf-8 -*-
"""_probe_r143u_chain123.py —— R143-u 的**端到端**判据：三条链自由悬挂必须落到 1:2:3。

（这是上一轮没做成的那条。「三条链自由悬挂落到 1:2:3」= 用户原始诉求的可观测形态。）

夹具（全部用产品自己的构造器，从零搭，**不碰录屏**）：
  天花板（长条、static）—— 三组并排，X=300/640/980：
    组A：spring → 圆                 （1 个）
    组B：spring → 圆 —hinge— 圆      （2 个）
    组C：spring → 圆 —hinge— 圆 —hinge— 圆（3 个）
  ★几何抄录屏实测：R=28、圆心距 **60.6**（不是 2R！2R 会让两个圆互埋 4.65px，
    Matter 每帧强行分开 ⇒ 能量泵，实测机械能从 32k 涨到 1.1M）。
  ★时间倍率 3×（每帧多跑子帧，物理步长不变）跑 12s ⇒ ≈36s 物理时间，
    默认阻尼 ζ≈0.03 的欠阻尼需要这么久才落定。

判据（A1~A3 是「伸长量」三条，A4 钉「真的静止」，A5 钉几何，A6 钉没掉到地上）：
  A1 组A 伸长 = mg/k（±8%）                —— 校准：这条不成立说明量尺本身坏了
  A2 组B / 组A ∈ [1.85, 2.15]              —— 2 个 ≈ 2×
  A3 组C / 组A ∈ [2.75, 3.30]              —— 3 个 ≈ 3×（**改前在这里红**：上限被顶死在
                                                2.25g，3g 吊不住 ⇒ 一路掉到地面）
  A4 末窗振幅：A ≤ 1.0px、B ≤ 1.2px、C ≤ 4.0px（静止态，不是抓了一个瞬间）
  A5 三组的横向偏移 |dx| ≤ 0.5px（链是竖直的 ⇒ 上面量的确实是轴向伸长）
  A6 组C 最下面那个圆**没落到地面**（y < 地面 − 20）
运行：`python _probe_r143u_chain123.py [html]`   末行：`R143U_CHAIN123_ALL_OK: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=3;          /* 3× 子帧：物理步长不变，只让欠阻尼快点落定 */
  var TOPY=30, TOP=150, R=28, D=60.6, XS=[300,640,980];
  var ceil=mkBoundary([[60,20],[1220,20],[1220,32],[60,32]],{closed:true,shape:'poly'});
  ceil.fixed=true;
  if(ceil.mb){Matter.Body.setStatic(ceil.mb,true);Matter.Sleeping.set(ceil.mb,false);}
  window.__G=[];
  for(var gi=0;gi<3;gi++){
    var X=XS[gi], n=gi+1, cs=[];
    for(var i=0;i<n;i++){
      var cy=TOP+i*D;
      var o=shapeOutline('circle', X-R, cy-R, X+R, cy+R);
      var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
      c.x=X;c.y=cy;
      if(c.mb)Matter.Body.setPosition(c.mb,{x:X,y:cy});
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
    window.__G.push({X:X,n:n,s:s,cs:cs});
  }
  window.__TR=[];
  (function rec(){
    var row=[], G=window.__G;
    for(var i=0;i<G.length;i++){
      var g=G[i], S=g.s;
      if(!S||S.dead){row.push(null);continue;}
      var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
      var cls=g.cs[g.n-1];
      row.push([+(d-(S.len||0)).toFixed(3), +(cls.y||0).toFixed(2), +((cls.x||0)-g.X).toFixed(2)]);
    }
    window.__TR.push(row);
    /* ★★★R143-u：**按「真的落定」判收工，不按墙钟**。
       并行回归（PAR=3）时帧率会掉，而 `stepMatter` 每帧最多推进 4 个 1/60 子步
       ⇒ 12s 墙钟可能只跑出十几秒物理时间 ⇒ 采样窗口停在半路 ⇒ A4 随机红
       （第一版就是这样被判 flaky 的）。改成：末 60 帧三组振幅都够小 ⇒ 置 __SETTLED。 */
    if(window.__TR.length>120){
      var okl=true;
      for(var gi2=0;gi2<3&&okl;gi2++){
        var vs=[];
        for(var q2=window.__TR.length-60;q2<window.__TR.length;q2++){
          var r2=window.__TR[q2]; if(r2&&r2[gi2])vs.push(r2[gi2][0]);
        }
        var lim=[0.30,0.30,1.00][gi2];   /* 比 A4 的断言阈值更紧：等它真的静下来 */
        if(vs.length<30)okl=false;
        else if(Math.max.apply(null,vs)-Math.min.apply(null,vs)>lim)okl=false;
      }
      if(okl)window.__SETTLED=true;
    }
    if(window.__TR.length<2600) requestAnimationFrame(rec);
  })();
  var ke=(typeof springKEff==='function')?springKEff(window.__G[0].s.ks):window.__G[0].s.ks;
  return {keff:ke, GRAV:(typeof GRAV!=='undefined')?GRAV:0,
          lens:window.__G.map(function(g){return g.s.len;}),
          bodyN:bodies.length,
          groundY:(typeof groundY!=='undefined')?groundY:null,
          hingeDep:(function(){
            var out=[];
            for(var i=0;i<window.__G.length;i++){
              var g=window.__G[i];
              for(var k=1;k<g.n;k++){
                if(typeof hingePairDepth==='function')
                  out.push(+hingePairDepth(g.cs[k-1].mb,g.cs[k].mb).toFixed(2));
              }
            }
            return out;
          })()};
}"""

TRACE = "()=>window.__TR"


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 96)
        print(" R143-u 端到端：三条链自由悬挂 1 : 2 : 3 ｜ 产品=%s" % HTML)
        print("=" * 96)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(200)
        init = pg.evaluate(SETUP)
        print("  GRAV=%s keff=%s len=%s 只数=%d 地面 y=%s 铰链互埋=%s" % (
            init["GRAV"], init["keff"], init["lens"], init["bodyN"],
            init["groundY"], init["hingeDep"]))
        try:
            pg.wait_for_function("()=>window.__SETTLED===true", timeout=60000)
            print("  已落定（末 60 帧三组振幅都 < 判据阈值）")
        except Exception:
            print("  ★60s 内没落定 —— 照样读末窗，让 A4 如实报红")
        pg.wait_for_timeout(120)
        tr = pg.evaluate(TRACE)
        print("  采样 %d 帧" % len(tr))

        win, amp, dx, boty = [], [], [], []
        for gi in range(3):
            ds, dxs, ys = [], [], []
            for r in tr[-60:]:
                if r[gi]:
                    ds.append(r[gi][0]); dxs.append(r[gi][2]); ys.append(r[gi][1])
            if not ds:
                win.append(None); amp.append(1e9); dx.append(1e9); boty.append(None)
                continue
            win.append(sum(ds) / len(ds))
            amp.append(max(ds) - min(ds))
            dx.append(max(abs(v) for v in dxs))
            boty.append(ys[-1])

        mgk = init["GRAV"] / init["keff"]
        print("  理论 mg/k = %.2f px（1 个）" % mgk)
        for gi in range(3):
            print("    组%d（%d 个）：伸长 %.2f｜振幅 %.2f｜|dx| %.2f｜最低圆 y=%s" % (
                gi + 1, gi + 1, win[gi] or 0, amp[gi], dx[gi],
                "%.1f" % boty[gi] if boty[gi] is not None else "-"))

        s.chk("A1 组A 伸长 = mg/k（±8%）",
              win[0] is not None and abs(win[0] - mgk) <= mgk * 0.08,
              "实测 %.2f / 理论 %.2f" % (win[0] or 0, mgk))
        r2 = (win[1] / win[0]) if (win[0] and win[1] is not None) else 0
        r3 = (win[2] / win[0]) if (win[0] and win[2] is not None) else 0
        s.chk("A2 组B = 2× 组A（[1.85, 2.15]）", 1.85 <= r2 <= 2.15, "比值 %.3f" % r2)
        s.chk("A3 ★组C = 3× 组A（[2.75, 3.30]）", 2.75 <= r3 <= 3.30, "比值 %.3f" % r3)
        s.chk("A4 末窗已静止（A≤1.0 / B≤1.2 / C≤4.0px）",
              amp[0] <= 1.0 and amp[1] <= 1.2 and amp[2] <= 4.0,
              "振幅 %.2f / %.2f / %.2f" % (amp[0], amp[1], amp[2]))
        s.chk("A5 三条链都竖直（|dx|≤0.5px）",
              max(dx) <= 0.5, "最大 |dx| = %.2f" % max(dx))
        gy = init["groundY"]
        # ★量「圆的底边」而不是圆心：圆心离地 R(=28) 是正常的（链挂在那儿），
        #   只有底边贴地才说明「吊不住、掉下去了」。改前基线实测圆心 609.8 ⇒ 底边 637.8
        #   而地面 640 ⇒ 差 2.2px = 压在地面上。
        bottom = (boty[2] + 28) if boty[2] is not None else None
        s.chk("A6 ★组C 最下面的圆没落到地面（底边离地 >10px）",
              bottom is not None and (gy is None or bottom < gy - 10),
              "圆的底边 y=%.1f ｜ 地面 %s" % (
                  bottom if bottom is not None else -1, gy))
        print("  页内错误：%s" % s.pageerrors[:3])
        print("R143U_CHAIN123_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
