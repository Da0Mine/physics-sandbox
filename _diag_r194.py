# -*- coding: utf-8 -*-
"""_diag_r194.py —— 定位 `_probe_r103.py` G2/G3 两条红的归属（已废除语义 vs 真回归）。

背景：CORE 里 r103 红两条：
  · G2|杆宿主进 HINGE_CGROUP（镜面板；按帧同步，静置后读）
      判据形如 `(R.mb&&R.mb.collisionFilter)?R.mb.collisionFilter.group:null` == -3
  · G3|C 未被直锚到杆（B1 守卫）        判据 `R.anc[0]` 必须为 false

要回答：
  ① G2 那条判据**访问的对象还在不在**。R131-21 用户拍板「杆没有碰撞箱，只是对物体起约束
     作用」⇒ `rebuildRodMirror` 首行 `removeMatterBody(B); return;` ⇒ 杆的 `B.mb` 恒 null。
     若确实如此，这条判据在访问一个**不存在的东西**（`rg` 恒 null）⇒ 已废除语义，不是回归。
     ★但必须同时证明「用户可见的语义没丢」：铰链**另一头**（有 mb 的宿主 C）应仍进 −3，
     即「C 与杆互不碰撞」这条契约仍由 C 那一侧承担。
  ② G3：`R.anc[0]` 是什么时候被设上的 —— 是 B_SETUP 里 rodTryAnchor 就锚上了（仪器夹具的
     几何问题），还是「双击解除铰链」那一刻新产生的（那才是 B1 守卫要抓的真回归）。
     量法：B_SETUP 返回后**立刻**读一次 anc，再在双击前后各读一次。

用法： /d/python3.12.1/python.exe -u _diag_r194.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 116)
print("r103 G2/G3 归属定位（已废除语义 vs 真回归）   基线 = %s" % HTML)
print("=" * 116)

# 与 _probe_r103.py 的 B_SETUP 逐字同源
B_SETUP = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];if(!b.dead)try{killBody(b);}catch(e){}}
  window.__R103={};
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var R=makeRod(cfg.ax,cfg.ay+cfg.ah+cfg.len/2,0,0);
  if(typeof setRodLen==='function')setRodLen(R,cfg.len,false);
  R.th=Math.PI/2;refresh(R);
  var snapBefore={anc0:!!R.anc[0],anc1:!!R.anc[1]};
  rodTryAnchor(R);
  var snapAfter={anc0:!!R.anc[0],anc1:!!R.anc[1]};
  var jy=cfg.ay+cfg.ah+cfg.len;
  var H=makeHinge(cfg.ax,jy);
  H.e0.x=cfg.ax;H.e0.y=jy;H.e1.x=cfg.ax;H.e1.y=jy;refreshSpringGeom(H);
  springTryAnchor(H);
  var C=box(cfg.cx,cfg.cy,cfg.ch);
  Matter.Sleeping.set(C.mb,false);
  var q=hostClosestPoint(C,H.e0.x,H.e0.y);
  var i2=(H.anc[0]?1:0);
  var px=q?q.x:H.e0.x,py=q?q.y:H.e0.y;
  if(i2===0){H.e0.x=px;H.e0.y=py;}else{H.e1.x=px;H.e1.y=py;}
  refreshSpringGeom(H);
  var snapPreHinge={anc0:!!R.anc[0],anc1:!!R.anc[1]};
  springTryAnchor(H);
  window.__R103.R=R;window.__R103.H=H;window.__R103.A=A;window.__R103.C=C;
  function id(h){return h===A?'A':(h===C?'C':(h===R?'R':(h?'?':'null')));}
  // 几何自证：杆两端世界坐标、到各宿主的距离
  var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
  function dist(b,e){return b?+Math.hypot(e.x-b.x,e.y-b.y).toFixed(2):null;}
  return {rodAnc0:!!R.anc[0],rodAnc1:!!R.anc[1],
          anc_after_make:{anc0:snapBefore.anc0,anc1:snapBefore.anc1},
          anc_after_rodTryAnchor:snapAfter,
          anc_after_setup:{anc0:snapPreHinge.anc0,anc1:snapPreHinge.anc1},
          anc_hosts:[R.anc[0]?(R.anc[0].B===A?'A':(R.anc[0].B===C?'C':(R.anc[0].B===R?'R':'?'))):null,
                     R.anc[1]?(R.anc[1].B===A?'A':(R.anc[1].B===C?'C':(R.anc[1].B===R?'R':'?'))):null],
          hAnc0:H.anc[0]?id(H.anc[0].B):null,hAnc1:H.anc[1]?id(H.anc[1].B):null,
          e0:[Math.round(e0.x),Math.round(e0.y)],e1:[Math.round(e1.x),Math.round(e1.y)],
          d_e0_A:dist(A,e0),d_e0_C:dist(C,e0),d_e1_A:dist(A,e1),d_e1_C:dist(C,e1),
          ROD_SNAP:(typeof ROD_SNAP!=='undefined')?ROD_SNAP:null,
          rod_mb_null:(R.mb===null),rod_mb_type:typeof R.mb,
          rgroup:(R.mb&&R.mb.collisionFilter)?R.mb.collisionFilter.group:null,
          cgroup:(C.mb&&C.mb.collisionFilter)?C.mb.collisionFilter.group:null,
          cg_marks:{C_hinG:!!C._hinG,C_rodHG:!!C._rodHG,C_sprG:!!C._sprG},
          A_box:[cfg.ax-cfg.ah,cfg.ay-cfg.ah,cfg.ax+cfg.ah,cfg.ay+cfg.ah],
          C_box:[cfg.cx-cfg.ch,cfg.cy-cfg.ch,cfg.cx+cfg.ch,cfg.cy+cfg.ch]};
}"""

