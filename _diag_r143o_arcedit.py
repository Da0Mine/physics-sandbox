# -*- coding: utf-8 -*-
"""诊断：弧在**形状调节模式**下拖两个端点手柄 / 半径手柄时，**什么在动**。

用户第九批原话：
> 「不是说了那个形状调节模式时这些形状要固定吗，怎么**那个弧没有固定**，
>   还有在弧**调节两边弧长**时，也显示两条连接弧的两个端点和圆心的半径，及其在圆心的夹角，
>   用来显示弧的角度」

逐帧量（页面内 rAF 采样，Python 往返太慢）：
  · `c`   = 弧心（`arcWorldCenter`）
  · `e0/e1` = 两个端点（`arcEndWorld`）
  · `span` = `|a1−a0|`（弧的张角，度）
  · `stat` = `B.mb.isStatic`
三档：
  A 拖**端点 0** 手柄（用户说的「调节两边弧长」）
  B 拖**半径**手柄（弧线上、远离端点处）
  C 静止基线（不做任何拖动，纯跑 2s）
末行：`R143O_ARCEDIT_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('arc',700,380);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:false,ell:r.ell,arcs:r.arcs});
  if(!B)return {err:'no-arc'};
  B.__id='arc';window.__B=B;paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();

  window.__SAMP=[];window.__SON=false;
  var p0=arcEndWorld(B,0),p1=arcEndWorld(B,1),wc=arcWorldCenter(B);
  var am=(B.ell.a0+B.ell.a1)/2;
  var pMid={x:wc.x+Math.cos(am)*B.ell.rx, y:wc.y+Math.sin(am)*B.ell.ry};
  function tick(){
    var B2=window.__B;
    if(window.__SON&&B2&&!B2.dead&&B2.ell){
      var c2=arcWorldCenter(B2), q0=arcEndWorld(B2,0), q1=arcEndWorld(B2,1);
      window.__SAMP.push([+c2.x.toFixed(3),+c2.y.toFixed(3),
                          +q0.x.toFixed(3),+q0.y.toFixed(3),
                          +q1.x.toFixed(3),+q1.y.toFixed(3),
                          +((B2.ell.a1-B2.ell.a0)*180/Math.PI).toFixed(3),
                          (B2.mb&&B2.mb.isStatic)?1:0]);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  TIME_SCALE=1;
  return {ok:true,wshape:B.wshape,wedit:!!B.wedit,
          c:[+wc.x.toFixed(3),+wc.y.toFixed(3)],
          e0:[+p0.x.toFixed(3),+p0.y.toFixed(3)],
          e1:[+p1.x.toFixed(3),+p1.y.toFixed(3)],
          rx:B.ell.rx, ry:B.ell.ry, a0:B.ell.a0, a1:B.ell.a1,
          mid:[+pMid.x.toFixed(3),+pMid.y.toFixed(3)],
          mesh:(B.mb&&B.mb.isStatic)?1:0};
}"""


def analyze(tag, samp):
    if not samp:
        print("  %s：**一帧都没采到**" % tag)
        return None
    c0 = (samp[0][0], samp[0][1])
    e00 = (samp[0][2], samp[0][3])
    e10 = (samp[0][4], samp[0][5])
    dc = max(math.hypot(r[0] - c0[0], r[1] - c0[1]) for r in samp)
    de0 = max(math.hypot(r[2] - e00[0], r[3] - e00[1]) for r in samp)
    de1 = max(math.hypot(r[4] - e10[0], r[5] - e10[1]) for r in samp)
    sp = [r[6] for r in samp]
    nstat = sum(1 for r in samp if r[7] == 1)
    print("  %s：采样 %d 帧 ｜ static %d/%d" % (tag, len(samp), nstat, len(samp)))
    print("      弧心最大漂移 %.2fpx ｜ 端点0 最大移动 %.2fpx ｜ 端点1 最大移动 %.2fpx ｜ 张角 %.2f° → %.2f°"
          % (dc, de0, de1, sp[0], sp[-1]))
    return dict(dc=dc, de0=de0, de1=de1)


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ── C 静止基线 ──
        st = pg.evaluate(SETUP)
        if st.get("err"):
            print("  夹具失败：", st["err"])
            return
        print("  夹具：弧心 %s 端点0 %s 端点1 %s ｜ rx=%.1f a0=%.3f a1=%.3f ｜ static=%d"
              % (st["c"], st["e0"], st["e1"], st["rx"], st["a0"], st["a1"], st["mesh"]))
        pg.evaluate("()=>{window.__SAMP=[];window.__SON=true;}")
        pg.wait_for_timeout(2000)
        analyze("C 静止基线（只跑物理）", pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}"))

        # ── A 拖端点 0 ──
        st = pg.evaluate(SETUP)
        ax, ay = st["e0"]
        pg.mouse.move(ax, ay)
        pg.wait_for_timeout(120)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        pg.evaluate("()=>{window.__SAMP=[];window.__SON=true;}")
        for k in range(1, 21):
            th = -0.9 + k * 0.06
            tx = st["c"][0] + math.cos(th) * st["rx"]
            ty = st["c"][1] + math.sin(th) * st["ry"]
            pg.mouse.move(tx, ty)
            pg.wait_for_timeout(22)
        gk = pg.evaluate("()=>({k:(grab&&grab.kind)||null,e:(grab&&grab.end)})")
        pg.wait_for_timeout(120)
        a = analyze("A 拖端点0手柄（grab=%s/%s）" % (gk["k"], gk["e"]),
                    pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}"))
        pg.mouse.up()
        pg.wait_for_timeout(200)

        # ── B 拖半径手柄（弧中点）──
        st = pg.evaluate(SETUP)
        mx, my = st["mid"]
        pg.mouse.move(mx, my)
        pg.wait_for_timeout(150)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        pg.evaluate("()=>{window.__SAMP=[];window.__SON=true;}")
        ux, uy = mx - st["c"][0], my - st["c"][1]
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        for k in range(1, 13):
            pg.mouse.move(mx + ux * 8 * k, my + uy * 8 * k)
            pg.wait_for_timeout(22)
        gk2 = pg.evaluate("()=>({k:(grab&&grab.kind)||null,e:(grab&&grab.edge)})")
        pg.wait_for_timeout(120)
        b = analyze("B 拖半径手柄（grab=%s/%s）" % (gk2["k"], gk2["e"]),
                    pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}"))
        pg.mouse.up()
        pg.wait_for_timeout(150)

        print("")
        print("  判读：A 档里如果**弧心也动了**，那就是用户说的『弧没有固定』。")
        print("页内异常：", s.pageerrors[:3])
        print("R143O_ARCEDIT_MEASURED: True")


if __name__ == "__main__":
    main()
