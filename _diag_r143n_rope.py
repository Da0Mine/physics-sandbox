# -*- coding: utf-8 -*-
"""诊断（**第一版，已作废 —— 只作留档，别再拿它下结论**）：③ 绳「绷紧后显示像另一条更长的绳」。

⚠⚠ 作废原因（2026-10-16）：这套夹具**没有牙**。用 `Matter.Body.setVelocity` 甩载荷（900 / 4200）踩到两坑：
   ① 单位是 **step**（Matter 内部 `positionPrev = position − v`）⇒ 900 实为 **54000px/s**，
      载荷一步跳 900px，量到的全是夹具自造的瞬态；
   ② **致命**：新旧两版读数**逐位相同**（B 档 `max|pl−d|` 0.00 vs 0.00、C 档 0.00 vs 0.00、
      超差帧占比 8.6% vs 8.7%），只有 D 档重叠着动（24.1%/53.7% vs 14.8%/22.9%）
      ⇒ 这把尺子**根本没有判别力**，只是看着像在量东西。
   ⇒ **正版** = `_verify_r143n_rope.py`（第二版：绳长故意 180 < 两端 230 ⇒ 每帧必定 conPull 的
     **定常绷紧**夹具）。标定：`max|pl−d|` 改前 37.07px / 改后 0.00px。
   ※留它的唯一价值：**"能跑出数字" ≠ "有判别力"** 这条教训的实物证据（→ `OPS.md` §J）。

----- 以下为原始说明（保留原样）-----
用户逐字：
> 「还有感觉那个绳子拉物体时，**绷紧后**，感觉拉物体的和实际显示的是两个，因为这明明绷紧了，
>   但是我看到的绳子却好像像是没绷紧一样**还在乱晃**，就好像有**两条绳子，一条短一点的拖住物体，
>   一条长一点的作为显示**」

★★怀疑的机制（顺序问题，**先量后改**）：
    `stepSprings` 的绳分支（index.html ≈5202）是
        `ropeVerletStep(B,dt);`   ← ① 按**当前** e0/e1 把链铺成直线（绷直分支）
        `ropeSolve(B,dt,h0,h1);`  ← ② 然后才 conPull/conProj **拉宿主的端点**
    ⇒ ② 把端点拉近之后**没有重刷链** ⇒ 这一帧渲染出来的链，跨的是**被拉之前**的那两个端点
      ⇒ 画出来的绳**比两端真实距离长**（而且还会越过锚点圆点）—— 正是用户说的"两条绳"。

本探针量四条（逐帧、页面内 rAF）：
  · `d`    = 两端真实距离 |e1−e0|
  · `pl`   = **画出来的**那条折线总长（e0 → nodes → e1，与 drawRope 的取点完全一致）
  · `pl−d` = 显示比物理长多少（绷直帧上正确值 = 0）
  · `t`    = 每个节点在 e0→e1 轴上的投影参数（正确应落在 [0,1]；>1 或 <0 = 绳**越过**锚点）
  · `dev`  = 节点到直线的最大垂距（绷直帧上正确值 = 0）
另记 `sag`（物理松弛量 len−d）与是否绷直 `d ≥ len−0.5`。

判据（打印）：**绷直帧**上 `max|pl−d|`、`max_t`、`max_dev` 应全部 ≈ 0；
改前预期 `pl−d` 达几十 px、`max_t` > 1。

末行：`R143N_ROPE_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';

  var AX=cfg.ax||420, AY=cfg.ay||150, AH=40;
  var BX=cfg.bx||420, BY=cfg.by||470, BH=50;

  var anc=mkBoundary([[AX-AH,AY-AH],[AX+AH,AY-AH],[AX+AH,AY+AH],[AX-AH,AY+AH]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'anchor null'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);

  var box=mkBoundary([[BX-BH,BY-BH],[BX+BH,BY-BH],[BX+BH,BY+BH],[BX-BH,BY+BH]],
                     {shape:'poly',closed:true});
  if(!box)return {err:'box null'};

  /* 绳：从锚的下表面到载荷的上表面 —— 距离就是绳长 ⇒ **出生即绷直** */
  var ay2=AY+AH, by2=BY-BH;
  var S=makeRope(AX,ay2,BX,by2);
  if(!S)return {err:'rope null'};
  /* 两端各自锚在宿主表面点上 */
  S.e0.x=AX;S.e0.y=ay2;S.e1.x=BX;S.e1.y=by2;
  S.len=Math.hypot(BX-AX,by2-ay2);
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:box};springAnchorOffset(S,1);
  refreshSpringGeom(S);
  initRopeNodes(S);

  window.__S=S;window.__ANC=anc;window.__BOX=box;

  /* ★逐帧采样：**与 drawRope 完全同源的取点**（e0 → nodes → e1） */
  window.__SAMP=[];window.__SON=false;
  function tick(){
    var S2=window.__S;
    if(window.__SON&&S2&&S2.nodes){
      var ns=S2.nodes,x0=S2.e0.x,y0=S2.e0.y,x1=S2.e1.x,y1=S2.e1.y;
      var dx=x1-x0,dy=y1-y0,d=Math.hypot(dx,dy)||1e-9;
      var pl=0,px=x0,py=y0,minT=1e9,maxT=-1e9,maxDev=0;
      for(var i=0;i<ns.length;i++){
        var q=ns[i];
        pl+=Math.hypot(q.x-px,q.y-py);px=q.x;py=q.y;
        var t=((q.x-x0)*dx+(q.y-y0)*dy)/(d*d);
        if(t<minT)minT=t;if(t>maxT)maxT=t;
        var perp=Math.abs((q.x-x0)*dy-(q.y-y0)*dx)/d;
        if(perp>maxDev)maxDev=perp;
      }
      pl+=Math.hypot(x1-px,y1-py);
      window.__SAMP.push([+(performance.now()).toFixed(1),d,S2.len,pl,pl-d,maxDev,
                          (d>=(S2.len||0)-0.5)?1:0,minT,maxT,ns.length]);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return {ok:true,len:S.len,d0:Math.hypot(BX-AX,by2-ay2),nodes:S.nodes.length,
          ax:AX,ay:ay2,bx:BX,by:by2,
          boxPos:[+box.x.toFixed(1),+box.y.toFixed(1)]};
}"""

