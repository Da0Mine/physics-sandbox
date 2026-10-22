# -*- coding: utf-8 -*-
"""_diag_r143w_loadlimit.py —— 「底下的重物超过一定限度就直直往下坠」到底卡在哪？

用户（2026-10-18）：「那个弹簧还是没有修好，只要底下的重物超过一定限度，
就会发生直直往下坠落」。

上一轮我只把**竖直加速度限幅**改成了按「个数」算。这次要量的是**另外两道闸**：
  ① `f=clamp(…,-fmax,fmax)` 里的 `fmax = springFMax(keff)`（ks=250 时 = 40000）—— **不随载荷变**；
  ② `limY = (1.35 + N − 1)·g·m·gain` —— 按**个数** N，而真正需要的是按**质量**。

扫两组：
  A 个数：N = 1..8，每个 m=1        （等质量 ⇒ N 与 Σm 等价）
  B 质量：N = 3，质量 (1,1,m3) m3=1..5（**个数不变、总重变大** ⇒ 能分辨①和②）
判据式读数：末窗伸长 / 理论 mg总/k。
运行：`python _diag_r143w_loadlimit.py [html]`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
WIN = (os.environ.get('WIN') == '1')

SETUP = r"""([n, mList])=>{
  clearAll(); TIME_SCALE=3;
  /* ★R=16 / 间距 36.6（=2×(R+墨厚2.3)，与录屏那组同比例）：8 个也不会够到地面 */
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
    /* ★★R143w：**两边都要改** —— 弹簧力通道读 `B.mass`，而 Gravity 走 Matter 的 `mb.mass`。
         只改 JS 侧的话重力不变 ⇒ 会量出「加质伸长不动」的假结论（第一版就这么错）。 */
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
  return {n:n, M:+M.toFixed(2), keff:(typeof springKEff==='function')?springKEff(s.ks):s.ks,
          fmax:(typeof springFMax==='function')?springFMax(springKEff(s.ks)):-1,
          GRAV:(typeof GRAV!=='undefined')?GRAV:0, kSSum:null};
}"""


def run(s, n, mList, secs=9.0):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(150)
    info = pg.evaluate(SETUP, [n, mList])
    pg.wait_for_timeout(int(secs * 1000))
    tr = pg.evaluate("()=>window.__TR")
    if WIN:
        nf = len(tr)
        parts = []
        for k in range(6):
            a, b2 = int(k * nf / 6), int((k + 1) * nf / 6)
            w = [r[0] for r in tr[a:b2]]
            if len(w) > 4:
                parts.append("%d%%:%6.1f" % (k * 16, max(w) - min(w)))
        print("     振幅走势 " + "  ".join(parts))
    win = tr[-50:] if len(tr) > 60 else tr
    ext = sum(r[0] for r in win) / max(1, len(win))
    amp = (max(r[0] for r in win) - min(r[0] for r in win)) if win else 0
    bot = win[-1][1] if win else 0
    need = info["M"] * info["GRAV"] / info["keff"]      # 需要的静伸长
    print("  N=%d Σm=%.1f ｜ 伸长 %7.2f ｜ 理论 %7.2f ｜ 比 %5.2f ｜ 振幅 %6.2f ｜ "
          "最低圆 y=%6.1f ｜ fmax=%.0f 需要力=%.0f%s" % (
              n, info["M"], ext, need, (ext / need if need else 0), amp, bot,
              info["fmax"], info["M"] * info["GRAV"],
              "  ← 顶到 fmax" if info["M"] * info["GRAV"] > info["fmax"] else ""))
    return ext, need, bot


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        print("=" * 118)
        print(" 弹簧载荷极限扫描 ｜ 产品=%s" % HTML)
        print("=" * 118)
        if WIN:
            for n in (3, 5, 8):
                run(s, n, None, 16.0)
            print("R143W_LOADLIMIT_DIAG_DONE: True")
            return
        print(" A 组：个数 N=1..8（每个 m=1）")
        for n in range(1, 9):
            run(s, n, None)
        print(" B 组：个数固定 3，把**最下面那个**加质（m3 = 1,2,3,4,5）")
        for m3 in (1, 2, 3, 4, 5):
            run(s, 3, [1, 1, m3])
        print(" 页内错误：%s" % s.pageerrors[:3])
        print("R143W_LOADLIMIT_DIAG_DONE: True")


if __name__ == "__main__":
    main()
