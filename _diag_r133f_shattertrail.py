# -*- coding: utf-8 -*-
"""_diag_r133f_shattertrail.py —— 一次性诊断台（只读产品、不改任何产品文件、不入册）

★★历史说明（读本文件前先读这里）：本诊断台定的是**「真因」**（撞碎当帧 `B` 被 `bodies.splice`
   掉 ⇒ `drawTrails` 再也遍历不到），这一条**至今成立**。但它当时对照的**修法**是初版设计
   （把点数搬进 `ghostTrails` 伪实体**快照**），该设计**已被推翻** —— 快照式有两个缺陷：
   ① 把 `ent.trail` 置 null（打红 `_verify_r133_trail.py` 的 C/G/I）、② 外观 cfg 冻在
   登记时刻（打红同尺子的 G）。现行为 `retiredTrails[]`（登记**实体本身**，外观走活链）。
   ⇒ 本文件里出现的 `ghostTrails` 字样只作**历史记录**看，别当成现状。

用户原话（第 3 条需求）：「这个字符为什么用力撞到墙壁后，轨迹会自动关闭？」

要回答两个问题、且都要**实测**（纪律：不许把机制推断写成已实测）：
  Q1 「撞墙后轨迹自动关闭」的机制是什么？
     待验假设：`shatter(B,'split')` 第一行就把 B 从 `bodies[]` 里 `splice` 掉了
     ⇒ `drawTrails` 只遍历 `bodies[]` + 非贴体 `freeL[]` ⇒ **当帧起这条轨迹就再也不被画**
     （视觉瞬失），而不是被 `trailResetOn` 关掉。
     量尺（产品级语义，不是实现位）：`drawablePts` = 「这一帧画布上真正会被画出来的轨迹点数」
       = Σ(bodies[]: !dead && !trailFrozen && trailEnabled 的 trail.length)
       + Σ(freeL[]: 非贴体 && trailEnabled 的 trail.length)
     它在撞碎前后从 N → 0 就说明轨迹**视觉上没了**。
  Q2 R133e 在撞碎路加的 `trailResetOn(L)`（L8365）到底有没有用？
     做法：**A/B 对照** —— 同样场景、同样位移，A 走产品原样；B 先把 `window.trailResetOn`
     临时换成「只计数、什么都不做」的壳，再撞一次。若两边读数**逐项一致**
     ⇒ 该行对「轨迹可见性 + 字母的轨迹状态」是**空操作**（它注释里给的理由不成立）。
     ★同时打印 B 组的调用次数，避免「根本没被调到」被误读成「空操作」。

夹具：`WHOLE_PRESETS[0]`（`mg`，U13/U16 已验证稳定）+ `GRAV=0` 悬空（不落地/不自爆）。
读数全部**一次 evaluate 取完**（纪律：原子取数），全程 try/except，末行 `DIAG_R133F_DONE`。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

# 页面里共用的只读探针（不改产品状态）
PROBE = r"""()=>{
  window.__DP=function(){
    var s=0,i,B,d;
    for(i=0;i<bodies.length;i++){B=bodies[i];
      if(!B||B.dead)continue; if(trailFrozen(B))continue;
      if(trailEnabled(B)&&B.trail)s+=B.trail.length;}
    for(i=0;i<freeL.length;i++){d=freeL[i];
      if(!d||d.dead)continue; if(d.inBody||d.body)continue;
      if(trailEnabled(d)&&d.trail)s+=d.trail.length;}
    return s;};
  window.__READ=function(){
    var B=window.__T,g=window.__TX;
    return {
      drawable:window.__DP(),
      bInBodies:(B?bodies.indexOf(B):-99),
      bPts:(B&&B.trail)?B.trail.length:(B&&B.trail===null?-1:-2),
      bOn:(B&&typeof B.trailOn!=='undefined')?String(B.trailOn):'undefined',
      bEn:!!(B&&trailEnabled(B)),
      gOn:(g&&typeof g.trailOn!=='undefined')?String(g.trailOn):'undefined',
      gPts:(g&&g.trail)?g.trail.length:(g&&g.trail===null?-1:-2),
      gEn:!!(g&&trailEnabled(g)),
      gInBody:!!(g&&g.inBody),
      nFree:freeL.length
    };};
  return true;}"""


def setup(pg, noop_reset):
    """清场 → 造 mg → 开体轨迹 → 位移 6 次采点（先开关后位移，见 U16 夹具坑②）。"""
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      if(%s){ window.__RTO_SAVE=trailResetOn; window.__RTO_HITS=0;
              window.trailResetOn=function(){window.__RTO_HITS++;}; }
      else  { if(window.__RTO_SAVE){window.trailResetOn=window.__RTO_SAVE;} window.__RTO_HITS=0; }
      var S=spawnWhole(WHOLE_PRESETS[0], 340, 300);
      window.__T=S; window.__TX=(S.mem&&S.mem.length)?S.mem[S.mem.length-1]:null;
      S.trailOn=1;
      return true;}""" % ("true" if noop_reset else "false"))
    pg.wait_for_timeout(600)
    for _ in range(6):
        pg.evaluate("()=>{var B=window.__T; if(B){B.y-=22;B.vx=0;B.vy=0;} return true;}")
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(300)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate("()=>{window.__T=null;window.__TX=null;return true;}")
    pg.evaluate(PROBE)

    print("=== Q1 撞碎前后「会被画出来的点数」 ===")
    setup(pg, False)
    a0 = pg.evaluate("()=>window.__READ()")
    print("  撞碎前: drawable=%d ｜ 体 inBodies=%d 点=%s on=%s en=%s"
          % (a0["drawable"], a0["bInBodies"], a0["bPts"], a0["bOn"], a0["bEn"]))
    print("          字母 on=%s 点=%s inBody=%s en=%s ｜ freeL=%d"
          % (a0["gOn"], a0["gPts"], a0["gInBody"], a0["gEn"], a0["nFree"]))
    pg.evaluate("()=>{try{shatter(window.__T,'split');}catch(e){window.__SH_ERR=String(e);} return true;}")
    a1 = pg.evaluate("()=>window.__READ()")
    print("  撞碎后(当帧): drawable=%d ｜ 体 inBodies=%d 点=%s ｜ 字母 on=%s 点=%s inBody=%s en=%s"
          " ｜ freeL=%d" % (a1["drawable"], a1["bInBodies"], a1["bPts"],
                            a1["gOn"], a1["gPts"], a1["gInBody"], a1["gEn"], a1["nFree"]))
    pg.wait_for_timeout(400)
    a2 = pg.evaluate("()=>window.__READ()")
    print("  撞碎后(0.4s): drawable=%d" % a2["drawable"])
    print("  ▶ 结论: drawable %d → %d（体已不在 bodies[]，轨迹当帧停画）"
          % (a0["drawable"], a1["drawable"]))

    print()
    print("=== Q2 A/B 对照：删掉 trailResetOn 那行会改变什么？ ===")
    # A 组 = 产品原样（上面 a0/a1 就是 A 组数据）
    print("  A 组(产品原样)         : 撞后 字母 on=%s 点=%s inBody=%s en=%s ｜ 体点=%s drawable=%d"
          % (a1["gOn"], a1["gPts"], a1["gInBody"], a1["gEn"], a1["bPts"], a1["drawable"]))
    setup(pg, True)                                  # B 组：trailResetOn 变 no-op
    b0 = pg.evaluate("()=>window.__READ()")
    pg.evaluate("()=>{try{shatter(window.__T,'split');}catch(e){window.__SH_ERR=String(e);} return true;}")
    b1 = pg.evaluate("()=>window.__READ()")
    hits = pg.evaluate("()=>window.__RTO_HITS")
    print("  B 组(no-op 壳, 调用 %s 次): 撞后 字母 on=%s 点=%s inBody=%s en=%s ｜ 体点=%s drawable=%d"
          % (hits, b1["gOn"], b1["gPts"], b1["gInBody"], b1["gEn"], b1["bPts"], b1["drawable"]))
    same = all(a1[k] == b1[k] for k in
               ("drawable", "bInBodies", "bPts", "gOn", "gPts", "gEn", "gInBody", "nFree"))
    print("  ▶ A/B 逐项一致 = %s  ⇒ %s"
          % (same, "该行对『轨迹可见性 + 字母轨迹状态』是**空操作**（注释给的理由不成立）"
             if same else "该行**有**可观测影响 ⇒ 不能直接删，要查差异项"))
    if not same:
        for k in ("drawable", "bInBodies", "bPts", "gOn", "gPts", "gEn", "gInBody", "nFree"):
            if a1[k] != b1[k]:
                print("     差异 %s: A=%s B=%s" % (k, a1[k], b1[k]))
    # 撞碎前字母本来就带轨迹吗？（决定 trailClearOne 是否必然空操作）
    print("  前情: 撞碎**前**字母自己的 trail 读数 = %s（A 组撞前 = %s）"
          % (b0["gPts"], a0["gPts"]))
    pg.evaluate("()=>{if(window.__RTO_SAVE)window.trailResetOn=window.__RTO_SAVE;return true;}")

    print()
    print("=== Q3 一帧里 stroke() 次数 / 轨迹规模（为第 2 条需求「丝滑」定实现口径） ===")
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0], 340, 300);
      window.__T=S; S.trailOn=1;
      return true;}""")
    pg.wait_for_timeout(500)
    for _ in range(14):
        pg.evaluate("()=>{var B=window.__T; if(B){B.x+=(B.x<900?18:-18);B.y+=(B.y<400?8:-8);B.vx=0;B.vy=0;} return true;}")
        pg.wait_for_timeout(90)
    pg.wait_for_timeout(300)
    sc = pg.evaluate("""()=>{
      var P=window.__T, L=(P&&P.trail)||[];
      var N_pts=L.length, span=0, minGap=1e9, maxGap=0;
      for(var i=1;i<L.length;i++){var g=Math.hypot(L[i].x-L[i-1].x,L[i].y-L[i-1].y);
        if(g<minGap)minGap=g; if(g>maxGap)maxGap=g; span+=g;}
      var NB=(typeof TRAIL_NB!=='undefined')?TRAIL_NB:-1;
      /* 只读地复算「按当前分档算法会 stroke 几次」：档位变化次数 */
      var cfg=trailCfgOf(P), life=+cfg.life||1.6, now=trailTime;
      var k=-2, segs=0;
      for(var j=0;j<L.length;j++){var a=1-(now-L[j].t)/life;
        var kk=(a<=0.02)?-1:Math.min(NB-1,Math.max(0,Math.floor((1-a)*NB)));
        if(kk!==k){ if(kk>=0)segs++; k=kk; }}
      /* 逐段连续 alpha（拟改法）会 stroke 几次：段数 = 点数 - 1（同档不再合并） */
      return {pts:N_pts, span:Math.round(span), minGap:+minGap.toFixed(2),
              maxGap:+maxGap.toFixed(2), NB:NB, strokes_now:segs,
              strokes_segwise:Math.max(0,N_pts-1), life:life,
              cfgFade:!!cfg.fade};}""")
    print("  轨迹点数=%d 总长=%dpx 段长[%s, %s] ｜ life=%ss fade=%s"
          % (sc["pts"], sc["span"], sc["minGap"], sc["maxGap"], sc["life"], sc["cfgFade"]))
    print("  TRAIL_NB=%d ⇒ 当前一帧 stroke 次数 ≈ %d（=档段数，这就是『一段一段阶梯』）"
          % (sc["NB"], sc["strokes_now"]))
    print("  逐段连续 alpha ⇒ 一帧 stroke 次数 ≈ %d（=点数-1；上限 %s）"
          % (sc["strokes_segwise"], "TRAIL_MAX_PTS-1=899"))

    print()
    print("PAGEERRORS:", errs if errs else "无")
    print("SH_ERROR:", pg.evaluate("()=>window.__SH_ERR||'无'"))
    print("DIAG_R133F_DONE")
    b.close()
