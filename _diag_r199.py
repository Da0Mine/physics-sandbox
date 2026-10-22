# -*- coding: utf-8 -*-
"""_diag_r199.py —— 定位 r104-F2「B 跟着 A 一起转」在 R131-41 之后的**机制归属**。

背景（A/B 已做完，证据在此）：
  同一份 `_probe_r104.py` 跑各基线，只报 F2 那一行的「拖动期转角」：
      R130_post3（全绿）      A 跨度=76.16°  B 跨度=77.21°   ΔB/ΔA=0.731   → 绿
      R131-37（绿）           A 跨度=78.51°  B 跨度=78.09°   ΔB/ΔA=0.729   → 绿
      R131-39b（绿）          A 跨度=78.55°  B 跨度=78.17°   ΔB/ΔA=0.738   → 绿
      R131-40（绿）           A 跨度=75.65°  B 跨度=76.01°   ΔB/ΔA=0.736   → 绿
      ★R131-41（红）          A 跨度=72.56°  B 跨度= 0.00°   ΔB/ΔA=0.879   → 红
      R131-44/48/51b/55/59/61/62/当前（红）  一律 B 跨度=0.00°
  ⇒ **引入点唯一**：R131-40 → R131-41。该版只有 4 处改动，其中一处是
     `rodSyncNoCollide` 把「S+hinge（铰链器件）」也纳入负碰撞组
     （= 用户 R131-38 拍板「铰链连接的两物体相互间不用边界判定，可以相互重叠」）。
     而 F2 的夹具里 A(360,300) 与 B(440,300) 是**两个 80px 方块、紧贴**（A 右沿 = B 左沿 = 销轴），
     ⇒ R131-41 之前 A 转动会**靠接触**把 B 推着转；之后两体不碰撞 ⇒ 这条通路被用户
        主动切断。

本 diag 要钉死的就是这一句，并把「B 到底还剩哪些转动通路」逐条量出来：
  臂 1  原样 F 夹具（GRAV=0，A/B 同一负组）           → 预期 B 跨度 ≈ 0
  臂 2  同上，但**放开负组**（还原 R131-40 的互撞）    → 预期 B 跨度恢复 ~78°（证明是接触在传）
  臂 3  同上，但**开重力**（GRAV 默认）                → 量「重力力矩」这条通路还剩多少
  臂 4  臂 3 + 放开负组                                → 两条通路都开

每臂打印：A 跨度 / B 跨度 / ΔA / ΔB / 销残差 d

判读：
  · 臂 2 恢复 ⇒ 结论「F2 的『一起转』是靠**接触**，而接触被用户 R131-38 的要求切断了」
    ⇒ 该断言属**语义变更**（不是产品回归），应改判据（只留用户可见的「另一个跟着走」）
    或按 KNOWN_STALE 登记。
  · 臂 3 若也能恢复 ⇒ 还有重力力矩这条通路 ⇒ 应改夹具（开重力）而不是改判据。

用法： /d/python3.12.1/python.exe -u _diag_r199.py [基线.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 116)
print("r104-F2 机制归属：接触 vs 重力力矩   基线 = %s" % HTML)
print("=" * 116)

# 与 _probe_r104.py 的 __Ffix 同构，多两个开关
FIX = r"""(cfg)=>{
  clearAll();ensureMatter();
  if(!cfg.grav)window.__grav(false);
  var A=window.__mkbox(360,300,40),B=window.__mkbox(440,300,40);   // A 右沿 = B 左沿 = 销轴
  var H=makeHinge(400,300);
  H.e0={x:400,y:300};H.e1={x:400,y:300};
  H.anc[0]={B:A};springAnchorOffset(H,0);
  H.anc[1]={B:B};springAnchorOffset(H,1);
  springSyncEnds(H);
  if(cfg.noCollide){
    /* 直接调产品函数把负组设上（= R131-41 起的常态）；cfg.noCollide=false 时不设，
       并在下一帧把它清掉以还原 R131-40 的互撞语义。 */
    rodSyncNoCollide();
  }else{
    rodSyncNoCollide=function(){};     // 关掉这条通道（还原互撞）
    A.mb.collisionFilter.group=0;B.mb.collisionFilter.group=0;
  }
  window.__A=A;window.__B=B;window.__S=H;
  window.__GA0=0;window.__GB0=0;
  window.__G=[];
  window.__Gon=true;
  (function loop(){
    if(!window.__Gon)return;
    var a=A.mb.angle*57.29578,b=B.mb.angle*57.29578;
    window.__G.push([+a.toFixed(3),+b.toFixed(3),
                     +A.x.toFixed(2),+B.x.toFixed(2)]);
    requestAnimationFrame(loop);
  })();
  return {d0:+window.__d(H).toFixed(2),
          Agroup:(A.mb.collisionFilter.group|0),Bgroup:(B.mb.collisionFilter.group|0),
          Hgroup:(H.mb?H.mb.collisionFilter.group:null),
          gravOn:!!cfg.grav,noCollide:!!cfg.noCollide};}"""

STAT = r"""()=>{
  var G=window.__G,aHi=-1e9,aLo=1e9,bHi=-1e9,bLo=1e9;
  for(var i=0;i<G.length;i++){
    if(G[i][0]>aHi)aHi=G[i][0];if(G[i][0]<aLo)aLo=G[i][0];
    if(G[i][1]>bHi)bHi=G[i][1];if(G[i][1]<bLo)bLo=G[i][1];}
  return {n:G.length,
          aSpan:G.length?+(aHi-aLo).toFixed(2):null,
          bSpan:G.length?+(bHi-bLo).toFixed(2):null,
          aEnd:G.length?G[G.length-1][0]:null,
          bEnd:G.length?G[G.length-1][1]:null,
          aDx:G.length?+(G[G.length-1][2]-G[0][2]).toFixed(1):null,
          bDx:G.length?+(G[G.length-1][3]-G[0][3]).toFixed(1):null};}"""


def main():
    arms = [
        ({"grav": False, "noCollide": True}, "臂 1  原样 F 夹具（GRAV=0 + A/B 同负组=用户要求的不互撞）"),
        ({"grav": False, "noCollide": False}, "臂 2  放开负组（还原 R131-40 的互撞；GRAV 仍=0）"),
        ({"grav": True, "noCollide": True}, "臂 3  开重力（GRAV 默认 + 不互撞）"),
        ({"grav": True, "noCollide": False}, "臂 4  开重力 + 放开负组（两条通路都开）"),
    ]
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        # 建立 __d 与抓取辅助（与 r104 探针同一套）
        pg.evaluate(r"""()=>{
          window.__d=function(S){var p=springAnchoredWorld(S,0),q=springAnchoredWorld(S,1);
            return (p&&q)?Math.hypot(p.x-q.x,p.y-q.y):-1;};
          window.__grav=function(on){
            if(on){if(window.__G0==null)window.__G0=GRAV;GRAV=window.__G0;}
            else{if(window.__G0==null)window.__G0=GRAV;GRAV=0;}
            return GRAV;};
          window.__mkbox=function(x,y,h){var B=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                      {shape:'poly',closed:true});
            if(B&&B.mb)Matter.Sleeping.set(B.mb,false);return B;};
        }""")
        for cfg, name in arms:
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            pg.evaluate(r"""()=>{
              window.__d=function(S){var p=springAnchoredWorld(S,0),q=springAnchoredWorld(S,1);
                return (p&&q)?Math.hypot(p.x-q.x,p.y-q.y):-1;};
              window.__grav=function(on){
                if(window.__G0==null)window.__G0=GRAV;
                GRAV=on?window.__G0:0;return GRAV;};
              window.__mkbox=function(x,y,h){var B=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                          {shape:'poly',closed:true});
                if(B&&B.mb)Matter.Sleeping.set(B.mb,false);return B;};
            }""")
            st = pg.evaluate(FIX, cfg)
            print("\n" + "-" * 106)
            print(name)
            print("  夹具: %s" % st)
            # 真鼠标拖 A 左沿 −260px（与 r104 同一操作）
            gp = pg.evaluate("()=>[window.__A.x-(window.__A.hw||40),window.__A.y]")
            pg.mouse.move(gp[0], gp[1])
            pg.wait_for_timeout(120)
            pg.mouse.down()
            pg.wait_for_timeout(120)
            N = 14
            for i in range(N):
                x = gp[0] - 260.0 * (i + 1) / N
                pg.mouse.move(x, gp[1])
                pg.wait_for_timeout(90)
            r = pg.evaluate(STAT)
            pg.evaluate("()=>{window.__Gon=false;}")
            pg.mouse.up()
            pg.wait_for_timeout(200)
            print("  拖动 %d 步 −260px：A 跨度=%.2f°  B 跨度=%.2f°  ΔA=%.1f  ΔB=%.1f  末角 A=%.2f° B=%.2f°"
                  % (r["n"], r["aSpan"], r["bSpan"], r["aDx"], r["bDx"], r["aEnd"], r["bEnd"]))
            verdict = ("B 跟着转 ✔（有转动通路）" if r["bSpan"] > 5 else "B 不转 ✘（该通路已关）")
            print("  ⇒ %s" % verdict)
        errs = s.pageerrors
        print("\n[页内错误] %s" % (errs if errs else "无"))
    print("=" * 116)
    print("DIAG_R199_DONE")


main()
