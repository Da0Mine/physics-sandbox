# -*- coding: utf-8 -*-
"""_diag_r51a_rod.py —— 重建 _verify_r51_matter.py 之前的**能力体检 + 量纲标定**（只打印，不改产品）。

要回答的四个问题（猜了就是坑，必须量）：
  Q1 makeRod 产出的杆：有没有 mb？在不在 bodies 里？（没有 mb ⇒ 进不去 RODS ⇒ 整个杆通道不跑）
  Q2 杆手写通道的量纲：B.vx/vy 是 px/s 还是 px/帧？B.om 是 rad/s 吗？（rodIntegrate 里 B.th+=om*dt）
  Q3 重力：自由杆下落多少？rod.grav=0 能不能吊住？
  Q4 封顶/耗散常量：WROD_WMAX、ROD_VKEEP 的实际值，以及 om 超上限会不会被截。
"""
import sys
from _harness import Suite

PROBE = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();   // ★MW 前置：没有它 stepMatter 直接 return，杆永远拿不到镜像板
  var gY=groundY;
  var B=makeRod(700, gY-200, 0,0);
  if(!B)return {err:'no-rod'};
  var r={
    inBodies: bodies.indexOf(B),
    hasMb: !!B.mb,
    mbIsStatic: B.mb?!!B.mb.isStatic:null,
    kind:B.kind, len:B.len, hasG:!!B.hasG,
    massOf: rodMassOf(B),
    th0:B.th, om0:B.om, vx0:B.vx, vy0:B.vy,
    WROD_WMAX: (typeof WROD_WMAX!=='undefined')?WROD_WMAX:null,
    ROD_VKEEP: (typeof ROD_VKEEP!=='undefined')?ROD_VKEEP:null,
    ROT_MIN_VN: (typeof ROT_MIN_VN!=='undefined')?ROT_MIN_VN:null,
    gY:gY, GRAV:(typeof GRAV!=='undefined')?GRAV:null,
    rodmassDef: !!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.rodmass),
    hasRodResolve: (typeof rodResolve==='function'),
    defaultLen: B.len
  };
  // 质量随 len / rmass 的契约（改之前先量，别照抄注释）
  var saved=B.len;
  B.len=340; r.massOf_len340=rodMassOf(B);
  B.len=saved; B.rmass=500; r.massOf_rmass500=rodMassOf(B);
  B.rmass=null;
  return r;
}"""

# Q2/Q3/Q4：给一个初速/角速，rAF 采样看它怎么动
SPIN = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();   // ★MW 前置：没有它 stepMatter 直接 return，杆永远拿不到镜像板
  var gY=groundY;
  var B=makeRod(700, gY-200, 0,0);
  if(cfg.grav0)B.grav=0;
  if(cfg.om!=null)B.om=cfg.om;
  if(cfg.vx!=null)B.vx=cfg.vx;
  if(cfg.vy!=null)B.vy=cfg.vy;
  window.__r=B;
  window.__q={on:true,n:0,y0:B.y,x0:B.x,th0:B.th||0,
              yMin:1e9,yMax:-1e9,omMax:-1e9,omAbsMax:0,thAbsMax:0,xMin:1e9,xMax:-1e9};
  var n=cfg.frames||180;
  (function loop(){
    var Q=window.__q; if(!Q||!Q.on)return;
    var R=window.__r;
    if(R.y<Q.yMin)Q.yMin=R.y;
    if(R.y>Q.yMax)Q.yMax=R.y;
    if(R.x<Q.xMin)Q.xMin=R.x;
    if(R.x>Q.xMax)Q.xMax=R.x;
    var o=R.om||0; if(Math.abs(o)>Q.omAbsMax)Q.omAbsMax=Math.abs(o);
    var t=Math.abs((R.th||0)-Q.th0); if(t>Q.thAbsMax)Q.thAbsMax=t;
    Q.n++;
    if(Q.n<n)requestAnimationFrame(loop); else Q.on=false;
  })();
  return {y0:B.y};
}"""

