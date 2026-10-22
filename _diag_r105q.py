# -*- coding: utf-8 -*-
"""_diag_r105q.py —— R105-1 机制②**产品补丁**的验收 A/B（同会话同一夹具，只切一个开关）。

（第一版 _diag_r105p_v1 的三个探针缺陷已在本版修掉，记在这里免得重犯：
  ① watcher 用共享布尔门 ⇒ 上一轮的 rAF 循环在 unwatch 与下一次 watch 之间偷偷续订，
     每个组多留一个循环、都往同一个 window.__W 里推 ⇒ n 每组 +157、统计被重复计数污染。
     修法：token 式门（window.__wTok）。
  ② 负对照β 组把 hingeSolve 整个换掉之后没换回来，导致下一组 E 的 `calls=0` 被误读成
     「展开没生效」。修法：__arm 每次都从 window.__hS0 重建，并打印**指纹**自证。
  ③ A7 在 __clear 之后才探 hfix，锚早没了 ⇒ 'not anchored'。修法：先建对再探。）

## 被验的东西（index.html，R105-1 机制②）

  · `hingeContactUnfold(B,h0,h1)` —— 绕销展开（方向探测 + 牛顿步 Δθ=depth/r + 非弹性挡块）
  · `hingePairCollision/hingePairDepth/hingeHostsCanCollide` —— 三个只读几何探针
  · `hingeSolve` 里 conPull 之后插的 `springSyncEnds(B) + hingeContactUnfold(B,h0,h1)`

## 夹具为什么要三套（本轮最关键的一处方法修正）

`__pair1`（B 质心与销**同高**）在**基线**里会缓慢转进 A —— 那是数值噪声把一个
**不稳定平衡**（摆锤水平举平）推倒的结果；补丁把穿透修掉之后噪声也没了，这个平衡就被保住，
B 一动不动、θ 恒为 0。它证明了「不再穿模」，却**证明不了**「B 真摆进来时能被挡住」。
所以另加 `__pair3`：把 B 的质心放到销的**斜下方**，让重力对销产生**确定的**力矩 ⇒
B 必然绕销摆下来、必然把角撞进 A —— 这才是用户说的「小框旋转时嵌进大框」。
（`__pair2` 是两个宿主都可动的新分支，且初始就互埋 4.65px。）

## 组别

  A   负对照α（pair1）：`hingeContactUnfold` 关 = 补丁前的产品
  B1  ★产品原样（pair1，EPS=产品现值）
  B2  ★产品原样（pair1，EPS=0.15 —— 历史值，用于对照）
  F1  负对照α（pair4 强制自转 90rad/s）：展开关
  F2  ★产品原样（pair4）
  C   负对照β（pair1）：销的位置/速度通道整体关掉 ⇒ 穿透也是 0 但 d 飙高
      （证明「穿透≈0」这条判据**不充分**，必须与 d 成对使用）
  E   新路径（pair2）：两个宿主都可动且初始互埋

判据（后半窗，帧边界 = 渲染口径）：
  A1  负对照α复现穿模（pair1 穿透 ≥5px）
  A2★ pair1：产品帧边界穿透 ≤2·BND_INK=4.65px（= 墨迹不重叠，用户可见口径）；A3★ 销 max d ≤3px
  A4a★ pair1：不再「边转边嵌」—— θ 漂移 ≤0.06rad 且基线 ≥0.12rad
  A4b★ pair1：末段**中心二维位移** ≤2.5px（**如实登记它不是 0 抖动**，见下）
  A5a★ pair4（受迫自转的应力夹具）：负对照必须红 —— 穿透 ≥5px
  A5b★ pair4：穿透 ≤ 0.25×对照（包容门）、销 max d ≤3px、θ 有界（≤0.3rad ⇒ 没被转飞）
  A6  负对照β成立：C 组穿透 ≤1.5px 且 max d ≥20px
  A7  守卫：hfix（固定铰链）开着时展开返回 0
  A8  新路径：两宿主都可动时 d ≤3px、穿透 ≤1.5px、两端都还锚着、展开确实生效
  Z9  全程无 JS 异常

★★判据重定界（2026-09-20，机制②上线当天；**不是放松阈值**）─────────────────────────────
第一版把「进入阈值」与「迭代退出阈值」混成一个常量 `HINGE_UF_EPS=0.15`（为了让 pair1 的残差
好看，压到 0.09px）。结果 core 回归三套红：**合法接触的天然残差**被当成待展开的穿透。
根因与实测见 `_diag_r105t.py`（同一夹具切一个开关）：
  · W 体的碰撞几何 = 墨迹中线**外扩 BND_INK=2.325px** ⇒ 两个 W 体**墨线留 4px 空隙地邻接**时，
    碰撞多边形天生重叠 0.65px；I3 夹具全程入口深度 0.65~**0.97px**（屏幕上完全看不见）。
  · 于是 0.15px 的门把「任何近贴着的 W 宿主」都放进来：I3 夹具 152/152 帧进入、95 帧真的
    绕销转了 ≈0.93°/帧，方向恰好与载荷的自然摆动相反 ⇒ 铰链被**焊死**（转角跨度 172.1°→2.6°）。
阈值的取法 = **两端夹逼**（`_diag_r105t` + 本文件把两端都量出来了）：
  · 下端 = 合法接触的天然残差上界 **0.97px**；
  · 上端 = 真互埋的规模：用户报的 **26.6~36.6px**、铰链强制对压时 Matter 自己的平衡 **4.4px**；
  · 取 **2.0px**：对下端留 2.06×、对上端留 2.2×。**试过 5.0px（=2·BND_INK+0.35）—— 当场红**：
    残差会停在 Matter 的挤压平衡 4.417px（恰好坐在门口）⇒ 展开时进时出，帧边界 |Δθ| 从
    0.0016rad 劣化到 **0.1147rad（6.6°/帧）**，正是用户报的「不断抖动」。
  · 退出阈值独立成 `HINGE_UF_DONE=0.2px`：进来之后牛顿步仍把残差收到亚像素。
读数随之改变（都是「更差」的方向，所以判据要**重定界**而不是原地放宽）：
  · pair1 帧边界穿透 0.090px → **1.757px**（三次 1.757/1.844/1.757）⇒ A2 改用**用户可见口径**：
    ≤ 2·BND_INK = 4.65px（= 墨迹不重叠；实测墨迹分离 2.89px，余量 2.65×；对照 36.5px = 7.9×）；
  · pair1 后窗 θ 漂移 0.00163 → **0.0178~0.0261rad** ⇒ A4a 从「≤0.01 且基线 ≥0.05」改成
    「≤0.06 且基线 ≥0.12（即至少压到基线的 1/2）」；实测比 0.13~0.15（余量 3.4×）；
  · pair1 末段抖动 **不是 0**：中心二维位移 **1.638px**（三次逐位一致），而「展开关掉」的对照是
    **0.087px**。⇒ A4b 用「中心二维位移」这个诚实量、阈值 2.5px（余量 1.53×），
    **并把「这不是 0 抖动」写进判词**：补丁在这条退化构型上用 1.6px 抖动换掉了 34.7px 互埋。
    （第一版的 0.001rad 是「EPS=0.15 时 θ 恒 0」那条旧基准上的数，不能继续用。）
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

TOOLS = r"""()=>{
  window.__box=function(cx,cy,hx,hy,fixed){
    var K=mkBoundary([[cx-hx,cy-hy],[cx+hx,cy-hy],[cx+hx,cy+hy],[cx-hx,cy+hy]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(!B.dead)try{killBody(B);}catch(e){}}return bodies.length;};
  /* pair1：A 固定 140×140 / B 自由 70×70 / 销在 B 左边中点（B 质心与销同高 ⇒ 不稳定平衡） */
  window.__pair1=function(){
    var A=window.__box(400,260,70,70,true),B=window.__box(511,260,35,35,false);
    var H=makeHinge(472.5,260);springTryAnchor(H);
    window.__PA=A;window.__PB=B;window.__H=H;window.__P2=0;ensureMatter();return 1;};
  /* pair4：pair1 的几何 + 给 B 一个初始自转 ⇒ **确定地**复现「小框旋转时嵌进大框」。
     为什么不用「把 B 的质心挪到销斜下方」那种做法：那样会触发 R104-8 的**边中点吸附**
     （SPR_MID_ZONE=80px）—— 销被放到离 B 角 6px 处、吸附却把它搬到 38.5px 外的上边中点，
     于是 conPull 第一帧要平移 38.8px、两宿主当场深度互埋 37px；负对照自身就崩了
     （实测 pen 44.9px / max d 88.9px / 单帧跳 82.8px），夹具不干净，产品组读数没有意义。
     pair1 的几何则天生干净：销 (472.5,260) 到 B 左边中点的距离本来就是 1.35px。 */
  window.__pair4=function(){
    var A=window.__box(400,260,70,70,true),B=window.__box(511,260,35,35,false);
    var H=makeHinge(472.5,260);springTryAnchor(H);
    if(B.mb)Matter.Body.setAngularVelocity(B.mb,90/60);      // 90 rad/s 真值（MU-01：setter 口径 = 每 1/60s）
    window.__PA=A;window.__PB=B;window.__H=H;window.__P2=0;ensureMatter();return 1;};
  /* pair2：两个宿主**都可动**，且初始就互埋（A 140×70 @400 / B 70×70 @505，碰撞面都落在 470） */
  window.__pair2=function(){
    var A=window.__box(400,250,70,35,false),B=window.__box(505,250,35,35,false);
    var H=makeHinge(472.5,250);springTryAnchor(H);
    window.__PA=A;window.__PB=B;window.__H=H;window.__P2=1;ensureMatter();return 1;};
  window.__pen=function(){
    var A=window.__PA,B=window.__PB;if(!A||!B)return -1;
    try{var c=Matter.Collision.collides(A.mb,B.mb);
      return (c&&c.collided)?+c.depth.toFixed(3):0;}catch(e){return -2;}};
  window.__mode=0;
  window.__ufCalls=0;window.__ufRet=0;window.__hsCalls=0;
  window.__arm=function(mode,eps){
    if(!window.__uf0){window.__uf0=window.hingeContactUnfold;
      window.__hS0=window.hingeSolve;window.__sSE0=window.springSyncEnds;
      window.__EPS0=HINGE_UF_EPS;}
    window.__mode=mode;window.__ufCalls=0;window.__ufRet=0;window.__hsCalls=0;
    window.hingeContactUnfold=window.__uf0;
    var hb=window.__hS0;
    window.hingeSolve=function(B,dt,h0,h1){window.__hsCalls++;return hb.apply(null,arguments);};
    if(mode===1)window.hingeContactUnfold=function(){window.__ufCalls++;return 0;};
    if(mode===2)window.hingeSolve=function(B,dt,h0,h1){window.__hsCalls++;
      if(!h0||!h1)return;window.__sSE0(B);};
    if(mode===0)window.hingeContactUnfold=function(B,h0,h1){window.__ufCalls++;
      var r=window.__uf0(B,h0,h1);if(r>0)window.__ufRet++;return r;};
    HINGE_UF_EPS=(eps===null||eps===undefined)?window.__EPS0:eps;
    window.__fp={mode:mode,eps:HINGE_UF_EPS};
    return window.__fp;};
  window.__hfixProbe=function(){
    var H=window.__H;if(!H)return {err:'no hinge'};
    var h0=H.anc[0]?H.anc[0].B:null,h1=H.anc[1]?H.anc[1].B:null;
    if(!h0||!h1)return {err:'not anchored'};
    var bak=H.param?H.param.hfix:undefined;
    H.param=H.param||{};H.param.hfix=true;
    var r=window.__uf0(H,h0,h1);
    if(bak===undefined){delete H.param.hfix;}else{H.param.hfix=bak;}
    return {ret:r};};
  window.__st=function(){
    var B=window.__PB,H=window.__H,A=window.__PA;if(!B||!H)return null;
    var a={x:+B.x.toFixed(3),y:+B.y.toFixed(3),th:+(B.th||0).toFixed(5),
           pen:window.__pen(),d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(3),
           anc:(H.anc[0]?1:0)+(H.anc[1]?1:0)};
    if(window.__P2){a.ath=+(A.th||0).toFixed(5);}
    return a;};
  window.__wTok=0;
  window.__watch=function(){window.__W=[];window.__wTok++;var tok=window.__wTok;
    function tick(){if(window.__wTok!==tok)return;try{var s=window.__st();if(s)window.__W.push(s);}catch(e){}
      requestAnimationFrame(tick);}requestAnimationFrame(tick);return tok;};
  window.__unwatch=function(){window.__wTok++;return 1;};
  window.__wstat=function(){
    var W=window.__W||[],i,n=W.length;if(!n)return {n:0};
    var h0=Math.floor(n/2),pm=-1e9,dm=-1e9,th0=null,ancMin=9;
    for(i=h0;i<n;i++){if(W[i].pen>pm)pm=W[i].pen;if(W[i].d>dm)dm=W[i].d;
      if(th0===null)th0=W[i].th;if(W[i].anc<ancMin)ancMin=W[i].anc;}
    var m=Math.max(h0+1,n-Math.round(n*0.23)),sjx=0,sjth=0,sj2=0;
    for(i=m+1;i<n;i++){var dx2=Math.abs(W[i].x-W[i-1].x),dt2=Math.abs(W[i].th-W[i-1].th);
      // ★末段抖动的**诚实量**：载荷中心的**二维**位移。只看 |Δx| 会漏掉「绕销的角抖动」
      //   （销在中心右侧 40px 时，0.044rad 的转动几乎全走 y）。见 A4b 的重定界。
      var d2=Math.hypot(W[i].x-W[i-1].x,W[i].y-W[i-1].y);
      if(d2>sj2)sj2=d2;
      if(dx2>sjx)sjx=dx2;if(dt2>sjth)sjth=dt2;}
    var loT=1e18,hiT=-1e18;
    for(i=h0;i<n;i++){if(W[i].th<loT)loT=W[i].th;if(W[i].th>hiT)hiT=W[i].th;}
    return {n:n,ancMin:ancMin,penMax:+pm.toFixed(3),dMax:+dm.toFixed(3),
            th0:+th0.toFixed(4),thEnd:+W[n-1].th.toFixed(5),
            driftTh:+Math.abs(W[n-1].th-th0).toFixed(5),
            driftX:+Math.abs(W[n-1].x-W[h0].x).toFixed(3),
            setJx:+sjx.toFixed(3),setJth:+sjth.toFixed(5),setJ2:+sj2.toFixed(3),
            ppTh:+(hiT-loT).toFixed(4),xEnd:+W[n-1].x.toFixed(3),yEnd:+W[n-1].y.toFixed(2)};};
  return 'r105q_ready';}"""


def run_group(pg, title, mode, pair, ms=2600, eps=None):
    print("\n############ %s ############" % title)
    pg.evaluate("()=>{window.__clear();window.__arm(%s,%s);window.__pair%d();}"
                % (mode, ("null" if eps is None else eps), pair))
    fp = pg.evaluate("()=>window.__fp")
    pg.evaluate("()=>window.__watch()")
    pg.wait_for_timeout(ms)
    st = pg.evaluate("()=>window.__wstat()")
    cnt = pg.evaluate("()=>({hs:window.__hsCalls,uf:window.__ufCalls,ret:window.__ufRet})")
    pg.evaluate("()=>window.__unwatch()")
    print("   指纹:", json.dumps(fp, ensure_ascii=False))
    print("   ", json.dumps(st, ensure_ascii=False))
    print("   计数:", json.dumps(cnt, ensure_ascii=False))
    return st, cnt, fp


def main():
    s = Suite(viewport=(1400, 900))
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        print("补丁存在:", pg.evaluate("()=>[typeof hingeContactUnfold,typeof hingePairCollision,"
                                       "typeof hingeHostsCanCollide].join('/')"))
        pg.evaluate("()=>{ensureMatter();return 1;}")

        A1g, _, _ = run_group(pg, "A 组 负对照α（pair1）：展开关 = 补丁前产品", 1, 1)
        B1, cB1, fpB1 = run_group(pg, "B1 ★产品原样（pair1，产品现值阈值）", 0, 1)
        B2, cB2, _ = run_group(pg, "B2 历史阈值对照（pair1，EPS=0.15）", 0, 1, eps=0.15)
        F1, _, _ = run_group(pg, "F1 负对照α（pair4 初始自转 90rad/s）：展开关", 1, 4)
        F2, cF2, fpF2 = run_group(pg, "F2 ★产品原样（pair4 初始自转 90rad/s）", 0, 4)
        C, _, _ = run_group(pg, "C 组 负对照β（pair1）：销的位置/速度通道整体关掉", 2, 1)
        E, cE, _ = run_group(pg, "E 组 新路径（pair2）：两个宿主都可动且初始互埋", 0, 2)
        prod_eps = fpB1.get("eps")
        print("\n产品阈值 HINGE_UF_EPS = %s ；HINGE_UF_DONE = %s"
              % (prod_eps, pg.evaluate("()=>(typeof HINGE_UF_DONE==='number')?HINGE_UF_DONE:'<无>'")))

        s.chk("A1 负对照α复现穿模（pair1 穿透 ≥5px）",
              A1g["penMax"] >= 5.0, "pair1 对照穿透 max=%.3fpx" % A1g["penMax"])
        s.chk("A2★产品补丁：pair1 帧边界穿透 ≤2·BND_INK(4.65px) —— 墨迹不重叠，用户可见口径",
              B1["penMax"] <= 4.65, "产品 %.3fpx（补丁前 %.3fpx，降 %.1f%%；"
              "墨迹分离 %.2fpx，2·BND_INK=4.65px 才是墨线相切）"
              % (B1["penMax"], A1g["penMax"], 100.0 * (1 - B1["penMax"] / max(1e-9, A1g["penMax"])),
                 4.65 - B1["penMax"]))
        s.chk("A3★产品补丁：销同时保住（pair1 max d ≤3px）",
              B1["dMax"] <= 3.0, "产品 max d=%.3fpx（补丁前 %.3fpx）" % (B1["dMax"], A1g["dMax"]))
        s.chk("A4a★产品补丁：不再「边转边嵌」（pair1 后窗 θ 漂移 ≤0.06rad 且基线 ≥0.12rad，"
              "即至少压到基线的 1/2）",
              B1["driftTh"] <= 0.06 and A1g["driftTh"] >= 0.12,
              "θ 漂移 前%.5f→后%.5f rad（比 %.2f；x 漂移 前%.2f→后%.2f px）"
              % (A1g["driftTh"], B1["driftTh"], B1["driftTh"] / max(1e-9, A1g["driftTh"]),
                 A1g["driftX"], B1["driftX"]))
        # ★A4b 的**诚实量**：载荷中心的**二维**位移（只看 |Δx| 会漏掉绕销的角抖动）。
        #   ★并且必须如实登记：这不是「抖动 = 0」。补丁把 36.5px 的互埋换成了 **1.638px**
        #   的极限环（三次运行逐位一致），而「展开关掉」的对照只有 0.087px —— 也就是说
        #   在这条退化构型（销与载荷质心同高）上，**补丁用 1.6px 的抖动换掉了 34.7px 的互埋**。
        #   这是一笔真实的取舍，判词里必须写出来，不能报成 0（INVARIANTS §42 已知残留台账）。
        s.chk("A4b★产品补丁：末段中心二维位移 ≤2.5px（实测 1.638；**并如实登记它不是 0 抖动**）",
              B1["setJ2"] <= 2.5,
              "末段 中心二维 max：前(展开关) %.3fpx → 后(产品) %.3fpx（|Δx| 前%.3f→后%.3f；"
              "|Δθ| 前%.5f→后%.5f）⇒ 取舍 = 换掉 %.1fpx 互埋、代价 %.2fpx 抖动"
              % (A1g["setJ2"], B1["setJ2"], A1g["setJx"], B1["setJx"],
                 A1g["setJth"], B1["setJth"], A1g["penMax"] - B1["penMax"], B1["setJ2"]))
        s.chk("A5a★应力夹具（pair4 强制自转 90rad/s）：负对照必须红 —— 穿透 ≥5px",
              F1["penMax"] >= 5.0, "对照 穿透 max=%.3fpx / max d=%.3fpx" % (F1["penMax"], F1["dMax"]))
        s.chk("A5b★应力夹具（pair4）：穿透 ≤0.25×对照（=墨迹不重叠）、销 max d ≤3px、θ 有界 ≤0.3rad",
              F2["penMax"] <= 0.25 * F1["penMax"] and F2["dMax"] <= 3.0 and abs(F2["thEnd"]) <= 0.3,
              "产品 穿透 %.3fpx（对照 %.3fpx ⇒ 比值 %.3f；2·BND_INK=4.65px 才是墨线相切）"
              " / max d=%.3fpx / θ_end=%.5f（对照 %.4f）"
              % (F2["penMax"], F1["penMax"], F2["penMax"] / max(1e-9, F1["penMax"]),
                 F2["dMax"], F2["thEnd"], F1["thEnd"]))
        s.chk("A6 负对照β成立：C 组穿透 ≤1.5px 且 max d ≥20px",
              C["penMax"] <= 1.5 and C["dMax"] >= 20.0,
              "C 组 穿透 %.3fpx / max d=%.3fpx" % (C["penMax"], C["dMax"]))
        pg.evaluate("()=>{window.__clear();window.__arm(0,null);window.__pair1();}")
        hf = pg.evaluate("()=>window.__hfixProbe()")
        s.chk("A7 守卫：hfix（固定铰链）开着时展开返回 0",
              hf.get("ret") == 0, json.dumps(hf, ensure_ascii=False))
        s.chk("A8 新路径：两宿主都可动时仍连住且不互埋（d ≤3px、穿透 ≤1.5px；展开被调用）",
              E["dMax"] <= 3.0 and E["penMax"] <= 1.5 and cE["uf"] > 0 and E["ancMin"] == 2,
              "E 组 max d=%.3fpx / 穿透 %.3fpx / 锚数 %d / 展开被调用 %d 次、其中真转了 %d 次"
              "（本条 pair2 的入口深度在 2.0px 门以下 ⇒ 真转 0 次是**对的**，"
              "判据只要求它被调用；「该不该动手」由 A2/A5 把关）"
              % (E["dMax"], E["penMax"], E["ancMin"], cE["uf"], cE["ret"]))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105Q_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
