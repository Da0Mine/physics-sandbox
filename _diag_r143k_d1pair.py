# -*- coding: utf-8 -*-
"""诊断（不入册）：D1 夹具 12s 里，球到底在和**谁**接触？各方的 `pr.restitution` 是多少？

为什么必须量这个（不量就只能猜，而本轮已经因为「拿读代码当结论」被打回来两次）：
  · V0（现状：球体级 rest=0）      ⇒ LS 下沉 +19.3%
  · V1（**只把球体级 rest 抬到 1**）⇒ +3.07%   ← 强正对照
  · V5（球体级 rest 保持 0，改在 `Pairs.update` 之后把「双方都 μ=0 光滑」的对抬到 1）
                                    ⇒ +6.04%   ← 卡在 6% 阈值上，**不够**
  两边都给了「球 vs 宿主」的 pair rest=1，读数却差一倍 ⇒ 说明**还有第三方接触**在吸能。
  最可疑的是**地面**：`shapeOutline('tub',380,300,1020,700)` 的槽底 y=700 **低于** `groundY=601`
  ⇒ 槽的下半段埋在土里，球滚到低处时真正的支撑是**地面**，不是槽壁。

本探针只报事实：按伙伴分类的接触步数 + 各自 `pr.restitution` 的均值 + 球的 y 包络。

末行：`R143K_D1PAIR_MEASURED: True`
"""
import os
import sys

from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

LIVE = open("_diag_r75_live.py", encoding="utf-8").read()
LIVE_SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]

# 分类累加器：挂在 `Pairs.update` **之后**，读到的就是求解器本步将看到的 pair 状态。
INSTRUMENT = r"""(o)=>{
  var P=(typeof Matter!=='undefined')?Matter.Pairs:null;
  if(!P||!P.update)return {err:'no-Pairs.update'};
  if(window.__d1pairInstalled)return {already:true};
  var st=window.__d1pair={hostN:0,hostR:0,groundN:0,groundR:0,otherN:0,otherR:0,
                          ymin:1e9,ymax:-1e9,touchG:0,steps:0,restSeen:[]};
  var raw=P.update;
  P.update=function(pairs,collisions,ts){
    raw(pairs,collisions,ts);
    var g=window.__g; if(!g)return;
    var ball=g.ball, host=g.host, ground=(MW&&MW.ground)?MW.ground:null;
    st.steps++;
    if(ball.mb.position.y<st.ymin)st.ymin=ball.mb.position.y;
    if(ball.mb.position.y>st.ymax)st.ymax=ball.mb.position.y;
    if((typeof groundY==='number')&&ball.mb.position.y+20>=groundY-1)st.touchG++;
    var L=pairs.list;
    for(var i=0;i<L.length;i++){
      var pr=L[i];
      if(!pr||pr.isSensor||!pr.collision||pr.isActive===false)continue;
      var A=pr.bodyA&&(pr.bodyA.parent||pr.bodyA),Bb=pr.bodyB&&(pr.bodyB.parent||pr.bodyB);
      var hasBall=(A===ball.mb||Bb===ball.mb);
      if(!hasBall)continue;
      var other=(A===ball.mb)?Bb:A;
      var isHost=(other===host.mb)||(host.mb.parts&&host.mb.parts.indexOf(other)>=0)||
                 (other&&other.parent===host.mb);
      var isGround=(ground&&(other===ground||other.parent===ground));
      if(isHost){st.hostN++;st.hostR+=pr.restitution;}
      else if(isGround){st.groundN++;st.groundR+=pr.restitution;}
      else{st.otherN++;st.otherR+=pr.restitution;
           if(st.restSeen.length<12)st.restSeen.push([o.tag||'',+pr.restitution.toFixed(3),
             (other&&other.label)?other.label:'?']);}
    }
  };
  window.__d1pairInstalled=1;
  return {installed:true};
}"""

