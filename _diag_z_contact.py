# -*- coding: utf-8 -*-
"""_diag_z_contact.py —— Z6/Z7 受控矩阵：圆球压在各式「自己画的 W 体」上，测回弹比与抖动。

为什么不用录屏回放：两份录屏里 **`sp` 数组根本不存在**（`recSnap` 跳过 `kind==='S'` 的体），
弹簧/绳/铰链一律没有被记录 ⇒ 无法排除「球被弹簧顶着」。所以先在**完全没有弹簧**的
受控场景里量：如果 e=0 的球落在自己画的固定板上仍然弹，那 bug 就在产品里，与弹簧无关。

矩阵（每组都走产品自己的 `mkBoundary` + `fixed` + `setStatic`）：
  M1 平板（a=0）    e=0   竖直落下      期望：一次贴住、不弹
  M2 斜板（45°）    e=0   竖直落下      期望：贴住后沿面滑走、不弹
  M3 平板（a=0）    e=0.52               期望：弹几下衰减到静置
  M4 斜板（45°）    e=0.52               期望：同上
  M5 斜板 + 球 e=0 静置（不落）          期望：不抽
  M6 平板 + 球 e=0.52 静置               期望：不抽
读数：落地前后法向速度比（回弹比）、静置后 1s 内 y 极差 / vy 极差。
运行：python _diag_z_contact.py
"""
import json
import os

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=1;
  GRAV=2600;
  var ang=cfg.ang, e=cfg.e, drop=cfg.drop, rad=cfg.rad||64;
  var cx=700, cy=380;
  /* 板：用产品自己的边界通道建（与用户画出来的完全同一条路） */
  var hw=170, hh=9;
  var ca=Math.cos(ang), sa=Math.sin(ang);
  var wp=[];
  [[-hw,-hh],[hw,-hh],[hw,hh],[-hw,hh]].forEach(function(p){
    wp.push([cx+p[0]*ca-p[1]*sa, cy+p[0]*sa+p[1]*ca]);
  });
  var P=mkBoundary(wp,{closed:true,shape:'poly'});
  P.x=cx;P.y=cy;P.th=0;
  if(P.mb){Matter.Body.setPosition(P.mb,{x:cx,y:cy});Matter.Body.setAngle(P.mb,0);}
  P.fixed=true;
  if(P.mb){Matter.Body.setStatic(P.mb,true);}
  P.wFrict=0.08; P.wBounc=0;
  if(typeof applyWFrict==='function')applyWFrict(P,0.08);
  if(typeof applyWBounc==='function')applyWBounc(P);

  /* 球：走 mkBoundary 的 circle 通道 */
  var bx=cx, by=cy-(hh+rad+drop);
  var Ball=mkBoundary([[bx,by-rad],[bx+rad,by],[bx,by+rad],[bx-rad,by]],
                      {closed:true,shape:'circle',rad:rad});
  if(!Ball)return {err:'ball fail'};
  Ball.x=bx;Ball.y=by;Ball.th=0;
  if(Ball.mb){
    Matter.Body.setPosition(Ball.mb,{x:bx,y:by});
    Matter.Body.setAngle(Ball.mb,0);
    Matter.Body.setVelocity(Ball.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(Ball.mb,0);
    Matter.Sleeping.set(Ball.mb,false);
  }
  Ball.wFrict=0.08; Ball.wBounc=e;
  if(typeof applyWFrict==='function')applyWFrict(Ball,0.08);
  if(typeof applyWBounc==='function')applyWBounc(Ball);
  if(typeof applyEffRest==='function')applyEffRest(Ball);
  window.__T={P:P,B:Ball,cx:cx,cy:cy,rad:rad,hh:hh};
  return {ballE:Ball.wBounc, mbE:Ball.mb?Ball.mb.restitution:null,
          plateE:P.mb?P.mb.restitution:null, effE:(typeof effRest==='function')?effRest(Ball):null,
          pairFric:null};
}"""

READ = r"""()=>{
  var T=window.__T,B=T.B,P=T.P;
  var out={y:+B.mb.position.y.toFixed(2), vy:+(B.mb.velocity.y*60).toFixed(2),
           vx:+(B.mb.velocity.x*60).toFixed(2), sleep:!!B.mb.isSleeping, pairs:[]};
  var pl=(MW&&MW.engine&&MW.engine.pairs)?MW.engine.pairs.list:[];
  for(var i=0;i<pl.length;i++){
    var p=pl[i]; if(p.bodyA!==B.mb&&p.bodyB!==B.mb)continue;
    out.pairs.push({e:+(p.restitution||0).toFixed(3), mu:+(p.friction||0).toFixed(3),
                    act:!!p.isActive,
                    pen:p.collision&&p.collision.penetration?+Math.hypot(p.collision.penetration.x,p.collision.penetration.y).toFixed(2):null});
  }
  return out;
}"""


def run(s, name, cfg, settle=0.9):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    r = pg.evaluate(SETUP, cfg)
    print("\n%s  \n  setup=%s" % (name, json.dumps(r, ensure_ascii=False)))
    rows = []
    n = int(settle * 50)
    for k in range(n):
        d = pg.evaluate(READ)
        rows.append(d)
        pg.wait_for_timeout(20)
    ys = [d["y"] for d in rows]
    vys = [d["vy"] for d in rows]
    # 落地前最大下降速度（vy 最大正值）与随后最大上升速度（vy 最小，即负得最多）
    vin = max(vys)
    i_in = vys.index(vin)
    vout = min(vys[i_in:]) if i_in < len(vys) - 1 else 0
    tail = rows[-25:]          # 最后 0.5s
    ty = [d["y"] for d in tail]
    tv = [d["vy"] for d in tail]
    print("  y %.2f..%.2f（幅 %.2f）  vy %.1f..%.1f" % (min(ys), max(ys), max(ys) - min(ys), min(vys), max(vys)))
    print("  入速 %+.1f → 出速 %+.1f ⇒ 回弹比 e_eff=%.3f" % (vin, vout, abs(vout) / (abs(vin) or 1)))
    print("  末 0.5s：y 幅 %.3f  vy 幅 %.3f  sleep=%s  pairs=%s"
          % (max(ty) - min(ty), max(tv) - min(tv), rows[-1]["sleep"],
             json.dumps(rows[-1]["pairs"], ensure_ascii=False)))
    return dict(vin=vin, vout=vout, eratio=abs(vout) / (abs(vin) or 1),
                tailY=max(ty) - min(ty), tailV=max(tv) - min(tv))


s = Suite(viewport=(1432, 751))
res = {}
with s:
    print("PAGE:", s.url)
    res["M1"] = run(s, "M1 平板 a=0     e=0   落下 150px", dict(ang=0.0, e=0.0, drop=150))
    res["M2"] = run(s, "M2 斜板 a=45°   e=0   落下 150px", dict(ang=0.7854, e=0.0, drop=150))
    res["M3"] = run(s, "M3 平板 a=0     e=0.52 落下 150px", dict(ang=0.0, e=0.52, drop=150))
    res["M4"] = run(s, "M4 斜板 a=45°   e=0.52 落下 150px", dict(ang=0.7854, e=0.52, drop=150))
    res["M5"] = run(s, "M5 斜板 a=45°   e=0   贴着放（drop=1）", dict(ang=0.7854, e=0.0, drop=1))
    res["M6"] = run(s, "M6 平板 a=0     e=0.52 贴着放（drop=1）", dict(ang=0.0, e=0.52, drop=1))
    print("\nPAGEERRORS:", s.pageerrors[:4])

print("\n==== 汇总 ====")
for k in sorted(res):
    r = res[k]
    print("%s  入%+.1f 出%+.1f  比值%.3f  末0.5s y幅%.3f vy幅%.3f"
          % (k, r["vin"], r["vout"], r["eratio"], r["tailY"], r["tailV"]))