GRABP = r"""()=>({sx:window.__BOX.x-window.__BOX.hw*0.9,sy:window.__BOX.y})"""


def summarize(tag, samp):
    taut = [r for r in samp if r[6] == 1]
    print("  %s：采样 %d 帧（其中绷直 %d 帧）" % (tag, len(samp), len(taut)))
    if not taut:
        print("     ！一个绷直帧都没有 ⇒ 没量到东西（夹具要调）")
        return None
    gap = [abs(r[4]) for r in taut]
    dev = [r[5] for r in taut]
    mt = [r[8] for r in taut]
    mn = [r[7] for r in taut]
    worst = max(taut, key=lambda r: abs(r[4]))
    print("     ★显示−物理 |pl−d|：最大 %.2fpx  均值 %.2fpx" % (max(gap), sum(gap) / len(gap)))
    print("     节点垂距 dev：最大 %.2fpx" % max(dev))
    print("     轴向投影 t：min %.3f / max %.3f（正确应落在 [0,1]）" % (min(mn), max(mt)))
    print("     最差帧：d=%.2f len=%.2f pl=%.2f（差 %.2fpx）dev=%.2f t=[%.3f,%.3f]"
          % (worst[1], worst[2], worst[3], worst[4], worst[5], worst[7], worst[8]))
    allgap = [abs(r[4]) for r in samp]
    bad = sum(1 for v in allgap if v > 5.0)
    badt = sum(1 for v in gap if v > 5.0)
    print("     ★稳健口径：**超差帧占比**（|pl−d|>5px）全帧 %d/%d = %.1f%% ｜ 绷直帧 %d/%d = %.1f%%"
          % (bad, len(allgap), 100.0 * bad / max(1, len(allgap)),
             badt, len(gap), 100.0 * badt / max(1, len(gap))))
    return {"maxgap": max(gap), "meangap": sum(gap) / len(gap), "maxdev": max(dev),
            "badpct": 100.0 * bad / max(1, len(allgap)),
            "badtpct": 100.0 * badt / max(1, len(gap)),
            "maxt": max(mt), "mint": min(mn), "ntaut": len(taut), "n": len(samp)}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP, {})
        if st.get("err"):
            print("夹具失败：", st["err"]); return
        print("  夹具：锚(%.0f,%.0f) 载荷(%.0f,%.0f) 绳长=%.1fpx 节点 %d 个"
              % (st["ax"], st["ay"], st["bx"], st["by"], st["len"], st["nodes"]))
        pg.wait_for_timeout(600)

        # ── A 静态：出生即绷直（先确认"静止绷直"本身就是一致的）──
        pg.evaluate("()=>{window.__SAMP=[];window.__SON=true;}")
        pg.wait_for_timeout(1200)
        samp = pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}")
        A = summarize("A 静态悬挂（出生即绷直、不动）", samp)

        # ── B 摆动：给载荷一个横向速度 ⇒ 绳全程绷直、且每帧都要被 conPull 收 ──
        pg.evaluate("()=>{Matter.Body.setVelocity(window.__BOX.mb,{x:900,y:0});"
                    "window.__SAMP=[];window.__SON=true;}")
        pg.wait_for_timeout(2500)
        sampB = pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}")
        B = summarize("B 摆动（绳绷直 + 每帧被拉回）", sampB)

        # ── C 真鼠标拖：就是用户说的"绳子拉物体" ──
        gp = pg.evaluate(GRABP)
        pg.mouse.move(gp["sx"], gp["sy"]); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(60)
        pg.evaluate("()=>{window.__SAMP=[];window.__SON=true;}")
        import math
        cx, cy = st["ax"], st["ay"] + 200
        for i in range(1, 26):
            ang = -1.1 + i * 0.18
            tx = cx + 190 * math.sin(ang)
            ty = cy + 120 * math.cos(ang)
            pg.mouse.move(tx, ty)
            pg.wait_for_timeout(22)
        pg.wait_for_timeout(150)
        sampC = pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}")
        pg.mouse.up()
        pg.wait_for_timeout(200)
        C = summarize("C 真鼠标拖（把载荷绕着锚点甩）", sampC)

        # ── D 快速甩：让 d 明显越过 len（clamp 必然生效的帧）──
        pg.evaluate("()=>{Matter.Body.setVelocity(window.__BOX.mb,{x:4200,y:-900});"
                    "window.__SAMP=[];window.__SON=true;}")
        pg.wait_for_timeout(1800)
        sampD = pg.evaluate("()=>{window.__SON=false;return window.__SAMP;}")
        D = summarize("D 猛甩（d 冲过 len）", sampD)

        print("")
        print("  ── D 档前 14 帧序列（t, d, len, pl, pl−d, taut）──")
        for r in (sampD or [])[:14]:
            print("     t=%8.1f d=%9.2f len=%7.2f pl=%10.2f pl−d=%10.2f taut=%d tmax=%.3f"
                  % (r[0], r[1], r[2], r[3], r[4], r[6], r[8]))
        print("")
        print("  判别：**绷直帧**上 |pl−d| ≈ 0、t ∈ [0,1]、dev ≈ 0 才算「显示 = 物理」；")
        print("        改前预期 |pl−d| 达几十 px、t_max > 1（绳越过锚点 = 用户看到的『两条绳』）。")
        print("页内异常：", s.pageerrors[:3])
        print("R143N_ROPE_MEASURED: True")


if __name__ == "__main__":
    main()