READ = r"""()=>{var W=window.__R103,H=W.H,R=W.R,C=W.C;
  function id(h){return h===W.A?'A':(h===C?'C':(h===R?'R':(h?'?':'null')));}
  return {hAnc0:H.anc[0]?id(H.anc[0].B):null,hAnc1:H.anc[1]?id(H.anc[1].B):null,
          rodAnc0:!!R.anc[0],rodAnc1:!!R.anc[1],
          rgroup:(R.mb&&R.mb.collisionFilter)?R.mb.collisionFilter.group:null,
          cgroup:(C.mb&&C.mb.collisionFilter)?C.mb.collisionFilter.group:null,
          cx:+C.x.toFixed(1),cy:+C.y.toFixed(1)};}"""

# 双击销点：直接调产品的解除入口，避免真鼠标的时序噪声（这里问的是「谁设的 anc」，不是手势）
PINCLICK = r"""()=>{var H=window.__R103.H,C=window.__R103.C,R=window.__R103.R;
  var before={h:[!!H.anc[0],!!H.anc[1]],r:[!!R.anc[0],!!R.anc[1]]};
  // 找产品自己处理「双击销点」的函数（名字可能因版本不同，逐个试）
  var names=['hingeReleaseAt','detachPoint','releasePin','unpinAt','tryUnpin'];
  var used=null,ret=null;
  for(var i=0;i<names.length;i++){
    if(typeof window[names[i]]==='function'){
      used=names[i];
      try{ret=window[names[i]](H.e0.x,H.e0.y);}catch(e){ret='ERR:'+e.message;}
      break;
    }
  }
  return {used:used,ret:ret,before:before,
          after:{h:[!!H.anc[0],!!H.anc[1]],r:[!!R.anc[0],!!R.anc[1]]}};}"""

