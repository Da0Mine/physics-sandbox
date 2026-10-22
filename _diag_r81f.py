# -*- coding: utf-8 -*-
"""R81-F 诊断：接触法线是否在**相邻分面间逐子步跳变**？（**只打印数据，不改产品**）

动机：
  tub 边界 = `fromVertices` 出来的 **47 部件复合体**，41 段折线近似 180° 弧 ⇒ 相邻分面法线差
  Δθ = 4.39°。若每个子步 pair 的 contact 几何在相邻分面之间来回改写（Pairs.update 用「最后一个
  写进去的 part 碰撞」覆盖 pair.collision），则求解器每子步看到跳变 4.39° 的法线；e=0 把
  v·sinΔθ 杀掉 ⇒ 每子步损耗 ≈ ½v²sin²Δθ。
  粗算：sin²(4.39°/2)=1.47e-3 ⇒ 每子步 0.147% 动能；半摆 ~100 子步 ⇒ ~14.7%/半摆
  ⇒ 与实测 ~11%/周期 同量级。

判据：把球参与的 contact 法线**按子步分组**，看
  · 相邻子步之间的 |Δangle| 均值/最大（跳变则 ≈4.4°，平滑则该 ≈0.0x°）；
  · 正负号翻转次数（来回横跳的证据）；
  · 半摆内累计 Σsin²(Δangle/2) ⇒ 折算成动能损耗份额，与实测振幅衰减对照。

用法： D:/python3.12.1/python.exe _diag_r81f.py [index.html]
"""
import math
import sys

from _harness import Suite

SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  window.__g=null;window.__arm=null;

  var w=cfg.w,h=cfg.h,cx=cfg.cx,cy=cfg.cy;
  var o=shapeOutline('tub',cx-w/2,cy-h/2,cx+w/2,cy+h/2);
  if(!o)return {err:'no-outline'};
  var host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
  if(!host)return {err:'no-host'};
  host.fixed=true;Matter.Body.setStatic(host.mb,true);
  var ar=o.arcs[0],want=ar.cx-cfg.offX,bd=1e9,P=null;
  for(var k=ar.i0;k<=ar.i1;k++){var d=Math.abs(o.pts[k][0]-want);if(d<bd){bd=d;P=o.pts[k];}}
  if(!P)return {err:'no-launch'};
  var C={x:ar.cx,y:ar.cy},den=Math.hypot(P[0]-C.x,P[1]-C.y);
  var ux=(P[0]-C.x)/den,uy=(P[1]-C.y)/den,rad=cfg.rad;
  var bx=P[0]-ux*rad,by=P[1]-uy*rad-cfg.drop,p=[],kk,aa;
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([bx+rad*Math.cos(aa),by+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  refreshAllPairs();

  // 记录：按子步分组的球接触法线（每个子步取 depth 最大的那一条）
  window.__arm={rows:[],n:0};
  var orig=Matter.Collision.collides;window.__armOrig=orig;
  Matter.Collision.collides=function(a,b,pairs){
    var c=orig(a,b,pairs);
    try{
      var A=window.__g&&window.__g.ball&&window.__g.ball.mb;
      if(c&&c.collided&&A&&(c.bodyA===A||c.bodyB===A)&&c.normal){
        var st=window.__arm;st.n++;
        st.rows.push([MW.engine.timing.timestamp,
                      Math.atan2(c.normal.y,c.normal.x),
                      c.depth,c._circleX?1:0,(c.bodyB&&c.bodyB.id)||-1,
                      A.position.x,A.position.y]);
      }
    }catch(e){window.__arm.err=(window.__arm.err||0)+1;}
    return c;
  };
  window.__g={ball:ball,host:host};
  return {mode:PHYS_MODE,nfac:ar.i1-ar.i0,dth:180/(ar.i1-ar.i0),
          hostParts:host.mb.parts.length,ball0:[Math.round(bx),Math.round(by)],
          mbRest:ball.mb.restitution,mbMu:ball.mb.friction,groundY:groundY};
}"""

READ = r"""()=>{if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  return {rows:window.__arm.rows.slice(0,40000),n:window.__arm.n,
          wx:0,by:window.__g.ball.mb.position.y};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html) as s:
        pg = s.page
        sec("A  接触法线的逐子步跳变（high 模式，μ=0/e=0/air=0）")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        pg.evaluate("(m)=>{PHYS_MODE=m;}", "high")
        cfg = {"w": 640, "h": 380, "cx": 700, "cy": 430, "rad": 20, "drop": 40, "offX": 150}
        st = pg.evaluate(SETUP, cfg)
        if "err" in st:
            print("  [skip] %s" % st)
            return
        print("  弧 %d 段（Δθ=%.2f°=%.5f rad）| 边界部件 %d | 体e=%s 体μ=%s"
              % (st["nfac"], st["dth"], math.radians(st["dth"]), st["hostParts"],
                 st["mbRest"], st["mbMu"]))
        pg.wait_for_timeout(9000)
        r = pg.evaluate(READ)
        rows = r["rows"]
        print("  接触记录 %d 条（collides 命中 %d）" % (len(rows), r["n"]))
        if not rows:
            print("  ★无记录")
            return
        # 按子步时间戳分组，每组取 depth 最大者（求解器实际用的那条）
        groups = {}
        for ts, ang, dep, cx_, pid, x, y in rows:
            g = groups.get(ts)
            if g is None or dep > g[0]:
                groups[ts] = (dep, ang, pid, x, y)
        keys = sorted(groups)
        print("  子步数 %d（%.1fs）" % (len(keys), (keys[-1] - keys[0]) / 1000.0))
        seq = [groups[k] for k in keys]
        # 相邻子步法线角差（解包到 ±π）
        d = []
        for i in range(1, len(seq)):
            diff = seq[i][1] - seq[i - 1][1]
            while diff > math.pi:
                diff -= 2 * math.pi
            while diff < -math.pi:
                diff += 2 * math.pi
            d.append((keys[i], diff, seq[i][2], seq[i - 1][2]))
        nz = [x for x in d if abs(x[1]) > 1e-9]
        flips = sum(1 for i in range(1, len(nz)) if nz[i][1] * nz[i - 1][1] < 0)
        tot = sum(abs(x[1]) for x in d)
        dth = math.radians(st["dth"])
        big = [x for x in d if abs(x[1]) > dth]
        print("  相邻子步 |Δangle|：均值 %.5f rad（%.3f°）  最大 %.5f rad（%.3f°）"
              % (sum(abs(x[1]) for x in d) / len(d), math.degrees(sum(abs(x[1]) for x in d) / len(d)),
                 max(abs(x[1]) for x in d), math.degrees(max(abs(x[1]) for x in d))))
        print("  Δθ(分面)=%.5f rad（%.3f°）| 非零跳变 %d/%d 条 | 超过 Δθ 的 %d 条"
              % (dth, st["dth"], len(nz), len(d), len(big)))
        print("  符号翻转 %d 次 / %d 条非零（横跳证据）" % (flips, len(nz)))
        # 参与接触的部件 id 分布（相邻分面应给相邻 id）
        ids = sorted(set(x[2] for x in seq))
        print("  参与接触的部件 id 共 %d 个（%s ...）" % (len(ids), ids[:6]))
        # 半摆内累计损耗估算：Σ sin²(Δ/2)
        loss = sum(math.sin(x[1] / 2) ** 2 for x in d)
        print("  Σsin²(Δangle/2) = %.4f  ⇒ 折算动能损耗 %.2f%%（9s 内）"
              % (loss, 100 * loss))
        # 与同夹具实测（每周期振幅 ×0.889 ⇒ 每周期动能 ≈ −22%%、9s≈9周期）对照
        print("  对照：同夹具实测振幅每周期 ×0.889（9s≈9 周期 ⇒ 动能 −%.0f%%）"
              % (100 * (1 - 0.889 ** 9)))
        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