READ = r"""()=>{
  var Q=window.__q,R=window.__r;
  return {frames:Q.n, hasMb:!!R.mb, inBodies:bodies.indexOf(R), y0:Q.y0, yEnd:R.y, dy:R.y-Q.y0,
          thAbsMax:Q.thAbsMax, omAbsMax:Q.omAbsMax, omEnd:R.om,
          dx:R.x-Q.x0, vxEnd:R.vx, vyEnd:R.vy,
          hinge:!!R._hinge};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(800)
        print("=" * 100)
        print("_diag_r51a_rod  基线 = %s" % html)
        print("=" * 100)

        r = pg.evaluate(PROBE, {})
        print("\n-- Q1 杆的出身 --")
        for k in ("inBodies", "hasMb", "mbIsStatic", "kind", "len", "hasG", "massOf",
                  "th0", "om0", "vx0", "vy0", "defaultLen"):
            print("   %-12s %s" % (k, r.get(k)))
        print("\n-- 常量 --")
        for k in ("WROD_WMAX", "ROD_VKEEP", "ROT_MIN_VN", "GRAV", "gY",
                  "rodmassDef", "hasRodResolve"):
            print("   %-14s %s" % (k, r.get(k)))
        print("\n-- 质量契约 --")
        print("   rodMassOf(len=170) = %s" % r.get("massOf"))
        print("   rodMassOf(len=340) = %s" % r.get("massOf_len340"))
        print("   rodMassOf(rmass=500) = %s" % r.get("massOf_rmass500"))

        print("\n-- Q3 重力（自由杆，180 帧）--")
        pg.evaluate(SPIN, {"grav0": False, "frames": 180})
        pg.wait_for_timeout(3300)
        q = pg.evaluate(READ)
        print("   dy=%+.2f  yEnd=%.2f (groundY=%s)  vyEnd=%.3f  hasMb=%s inBodies=%s" %
              (q["dy"], q["yEnd"], r.get("gY"), q["vyEnd"], q["hasMb"], q["inBodies"]))

        print("\n-- Q3b 吊住（rod.grav=0，180 帧）--")
        pg.evaluate(SPIN, {"grav0": True, "frames": 180})
        pg.wait_for_timeout(3300)
        q = pg.evaluate(READ)
        print("   dy=%+.4f  yEnd=%.4f  vyEnd=%s" % (q["dy"], q["yEnd"], q["vyEnd"]))

        print("\n-- Q2/Q4 转动（rod.om=2 rad/s，grav=0，180 帧）--")
        pg.evaluate(SPIN, {"grav0": True, "om": 2.0, "frames": 180})
        pg.wait_for_timeout(3300)
        q = pg.evaluate(READ)
        print("   thAbsMax=%.4f rad  omAbsMax=%.4f  omEnd=%s" %
              (q["thAbsMax"], q["omAbsMax"], q["omEnd"]))

        print("\n-- Q4b 封顶（rod.om=1e6，grav=0，60 帧）--")
        pg.evaluate(SPIN, {"grav0": True, "om": 1e6, "frames": 60})
        pg.wait_for_timeout(1300)
        q = pg.evaluate(READ)
        print("   omAbsMax=%.4f  thAbsMax=%.4f" % (q["omAbsMax"], q["thAbsMax"]))

        print("\n-- Q2b 平动（rod.vx=200 px/s，grav=0，180 帧）--")
        pg.evaluate(SPIN, {"grav0": True, "vx": 200, "frames": 180})
        pg.wait_for_timeout(3300)
        q = pg.evaluate(READ)
        print("   dx=%+.2f  vxEnd=%s" % (q["dx"], q["vxEnd"]))

        print("\nPAGEERRORS: %s" % (s.pageerrors[:3] or "无"))


if __name__ == "__main__":
    main()
