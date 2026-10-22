# -*- coding: utf-8 -*-
"""_tmp_r343_hinge_ab.py —— 铰链「角吸附偏移」修法的对照臂生成器（不改 index.html）。

## 现场（`hingeSurfacePoint` 的内嵌留档 + `_diag_r323_snap.py` S5 实测）
铰链锚点必须落在宿主的**碰撞面**上（R105-1：两锚点重合 ⇒ 两碰撞体相切而非互埋），
所以 `hingeSurfacePoint` 要把吸附点沿宿主表面的外法向推 `pad = BND_INK ≈ 2.325px`。
R132-9j 记录了两次失败的"消除偏移"尝试：
  ① 角点**跳过**外推 ⇒ 两碰撞体互埋 ⇒ `_diag_r107b.py` Q3 打红（v=(0.0,49.1)px/s、dPos 0.186px）；
  ② 改用**角平分线**方向 ⇒ 同样互埋（平分线可能正对着另一个宿主）。
⇒ 结论：**推力必须保留**，但在角点上「取哪一侧」不能靠单侧边的法线盲选。

## 本支的修法（只改方向选择，不改幅度、不改调用的其它任何语义）
给 `hingeSurfacePoint` 增加第三个参数「另一端宿主」，当它存在时：
    d_plus  = distToHost(other, q + n·pad)
    d_minus = distToHost(other, q − n·pad)
    若 d_plus < d_minus ⇒ 翻转 n
即**在两个候选方向里挑「离另一个宿主更远」的那一个** —— 这正是 R132-9j 留档里
写明的"真正修法（要拿到另一端宿主的位置）"，而两次失败尝试都是**单侧**的简化。
另一端尚未锚定时（`other == null`）行为与现状**逐字节一致**。

## 臂
    fixH_hinge.html  ：加第三参数 + 两个调用点传入另一端宿主
    base.html        ：修复前原样（用于对照读数）
"""
import io
import os
import sys

SRC = "index.html"
TMP = "_tmp_r343"

A_FN_OLD = """  if(nx*mx+ny*my<0){nx=-nx;ny=-ny;}                      // 取背离宿主质心那一侧 = 外法向
  return {x:q.x+nx*pad,y:q.y+ny*pad};
}
"""
A_FN_NEW = """  if(nx*mx+ny*my<0){nx=-nx;ny=-ny;}                      // 取背离宿主质心那一侧 = 外法向
  /* ★★R132-9l：在**角点**上，单侧边法线可能正好指着**另一个宿主**，把锚点推进对方体内
   *   ⇒ 两碰撞体互埋（R132-9j 两次失败尝试的实测症状：`_diag_r107b.py` Q3 抖动）。
   *   真正修法（R132-9j 留档里写明的方向）＝ 拿**另一端宿主**的位置来裁决方向：
   *   在两个候选方向里挑「离另一个宿主更远」的那一个。幅度仍是 pad（R105-1 必需），
   *   只改"取哪一侧"。`other` 为空（另一端还没锚定）时，行为与改动前逐字节一致。 */
  if(other&&other!==host&&!other.dead&&distToHost(other,q.x,q.y)<1e8){
    var _dp=distToHost(other,q.x+nx*pad,q.y+ny*pad);
    var _dm=distToHost(other,q.x-nx*pad,q.y-ny*pad);
    if(_dp<_dm){nx=-nx;ny=-ny;}
  }
  return {x:q.x+nx*pad,y:q.y+ny*pad};
}
"""

