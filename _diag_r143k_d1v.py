# -*- coding: utf-8 -*-
"""诊断（不入册）：R143-k 连带 —— `_probe_r76.py` D1「槽内球越滑越低」的真回归。

背景（已查清的事实，不是猜测）：
  · D1 夹具把宿主 `tub` 建好后先 `applyParam(wfrict/wbounc, 0)`，**再** `Matter.Body.setStatic(true)`。
  · Matter 的 `setStatic(true)` 会把每个 part 的 `restitution` **清零**（bundle 内实测源码）。
  · 于是宿主 rest=0；而球自己也 rest=0（本轮 `wMuIdeal` 加了 `&&wBounc==null` 之后
    `effRest(球)=wEffE(球)=0`）⇒ **pair rest = max(0,0) = 0** ⇒ 子步内非弹性求解 ⇒ 接缝漏能。
  · 代码注释里写「⑥ 的 `pr.restitution=1`」是接缝无损机制 —— 但 `Pairs.update` **每步**从两个体
    重算 `pair.restitution`，而 ⑥ 写在子步循环**之后**（`stepMatter` 末尾 `if(n>0)refreshAllPairs()`）
    ⇒ 那个写**对物理无效**。这条要靠本探针量，不靠读代码下结论。

本探针只问一个问题：**D1 的下沉量由哪一侧的体级 `restitution` 决定？**
做法 = 同一夹具 + 同一最小二乘估计量，只改 ball / host 的体级 rest 四个组合。

末行：`R143K_D1V_MEASURED: True`
"""
import os
import sys

from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

LIVE = open("_diag_r75_live.py", encoding="utf-8").read()
LIVE_SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]

D_SAMPLE = r"""()=>{var b=window.__g.ball.mb;
  return [b.position.x,b.position.y,b.velocity.x,b.velocity.y,b.angularVelocity,
          (typeof MW!=='undefined'&&MW.engine)?MW.engine.timing.timestamp:0];}"""

# 体级 rest 覆盖 + 顺带把「求解器真正看到的 pair.restitution」抓一个样本
D_OVR = r"""(o)=>{
  var g=window.__g;
  function set(B,v){ if(!B||!B.mb)return; B.mb.restitution=v;
    var ps=B.mb.parts||[]; for(var i=0;i<ps.length;i++)ps[i].restitution=v; }
  if(o.ball!=null)set(g.ball,o.ball);
  if(o.host!=null)set(g.host,o.host);
  var seen=[];
  try{
    var list=MW.engine.pairs.list;
    for(var k=0;k<list.length;k++){
      var p=list[k];
      var mine=function(x){return x===g.ball.mb||(x&&x.parent===g.ball.mb);};
      var isHost=function(x){return x===g.host.mb||(x&&x.parent===g.host.mb)||
                                   (g.host.mb.parts&&g.host.mb.parts.indexOf(x)>=0);};
      if((mine(p.bodyA)&&isHost(p.bodyB))||(mine(p.bodyB)&&isHost(p.bodyA)))
        seen.push(+p.restitution.toFixed(3));
    }
  }catch(e){}
  return {ballRest:g.ball.mb.restitution,hostRest:g.host.mb.restitution,
          pairRestSeen:seen,pairN:seen.length};
}"""


# 「配对级」候选：在 `Pairs.update` 之后、`solveVelocity` 之前，把「**双方都是 μ=0 光滑面**」的
# 活动对 restitution 抬到 1 —— 这才是注释里 R70⑥ 想表达、但写在子步之后因此失效的那件事。
HOOK_PAIRS = r"""(o)=>{
  var P=(typeof Matter!=='undefined')?Matter.Pairs:null;
  var info={hasPairs:!!P,hasUpdate:!!(P&&P.update),installed:false};
  if(!P||!P.update)return info;
  if(P.__r143kHook)return {hasPairs:true,hasUpdate:true,installed:true,already:true};
  var smooth=function(mb){try{var B=bodyOfMb(mb);return !!(B&&typeof wMuSmooth==='function'&&wMuSmooth(B));}catch(e){return false;}};
  var raw=P.update;
  P.update=function(pairs,collisions,ts){
    raw(pairs,collisions,ts);
    try{
      var L=pairs.list;
      for(var i=0;i<L.length;i++){
        var pr=L[i];
        if(!pr||pr.isSensor||!pr.collision||pr.isActive===false)continue;
        var A=pr.bodyA&&(pr.bodyA.parent||pr.bodyA),Bb=pr.bodyB&&(pr.bodyB.parent||pr.bodyB);
        if(A&&Bb&&smooth(A)&&smooth(Bb))pr.restitution=1;
      }
    }catch(e){}
  };
  P.__r143kHook=1;info.installed=true;
  return info;
}"""


