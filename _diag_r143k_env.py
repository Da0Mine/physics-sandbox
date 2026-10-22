# -*- coding: utf-8 -*-
"""诊断（不入册）：**地面/墙豁免钩子** 的双向验证。

设计依据（来自产品自己的注释，不是我发明的规则）：
  `elasticContactFix` 里写着 ——「R74-B：μ=0 极值体（EL_Z）不查 pair.restitution …
   **地面/墙门照旧：μ=0 方块落地面维持 R72 语义（衰减弹跳），只有场上物体之间的曲面接触才补偿**」。
  也就是产品本来就把「地面/墙」当作**不能走 μ=0 极值弹性**的一类伙伴；只是体级 `mb.restitution`
  是「双方取 max」，没法区分伙伴 ⇒ 落地面时被 μ=0 抬起来的 1 直接生效。

钩子语义（**只在对侧显式设过 `wBounc` 时才动手**）：
      若 pair 一侧是 `MW.ground/wl/wr/wt`，另一侧是「显式设过弹性」的 W 体
      ⇒ `pr.restitution = max(wEffE(A), wEffE(B))`
  · 用户显式 e=0 ⇒ 0（修 bug）
  · μ=0 且**没调过** e ⇒ **不动**（R76 的「理想光滑面 = 无耗散」语义、面板读数一起保住）
  · μ=0 + 显式 e=0.5 ⇒ 0.5（与体级本来就一致）

本探针量两组：
  G 组：用户场景（合成落体，`_diag_r143k_restit.py` 的夹具）—— 钩子开/关的实测回弹比。
  H 组：D1 夹具 —— 把球体级 rest 恢复到 1（= R76-B 口径）后，钩子会不会误伤 D1。

末行：`R143K_ENV_MEASURED: True`
"""
import os
import sys

from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(HTML).replace("\\", "/")
VW, VH = 1432, 751

_RES = open("_diag_r143k_restit.py", encoding="utf-8").read()
G_SETUP = _RES.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
G_COLLECT = _RES.split('COLLECT = r"""', 1)[1].split('"""', 1)[0]

_LIVE = open("_diag_r75_live.py", encoding="utf-8").read()
D_SETUP = _LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]
D_SAMPLE = r"""()=>{var b=window.__g.ball.mb;
  return [b.position.x,b.position.y,b.velocity.x,b.velocity.y,b.angularVelocity,
          (typeof MW!=='undefined'&&MW.engine)?MW.engine.timing.timestamp:0];}"""

FORCE_REST = r"""(o)=>{var g=window.__g;var B=o.g?g.host:window.__B;
  if(!B)return {err:'no-body'};
  B.mb.restitution=o.v;var p=B.mb.parts||[];
  for(var i=0;i<p.length;i++)p[i].restitution=o.v;
  return {rest:B.mb.restitution};}"""

# ★候选实现：与 `Matter.Pairs.update` 同窗口（Pairs.update 之后、solveVelocity 之前）
HOOK = r"""()=>{
  var P=(typeof Matter!=='undefined')?Matter.Pairs:null;
  if(!P||!P.update)return {err:'no-Pairs.update'};
  if(P.__envHook)return {already:true};
  function isEnv(x){return !!x&&(x===MW.ground||x===MW.wl||x===MW.wr||x===MW.wt);}
  function expl(mb){var B=bodyOfMb(mb);return (B&&B.wBounc!=null)?wEffE(B):null;}
  var raw=P.update;
  P.update=function(pairs,collisions,ts){
    raw(pairs,collisions,ts);
    var L=pairs.list;
    for(var i=0;i<L.length;i++){
      var pr=L[i];
      if(!pr||pr.isSensor||!pr.collision||pr.isActive===false)continue;
      var A=pr.bodyA&&(pr.bodyA.parent||pr.bodyA),Bb=pr.bodyB&&(pr.bodyB.parent||pr.bodyB);
      if(!A||!Bb)continue;
      var envA=isEnv(A),envB=isEnv(Bb);
      if(!envA&&!envB)continue;
      var eA=expl(A),eB=expl(Bb);
      if(eA==null&&eB==null)continue;
      var e=Math.max(eA==null?-1:eA,eB==null?-1:eB);
      pr.restitution=e;
      window.__hookHits=(window.__hookHits||0)+1;
    }
  };
  P.__envHook=1;
  window.__hookHits=0;
  return {ok:true};
}"""