# ---- 臂 2：斜接点（miter）几何 —— 角点上按「外角平分线 × d/sinφ」外推 ----------------
A_FN2_OLD = """  var lim=host.closed?n:n-1,bd=1e9,ne=null;
  for(var i=0;i<lim;i++){
    var a=host.pts[i],b=host.pts[(i+1)%n];
    var ax=host.x+a[0]*c-a[1]*s,ay=host.y+a[0]*s+a[1]*c;
    var bx=host.x+b[0]*c-b[1]*s,by=host.y+b[0]*s+b[1]*c;
    var qq=segClosest(ax,ay,bx,by,q.x,q.y);
    var dd=Math.hypot(q.x-qq.x,q.y-qq.y);
    if(dd<bd){bd=dd;ne=[ax,ay,bx,by];}
  }
  if(!ne)return q;
  var ex=ne[2]-ne[0],ey=ne[3]-ne[1],L=Math.hypot(ex,ey)||1;
  var nx=ey/L,ny=-ex/L;                                  // 边的法线（方向待定）
  var mx=(ne[0]+ne[2])/2-host.x,my=(ne[1]+ne[3])/2-host.y;
  if(nx*mx+ny*my<0){nx=-nx;ny=-ny;}                      // 取背离宿主质心那一侧 = 外法向
  return {x:q.x+nx*pad,y:q.y+ny*pad};
}
"""
A_FN2_NEW = """  /* ★★R132-9l：**斜接点（miter）几何**。`host.pts` 是墨迹**中线**，碰撞体是沿中线铺的
   *   定厚盒子（半厚 pad）⇒ 在夹角 2φ 的角点上，碰撞面的角点不在「中线角点沿某条边的法线
   *   推 pad」处，而在**外角平分线方向推 pad/sinφ** 处（两条外偏线的交点 = 斜接点）。
   *   两点相距 pad·(1/sinφ − 1)：直角时 2.325×(1.414−1) = **0.96px** —— 落点会**埋进**
   *   碰撞体里 0.96px ⇒ 两体互埋 ⇒ 抖动。这正是 R132-9j「尝试②（角平分线方向、幅度仍取
   *   pad）」失败的原因：方向对了、**幅度没跟上**。本支两处一起改（方向 = 外角平分线，
   *   幅度 = pad/sinφ），落点**恰好**在碰撞面的斜接角上。
   *   直线段上 φ=90° ⇒ 幅度回落为 pad、方向仍是外法向，与改动前逐字节等价。 */
  var lim=host.closed?n:n-1,bd=1e9,bi=-1,bq=null;
  for(var i=0;i<lim;i++){
    var a=host.pts[i],b=host.pts[(i+1)%n];
    var ax=host.x+a[0]*c-a[1]*s,ay=host.y+a[0]*s+a[1]*c;
    var bx=host.x+b[0]*c-b[1]*s,by=host.y+b[0]*s+b[1]*c;
    var qq=segClosest(ax,ay,bx,by,q.x,q.y);
    var dd=Math.hypot(q.x-qq.x,q.y-qq.y);
    if(dd<bd){bd=dd;bi=i;bq=qq;}
  }
  if(bi<0||!bq)return q;
  /* 命中点落在这一段的哪一端？到端点的距离在 pad 之内就按「角点」处理。 */
  var _a=host.pts[bi],_b=host.pts[(bi+1)%n];
  var _awx=host.x+_a[0]*c-_a[1]*s,_awy=host.y+_a[0]*s+_a[1]*c;
  var _bwx=host.x+_b[0]*c-_b[1]*s,_bwy=host.y+_b[0]*s+_b[1]*c;
  var _dA=Math.hypot(bq.x-_awx,bq.y-_awy),_dB=Math.hypot(bq.x-_bwx,bq.y-_bwy);
  var _useCorner=(_dA<pad||_dB<pad);
  if(_useCorner){
    var _ci=(_dA<=_dB)?bi:((bi+1)%n);                 /* 角点在 pts 里的下标 */
    var _prevS=(host.closed||_ci>0)?((_ci-1+n)%n):-1;
    var _nextS=(_ci<(host.closed?n:(n-1)))?_ci:-1;    /* 开链末端没有下一条边 */
    if(_prevS>=0&&_nextS>=0){
      var _p0=host.pts[_prevS],_p1=host.pts[_ci],_p2=host.pts[(_ci+1)%n];
      function _w2(p){return [host.x+p[0]*c-p[1]*s,host.y+p[0]*s+p[1]*c];}
      var _c0=_w2(_p0),_c1=_w2(_p1),_c2=_w2(_p2);
      var _u1x=_c0[0]-_c1[0],_u1y=_c0[1]-_c1[1],_L1=Math.hypot(_u1x,_u1y)||1;
      var _u2x=_c2[0]-_c1[0],_u2y=_c2[1]-_c1[1],_L2=Math.hypot(_u2x,_u2y)||1;
      _u1x/=_L1;_u1y/=_L1;_u2x/=_L2;_u2y/=_L2;
      var _bx=_u1x+_u2x,_by=_u1y+_u2y,_bl=Math.hypot(_bx,_by);
      if(_bl>1e-6){                                    /* 非退化的角 */
        _bx/=_bl;_by/=_bl;
        var _cosHalf=_bx*_u1x+_by*_u1y;                /* = cos(φ)，φ = 半步角 */
        if(_cosHalf>0.15){                             /* sinφ 不太小（避免尖刺放大） */
          var _mag=pad/Math.sqrt(Math.max(1e-6,1-_cosHalf*_cosHalf));
          return {x:_c1[0]+_bx*_mag,y:_c1[1]+_by*_mag};
        }
      }
    }
  }
  /* 直线段（或退化角/开链端）：退回原来的「外法向 × pad」 */
  var ex=_bwx-_awx,ey=_bwy-_awy,L=Math.hypot(ex,ey)||1;
  var nx=ey/L,ny=-ex/L;
  var mx=(_awx+_bwx)/2-host.x,my=(_awy+_bwy)/2-host.y;
  if(nx*mx+ny*my<0){nx=-nx;ny=-ny;}
  return {x:q.x+nx*pad,y:q.y+ny*pad};
}
"""
A_SIG_OLD = "function hingeSurfacePoint(host,q){\n"
A_SIG_NEW = "function hingeSurfacePoint(host,q,other){\n"

