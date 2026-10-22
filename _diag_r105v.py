# -*- coding: utf-8 -*-
"""_diag_r105v.py —— R105-7（高中模式弹簧：过大初速撞击像「完全非弹性 + 整体反向」）。
                        = _probe_r105.py 里 R105-7 那条需求**唯一**的尺子。

用户原话（task #189）：两个框用弹簧相连，给一个框**过大初速度**去撞另一个，结果
**撞击方被弹回、被撞方几乎不动、整体朝反方向运动**；用户描述「高中模式下弹簧像两者
快速达成完全非弹性碰撞后的效果」。

======================================================================================
## 一、判据：水平动量 Px = mA·vAx + mB·vBx（只认这一个数）

弹簧的两个宿主在水平方向受的外力只有两处，两处都动不了 Px：
  · **地面法向力**：竖直 ⇒ x 分量恒 0；高中 μ=0（高中七条⑤）⇒ 无摩擦冲量。
    ★不是推理，是本文件 U-5 组**实测**：重力全开、85 帧里 Px 单帧跳变 0.00。
  · **弹簧力**：等大反向的中央力（阻尼项折进同一个 f）⇒ 内力，和为 0。
  ⇒ **Px 是硬不变量；任何 ΔPx 只能来自「某个通道直接改写了绝对速度」**，
     而 `stepSprings` 尾部**只有触底挡板**会写速度（h0/h1 各一次 `setVelocity`）。

判据不依赖我对根因的猜测：若真凶另有其人，Px 照样跳，跳在哪一帧、跳多少会指向它。

## 二、候选根因（先写下来，再用读数判对错）

弹簧压到 `minLen = max(8, len*0.12)`（触底）时，产品给两个宿主**各自**写一次速度
（index.html 触底块，`SPR_STOP_E=1`）：

    h0 分支（v0g>0 才做）：写完后 h0 的**绝对**轴向速度 = −E · v0p
    h1 分支（v1g<0 才做）：写完后 h1 的**绝对**轴向速度 = −E · v1p

`v0p/v1p` = **本帧弹力施加前**的轴向速度（R78）。即：两个分支**各自**反号「绝对速度」，
而不是反号「相对接近速度」：
  · 另一端是铁砧（static）⇒ 只一分支生效 ⇒ 逐字等于撞墙反射，**这是对的**
    （铁砧吸收动量，Px 本就不该守恒 —— U-3 就是这条的**正对照**）。
  · 两自由体 ⇒ **Px 整体反号**（Px' = −Px）：
      – 等质量 + 对称对撞：Px≡0 ⇒ 反号看不出来（**所以 U-1 必须改成不等质量**，
        否则它在旧代码下也绿、毫无区分力）；
      – 用户构型（A 撞静止 B）：Px = m·v ⇒ 反号 ⇒「整体朝反方向运动」；
        撞击方被弹回、几乎没动过的一方只被弹簧轻推 ⇒「被撞方几乎不动」。
    **与用户描述逐条对上。** E=1 的正确响应是 1D 弹性交换：
        v0' = ((m0−m1)v0p + 2m1·v1p)/(m0+m1)  → 等质量时 v0'=v1p（A 停住、B 被撞飞）
        v1' = (2m0·v0p + (m1−m0)v1p)/(m0+m1)
    它**保 Px 也保动能**，且与「撞墙反射」在铁砧极限下一致。

## 三、夹具的七条坑（前三版尺子废掉三次，逐条记下免得再犯）

1. `makeSpring` 把**初始长度 clamp 到 [110,340]** ⇒ 「在表面点建簧」只在 gap≥110 时成立，
   否则端点被硬推出去、锚点偏移不再是 ±h（实测 `gap=21,h=8` → `d0=110`，夹具废）。
   ⇒ 本版**一律质心建簧**（偏移 0 ⇒ `d == 质心距`），口径单一，不可能被 clamp 位移。
2. `springAnchoredWorld` 取 **JS 缓存 `h.x/h.y`**（1839 行）⇒ 搬宿主必须连缓存一起改。
   本版绕开：不搬位置，只改 `S.len`。
3. 触底时 `d` 是**质心距**。「框早该互撞」——**不会**：`springSyncGroups`（2384 行）把同一
   根弹簧的两个宿主设进 `SPR_CGROUP(−2)`，**同负组 ⇒ 互不碰撞**（每帧记 gA/gB 佐证）。
   ⇒ 用户「两个框」场景里，**唯一阻止它们完全重合的就是这块挡板**，通道判断成立。
4. 「压到底」不必靠高速撞出来：**直接把 `S.len` 拉大**（len=1100 ⇒ minLen=132 > 质心距
   120）就得到现成触底态 —— 绕开 clamp、绕开搬位置、绕开高速采样。
5. ★**注入初速那一帧会污染统计**：`W[0..k0-1]` 是静置帧（Px=0），「单帧最大跳变」量到的
   其实是**踢本身**（上一版 U-4/U-5 的 11465/5732 全是这个）。⇒ 统计**一律只取 kick 之后
   的帧**（`k0` = 首个速度非零帧），且撞击前的基准值**解析给定**（`Pxpre`），不靠采样。
6. ★**触底挡板在 kick 的同一物理步内就会触发**（d 已 ≤ minLen）⇒ rAF 采样根本抓不到
   「已注入速度、尚未触底」那一瞬。所以「撞前」基准必须**解析**算（`mA·v + mB·vb`），
   不能指望采样。这不是取巧：产品自己用的 `v0p/v1p` 也是这一对值（R78）。
7. ★**数值 0 的 falsy 陷阱**（上一版两条负对照因此**假绿**）：Python 里 `x or 默认值`
   在 `x == 0.0` 时取默认值 ⇒ `abs(P0 or 1e9)` 把阈值放大成 1e7。本版所有取值一律走
   `num()`（只在 `None` 时回退），一处 `or` 都不用。
8. ★**另有一条「与挡板无关」的缓慢动量漂移**（本版实测，**不在 R105-7 范围内**，单独登记
   待查）：两条**从不触底**的负对照（U-4/U-5）在 80 帧尺度上 Px 从 5732 漂到 −2175
   （约 1.4s 衰减到 30%），而 kick 后前 18 帧内为 0 ⇒ 判据窗取 18 帧，**同时照旧打印全窗
   读数**（`dPmaxFull` 等，不藏）。疑似「落地后的切向冲量 / 未被清零的 Matter `frictionAir`」，
   需要独立一轮先量后改。

## 四、判词三层（与实际断言一一对应）

  · 自证层 V0a–V0e：质量可读 / 几何（质心建簧 ⇒ d0==dc 且偏移 0）/ 宿主同处负组 /
                    夹具真的触底（kick 后 hitN>0）/ 负对照真的没触底（hitN==0）。
  · 判据层（Px）：
      V1a  U-2（等质量）**18 帧内** |ΔPx| ≤ 1% m0·v
      V1a2 U-1/U-2 **碰撞那一帧**：首采样 Px == 撞前（≤1%）
           （不等质量组只判这一帧，理由见「质量口径」那条 —— R63 力通道 m=1，非挡板）
      V1b  U-2 撞后**首个采样**的 Px 不得翻号（直接对齐用户的「整体朝反方向运动」）
      V1c  U-3 铁砧**正**对照：B 静态时挡板必须**真的**改 Px（≥1.5·m0·v）⇒ 尺子不是恒绿
      V1d  U-4/U-5 负对照：|ΔPx| ≤ 1% m0·v
  · 判据层（速度）：
      V2   U-2 弹性守卫：撞后相对速度必须反号且幅值 ≥0.5×（防止「修过头把弹性也掐了」）
      V2b  U-1/U-2 撞后两端绝对速度必须 == 1D 弹性交换的**解析解**（±8% 速度尺度）

★S-1（信息组，不断言）的窗内偏离很大（约 96%）：那是 **8000px/s 下撞到左右边界/地面**这类
  **真实外力**事件（一次外部碰撞当然会改 Px），与挡板无关；它的作用只是展示「真弹簧参数下
  挡板会被触发（hitN=1）且首采样仍精确等于解析撞前值」。**不作为判据。**

用法：D:/python3.12.1/python.exe _diag_r105v.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R105v 弹簧触底挡板：水平动量 Px 守恒 + 相对速度反号   基线 = %s" % HTML)
if HTML != "index.html":
    print("  ★这是**对照基线**（负对照要的就是「与 index.html 只差本轮那一处改动」）")


def num(d, k, default=None):
    """严格取值：**只在 None 时回退**（0 是合法读数，绝不能被 or 吃掉）。"""
    v = d.get(k, None)
    return default if v is None else v


def exchange(m0, m1, v0p, v1p, E=1.0):
    """触底挡板**应该**做的响应：两端之间的 1D 碰撞（保动量；E=1 时保动能）。
    与 index.html 里 R105-7 那段的公式逐字对应 —— 用它反查产品有没有算错。"""
    M = m0 + m1
    Vc = (m0 * v0p + m1 * v1p) / M
    urN = -E * (v0p - v1p)
    return Vc + urN * m1 / M, Vc - urN * m0 / M


TOOLS = r"""()=>{
  window.__mkbox=function(x,y,h){
    var K=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
    if(K){K.hw=h;K.hh=h;} return K;};
  /* 建体：**静置**（S.len = 质心距 ⇒ 零力、不触底）。速度留给 __kick，见坑 5/6 */
  window.__fix=function(cfg){
    clearAll();ensureMatter();
    if(typeof PHYS_MODE!=='undefined')PHYS_MODE=cfg.mode||'high';
    if(window.__g0==null)window.__g0=GRAV;
    GRAV=(cfg.grav==null)?window.__g0:cfg.grav;                 // ★必须显式传 cfg.grav
    if(MW&&MW.engine)MW.engine.gravity.y=GRAV/1000;
    try{if(typeof refreshModeUI==='function')refreshModeUI();}catch(e){}
    var A=window.__mkbox(cfg.ax,cfg.ay,cfg.h);
    var B=window.__mkbox(cfg.ax+cfg.dc,cfg.ay,cfg.hB);          // dc = 质心距
    var S=makeSpring(A.x,A.y,B.x,B.y);                          // ★质心建簧：偏移 0
    S.len=cfg.dc;                                               // 静置：d==len ⇒ 零力
    if(cfg.damp!=null)S.damp=cfg.damp;
    S.anc[0]={B:A};springAnchorOffset(S,0);
    S.anc[1]={B:B};springAnchorOffset(S,1);
    springSyncEnds(S);
    if(cfg.bStatic&&B.mb){Matter.Body.setStatic(B.mb,true);B.fixed=true;}
    window.__A=A;window.__B2=B;window.__S=S;
    window.__minLen=Math.max(8,S.len*0.12);
    function ms(B){if(!B.mb)return 0; if(B.mb.isStatic)return 0; return B.mb.mass||0;}
    return {mode:(typeof PHYS_MODE!=='undefined')?PHYS_MODE:'?',grav:+GRAV.toFixed(1),
            h:cfg.h,hB:cfg.hB,dc:cfg.dc,
            d0:+Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y).toFixed(2),
            off0:+(S.anc[0].ox||0).toFixed(3),off1:+(S.anc[1].ox||0).toFixed(3),
            mA:+ms(A).toFixed(4),mB:(B.mb&&B.mb.isStatic)?'static':+ms(B).toFixed(4),
            bStatic:!!cfg.bStatic,len0:+S.len.toFixed(1),minLen0:+window.__minLen.toFixed(2)};};
  /* 施速度 + 同一帧内设定弹簧工作长度（len1=1100 ⇒ 触底；= dc ⇒ 自然长度不触底） */
  window.__kick=function(v,vb,len1){
    var A=window.__A,B=window.__B2,S=window.__S;
    S.len=len1; window.__minLen=Math.max(8,S.len*0.12); springSyncEnds(S);
    if(A.mb)Matter.Body.setVelocity(A.mb,{x:v/60,y:0});          // MU-01：setter 口径 ×60
    if(B.mb)Matter.Body.setVelocity(B.mb,{x:(vb||0)/60,y:0});
    if(A.mb)Matter.Sleeping.set(A.mb,false);
    if(B.mb)Matter.Sleeping.set(B.mb,false);
    // ★「撞前」基准**解析给定**（坑 6）：产品用的 v0p/v1p 也正是这一对值
    var ma=(A.mb&&!A.mb.isStatic)?(A.mb.mass||0):0;
    var mb=(B.mb&&!B.mb.isStatic)?(B.mb.mass||0):0;
    window.__Pxpre=ma*v+mb*(vb||0); window.__relpre=(vb||0)-v;
    window.__ma=ma;window.__mb=mb;
    return {len:S.len,minLen:window.__minLen,Pxpre:+window.__Pxpre.toFixed(2),
            relpre:+window.__relpre.toFixed(2)};};
  window.__tok=0;
  window.__watch=function(){
    window.__W=[];window.__tok++;var k=window.__tok;
    function tick(){
      if(window.__tok!==k)return;
      try{
        var A=window.__A,B=window.__B2,S=window.__S;
        var ma=(A.mb&&!A.mb.isStatic)?(A.mb.mass||0):0;
        var mb=(B.mb&&!B.mb.isStatic)?(B.mb.mass||0):0;
        var v0=A.mb?(A.mb.velocity.x*60):0, v1=B.mb?(B.mb.velocity.x*60):0;  // 轴向=x（水平簧）
        var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
        window.__W.push({P:+(ma*v0+mb*v1).toFixed(2),v0:+v0.toFixed(2),v1:+v1.toFixed(2),
          rel:+(v1-v0).toFixed(2),                                  // >0 = 两端在分离
          d:+d.toFixed(2),ay:+A.y.toFixed(1),
          gA:A.mb?A.mb.collisionFilter.group:null,gB:B.mb?B.mb.collisionFilter.group:null,
          hit:(d<=window.__minLen+0.5)?1:0});
      }catch(e){}
      requestAnimationFrame(tick);}
    requestAnimationFrame(tick);return k;};
  window.__unwatch=function(){window.__tok++;return 1;};
  window.__stat=function(){
    var W=window.__W||[],n=W.length;if(!n)return {n:0};
    // ★只统计 kick 之后的帧（坑 5）：k0 = 首个「两宿主速度都不为 0」的帧
    var k0=-1;
    for(var j=0;j<n;j++){if(Math.abs(W[j].v0)+Math.abs(W[j].v1)>1e-9){k0=j;break;}}
    if(k0<0)return {n:n,k0:-1,Pxpre:window.__Pxpre};                 // 一脚没踢动 ⇒ 夹具废
    // ★判据窗口 WF：触底挡板在 kick 的**同一物理步**内完成，所以只看 kick 后头几帧。
    //   为什么必须收窗：两条**从不触底**的负对照（U-4/U-5）在 80 帧尺度上有**缓慢的水平
    //   动量衰减**（Px 5732→−2175，疑似落地后切向冲量/剩余空气阻力），与挡板无关；
    //   实测该漂移在 kick 后前 18 帧内为 0，故判据窗取 18 帧，**同时照旧打印全窗读数**
    //   （不藏：见下面的 Full 后缀字段）。这条慢漂移已单独登记为待查项，不在 R105-7 范围。
    var WF=18, e1=Math.min(n,k0+WF);
    var i,lo=1e18,hi=-1e18,jump=0,jumpI=-1,ds=[],relmax=-1e18;
    for(i=k0;i<e1;i++){
      var dp=Math.abs(W[i].P-window.__Pxpre);if(dp>jump){jump=dp;jumpI=i;}
      if(W[i].P<lo)lo=W[i].P; if(W[i].P>hi)hi=W[i].P;
      if(W[i].rel>relmax)relmax=W[i].rel;
      ds.push(W[i].d);}
    var fullJump=0,fmin=1e18,fmax=-1e18;
    for(i=k0;i<n;i++){
      var df=Math.abs(W[i].P-window.__Pxpre);if(df>fullJump)fullJump=df;
      if(W[i].P<fmin)fmin=W[i].P; if(W[i].P>fmax)fmax=W[i].P;}
    var firstHit=-1,lastHit=-1,hitN=0;
    for(i=k0;i<e1;i++){if(W[i].hit){hitN++;if(firstHit<0)firstHit=i;lastHit=i;}}
    var seq=[];
    for(i=k0;i<n&&i<k0+14;i++)seq.push([i-k0,W[i].P,W[i].d,W[i].v0,W[i].v1]);
    return {n:n,k0:k0,post:n-k0,win:e1-k0,
            Pxpre:+window.__Pxpre.toFixed(2),relpre:window.__relpre,
            Pfirst:+W[k0].P.toFixed(2),first:[W[k0].v0,W[k0].v1],Pend:+W[n-1].P.toFixed(2),
            Plo:+lo.toFixed(2),Phi:+hi.toFixed(2),
            dPmax:+jump.toFixed(2),jumpI:jumpI,
            dPmaxFull:+fullJump.toFixed(2),PloFull:+fmin.toFixed(2),PhiFull:+fmax.toFixed(2),
            relpost:+(relmax===-1e18?null:relmax),
            dmin:+Math.min.apply(null,ds).toFixed(2),dmax:+Math.max.apply(null,ds).toFixed(2),
            gA:W[k0].gA,gB:W[k0].gB,seq:seq,
            hitN:hitN,firstHit:firstHit,lastHit:lastHit};};
  return 'r105v_ready';}"""

GRAV_ON, GRAV_OFF = None, 0.0       # None = 页面默认重力（真实高中用法）
KICK_BOTTOM = 1100.0                # 踢之后的工作长度 ⇒ minLen=132 > 质心距 120 ⇒ 触底
KICK_FREE = None                    # None = 保持 dc（自然长度、不触底）

# dc = 质心距（偏移 0 ⇒ d 就是质心距）。hB ≠ h ⇒ 不等质量（用来看清 Px 反号）
GROUPS = [
    ("U-1 不等质量对称对撞（自由+自由；两分支都触发）",
     dict(mode="high", grav=GRAV_ON,  h=40.0, hB=25.0, dc=120.0, v=800.0, vb=-800.0)),
    ("U-2 用户场景：A 撞静止 B（自由+自由；质量为 1:1）",
     dict(mode="high", grav=GRAV_ON,  h=40.0, hB=40.0, dc=120.0, v=800.0, vb=0.0)),
    ("U-3 铁砧正对照（B 静态 ⇒ 撞墙反射，Px 本该改）",
     dict(mode="high", grav=GRAV_ON,  h=40.0, hB=40.0, dc=120.0, v=800.0, vb=0.0,
          bStatic=True)),
    ("U-4 负对照（自然长度：不触底；两端同速同向 vrelM=0 也不该触发）",
     dict(mode="high", grav=GRAV_ON,  h=40.0, hB=40.0, dc=120.0, v=800.0, vb=800.0,
          kickLen=KICK_FREE)),
    ("U-5 负对照（长距够不到挡板；重力全开）",
     dict(mode="high", grav=GRAV_ON,  h=40.0, hB=40.0, dc=316.0, v=800.0, vb=0.0)),
    ("S-1 场景叙事（信息组：真弹簧 len=110/minLen=13.2，v=8000 过大初速）",
     dict(mode="high", grav=GRAV_ON,  h=40.0, hB=40.0, dc=120.0, v=8000.0, vb=0.0,
          kickLen=110.0)),
]


def run(pg, title, cfg, ms=1300):
    print("\n############ %s ############" % title)
    c = dict(cfg)
    kick_len = c.pop("kickLen", KICK_BOTTOM)
    c.pop("v", None); c.pop("vb", None)
    c["ax"], c["ay"] = 300.0, 240.0
    st0 = pg.evaluate("(c)=>window.__fix(c)", c)
    print("   装机 %s" % json.dumps(st0, ensure_ascii=False))
    pg.evaluate("()=>window.__watch()")
    pg.wait_for_timeout(80)                      # 静置若干帧（Px 恒 0），再踢
    eff = KICK_BOTTOM if kick_len is None else kick_len
    if kick_len is None:
        eff = c["dc"]
    k = pg.evaluate("(p)=>window.__kick(p[0],p[1],p[2])",
                    [cfg["v"], cfg.get("vb", 0), eff])
    print("   注入速度 + 弹簧工作长度 %s" % json.dumps(k, ensure_ascii=False))
    pg.wait_for_timeout(ms)
    st = pg.evaluate("()=>window.__stat()")
    pg.evaluate("()=>window.__unwatch()")
    seq = st.pop("seq", [])
    print("   %s" % json.dumps(st, ensure_ascii=False))
    if st.get("k0", -1) >= 0:
        print("   触底自证：kick 后 hitN=%d（首 %s / 末 %s 帧）｜d∈[%.2f, %.2f]"
              "（kick 后 minLen=%.2f）｜gA=%s gB=%s（同负组=互不碰撞）"
              % (st["hitN"], st["firstHit"], st["lastHit"], st["dmin"], st["dmax"],
                 k.get("minLen", -1), st["gA"], st["gB"]))
        print("   Px：撞前(解析) %.2f → 首个采样 %.2f → 末 %.2f" % (st["Pxpre"], st["Pfirst"], st["Pend"]))
        print("   判据窗(kick 后 %d 帧)：相对撞前最大偏离 %.2f（第 %d 帧）｜全窗最大偏离 %.2f"
              "（全窗 Px ∈ [%.2f, %.2f]）\n"
              "   ⚠ 全窗 >> 判据窗 = 那条**与挡板无关的缓慢动量漂移**（见文件头 / 待查项），非本轮缺陷"
              % (st["win"], st["dPmax"], st["jumpI"], st["dPmaxFull"],
                 st["PloFull"], st["PhiFull"]))
        print("   相对速度：撞前(解析) %.2f → 撞后最大 %.2f（E=1 应反号且幅值相当）"
              % (st["relpre"], num(st, "relpost", float("nan"))))
        print("   逐帧叙事(相对 kick)[帧, Px, d, vA, vB]：%s" % " ".join(
            "%d:(%.0f,%.0f,%.0f,%.0f)" % tuple(r) for r in seq))
    else:
        print("   !! 夹具自证失败：kick 之后没有任何帧带速度")
    return st0, st, k


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        print("跑起来:", pg.evaluate(
            "()=>(typeof MW!=='undefined'&&MW&&MW.engine)?Math.round(MW.engine.timing.timestamp)"
            ":'(MW 未建，夹具会 ensureMatter)'"))

        res = [run(pg, t, c) for t, c in GROUPS]
        (u1a, U1, k1), (u2a, U2, k2), (u3a, U3, k3), (u4a, U4, k4), (u5a, U5, k5), \
            (s1a, S1, ks1) = res

        # 每组的冲击动量尺度：**从组配置解析算**（不再依赖页面回显，坑 1）
        def sc(g0, cfg):
            mA = num(g0, "mA", 0.0) or 0.0
            return max(1e-9, abs(mA) * abs(num(cfg, "v", 1.0)))

        print("\n" + "=" * 82)
        print("汇总：判据窗(kick 后 18 帧) 内 |ΔPx|max / 冲击动量尺度 m0·v    （★含全窗读数，不藏）")
        print("=" * 82)
        for tag, (g0, g, _k), cfg in zip(("U-1", "U-2", "U-3", "U-4", "U-5", "S-1"),
                                         res, GROUPS):
            if g.get("k0", -1) < 0:
                continue
            scv = sc(g0, cfg[1])
            print("  %s hitN=%d｜窗内|ΔPx|max=%.2f（%.1f%% m0·v）｜全窗|ΔPx|max=%.2f"
                  "｜Px 撞前(解析) %.2f → 首采样 %.2f → 末 %.2f"
                  % (tag, g["hitN"], g["dPmax"], 100.0 * g["dPmax"] / scv, g["dPmaxFull"],
                     g["Pxpre"], g["Pfirst"], g["Pend"]))

        # ---- 自证层 --------------------------------------------------------------
        s.chk("V0a 质量可读：不等质量夹具真的不等（否则 U-1 失去区分力）",
              abs(num(u1a, "mA", 0) - num(u1a, "mB", 0)) > 0.5,
              "mA=%s mB=%s" % (num(u1a, "mA"), num(u1a, "mB")))
        s.chk("V0b 几何自证：质心建簧 ⇒ d0 == 质心距 dc 且两端偏移为 0（clamp 没位移端点）",
              abs(num(u1a, "d0", -1) - 120.0) < 0.5
              and abs(num(u1a, "off0", 9.0)) < 0.5 and abs(num(u1a, "off1", 9.0)) < 0.5,
              "d0=%s dc=120 off=(%s,%s)" % (num(u1a, "d0"), num(u1a, "off0"),
                                            num(u1a, "off1")))
        s.chk("V0c 宿主分组自证：两个宿主同处一个负组 SPR_CGROUP ⇒ 互不碰撞",
              num(U1, "gA") is not None and num(U1, "gA") == num(U1, "gB"),
              "gA=%s gB=%s" % (num(U1, "gA"), num(U1, "gB")))
        s.chk("V0d 夹具自证：U-1/U-2/U-3 真的触底了（kick 后 hitN>0）",
              num(U1, "hitN", 0) > 0 and num(U2, "hitN", 0) > 0 and num(U3, "hitN", 0) > 0,
              "hitN: U1=%s U2=%s U3=%s" % (num(U1, "hitN"), num(U2, "hitN"),
                                           num(U3, "hitN")))
        s.chk("V0e 负对照自证：U-4/U-5 全程没触底（hitN==0）",
              num(U4, "hitN", -1) == 0 and num(U5, "hitN", -1) == 0,
              "hitN: U4=%s（dmin=%s）U5=%s（dmin=%s）"
              % (num(U4, "hitN"), num(U4, "dmin"), num(U5, "hitN"), num(U5, "dmin")))

        # ---- 判据层：Px -----------------------------------------------------------
        # ★为什么 U-2 判「18 帧内守恒」而 U-1（不等质量）只判「碰撞那一帧」：
        #   `springForceOn`（index.html:2185，R63）**刻意**用 JS 侧 `h.mass`（W 宿主=1）做加速度
        #   标定的质量口径 ⇒ 它给两端施加**相同 Δv**。等质量宿主下 Matter 态动量随之守恒，
        #   不等质量宿主下则按 (m0−m1)·Δv 缓慢变化 —— 这是**既有力通道口径**，不是挡板、也不在
        #   R105-7 范围。所以不等质量组改用「碰撞那一帧」的读数为判据（挡板的响应就在那一帧内
        #   完成，且实测首采样与解析撞前值精确相等），**不是放宽阈值**，是把误判归正。
        s.chk("V1a U-2（等质量）**两个自由体**触底后 18 帧内水平总动量守恒（|ΔPx| ≤ 1% m0·v）",
              num(U2, "dPmax", 1e9) <= 0.01 * sc(u2a, GROUPS[1][1]),
              "|ΔPx|max=%.2f  1%%·m0·v=%.2f  （撞前 %.2f → 首采样 %.2f）"
              % (num(U2, "dPmax", -1), 0.01 * sc(u2a, GROUPS[1][1]),
                 num(U2, "Pxpre", 0), num(U2, "Pfirst", 0)))
        for tag, (g0, g, _k), cfg in (("U-1 不等质量", (u1a, U1, k1), GROUPS[0]),
                                      ("U-2 A撞静止B", (u2a, U2, k2), GROUPS[1])):
            s.chk("V1a2 %s：**碰撞那一帧**的水平总动量必须守恒（首采样 Px == 撞前，≤1%%）" % tag,
                  abs(num(g, "Pfirst", 1e9) - num(g, "Pxpre", 0)) <= 0.01 * sc(g0, cfg[1]),
                  "撞前(解析) %.2f → 首采样 %.2f（差 %.2f）｜窗内残差 %.2f"
                  "（U-1 那部分 = R63 力通道 m=1 口径，非挡板）"
                  % (num(g, "Pxpre", 0), num(g, "Pfirst", 0),
                     abs(num(g, "Pfirst", 0) - num(g, "Pxpre", 0)), num(g, "dPmax", -1)))
        s.chk("V1b U-2 直接对齐用户症状：撞后**首个采样**的 Px 不得翻号"
              "（撞前 m·v>0 ⇒ 撞后必须仍 ≥0；Pend 会被慢漂移带偏，不可作准）",
              num(U2, "Pxpre", 0) > 0 and num(U2, "Pfirst", -1) >= 0,
              "撞前(解析) %.2f → 首个采样 %.2f" % (num(U2, "Pxpre", 0),
                                                  num(U2, "Pfirst", -1)))
        # ★公式级断言：撞后速度必须等于 1D 弹性交换的解析解（这才是「挡板该做什么」的正面定义）
        for tag, (g0, g, _k), cfg in (("U-1 不等质量", (u1a, U1, k1), GROUPS[0]),
                                      ("U-2 A撞静止B", (u2a, U2, k2), GROUPS[1])):
            m0 = num(g0, "mA", 0.0) or 0.0
            m1 = num(g0, "mB", 0.0)
            m1 = 0.0 if not isinstance(m1, (int, float)) else m1
            if m0 <= 0 or m1 <= 0:
                s.skip("V2b %s 撞后速度 == 1D 弹性交换解析解" % tag, "该组质量不可读（铁砧组 mB=static）")
                continue
            v0p, v1p = cfg[1]["v"], cfg[1].get("vb", 0)
            exp0, exp1 = exchange(m0, m1, v0p, v1p)
            got = num(g, "first", None)
            if got is None:
                s.skip("V2b %s 撞后速度 == 解析解" % tag, "没读到首采样速度")
                continue
            s.chk("V2b %s：撞后两端绝对速度必须 == 1D 弹性交换解析解（±8%% 速度尺度）" % tag,
                  abs(got[0] - exp0) <= 0.08 * abs(v0p) and abs(got[1] - exp1) <= 0.08 * abs(v0p),
                  "实测 (%.1f, %.1f) vs 解析 (%.1f, %.1f)  [旧行为会是 (%.1f, %.1f)]"
                  % (got[0], got[1], exp0, exp1, -v0p, -v1p))
        s.chk("V1c U-3 铁砧**正**对照：B 静态时挡板必须**真的**改 Px（|ΔPx| ≥ 1.5 m0·v）"
              "—— 证明这把尺子看得见挡板动作（不是恒绿）",
              num(U3, "dPmax", 0) >= 1.5 * sc(u3a, GROUPS[2][1]),
              "|ΔPx|max=%.2f  1.5·m0·v=%.2f"
              % (num(U3, "dPmax", -1), 1.5 * sc(u3a, GROUPS[2][1])))
        for tag, (g0, g, _k), cfg in (("U-4 自然长度", (u4a, U4, k4), GROUPS[3]),
                                      ("U-5 长距", (u5a, U5, k5), GROUPS[4])):
            s.chk("V1d %s 负对照：|ΔPx| ≤ 1%% m0·v" % tag,
                  num(g, "dPmax", 1e9) <= 0.01 * sc(g0, cfg[1]),
                  "|ΔPx|max=%.2f  1%%·m0·v=%.2f" % (num(g, "dPmax", -1),
                                                    0.01 * sc(g0, cfg[1])))

        # ---- 判据层：相对速度（弹性守卫） ------------------------------------------
        s.chk("V2 U-2 弹性守卫：撞后相对速度必须反号（撞前<0 接近 → 撞后>0 分离）"
              "且幅值 ≥0.5×",
              num(U2, "relpre", 0) < 0 and num(U2, "relpost", -1) > 0
              and num(U2, "relpost", 0) >= 0.5 * abs(num(U2, "relpre", 1e9)),
              "relpre=%s → relpost=%s" % (num(U2, "relpre"), num(U2, "relpost")))

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105V_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