def ls_sink(pg):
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
        return None, N
    tb = sum(TS) / N; yb = sum(Y) / N
    sxy = sum((TS[j] - tb) * (Y[j] - yb) for j in range(N))
    sxx = sum((TS[j] - tb) ** 2 for j in range(N))
    return (sxy / sxx if sxx else 0.0) * 12000.0 / yb, N


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        print("========== H 组：D1 夹具（**必须 1400x900**，与 `_probe_r76.py` 同视口）==========")
        print("（注意：D1 视口若用录屏的 1432x751，groundY=601 会把槽底 y=700 截断 ⇒ 不是同一个场景）")
        pg.set_viewport_size({"width": 1400, "height": 900})
        # ★交叉重复：D1 的读数受负载/混沌影响（判据自己的注释承认「套件内实测 +6.16%，
        #   空载 5 次只有 3.48~4.44%」）⇒ 必须**交叉**跑同一对两遍以上才能比较。
        HCASES = [("H0 无钩子", False), ("H1 钩子开", True),
                  ("H0 无钩子(复)", False), ("H1 钩子开(复)", True),
                  ("H0 无钩子(三)", False), ("H1 钩子开(三)", True)]
        for name, hook in HCASES:
            pg.goto(URL); pg.wait_for_timeout(900)
            pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
            st = pg.evaluate(D_SETUP)
            if "err" in st:
                print("%-56s ERR=%s" % (name, st["err"])); continue
            pg.evaluate(FORCE_REST, {"v": 1.0, "g": True})
            h = pg.evaluate(HOOK) if hook else None
            sink, n = ls_sink(pg)
            hits = pg.evaluate("()=>window.__hookHits||0") if hook else 0
            print("%-56s 钩子部位写值次数=%s" % (name, hits))
            print("     ⇒ LS 下沉 %s（样本 %d）"
                  % (("%+.2f%%" % (100 * sink)) if sink is not None else "n/a", n))
            print("-" * 100)
        pg.set_viewport_size({"width": VW, "height": VH})

        print("========== G 组：用户场景（合成落体，μ=0 / e 显式）==========")
        GCASES = [
            ("G0 μ=0 e=0（显式）｜体级 rest 强制 1 ｜ 无钩子 = 复现 bug", 0.0, False, 1.0),
            ("G1 ★同 G0 + 地面豁免钩子", 0.0, True, 1.0),
            ("G2 μ=0 e **未调过** ｜rest 1 ｜钩子开（语义应保持完全弹性）", None, True, 1.0),
            ("G3 μ=0 e=0.5 ｜rest 1 ｜钩子开（应回到 0.5 附近）", 0.5, True, 1.0),
        ]
        for name, e, hook, force in GCASES:
            pg.goto(URL); pg.wait_for_timeout(800)
            cfg = {"a": 4.5108, "w": 8.812, "vy": -553.71, "cx": 700, "cy": 601 - 260,
                   "mu": 0.0, "e": e}
            st = pg.evaluate(G_SETUP, cfg)
            if "err" in st:
                print("%-56s ERR=%s" % (name, st["err"])); continue
            r1 = pg.evaluate(FORCE_REST, {"v": force, "g": False})
            h = pg.evaluate(HOOK) if hook else None
            pg.wait_for_timeout(2400)
            c = pg.evaluate(G_COLLECT)
            print("%-56s" % name)
            print("     wBounc=%s wFrict=%s ｜ effRest=%s mb.rest=%s ｜ 钩子=%s ｜ 地面配对 rest=%s"
                  % (st.get("wBounc"), st.get("wFrict"), st.get("effRest"), r1.get("rest"),
                     h, c.get("prRest")))
            print("     ⇒ 实测弹性 = %s（vy %s → %s）" % (c.get("eMeasured"), c.get("vDown"), c.get("vUp")))
            print("-" * 100)

        print("PAGEERRORS:", errs)
        print("R143K_ENV_MEASURED:", True)
        br.close()


if __name__ == "__main__":
    main()
