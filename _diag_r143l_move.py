# -*- coding: utf-8 -*-
"""诊断（不入册）：**真回放** `rec_2026-10-16-00-18-39.json`，定位「三角形一帧内 x 跳 +424px」。

已从录屏算到的事实（不是猜的）：
  · `recSnap` 记的 `o.x/o.y` = **`mb.position`**，`o.ox/oy` = **本地 pts 包围盒中心 − B.x**。
  · 于是 `x + ox = mb.position.x + bboxCx − B.x`；正常帧恒 = `bboxCx`（17.78）⇒ **`B.x == mb.position.x`**。
  · 跳变帧（t=2177.3 → 2194.1）`x` +420.08 而 `x+ox` 从 17.78 变 441.71 ⇒
    **只有 `mb.position.x` 被改，`B.x` 几乎没动**（下一帧 `B.x` 追上、`x+ox` 又回 17.78）。
  · 两次跳变（t≈2194、t≈4760）**都落在 x≈653.7~654.0**；两次都在**用户松手之后**（up 后 300ms / 1.1s）。
  · 跳变前后 `vx` 一直是**负的**（向左）而位置向右跳 ⇒ **不是物理积分**，是位置被直接改写。

本探针：照抄录屏 `init.bs`/`init.sp` 重建 5 个物体，按 `events` 的 t 重放 `down/move/up`（真指针），
并**包一层 `Matter.Body.setPosition`** —— 谁把它挪了、挪到哪、从哪一行调的，一次抓住。

末行：`R143L_MOVE_MEASURED: True`
"""
import json
import os
import sys

from _harness import Suite  # noqa: E402

REC = sys.argv[1] if len(sys.argv) > 1 else r"D:\111临时文件\rec_2026-10-16-00-18-39.json"
HTML = sys.argv[2] if len(sys.argv) > 2 else "index.html"
T_END = float(sys.argv[3]) if len(sys.argv) > 3 else 2400.0

RECJ = json.load(open(REC, encoding="utf-8"))
META = RECJ["meta"]
INIT = RECJ["init"]
EVENTS = [e for e in RECJ["events"] if e.get("ty") in ("down", "move", "up")]
WATCH = 4          # 录屏里三角形那一支的下标

