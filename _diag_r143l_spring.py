# -*- coding: utf-8 -*-
"""诊断（不入册）：复现「三角形落在弹簧内侧 ⇒ 一帧被向右瞬移 400+px」。

**根因（读代码 + 录屏数据推出来的）**：`springEndCaps` 的「② 防穿透兜底」——
    `_ov = H.raw - _maxCmp + 0.5;`
    `Matter.Body.setPosition(hb.mb, {x: pos.x + H.ox*_ov, ...})`
  `H.raw = penRaw = pReach - ptOut` 是**未限幅**的穿透量；而 `ptOut` 是「物体相对该自由端
  的**向外**投影」。物体若落在弹簧**内侧**（远离自由端那一侧），`ptOut` 是个**大负数**
  ⇒ `penRaw` 巨大 ⇒ 一次性沿"向外"方向把物体推出几百 px。
  · 录屏实测：`t=2177.3 x=233.87` → `t=2194.1 x=653.95`（一帧 **+420.08**），
    而 `vx` 全程为负（向左）⇒ 不是物理积分，是位置被直接改写。
  · 「向外」=`oxw=-ux`：端 0 已锚 ⇒ 只有端 1 自由 ⇒ `u` 从 e1 指向 e0（向左）⇒ 向外 = **向右**
    ⇒ 与用户「**瞬间瞬移到右边**」逐字吻合；落点 x≈654 也落在弹簧的 x 区间 [556.5,717.9] 内。

本探针 = 最小夹具（照抄录屏几何）：
  A 臂：端 0 锚在固定竖板上（= 录屏拓扑）⇒ **预期跳**
  B 臂：双端自由（对照）⇒ 预期不跳（因为最近的端是左端、它的"向外"是向左，三角形本就在左侧）

末行：`R143L_SPRING_MEASURED: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1432, 751

# 录屏里三角形 b4 的**世界顶点**（由 init.bs 的 x/y + ptsF 还原）
TRI_PTS = [[773.37 - 35.2, 543.44 - 107.3],
           [773.37 - 35.2, 543.44 + 55.2],
           [773.37 + 53.0, 543.44 + 55.2]]     # 第三点由 hw=53 推（ptsF 只用得上前两点+bbox 宽）

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  PHYS_MODE='uni';TIME_SCALE=1;
  /* ---- 固定竖板（照录屏 b0：宽260高18，转到 90°）---- */
  var cx=547.5,cy=537.5;
  var bp=[[cx-130,cy-9],[cx+130,cy-9],[cx+130,cy+9],[cx-130,cy+9]];
  var board=mkBoundary(bp,{shape:'poly',closed:true});
  if(!board)return {err:'no-board'};
  Matter.Body.setPosition(board.mb,{x:cx,y:cy});
  Matter.Body.setAngle(board.mb,Math.PI/2);
  board.th=Math.PI/2;
  board.fixed=true;Matter.Body.setStatic(board.mb,true);
  /* ---- 水平弹簧（照录屏 sp[0]：e0=(556.5,572.7) e1=(717.9,572.7)）---- */
  var S=makeSpring(556.5,572.7,717.9,572.7);
  if(!S)return {err:'no-spring'};
  if(cfg.anchor){
    S.anc=[{B:board,ox:0,oy:0},null];        // 端 0 锚在板上 ⇒ 只留端 1 自由（= 录屏拓扑）
    if(typeof springSyncEnds==='function')springSyncEnds(S);
  }else{
    S.anc=[null,null];                       // 对照：双端自由
  }
  /* ---- 三角形（照录屏 b4），放到弹簧**内侧**（左侧）---- */
  var tp=cfg.tri,wp=[];
  for(var k=0;k<tp.length;k++)wp.push([tp[k][0]-772.6,tp[k][1]-543.44]);   // 相对质心
  var T=mkBoundary(wp,{shape:'tri',closed:true});
  if(!T)return {err:'no-tri'};
  var tx=cfg.tx,ty=cfg.ty;
  T.x=tx;T.y=ty;
  Matter.Body.setPosition(T.mb,{x:tx,y:ty});
  Matter.Body.setVelocity(T.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(T.mb,0);
  Matter.Sleeping.set(T.mb,false);
  T.vx=0;T.vy=0;T.om=0;
  window.__W={T:T,S:S,board:board};
  window.__TR=[];window.__STOP=0;
  var t0=performance.now();
  function smp(){
    if(window.__STOP)return;
    window.__TR.push([+(performance.now()-t0).toFixed(1),+T.mb.position.x.toFixed(2),
                      +T.mb.position.y.toFixed(2),+(T.mb.velocity.x*60).toFixed(1)]);
    if(performance.now()-t0<9000)requestAnimationFrame(smp);
  }
  requestAnimationFrame(smp);
  return {ok:true,anchor:!!cfg.anchor,
          e0:[+S.e0.x.toFixed(2),+S.e0.y.toFixed(2)],e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
          cur:+S.cur.toFixed(2),len:+S.len.toFixed(2),
          anc0:!!(S.anc&&S.anc[0]&&S.anc[0].B),anc1:!!(S.anc&&S.anc[1]&&S.anc[1].B),
          tri:[+T.x.toFixed(2),+T.y.toFixed(2)],maxCmp:Math.max(0,(S.len||0)-Math.max(8,(S.len||0)*0.12))};
}"""

