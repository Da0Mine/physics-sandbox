# -*- coding: utf-8 -*-
"""_verify_r143m_iu.py —— R143-m ⑤ 守卫：弹簧/绳/杆吊起图案时，**旋转惯量按质量分布算**。

用户逐字（2026-10-16 第七批）：
> 「还有那个画笔在绳子和杆调起来的时候是否也是**按照质量分布严格计算**的？如果不是，请同步修改」

产品改动（`springForceOn` 的 τ=r×F 通道，index.html ≈4296）：
    改前  Iu = h.rad ? rad²/2 : ((hw²+hh²)/3)          ← **包围盒矩形**近似
    改后  Iu = h.mb.inertia / h.mb.mass                 ← 引擎自己按**实际几何**积出来的
    （两者对"方"的形状差不多，对**环/凹槽/L 形**差 20%~50% —— 那正是用户看得出"转得不对"的一类。）

★★本守卫的读数是**行为读数**，不是读源码、也不是复算产品那一行：
    把 GRAV 关掉（两支限幅都在 `GRAV>0` 里 ⇒ τ 不被夹）、TIME_SCALE=0（引擎不推进），
    然后**直接调 `springForceOn`** 一次，用已知的 (fx,fy,px,py) 算出**精确的 τ**，
    再量 `mb.angularVelocity` 的前后差 Δω ⇒  `Iu = τ·dt/60 / Δω`。
    产品那两行就是 `setAngularVelocity(mb, ω + τ/Iu·dt/60)`，所以 Δω 是 Iu 的**直接可观测函数**。
    ⇒ 只要有人把这条通道改回"包围盒口径"，本守卫立刻红（见下方负对照）。

独立口径（oracle，**不读 `mb.inertia`**）：
    · 墨线条带（环/凹槽/半凹槽/开链画笔）⇒ `bndI / bndM`
      —— `mkBoundary` 按"线段长度加权 + 平行轴"积出来的单位质量极惯量；
      R143-l ⑧ 的拖拽悬摆判据正是拿它做真值。
    · 实心圆  ⇒ ½·(rad + BND_INK)²   （碰撞半径含墨厚，R121 定版）
    · 实心矩形⇒ ((hw+BND_INK)² + (hh+BND_INK)²) / 3
      （与 `((2(w/2+BND_INK))² + (2(h/2+BND_INK))²)/12` 同一个式子）
    · 实心三角形 ⇒ 无闭式 ⇒ 只报数（自己在页内按多边形面积公式算一个作参考）

断言：
  A0 前提：`IuMeas` 解出来了（Δω ≠ 0），且桩没把被测路径接走
  A1 ★**判别力所在**：`|IuMeas − IuMap| / IuMap < 1%`   ← 通道用的就是引擎的物理惯量
  A2 `|IuMap − oracle| / oracle < 5%`                    ← 引擎那个数确实是质量分布的
  A3 `|IuMeas − oracle| / oracle < 6%`                   ← 通道 = 质量分布（端到端一句）
  D  夹具判别力自检：legacy 口径在**选定形状上**确实与 oracle 差 > 10%（否则本组量不出东西）
  Z  全程无 JS 异常

★负对照（判据的牙）：`backups/index_20261016_R143l_df4de43b_final.html`（改前版本）
  预期红：ring 50.1% / tub 38.1% / trough 25.2% / penL 20% / tri 24.5% ⇒ A1 五处红，
  外加 penLine 的 A2（改前单段笔画是库的 4 倍值）。

运行：`python _verify_r143m_iu.py [html]`     末行：`R143M_IU_ALL_OK: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0; GRAV=0; PHYS_MODE='uni';          /* 两支限幅都在 GRAV>0 里 ⇒ τ 不被夹 */
  if(grab){grab.kind=null;grab.obj=null;}

  /* 参考用：单位密度实心多边形绕质心的 I/m（**我自己的公式**，与 Matter 无关） */
  function polyIm(vs){
    var n=vs.length,A=0,Mx=0,My=0,I0=0;
    for(var i=0;i<n;i++){
      var p=vs[i],q=vs[(i+1)%n];
      var cr=p.x*q.y-q.x*p.y;
      A+=cr;Mx+=(p.x+q.x)*cr;My+=(p.y+q.y)*cr;
      I0+=cr*(p.x*p.x+p.x*q.x+q.x*q.x+p.y*p.y+p.y*q.y+q.y*q.y);
    }
    if(!(Math.abs(A)>1e-9))return null;
    A*=0.5;Mx/=6;My/=6;I0/=12;
    var cx=Mx/A,cy=My/A;
    return (I0-A*(cx*cx+cy*cy))/Math.abs(A);
  }

  var cases=[
    ['circle','disk',      function(){return shapeDefault('circle',220,220);}],
    ['ring',  'ink',       function(){return shapeDefault('ring',520,220);}],
    ['rect',  'rect',      function(){return shapeDefault('rect',820,220);}],
    ['tri',   'poly',      function(){return shapeDefault('tri',1120,220);}],
    ['tub',   'ink',       function(){return shapeOutline('tub',260,560,660,760);}],
    ['trough','ink',       function(){return shapeOutline('trough',900,560,1240,780);}],
    ['penL',  'ink',       function(){return {pts:[[-50,-50],[-50,50],[50,50]],shape:'poly',open:true};}],
    ['penLine','ink',      function(){return {pts:[[-200,0],[200,0]],shape:'poly',open:true};}]
  ];
  var out=[];
  for(var i=0;i<cases.length;i++){
    var nm=cases[i][0],kmap=cases[i][1],r=cases[i][2]();
    var closed=(r.shape!=='arc')&&!r.open;
    var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:closed,notch:r.notch,
                            ell:r.ell,arcs:r.arcs});
    if(!B){out.push({sh:nm,err:'no-body'});continue;}
    var mb=B.mb;
    if(!mb){out.push({sh:nm,err:'no-mb'});continue;}

    /* ── 行为读数：给一个偏心锚点 + 已知力，从 Δω 反解产品真正用的 Iu ── */
    var rx=0.62*(B.hw||30)+7, ry=-(0.55*(B.hh||30)+5);   /* 局部系下的锚点偏移 */
    var px=mb.position.x+rx, py=mb.position.y+ry;        /* th=0 且静止 ⇒ 世界偏移同上 */
    var fx=137.0, fy=411.0, dt=1/60;
    var tq=rx*fy-ry*fx;                                  /* 与产品内部同一个叉积 */
    var w0=mb.angularVelocity;
    springForceOn(B,fx,fy,dt,px,py,300);
    var w1=mb.angularVelocity;
    var dw=w1-w0;
    var IuMeas=(Math.abs(dw)>1e-14)?(tq*dt/60/dw):null;
    /* 桩自检：力/力矩通道真的跑过了吗（线速度应也变了） */
    var vTouched=Math.abs(mb.velocity.x)>1e-12||Math.abs(mb.velocity.y)>1e-12;

    /* ── 引擎口径 / 独立口径 / 旧口径 ── */
    var IuMap=(isFinite(mb.inertia)&&isFinite(mb.mass)&&mb.mass>1e-9)?(mb.inertia/mb.mass):null;
    var hw2=B.hw||0, hh2=B.hh||0;
    /* 实心多边形的参考口径：用**我自己的**多边形面积公式在**引擎实际用的那组顶点**上算
       （`mb.parts[0].vertices`）—— 这是一个与 `mb.inertia` 完全无关的独立计算。
       实测（2026-10-16）：三角 2980.8 与引擎值**逐位相同**、圆 2608.0 vs 2615.5（24 边形近似的
       0.29% 差）⇒ 可以当 oracle 用（容差 3%）。 */
    var IuPoly=(mb.parts&&mb.parts[0]&&mb.parts[0].vertices)
                 ?polyIm(mb.parts[0].vertices):null;
    var oracle=null;
    if(kmap==='ink')      oracle=(B.bndM>0)?(B.bndI/B.bndM):null;
    else if(kmap==='disk')oracle=(B.rad!=null)?((B.rad+BND_INK)*(B.rad+BND_INK)/2):null;
    else if(kmap==='rect')oracle=((hw2+BND_INK)*(hw2+BND_INK)+(hh2+BND_INK)*(hh2+BND_INK))/3;
    else if(kmap==='poly')oracle=IuPoly;
    var IuLegacy=B.rad?(B.rad*B.rad/2):((hw2>0&&hh2>0)?(hw2*hw2+hh2*hh2)/3:0);

    function dev(a,b){return (a==null||b==null||!(Math.abs(b)>1e-9))?null
                            :Math.abs(a-b)/Math.abs(b);}
    out.push({sh:nm,kmap:kmap,wshape:B.wshape,rad:B.rad==null?null:+B.rad.toFixed(2),
              hw:+hw2.toFixed(1),hh:+hh2.toFixed(1),
              parts:(mb.parts?mb.parts.length:0),
              IuMeas:IuMeas==null?null:+IuMeas.toFixed(3),
              IuMap:IuMap==null?null:+IuMap.toFixed(3),
              oracle:oracle==null?null:+oracle.toFixed(3),
              IuPoly:IuPoly==null?null:+IuPoly.toFixed(3),
              IuLegacy:+IuLegacy.toFixed(3),
              dMeasMap:dev(IuMeas,IuMap), dMapOra:dev(IuMap,oracle),
              dMeasOra:dev(IuMeas,oracle), dLegacyOra:dev(IuLegacy,oracle),
              vTouched:vTouched, tq:+tq.toFixed(2), dw:+dw.toFixed(9)});
  }
  return out;
}"""