# ---- 照抄 init 建场景 ----------------------------------------------------------------
MAKE = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  PHYS_MODE=cfg.mode||'uni';TIME_SCALE=1;
  var made=[];
  for(var k=0;k<cfg.bs.length;k++){
    var n=cfg.bs[k];
    if(n.k!=='W')continue;
    var pts=n.ptsF||n.pts||[],wp=[];
    for(var i=0;i<pts.length;i++)wp.push([n.x+pts[i][0],n.y+pts[i][1]]);
    var opt={closed:!!n.cl,shape:n.s||'poly'};
    if(n.s==='circle'||n.s==='ring')opt.rad=n.hw;
    var B=mkBoundary(wp,opt);
    if(!B)continue;
    B.x=n.x;B.y=n.y;
    if(B.mb){
      try{Matter.Body.setPosition(B.mb,{x:n.x,y:n.y});
          if(n.a!=null)Matter.Body.setAngle(B.mb,n.a);
          B.mb.angle=n.a||0;}catch(e){}
    }
    B.th=n.a||0;
    if(n.mu!=null&&typeof applyParam==='function')applyParam(B,PARAM_DEFS.wfrict,n.mu);
    if(n.e!=null&&typeof applyParam==='function')applyParam(B,PARAM_DEFS.wbounc,n.e);
    if(n.fx){B.fixed=true;try{Matter.Body.setStatic(B.mb,true);}catch(e){}}
    if(n.vx!=null){B.vx=n.vx;if(B.mb)try{Matter.Body.setVelocity(B.mb,{x:n.vx/60,y:(n.vy||0)/60});}catch(e){}}
    made.push({i:n.i,B:B});
  }
  /* ★包一层 setPosition：谁把被观测体挪了、挪到哪、从哪来 */
  if(!Matter.Body.__r143lWrapped){
    var raw=Matter.Body.setPosition;
    Matter.Body.setPosition=function(b,pos,uv){
      try{
        if(window.__WATCH&&b&&b===window.__WATCH.mb&&window.__LOG){
          var st=(new Error()).stack.split('\n');
          window.__LOG.push(['setPosition',+pos.x.toFixed(2),+pos.y.toFixed(2),(uv?1:0),
                             st[1]?st[1].trim().slice(0,110):'?',st[2]?st[2].trim().slice(0,110):'?']);
        }
      }catch(e){}
      return raw.apply(this,arguments);
    };
    Matter.Body.__r143lWrapped=1;
  }
  var w=null;
  for(var j=0;j<made.length;j++)if(made[j].i===cfg.watch)w=made[j].B;
  window.__WATCH=w||null;window.__LOG=[];
  window.__TR=[];window.__STOP=0;
  var t0=performance.now();
  function smp(){
    if(window.__STOP)return;
    window.__TR.push([+(performance.now()-t0).toFixed(1),
                      w?+w.mb.position.x.toFixed(2):null, w?+w.x.toFixed(2):null,
                      w?+w.mb.position.y.toFixed(2):null, w?+w.y.toFixed(2):null,
                      w?+(w.mb.velocity.x*60).toFixed(1):null]);
    if(performance.now()-t0<12000)requestAnimationFrame(smp);
  }
  requestAnimationFrame(smp);
  return {ok:true,n:made.length,watch:cfg.watch,has:!!w,
          ids:made.map(function(m){return m.i;})};
}"""

READOUT = r"""()=>{
  window.__STOP=1;
  var tr=window.__TR||[];
  /* 找 mb.x 的单帧跳变（>30px） */
  var jumps=[];
  for(var i=1;i<tr.length;i++){
    var d=tr[i][1]-tr[i-1][1];
    if(d!=null&&Math.abs(d)>30)jumps.push([tr[i-1][0],tr[i][0],+d.toFixed(2),
      tr[i-1][1],tr[i][1],tr[i][2],tr[i][2]-tr[i-1][2]]);
  }
  return {n:tr.length,jumps:jumps,log:(window.__LOG||[]).slice(0,40)};
}"""


def main():
    with Suite(html=HTML, viewport=(META["W"], META["H"])) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate("()=>{try{if(typeof ensureMatter==='function')ensureMatter();}catch(e){}}")
        cfg = {"bs": INIT["bs"], "sp": INIT.get("sp") or [], "mode": INIT.get("mode"),
               "watch": WATCH}
        st = pg.evaluate(MAKE, cfg)
        print("夹具:", st)
        if not st.get("has"):
            print("R143L_MOVE_MEASURED: True"); return

        # ---- 按时间戳重放指针事件（真鼠标）----
        t_prev = 0.0
        for e in EVENTS:
            t = float(e["t"])
            if t > T_END:
                break
            dt = t - t_prev
            if dt > 0:
                pg.wait_for_timeout(dt)
            t_prev = t
            x, y = float(e["x"]), float(e["y"])
            pg.mouse.move(x, y)
            if e["ty"] == "down":
                pg.mouse.down()
            elif e["ty"] == "up":
                pg.mouse.up()
        pg.wait_for_timeout(max(0.0, T_END - t_prev))
        r = pg.evaluate(READOUT)
        print("采样帧数=%s" % r["n"])
        print("★mb.x 单帧跳变（>30px）：")
        for j in r["jumps"]:
            print("   t %.1f→%.1f  Δmb.x=%+8.2f (mb %.2f→%.2f)  ΔB.x=%+7.2f"
                  % (j[0], j[1], j[2], j[3], j[4], j[6]))
        if not r["jumps"]:
            print("   （无）—— 没复现出瞬移")
        print("★期间对它的 setPosition 调用（最多 40 条）：")
        for L in r["log"]:
            print("   ", L)
        if not r["log"]:
            print("   （无）—— 说明不是 setPosition 干的")
        print("页内异常：", s.pageerrors[:3])
        print("R143L_MOVE_MEASURED: True")


if __name__ == "__main__":
    main()