# 调用点 1（springTryAnchor）
A_C1_OLD = "      if(q&&B.hinge)q=hingeSurfacePoint(hit,q);\n"
A_C1_NEW = ("      if(q&&B.hinge)q=hingeSurfacePoint(hit,q,"
            "(B.anc&&B.anc[1-i])?B.anc[1-i].B:null);   /* ★R132-9l：把另一端宿主交给方向裁决 */\n")

# 调用点 2（第二入口，逐字同款）
A_C2_OLD = "        if(q&&S.hinge)q=hingeSurfacePoint(host,q);\n"
A_C2_NEW = ("        if(q&&S.hinge)q=hingeSurfacePoint(host,q,"
            "(S.anc&&S.anc[1-i])?S.anc[1-i].B:null);   /* ★R132-9l：同上 */\n")


def build(name, ops, why):
    raw = io.open(SRC, "r", encoding="utf-8", newline="").read()
    out = raw
    for old, new in ops:
        n = out.count(old)
        if n != 1:
            print("  FAIL %s 锚点命中 %d 次（应为 1）：%r" % (name, n, old[:60]))
            return False
        out = out.replace(old, new)
    assert len(out) > 800000, "长度自检失败"
    io.open(os.path.join(TMP, name), "w", encoding="utf-8", newline="\n").write(out)
    print("  OK   %-22s <%s>" % (name, why))
    return True


def main():
    os.makedirs(TMP, exist_ok=True)
    ok = build("base.html", [], "修复前原样（对照）")
    ok &= build("fixH_hinge.html",
                [(A_SIG_OLD, A_SIG_NEW), (A_FN_OLD, A_FN_NEW),
                 (A_C1_OLD, A_C1_NEW), (A_C2_OLD, A_C2_NEW)],
                "方向按「离另一宿主更远」裁决")
    ok &= build("fixM_miter.html",
                [(A_FN2_OLD, A_FN2_NEW)],
                "斜接点几何（外角平分线 × pad/sinφ）")
    print("_TMP_R343_AB_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())