# 夹具判别力自检用的「必须能分辨两版」的形状（legacy 与真值差 > 10%）
DISCRIM = {"ring": 0.50, "tub": 0.38, "trough": 0.25, "penL": 0.20, "tri": 0.245}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        rows = pg.evaluate(SETUP)
        print("  %-8s %-6s %4s %9s %9s %9s %8s %8s"
              % ("形状", "类别", "段数", "Iu(实测)", "Iu(引擎)", "Iu(真值)", "测↔引", "旧↔真"))
        bad_disc = []
        for r in rows:
            if r.get("err"):
                s.chk("A·%s 建体" % r["sh"], False, r["err"])
                continue
            print("  %-8s %-6s %4d %9s %9s %9s %7s%% %7s%%"
                  % (r["sh"], r["kmap"], r["parts"],
                     "%.1f" % r["IuMeas"] if r["IuMeas"] is not None else "-",
                     "%.1f" % r["IuMap"] if r["IuMap"] is not None else "-",
                     "%.1f" % r["oracle"] if r["oracle"] is not None else "-",
                     "%.2f" % (100 * r["dMeasMap"]) if r["dMeasMap"] is not None else "-",
                     "%.1f" % (100 * r["dLegacyOra"]) if r["dLegacyOra"] is not None else "-"))
            print("           Δω=%.3e τ=%.1f ｜ 自算多边形 I/m=%s ｜ 旧口径 Iu=%.1f"
                  % (r["dw"], r["tq"],
                     ("%.1f" % r["IuPoly"]) if r["IuPoly"] is not None else "-",
                     r["IuLegacy"]))
            # A0 前提
            s.chk("A0·%-8s 前提：Δω≠0 且力通道真的跑过（线速度被动过）" % r["sh"],
                  r["IuMeas"] is not None and r["vTouched"],
                  "Δω=%.3e vTouched=%s" % (r["dw"], r["vTouched"]))
            # A1 通道 == 引擎（判别力所在）
            s.chk("A1·%-8s ★通道用的惯量 == 引擎的物理惯量（<1%%）" % r["sh"],
                  r["dMeasMap"] is not None and r["dMeasMap"] < 0.01,
                  "偏差 %.3f%%" % (100 * r["dMeasMap"] if r["dMeasMap"] is not None else -1))
            # A2 引擎 == 独立口径
            if r["oracle"] is not None:
                tol = 0.03 if r["kmap"] == "poly" else 0.05
                s.chk("A2·%-8s 引擎惯量 == 质量分布真值（%s，<%g%%）"
                      % (r["sh"], r["kmap"], 100 * tol), r["dMapOra"] < tol,
                      "偏差 %.3f%%" % (100 * r["dMapOra"]))
                s.chk("A3·%-8s 通道惯量 == 质量分布真值（<%g%%）" % (r["sh"], 100 * (tol + 0.01)),
                      r["dMeasOra"] < tol + 0.01, "偏差 %.3f%%" % (100 * r["dMeasOra"]))
            if r["sh"] in DISCRIM and r["dLegacyOra"] is not None:
                bad_disc.append((r["sh"], r["dLegacyOra"]))
        print("")
        # D 夹具判别力：这组形状必须真的能分辨两版
        lowest = min([d for _, d in bad_disc], default=0)
        s.chk("D 夹具判别力：legacy 口径在这组形状上与真值差 > 10%（否则量不出东西）",
              len(bad_disc) >= 4 and lowest > 0.10,
              "最小偏差 %.1f%%（%d 个形状）" % (100 * lowest, len(bad_disc)))
        print("  判别：A1 全绿 = 这条通道用的就是引擎的物理惯量；A2/A3 = 那个数确实是质量分布的")
        print("        改前版本预期 A1 在 ring/tub/trough/penL/tri 五处红（差 20%~50%）")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143M_IU_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