COLLECT = r"""()=>{
  window.__STOP=1;
  var tr=window.__TR||[],jumps=[];
  for(var i=1;i<tr.length;i++){
    var d=tr[i][1]-tr[i-1][1];
    if(Math.abs(d)>30)jumps.push([tr[i-1][0],tr[i][0],+d.toFixed(2),tr[i-1][1],tr[i][1]]);
  }
  var a=tr[0]||[],b=tr[tr.length-1]||[];
  return {n:tr.length,first:a[1],last:b[1],dx:(a[1]!=null&&b[1]!=null)?+(b[1]-a[1]).toFixed(2):null,
          jumps:jumps,capCmp:window.__W?+((window.__W.S._capCmp||0)).toFixed(2):null};
}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        # C 臂 = **端帽功能没被改坏**的正向对照：三角形压在右端帽上（质心 x < 端帽 e1 + pReach）
        #   ⇒ 期望 `_capCmp > 0`（挡到了、弹簧被压）。放 x=750 / y=572.7（与弹簧同高）。
        CASES = [("A 臂 端0锚定 · 三角在弹簧内侧远处（= 录屏拓扑）", True, 234.0, 543.44),
                 ("B 臂 双端自由 · 三角在弹簧外侧远处（对照）", False, 234.0, 543.44),
                 ("C 臂 端0锚定 · 三角**压在右端帽上**（功能正向对照）", True, 750.0, 572.7)]
        for name, anchor, tx, ty in CASES:
            s.page.goto(s.url)
            s.page.wait_for_timeout(800)
            cfg = {"anchor": anchor, "tri": TRI_PTS, "tx": tx, "ty": ty}
            st = s.page.evaluate(SETUP, cfg)
            if "err" in st:
                print("  · %s  ERR=%s" % (name, st["err"])); continue
            s.page.wait_for_timeout(1500)
            c = s.page.evaluate(COLLECT)
            print("  · %s" % name)
            print("     夹具：e0=%s e1=%s cur=%s len=%s anc=(%s,%s) 三角@%s _maxCmp=%s"
                  % (st["e0"], st["e1"], st["cur"], st["len"], st["anc0"], st["anc1"],
                     st["tri"], st["maxCmp"]))
            print("     三角 x：起 %s → 终 %s （净 %s）｜ 一帧跳变：%s ｜ _capCmp=%s"
                  % (c["first"], c["last"], c["dx"], c["jumps"], c["capCmp"]))
        print("页内异常：", s.pageerrors[:3])
        print("R143L_SPRING_MEASURED: True")


if __name__ == "__main__":
    main()
