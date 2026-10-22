# -*- coding: utf-8 -*-
"""_diag_r127f.py —— **定位仪器（不入册）**：为「r72-G 重建」**先量后改**——找姿态稳健的落体构型

## 背景
R127 把复合体惯量改对之后，`_probe_r72.py` 的 G 组（弧自由落体停稳后自动吸附）转 FAIL：
老的夹具是「**默认深弧**（`shapeArcPts(700,200,140,90,0.35,π−0.35)`，就是一只碗）+ 倾角 0.35 rad +
从 ~430px 高处落」—— 惯量变对之后这个碗**滚翻 180°**（`_diag_r127d.py` 有 8s 时间线），
末态局部切线 −57.3° ⇒ 被「够平 9°」门**正当拒绝**。
用户拍板：**保留新物理**，把夹具换成**姿态稳健**的落体臂。

## 本文件干什么
**不猜**，先跑一个小矩阵，按四条硬指标挑构型：
  · `fell`   = 峰值 |v| **> 5 px/子步** ⇒ 它真的**自由落体**过（不是"放上去就吸"）
  · `snapped`= 停稳后**必须**触发吸附（`B._snapped`）
  · `th`     = 吸附后**被摆平**（|th| < 0.05 rad）
  · `gap`    = 吸附后墨迹下缘**贴齐地面**（|gap| < 0.6px）
★还要在**两条基线**上都不翻车（`index.html` 与 `R127_pre`），否则夹具就是在跟物理改动打架。

★不入册：末行只报 `R127F_DONE`。用法：`_diag_r127f.py [基线.html]`
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# 夹具：把「留出 h 净空的墨迹下缘」放到地面之上，给定倾角，然后**放手**（速度清零、唤醒）
ARM = r"""(arg)=>{
  if(!window.__F){
    window.__F={rows:[],on:false};
    Matter.Events.on(MW.engine,'afterUpdate',function(){
      var F=window.__F;
      if(!F||!F.on||!F.B||F.B.dead)return;
      if((F.k=(F.k||0)+1)%12)return;
      var B=F.B,m=B.mb; if(!m)return;
      var wp=bndPts(B),n=wp.length,i,lo=-1e9,li=0;
      for(i=0;i<n;i++)if(wp[i][1]>lo){lo=wp[i][1];li=i;}
      var pa,pb;
      if(li===0){pa=wp[0];pb=wp[1];}
      else if(li===n-1){pa=wp[n-2];pb=wp[n-1];}
      else {pa=wp[li-1];pb=wp[li+1];}
      var d=Math.atan2(pb[1]-pa[1],pb[0]-pa[0]);
      while(d>Math.PI/2)d-=Math.PI;
      while(d<=-Math.PI/2)d+=Math.PI;
      F.rows.push({t:+((performance.now()-F.t0)/1000).toFixed(3),
        th:+m.angle.toFixed(3),
        sp:+Math.hypot(m.velocity.x,m.velocity.y).toFixed(3),
        gap:+(groundY-(lo+BND_INK)).toFixed(2),
        ddeg:+(d*180/Math.PI).toFixed(1),
        sn:B._snapped?1:0});
    });
  }
  clearAll(); GRAV=2600;
  var r=shapeArcPts(700,200,140,90,arg.a0,arg.a1);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B||!B.mb)return {err:'no-body'};
  Matter.Body.setAngle(B.mb,arg.tilt); B.th=arg.tilt;          // 先定角度
  var wp=bndPts(B),i,lo=-1e9;                                  // 再按**转好之后**的几何定高度
  for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
  Matter.Body.setPosition(B.mb,{x:B.mb.position.x,y:B.mb.position.y+((groundY-arg.h)-(lo+BND_INK))});
  B.x=B.mb.position.x;B.y=B.mb.position.y;
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,0);
  Matter.Sleeping.set(B.mb,false);
  var F=window.__F;
  F.B=B;F.rows=[];F.t0=performance.now();F.on=true;F.k=0;
  return {ok:true,parts:(B.mb.parts?B.mb.parts.length:1),I:+(+B.mb.inertia).toFixed(1)};
}"""

DUMP = r"""()=>{var F=window.__F;if(!F)return {err:'no-diag'};F.on=false;
  return {rows:F.rows,snapped:!!(F.B&&F.B._snapped),
          th:F.B?+F.B.mb.angle.toFixed(3):null};}"""

# tag, a0, a1, h(净空), tilt
SPECS = [
    ("深弧 h400 tilt0   ", 0.35, 3.14159265 - 0.35, 400.0, 0.00),
    ("深弧 h60  tilt0   ", 0.35, 3.14159265 - 0.35, 60.0, 0.00),
    ("深弧 h60  tilt0.12", 0.35, 3.14159265 - 0.35, 60.0, 0.12),
    ("深弧 h120 tilt0.12", 0.35, 3.14159265 - 0.35, 120.0, 0.12),
    ("浅弧 h60  tilt0.12", 1.00, 3.14159265 - 1.00, 60.0, 0.12),
    ("浅弧 h120 tilt0.12", 1.00, 3.14159265 - 1.00, 120.0, 0.12),
    ("浅弧 h400 tilt0.12", 1.00, 3.14159265 - 1.00, 400.0, 0.12),
    ("浅弧 h120 tilt0.00", 1.00, 3.14159265 - 1.00, 120.0, 0.00),
]


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R127F 落体构型矩阵 —— 基线：%s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(1000)
        pg.evaluate(A.SETUP, {"scn": "R127F"})
        pg.wait_for_timeout(300)
        print("  %-18s %-7s %-8s %-8s %-9s %s" % ("构型", "峰值|v|", "吸附", "末态th", "末态gap", "判读"))
        for tag, a0, a1, h, tilt in SPECS:
            pg.evaluate(ARM, {"a0": a0, "a1": a1, "h": h, "tilt": tilt})
            pg.wait_for_timeout(3500)
            d = pg.evaluate(DUMP)
            rows = d["rows"]
            if not rows:
                print("  %-18s **没记到子步**" % tag)
                continue
            peak = max(r["sp"] for r in rows)
            last = rows[-1]
            fell = peak > 5.0
            ok = (fell and d["snapped"] and abs(last["th"]) < 0.05 and abs(last["gap"]) < 0.6)
            print("  %-18s %-7.2f %-8s %-8.3f %-9.2f %s"
                  % (tag, peak, ("是" if d["snapped"] else "**否**"), last["th"], last["gap"],
                     ("✅ 可用（自由落体+吸附+摆平+贴地）" if ok else
                      ("有落体但吸附/摆平不成立" if fell else "**峰值太小 ⇒ 不是自由落体**"))))
        br.close()
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR127F_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