def ls_sink(pg, m, I):
    """★与 `_probe_r76.py` D1 **逐字同款**：物理时间 12000ms、LS 斜率×12s / 均值。"""
    Y, TS = [], []
    ts0 = None
    for _ in range(200):
        pg.wait_for_timeout(100)
        x, y, vx, vy, w, ts = pg.evaluate(D_SAMPLE)
        if ts0 is None:
            ts0 = ts
        if ts - ts0 >= 12000:
            break
        Y.append(y); TS.append(ts - ts0)
    N = len(Y)
    if N < 8:
        return None, None, N
    tb = sum(TS) / N; yb = sum(Y) / N
    sxy = sum((TS[j] - tb) * (Y[j] - yb) for j in range(N))
    sxx = sum((TS[j] - tb) ** 2 for j in range(N))
    slope = sxy / sxx if sxx > 0 else 0.0
    return slope * 12000.0 / yb, yb, N


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        CASES = [
            ("V0 现状（ball=effRest=0, host=setStatic 后 0）", None, False),
            ("V1 只把 **球** 体级 rest 抬到 1（正对照）", {"ball": 1.0}, False),
            ("V5 两侧体级 rest=0（用户语义）+ 挂钩「双方光滑 ⇒ pair rest=1」", {"ball": 0.0, "host": 0.0}, True),
            ("V6 同上但不挂钩（= V0，量挂钩前基线）", {"ball": 0.0, "host": 0.0}, False),
        ]
        for name, ovr, hook in CASES:
            pg.goto(URL); pg.wait_for_timeout(900)
            pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
            st = pg.evaluate(LIVE_SETUP)
            if "err" in st:
                print("%-46s ERR=%s" % (name, st["err"]))
                continue
            info = pg.evaluate("()=>{var g=window.__g;return {bw:g.ball.wshape,hw:g.host.wshape,"
                               "eB:g.ball.mb.restitution,eH:g.host.mb.restitution,"
                               "wb:g.ball.wBounc,wh:g.host.wBounc,"
                               "miB:(typeof wMuIdeal==='function')?wMuIdeal(g.ball):null,"
                               "miH:(typeof wMuIdeal==='function')?wMuIdeal(g.host):null,"
                               "msB:(typeof wMuSmooth==='function')?wMuSmooth(g.ball):null,"
                               "msH:(typeof wMuSmooth==='function')?wMuSmooth(g.host):null}}")
            pre = None
            if ovr is not None:
                pre = pg.evaluate(D_OVR, ovr)
            hookinfo = pg.evaluate(HOOK_PAIRS) if hook else None
            sink, yb, n = ls_sink(pg, st["mass"], st["inertia"])
            post = pg.evaluate(D_OVR, {"ball": None, "host": None})
            print("%-60s" % name)
            print("     夹具：ball.wshape=%s host.wshape=%s ｜ 体级 rest 球=%s 宿主=%s ｜ "
                  "wBounc 球=%s 宿主=%s ｜ wMuIdeal 球=%s 宿主=%s ｜ wMuSmooth 球=%s 宿主=%s"
                  % (info["bw"], info["hw"], info["eB"], info["eH"], info["wb"], info["wh"],
                     info["miB"], info["miH"], info["msB"], info["msH"]))
            if pre:
                print("     覆盖后：球 rest=%s 宿主 rest=%s ｜ 跑动中实际 pair.restitution=%s (n=%s)"
                      % (pre["ballRest"], pre["hostRest"], pre["pairRestSeen"], pre["pairN"]))
            if hookinfo is not None:
                print("     配对挂钩：%s" % hookinfo)
            print("     ⇒ LS 下沉 %s（样本 %d）" % ("%+.2f%%" % (100 * sink) if sink is not None else "n/a", n))
            print("-" * 100)

        print("PAGEERRORS:", errs)
        print("R143K_D1V_MEASURED:", True)
        br.close()


if __name__ == "__main__":
    main()
