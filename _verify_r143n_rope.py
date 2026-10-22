# -*- coding: utf-8 -*-
"""_verify_r143n_rope.py —— R143-n ③ 守卫：绳「绷紧后显示与实际变成了两条绳」。

用户逐字（2026-10-16 第八批）：
> 「还有感觉那个绳子拉物体时，**绷紧后**，感觉拉物体的和实际显示的是两个，因为这明明绷紧了，
>   但是我看到的绳子却好像像是没绷紧一样**还在乱晃**，就好像有**两条绳子，一条短一点的拖住
>   物体，一条长一点的作为显示**」

★★机制（`stepSprings` 的绳分支）：
     原顺序 = `ropeVerletStep(B,dt)` → `ropeSolve(B,dt,h0,h1)`
     ⇒ 链先按「**被拉之前**」的 e0/e1 铺好（绷直分支就是一条直线），**然后** conPull/conProj
       才把宿主的端点拉近 ⇒ 这一帧渲染出来的那条折线，跨的是**旧端点**
     ⇒ 画出来的绳比两端真实距离**长**、而且越过锚点 ⇒ 正是用户说的「两条绳」。
     修：两行**对调** —— 先 `ropeSolve`（端点先落位）、再 `ropeVerletStep`（再按新端点铺链）。

★★★夹具设计（**这是第二版；第一版无牙，已作废并留档**）：
   第一版用 `Matter.Body.setVelocity` 给载荷甩一把（900 / 4200）。踩到的坑：
     ① `setVelocity` 的单位是 **step**（Matter 内部 `positionPrev = position − v`），
        900 写下去是 **54000px/s** —— 载荷一步跳 900px，绳被扯到 1336px，
        量到的全是**夹具自己制造的瞬态**；
     ② 更致命的是**新旧两版读数逐位相同**（B/C 档 `max|pl−d|` 0.00 vs 0.00、
        超差帧占比 8.6% vs 8.7%）⇒ 那把尺子**根本没有牙**。
     ⇒ 直接量「甩」这个动作不行（甩出来的瞬态在两种顺序下都测不出差别）。
   第二版（本版）改成**定常绷紧**：让两端距离**每帧都被强行撑回 230px**，而绳长只有 180px
     ⇒ `ropeSolve` 第一行 `if(!(d>B.len+0.01))return;` **必然通过**（230 > 180.01）
     ⇒ **每一帧**都真的发生 conPull（没有一帧是靠"碰巧"）。
     量法（与 `drawRope` 取点**完全同源**：e0 → nodes → e1）：
       · `d`   = 两端真实距离
       · `pl`  = **画出来的**那条折线总长
       · 绷直帧上唯一正确的构型是直线 ⇒ **`pl == d`**。
     ★改前：链先铺（d=230 那一刻）→ 再拉（d→180）⇒ `pl−d` 恒 ≈ **+50px**；
      改后：先拉（d=180）→ 再铺 ⇒ `pl−d` = **0**。
   时序（我的 rAF 回调排在产品物理循环之后，同一帧内）：
      ① 采样（读产品留下的末态：d=180、链=？）
      ② 把载荷推回原位 + `springSyncEnds` ⇒ 下一帧开局 d=230 ⇒ 拉必然发生。

判据：
  P1 前提：绳长 180、开局两端距离被撑回 230、且**帧末 d 真的被拉小了**（拉发生了）
  P2 ★**绷直帧上 |pl−d| ≤ 2px**（判别力所在：改前 ≈ 50px）
  P3 ★绷直帧上节点轴向投影 t ∈ [−0.05, 1.05]（绳**不许越过锚点** —— 「第二条绳」的直接证据）
  P4 ★绷直帧上节点到直线的垂距 dev ≤ 1px（绷直 = 直线，别再"乱晃"）
  Z  全程无 JS 异常

★★L071 双版本标定（同一夹具、各跑 133 帧，**绷直帧 100%**）：

  | 量                    | 改前 `fa910677`      | 改后（本版）        | 阈值  |
  |-----------------------|----------------------|---------------------|-------|
  | max\\|pl−d\\|（绷直帧） | **37.07px**（均值35.35） | **0.00px**          | ≤ 2px |
  | 轴向投影 t 的 max      | **1.103**（越过锚点） | 0.874               | ≤1.05 |
  | 垂距 dev 的 max        | 0.00px               | 0.00px              | ≤ 1px |
  | 帧末端距 d             | 180.00（== len）     | 180.00              | —     |

  ⇒ **有牙的是 P2 / P3**（余量 18.5× / 判别干净）；**P4 不具判别力**（两版都是 0.00
     —— 绷直分支本来就是"铺一条直线"，`dev` 在两种顺序下都为 0）。P4 保留为**同基线自检**：
    哪天绷直分支被改坏（比如铺点用了旧 `uxe/uye`），它会先响。
  ★负对照：`backups/index_20261016_R143n_fa910677_pre.html` ⇒ P2/P3 红、P1/P4/Z 绿。

运行：`python _verify_r143n_rope.py [html]`   末行：`R143N_ROPE_ALL_OK: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

# 几何：锚 (420,150) 半高 40 ⇒ e0=(420,190)；载荷 (420,470) 半高 50 ⇒ e1=(420,420)
#       两端距离 = 230；★绳长故意设 180 ⇒ **每帧** conPull 都必然触发（d>len+0.01）
LEN_ROPE = 180.0
D_SPAN = 230.0

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';

  var AX=cfg.ax, AY=cfg.ay, AH=40;
  var BX=cfg.bx, BY=cfg.by, BH=50;

  var anc=mkBoundary([[AX-AH,AY-AH],[AX+AH,AY-AH],[AX+AH,AY+AH],[AX-AH,AY+AH]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'anchor null'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);

  var box=mkBoundary([[BX-BH,BY-BH],[BX+BH,BY-BH],[BX+BH,BY+BH],[BX-BH,BY+BH]],
                     {shape:'poly',closed:true});
  if(!box)return {err:'box null'};

  var ay2=AY+AH, by2=BY-BH;                  /* 190 / 420 */
  var S=makeRope(AX,ay2,BX,by2);
  if(!S)return {err:'rope null'};
  S.e0.x=AX;S.e0.y=ay2;S.e1.x=BX;S.e1.y=by2;
  S.len=cfg.len;                             /* ★比两端距离短 ⇒ 定常绷紧 */
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:box};springAnchorOffset(S,1);
  refreshSpringGeom(S);
  initRopeNodes(S);                          /* ★必须在设完 len 之后（_segLen 由 len 推出） */

  window.__S=S;window.__LD=box;window.__ANC=anc;
  window.__BX0=BX;window.__BY0=BY;
  window.__RSAMP=[];window.__RON=false;

  /* ★逐帧采样：**与 drawRope 完全同源的取点**（e0 → nodes → e1） */
  function tick(){
    var S2=window.__S, L=window.__LD;
    if(window.__RON&&S2&&S2.nodes){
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
      window.__RSAMP.push([+d.toFixed(3),+(S2.len||0).toFixed(2),+pl.toFixed(3),
                           +(pl-d).toFixed(3),+maxDev.toFixed(3),
                           +minT.toFixed(3),+maxT.toFixed(3),
                           (d>=(S2.len||0)-0.5)?1:0]);
    }
    /* ★把载荷推回原位（恢复 230px 端距）并同步端点 ⇒ 下一帧开局必然 d>len ⇒ 拉必然发生。
       这一步等价于「用户一直把物体拽在绳绷紧的位置」—— 也就是用户说的那个姿态。 */
    if(window.__RON&&L&&S2){
      Matter.Body.setPosition(L.mb,{x:window.__BX0,y:window.__BY0});
      Matter.Body.setVelocity(L.mb,{x:0,y:0});
      Matter.Body.setAngularVelocity(L.mb,0);
      if(typeof springSyncEnds==='function')springSyncEnds(S2);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);

  return {ok:true,len:S.len,nodes:S.nodes.length,
          d0:Math.hypot(BX-AX,by2-ay2),
          ax:AX,ay:ay2,bx:BX,by:by2};
}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP, {"ax": 420, "ay": 150, "bx": 420, "by": 470, "len": LEN_ROPE})
        if st.get("err"):
            print("  夹具失败：%s" % st["err"])
            s.chk("P0 夹具建成", False, st["err"])
            s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
            print("R143N_ROPE_ALL_OK: %s" % (not s.failed))
            return
        print("  夹具：锚端 (%.0f,%.0f) → 载荷端 (%.0f,%.0f)  两端距离 %.1fpx ／ **绳长 %.1fpx**"
              % (st["ax"], st["ay"], st["bx"], st["by"], st["d0"], st["len"]))
        print("        节点 %d 个 ｜ 每帧把端距撑回 %.1fpx ⇒ d>len+0.01 必然成立 ⇒ 每帧必定触发 conPull"
              % (st["nodes"], st["d0"]))

        pg.evaluate("()=>{window.__RSAMP=[];window.__RON=true;}")
        pg.wait_for_timeout(2200)
        samp = pg.evaluate("()=>{window.__RON=false;return window.__RSAMP;}")

        n = len(samp)
        taut = [r for r in samp if r[7] == 1]
        print("  采样 %d 帧，其中**绷直** %d 帧（%.0f%%）" % (n, len(taut), 100.0 * len(taut) / max(1, n)))
        # P1 前提：拉真的发生了
        ds = [r[0] for r in samp]
        pulled = sum(1 for d in ds if d < st["d0"] - 5.0)
        print("  帧末端距 d：min %.2f / max %.2f（开局被撑回 %.1f）⇒ 被拉近的帧 %d/%d"
              % (min(ds), max(ds), st["d0"], pulled, n))
        s.chk("P1 前提：绳长(180) < 两端距离(230) 且**帧末端距真的被拉小了**（conPull 在跑）",
              abs(st["len"] - LEN_ROPE) < 1e-6 and pulled >= n * 0.5,
              "len=%.1f 被拉近 %d/%d 帧" % (st["len"], pulled, n))
        s.chk("P1 前提：夹具撑得住（**绷直帧占比 ≥ 50%**，否则量到的全是松弛帧）",
              len(taut) >= n * 0.5, "绷直 %d/%d" % (len(taut), n))

        if not taut:
            for nm in ("P2 ★绷直帧 pl == d", "P3 ★不越过锚点", "P4 ★绷直帧是直线"):
                s.chk(nm, False, "一个绷直帧都没有（夹具失效）")
        else:
            gap = [abs(r[3]) for r in taut]
            tv = [v for r in taut for v in (r[5], r[6])]
            dev = [r[4] for r in taut]
            worst = max(taut, key=lambda r: abs(r[3]))
            print("")
            print("  ★ |pl − d|（画出来的链总长 − 两端真实距离）：")
            print("      最大 %.2fpx  均值 %.2fpx  中位 %.2fpx"
                  % (max(gap), sum(gap) / len(gap), sorted(gap)[len(gap) // 2]))
            print("  ★ 节点轴向投影 t：min %.3f / max %.3f（正确应落在 [0,1]；>1 = 绳越过锚点）"
                  % (min(tv), max(tv)))
            print("  ★ 节点到直线的垂距 dev：最大 %.2fpx（绷直 ⇒ 应为 0）" % max(dev))
            print("  最差帧：d=%.2f len=%.2f pl=%.2f (差 %+.2f) dev=%.2f t=[%.3f,%.3f]"
                  % (worst[0], worst[1], worst[2], worst[3], worst[4], worst[5], worst[6]))
            print("")
            print("  ── 前 10 帧序列（d, len, pl, pl−d, dev, tmin, tmax, taut）──")
            for r in samp[:10]:
                print("     d=%9.3f len=%7.2f pl=%10.3f pl−d=%+9.3f dev=%7.3f t=[%6.3f,%6.3f] taut=%d"
                      % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]))
            print("")
            s.chk("P2 ★绷直帧上 **画出来的链总长 pl == 两端真实距离 d**（|pl−d| ≤ 2px）",
                  max(gap) <= 2.0, "max|pl−d|=%.2fpx（改前预期 ≈ +50px）" % max(gap))
            s.chk("P3 ★绷直帧上节点**不越过锚点**（轴向投影 t ∈ [−0.05, 1.05]）",
                  min(tv) >= -0.05 and max(tv) <= 1.05,
                  "t=[%.3f,%.3f]（>1 = 用户说的『第二条绳』）" % (min(tv), max(tv)))
            s.chk("P4 ★绷直帧上节点全部落在直线上（垂距 dev ≤ 1px ⇒ 不再『乱晃』）",
                  max(dev) <= 1.0, "max dev=%.2fpx" % max(dev))

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143N_ROPE_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