READOUT = r"""()=>({st:window.__d1pair,g:window.__g?{
  bx:(window.__g.ball.mb.position.x),by:(window.__g.ball.mb.position.y),
  ballRest:window.__g.ball.mb.restitution,hostRest:window.__g.host.mb.restitution}:null,
  groundY:(typeof groundY==='number')?groundY:null,
  hostY:window.__g?window.__g.host.mb.position.y:null})"""

HOOK = r"""(o)=>{
  var P=(typeof Matter!=='undefined')?Matter.Pairs:null;
  if(!P||!P.update||P.__r143kHook)return {skip:true};
  var smooth=function(mb){try{var B=bodyOfMb(mb);return !!(B&&typeof wMuSmooth==='function'&&wMuSmooth(B));}catch(e){return false;}};
  var raw=P.update;
  P.update=function(pairs,collisions,ts){
    raw(pairs,collisions,ts);
    try{var L=pairs.list;
      for(var i=0;i<L.length;i++){var pr=L[i];
        if(!pr||pr.isSensor||!pr.collision||pr.isActive===false)continue;
        var A=pr.bodyA&&(pr.bodyA.parent||pr.bodyA),Bb=pr.bodyB&&(pr.bodyB.parent||pr.bodyB);
        if(A&&Bb&&smooth(A)&&smooth(Bb))pr.restitution=1;}
    }catch(e){}
  };
  P.__r143kHook=1;return {hooked:true};
}"""


def run(pg, tag, hook, ovr):
    pg.goto(URL); pg.wait_for_timeout(900)
    pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
    st = pg.evaluate(LIVE_SETUP)
    if "err" in st:
        print("%s ERR=%s" % (tag, st["err"])); return
    if ovr is not None:
        pg.evaluate("(o)=>{var g=window.__g;function s(B,v){B.mb.restitution=v;"
                    "var p=B.mb.parts||[];for(var i=0;i<p.length;i++)p[i].restitution=v;}"
                    "if(o.ball!=null)s(g.ball,o.ball);if(o.host!=null)s(g.host,o.host);}", ovr)
    h = pg.evaluate(HOOK) if hook else None
    ins = pg.evaluate(INSTRUMENT, {"tag": tag})
    pg.wait_for_timeout(12500)
    r = pg.evaluate(READOUT)
    s = r["st"]
    f = lambda n, ra: ("%.3f" % (ra / n)) if n else "n/a"
    print("==== %s" % tag)
    print("     夹具：球 rest=%s  宿主 rest=%s ｜ groundY=%s 宿主 y=%s ｜ hook=%s 插桩=%s"
          % (r["g"]["ballRest"] if r["g"] else "?", r["g"]["hostRest"] if r["g"] else "?",
             r["groundY"], r["hostY"], h, ins))
    print("     球 y 包络：[%.1f, %.1f]，其中 y+20 ≥ groundY-1 的步数 %d / 总步数 %d"
          % (s["ymin"], s["ymax"], s["touchG"], s["steps"]))
    print("     球×宿主  接触步数 %-5d  mean pr.rest=%s" % (s["hostN"], f(s["hostN"], s["hostR"])))
    print("     球×地面  接触步数 %-5d  mean pr.rest=%s" % (s["groundN"], f(s["groundN"], s["groundR"])))
    print("     球×其它  接触步数 %-5d  mean pr.rest=%s  样本=%s"
          % (s["otherN"], f(s["otherN"], s["otherR"]), s["restSeen"]))
    print("-" * 100)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        run(pg, "P0 现状（球 rest=0，无挂钩）", False, None)
        run(pg, "P1 球 rest=1（V1 正对照）", False, {"ball": 1.0})
        run(pg, "P2 球 rest=0 + 「双方光滑⇒1」挂钩（V5）", True, {"ball": 0.0, "host": 0.0})
        print("PAGEERRORS:", errs)
        print("R143K_D1PAIR_MEASURED:", True)
        br.close()


if __name__ == "__main__":
    main()