CAP = r"""()=>({ROD_SNAP:(typeof ROD_SNAP!=='undefined')?ROD_SNAP:null,
  has_makeHinge:(typeof makeHinge==='function'),HINGE_CGROUP:(typeof HINGE_CGROUP!=='undefined')?HINGE_CGROUP:null,
  has_rebuildRodMirror:(typeof rebuildRodMirror==='function'),
  has_hingeReleaseAt:(typeof hingeReleaseAt==='function'),
  has_detachAt:(typeof detachAt==='function'),
  has_rodEndWorld:(typeof rodEndWorld==='function')})"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        print("\n【能力】%s" % pg.evaluate(CAP))

        st = pg.evaluate(B_SETUP, dict(ax=500, ay=250, ah=28, len=150, cx=500, cy=520, ch=26))
        print("\n【① 夹具几何自证】")
        for k in ["A_box", "C_box", "e0", "e1", "d_e0_A", "d_e0_C", "d_e1_A", "d_e1_C",
                  "ROD_SNAP", "hAnc0", "hAnc1"]:
            print("   %-12s = %s" % (k, st.get(k)))
        print("\n【② R.anc 的**写入时刻**追踪】")
        print("   makeRod 之后            : %s" % st.get("anc_after_make"))
        print("   rodTryAnchor(R) 之后    : %s" % st.get("anc_after_rodTryAnchor"))
        print("   B_SETUP 全部跑完        : %s   hosts=%s"
              % (st.get("anc_after_setup"), st.get("anc_hosts")))
        print("\n【③ 杆的 Matter 体（R131-21 已删）】")
        print("   R.mb === null : %s   typeof = %s   rgroup = %s"
              % (st.get("rod_mb_null"), st.get("rod_mb_type"), st.get("rgroup")))
        print("   C 那一侧仍在 −3 吗：cgroup = %s   _hinG=%s _rodHG=%s _sprG=%s"
              % (st.get("cgroup"), st.get("cg_marks", {}).get("C_hinG"),
                 st.get("cg_marks", {}).get("C_rodHG"), st.get("cg_marks", {}).get("C_sprG")))

        pg.wait_for_timeout(2000)
        rd0 = pg.evaluate(READ)
        print("\n【④ 静置 2s 后】%s" % rd0)

        # 双击解除（直接走产品入口）
        pk = pg.evaluate(PINCLICK)
        print("\n【⑤ 解除销点】%s" % pk)
        pg.wait_for_timeout(800)
        rd1 = pg.evaluate(READ)
        print("   解除后 %s" % rd1)

        print("\n" + "-" * 116)
        # 结论 1：G2
        if st.get("rod_mb_null") and rd1.get("cgroup") == -3:
            print("G2 结论：**已废除语义**。杆无 Matter 体（R131-21 拍板删板）⇒ `R.mb` 恒 null"
                  " ⇒ 判据读到的 `rg` 恒 null，永远 != -3。")
            print("        但『C ↔ 杆互不碰撞』这条**用户可见契约仍由 C 那一侧承担**（cgroup=%s = HINGE_CGROUP）"
                  % rd1.get("cgroup"))
            print("        ⇒ 该判据的正确写法是：查**有 Matter 体的那一端**是否进 −3（本条已由"
                  "『C 进 HINGE_CGROUP』覆盖），不要再查已删除的杆镜面板。")
        else:
            print("G2 结论：**需要继续查产品**（rod_mb_null=%s cgroup=%s）"
                  % (st.get("rod_mb_null"), rd1.get("cgroup")))
        # 结论 2：G3
        if st.get("anc_after_rodTryAnchor", {}).get("anc0"):
            print("G3 结论：**仪器夹具的几何问题**。`R.anc[0]` 在 `rodTryAnchor(R)` 那一刻就被设上了")
        elif rd1.get("rodAnc0") and not rd0.get("rodAnc0"):
            print("G3 结论：**真回归** —— anc[0] 是在『解除销点』那一刻新产生的（B1 守卫要抓的正是它）")
        elif rd0.get("rodAnc0"):
            print("G3 结论：anc[0] 在静置阶段就已存在（不是双击那一刻产生的）")
        else:
            print("G3 结论：本次 anc[0] 全程为 false ⇒ 未复现（时序敏感）")
        errs = s.pageerrors
        print("\n[页内错误] %s" % (errs if errs else "无"))
    print("=" * 116)


main()
