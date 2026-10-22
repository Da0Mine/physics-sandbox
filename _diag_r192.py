# -*- coding: utf-8 -*-
"""_diag_r192.py —— **R131-63 收尾证据**：一次性量清「哪些内部机制在当前产品里已不存在」。

为什么需要这份 diag（而不是继续拿历史日志互相引用）：
  用户明确要求「修复后自测一下，测试没问题才给我」。CORE 里仍有 7 套探针红，历史记忆说它们
  依赖 R131-21 拍板后**已废除**的「杆 Matter 镜面板」语义。但「记忆说」不算证据 —— 这份 diag
  逐条**现测**下列符号在当前 index.html 里的实际状态，用同一份产品、同一次会话取完：

    · 杆是否有 Matter 体        （B.mb !== null ⇒ 镜面板存在；R131-21 拍板后应为 null）
    · rodResolve 是否早退        （首行 `if(B.dead||!B.mb)return` ⇒ mb=null 时恒 0 帧）
    · rodImpactFeedback 的护栏④  （`if(!B._hinge)return` ⇒ _hinge 恒 false 时恒早退）
    · HINGE_CGROUP 分支是否可达   （`setCGroup(...,HINGE_CGROUP)` 在 rodSyncNoCollide 里，
                                  但 rodSyncNoCollide 的循环前置是杆有 mb）
    · rodSyncNoCollide 的实际效果（连通对是否真的没被设组）
    · 静态边界（地面/墙）是否被误设组（R131-63 修的正是这条）
    · T↔T 手写碰撞是否真的被跳过（R131-63 改动，多杆链分离的病根）

  判定：把「产品里符号是否存在」「该机制是否需要 mb（已废止）」分开报表。
  这份 diag **只报 DONE**，不入册、不删（A/B 证据）。

用法： /d/python3.12.1/python.exe -u _diag_r192.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 118)
print("R131-63 内部机制现状盘点   基线 = %s" % HTML)
print("=" * 118)

# ── ① 静态盘点：符号在不在、机制存不存在 ─────────────────────────────────────
STATIC = r"""()=>{
  var out={};
  out.has_rodResolve=(typeof rodResolve==='function');
  out.has_rodSyncNoCollide=(typeof rodSyncNoCollide==='function');
  out.has_rodImpactFeedback=(typeof rodImpactFeedback==='function');
  out.has_rebuildRodMirror=(typeof rebuildRodMirror==='function');
  out.has_sameRodGroup=(typeof sameRodGroup==='function');
  out.HINGE_CGROUP=(typeof HINGE_CGROUP!=='undefined')?HINGE_CGROUP:null;
  // rebuildRodMirror 的源码里有没有那句早退（最硬的证据：不是"记忆说"）
  var src=out.has_rebuildRodMirror?String(rebuildRodMirror):'';
  out.rebuild_head=src.split('\n').slice(0,14).join('\n');
  out.rebuild_early_ret=(src.indexOf('removeMatterBody')>=0&&src.indexOf('return')>=0);
  // rodResolve 的首行早退
  var rs=out.has_rodResolve?String(rodResolve):'';
  out.rodResolve_head=rs.split('\n').slice(0,6).join('\n');
  // rodImpactFeedback 的护栏④
  var ri=out.has_rodImpactFeedback?String(rodImpactFeedback):'';
  out.rodImpact_head=ri.split('\n').slice(0,10).join('\n');
  return out;}"""

# ── ② 动态盘点：造一条杆，量它的 mb / _hinge / 组 / 连通对组 ─────────────────
DYNAMIC = r"""()=>{
  var out={ok:false,log:[]};
  function grp(b){return (b&&b.mb&&b.mb.collisionFilter)?b.mb.collisionFilter.group:null;}
  function snap(b){return b?{kind:b.kind,has_mb:!!b.mb,static:!!(b.mb&&b.mb.isStatic),
                            group:grp(b),fixed:!!b.fixed}:null;}
  try{
    for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
      if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
    if(typeof ensureMatter==='function')ensureMatter();
    // 一条水平杆 + 两个方块，方块各自压在杆的两端上（走产品自己的 rodTryAnchor）
    var R=makeRod(400,400,600,400);
    if(!R)return {ok:false,err:'makeRod null'};
    var A=mkBoundary([[300,330],[390,330],[390,450],[300,450]],{shape:'poly',closed:true});
    var Bx=mkBoundary([[610,330],[700,330],[700,450],[610,450]],{shape:'poly',closed:true});
    if(!A||!Bx)return {ok:false,err:'box null'};
    out.rod_before=snap(R);
    // 让两端都锚上（rodTryAnchor 是产品的正式入口；杆端在方块内部 ⇒ 命中）
    if(typeof rodTryAnchor==='function'){rodTryAnchor(R);}
    out.anc=[!!R.anc[0],!!R.anc[1]];
    out.anc_hosts=[R.anc[0]?(R.anc[0].B===A?'A':(R.anc[0].B===Bx?'B':R.anc[0].B.kind||'?')):null,
                   R.anc[1]?(R.anc[1].B===A?'A':(R.anc[1].B===Bx?'B':R.anc[1].B.kind||'?')):null];
    out.rod_after=snap(R);
    out.A_after=snap(A);
    out.B_after=snap(Bx);
    // 跑一次 rodSyncNoCollide，看连通对是否真的没被设组
    if(typeof rodSyncNoCollide==='function')rodSyncNoCollide();
    out.rod_post_sync=snap(R);
    out.A_post_sync=snap(A);
    out.B_post_sync=snap(Bx);
    out.A_rcg=A._rcg||0;out.B_rcg=Bx._rcg||0;
    // 静态边界（用户画的「墙」）：R131-63 修的正是「它不再被拖进负组」
    var W=mkBoundary([[200,700],[1400,700],[1400,760],[200,760]],{shape:'poly',closed:true});
    if(W){
      W.fixed=true;
      if(W.mb)Matter.Body.setStatic(W.mb,true);
      out.W_before=snap(W);
      if(typeof rodSyncNoCollide==='function')rodSyncNoCollide();
      out.W_after=snap(W);
      out.W_rcg=W._rcg||0;
    }
    // 同组判定（手写碰撞通道的前置）：连通的两宿主应为 true
    if(typeof sameRodGroup==='function'){
      out.sameRodGroup_A_B=sameRodGroup(A,Bx);
      if(W)out.sameRodGroup_A_W=sameRodGroup(A,W);
    }
    out.ok=true;
    return out;
  }catch(e){return {ok:false,err:String(e&&e.message||e),log:out.log};}}"""

# ── ③ 运行若干帧，统计 rodResolve / _hinge 的命中 ─────────────────────────────
RUNWATCH = r"""()=>{
  // 装一个探针：拦 rodResolve，统计它「进过函数体」（不是进了就 return）
  if(!window.__r192){
    window.__r192={resolve_calls:0,resolve_body:0,hinge_true_frames:0,frames:0};
    var ors=rodResolve;
    window.rodResolve=rodResolve=function(B){
      window.__r192.resolve_calls++;
      var wasDead=(!B)||B.dead||(!B.mb);
      var r=ors(B);
      if(!wasDead)window.__r192.resolve_body++;
      return r;
    };
  }
  // 每帧统计杆的 _hinge
  if(!window.__r192loop){
    window.__r192loop=true;
    (function loop(){
      var st=window.__r192;
      st.frames++;
      for(var i=0;i<bodies.length;i++){var b=bodies[i];
        if(b.kind==='T'&&b._hinge)st.hinge_true_frames++;}
      requestAnimationFrame(loop);
    })();
  }
  return window.__r192;}"""


def main():
    ok = 0
    bad = []
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)

        st = pg.evaluate(STATIC)
        print("\n【① 静态盘点】符号是否在源码里")
        for k in ["has_rodResolve", "has_rodSyncNoCollide", "has_rodImpactFeedback",
                  "has_rebuildRodMirror", "has_sameRodGroup", "HINGE_CGROUP"]:
            print("   %-24s = %s" % (k, st.get(k)))
        print("   rebuild_early_ret(removeMatterBody+return) = %s" % st.get("rebuild_early_ret"))
        print("   --- rebuildRodMirror 头部 ---")
        for ln in (st.get("rebuild_head") or "").split("\n"):
            print("      " + ln)
        print("   --- rodResolve 头部 ---")
        for ln in (st.get("rodResolve_head") or "").split("\n"):
            print("      " + ln)
        print("   --- rodImpactFeedback 头部 ---")
        for ln in (st.get("rodImpact_head") or "").split("\n"):
            print("      " + ln)

        # 动态：造杆，先看 mb
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        dyn = pg.evaluate(DYNAMIC)
        print("\n【② 动态盘点】造一条杆，量 B.mb / _hinge / 组")
        if not dyn.get("ok"):
            print("   !! 夹具失败: %s" % dyn.get("err"))
            bad.append("动态夹具")
        else:
            print("   rod_before = %s" % dyn["rod_before"])
            print("   anc        = %s   hosts=%s" % (dyn["anc"], dyn["anc_hosts"]))
            print("   rod_after  = %s" % dyn["rod_after"])
            print("   A_after    = %s" % dyn["A_after"])
            print("   B_after    = %s" % dyn["B_after"])
            print("   rod_post_sync = %s" % dyn["rod_post_sync"])
            print("   A_post_sync   = %s  _rcg=%s" % (dyn["A_post_sync"], dyn["A_rcg"]))
            print("   B_post_sync   = %s  _rcg=%s" % (dyn["B_post_sync"], dyn["B_rcg"]))
            print("   W(用户画的静态边界) = %s -> %s  _rcg=%s"
                  % (dyn.get("W_before"), dyn.get("W_after"), dyn.get("W_rcg")))
            print("   sameRodGroup(A,B) = %s   sameRodGroup(A,W) = %s"
                  % (dyn.get("sameRodGroup_A_B"), dyn.get("sameRodGroup_A_W")))

        # ③ 运行 4 秒，统计 rodResolve 调用/进体、_hinge 帧
        pg.evaluate(RUNWATCH)
        pg.wait_for_timeout(4000)
        w = pg.evaluate("()=>window.__r192")
        print("\n【③ 4 秒运行统计】")
        print("   rodResolve 调用次数 = %s" % w.get("resolve_calls"))
        print("   rodResolve **进了函数体**（未被首行早退）次数 = %s" % w.get("resolve_body"))
        print("   _hinge===true 的 (杆·帧) 计数 = %s / 共 %s 帧" % (w.get("hinge_true_frames"), w.get("frames")))

        if not (st.get("rebuild_early_ret") and w.get("resolve_body") == 0
                and w.get("hinge_true_frames") == 0):
            bad.append("机制盘点不符合预期")

        errs = s.pageerrors
        print("\n[页内错误] %s" % (errs if errs else "无"))
        if errs:
            bad.append("pageerror")

    print("\n" + "=" * 118)
    print("DIAG_R192_ALL_OK: %s   failed=%s" % (not bad, bad))
    print("=" * 118)


main()
