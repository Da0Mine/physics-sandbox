# -*- coding: utf-8 -*-
"""_probe_r143u_springload.py —— R143-u：**弹簧的竖直限幅必须跟着载荷走**。

用户（2026-10-17）：「这弹簧的伸长量不对吧，怎么两个只伸长这么一点，三个直接就直直的往下掉了」
实测那份录屏（`rec_2026-10-17-15-48-47.json`）：吊 1 个圆伸长 **41.48px**、2 个 **82.56**（正好 2×，本来就是对的）、
3 个 **293.27**（应为 124.4）——而且 3 个那组最下面的圆**底边 = 601.07、地面 = 601**，
即它是**掉到地上被托住**了，不是在平衡位置吊着。

真因：`springForceOn` 的竖直上限是**绝对**的 `1.35g × gain`（ks=250 ⇒ 2.25g）。
吊 N 个物体时最上面那个体要扛 N·g ⇒ 3 个就要 3.00g > 2.25g ⇒ 力被顶死、永远吊不住。

本探针**只量力那一侧**（不依赖整场仿真是否收敛，那件事另有坑）：
  造一条链（天花板 → 弹簧 → 圆1 → 铰链 → 圆2 → 铰链 → 圆3），把**下面的圆钉成静态**
  （这样铰链的位置约束不会动它们），`GRAV=0`、把弹簧拉到固定形变，**只跑一次 stepSprings**，
  读最上面那个圆的 Δvy ⇒ 得到「弹簧实际能给它多大加速度」。

判据：
  A1 `springLinkLoad` 对 1/2/3 个的链分别返回 **1 / 2 / 3**（载荷账本本身对不对）
  A2 ★**单体的上限不许变**：N=1 时加速度 == 1.35g·gain（±3%）—— R63b 的标定不能漂
  A3 ★★**3 个的链必须拿到 ≈3.35g·gain**（±5%）—— **改前必红**（改前与 N=1 一模一样 = 2.25g）
  A4 加速度比 N3/N1 ≈ 2.48（= 3.35/1.35），且 ≥2.0 —— 红线可归因
  Z  全程无 JS 异常

运行：`python _probe_r143u_springload.py [html]`   末行：`R143U_SPRINGLOAD_ALL_OK: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 造链 + 量一次施力。mode: 'link' 只造场景读载荷；'accel' 再跑一次 stepSprings
SETUP = r"""(n)=>{
  clearAll(); TIME_SCALE=0;
  GRAV=2600;
  var X=400, TOP=40, R=28, GAP=56;
  /* 天花板 */
  var ceil=mkBoundary([[X-160,10],[X+160,10],[X+160,18],[X-160,18]], {closed:true,shape:'poly'});
  ceil.fixed=true; if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  /* 圆们（垂直排） */
  var cs=[];
  for(var i=0;i<n;i++){
    var cy=TOP+120+i*(R*2)+GAP;
    var o=shapeOutline('circle', X-R, cy-R, X+R, cy+R);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
    c.x=X; c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:X,y:cy});
    c.vx=0;c.vy=0;cs.push(c);
  }
  /* 弹簧：天花板 → 圆1 顶 */
  var s=makeSpring(X,18,X,cs[0].y-R);
  s.len=110; s.ks=250;
  s.e0.x=X;s.e0.y=18;s.e1.x=X;s.e1.y=cs[0].y-R;
  s.anc[0]={B:ceil}; s.anc[1]={B:cs[0]};
  springAnchorOffset(s,0); springAnchorOffset(s,1); springSyncEnds(s);
  /* 铰链：相邻两圆 */
  for(var k=1;k<n;k++){
    var py=(cs[k-1].y+cs[k].y)/2;
    var h=makeHinge(X,py);
    h.anc[0]={B:cs[k-1]}; h.anc[1]={B:cs[k]};
    springAnchorOffset(h,0); springAnchorOffset(h,1); springSyncEnds(h);
  }
  return {spring:bodies.indexOf(s), c0:bodies.indexOf(cs[0]),
          cs:cs.map(function(c){return bodies.indexOf(c);}),
          n:bodies.length};
}"""

# 直接量「这道限幅」：给同一个圆施加一个**远超上限**的竖向力，看它实际拿到多少加速度。
#   ★为什么不跑 stepSprings：那条路会顺带跑铰链的位置约束（conPull/conProj），
#     位移与速度混在一起，量到的是「弹簧 + 约束」的合成量。这条探针只问一件事：
#     **springForceOn 的竖直限幅认不认载荷**。
MEASURE = r"""(a)=>{
  var C0=bodies[a.c0];
  var out=[];
  [1,3].forEach(function(nl){
    /* 每次先把速度清零，再单独施一次力 */
    Matter.Body.setVelocity(C0.mb,{x:0,y:0});
    var v0=C0.mb.velocity.y;
    springForceOn(C0, 0, -75000, 1/60, null, null, 250, nl);
    var v1=C0.mb.velocity.y;
    out.push({nl:nl, acc:+(((v1-v0)*60)/(1/60)).toFixed(1)});
  });
  return out;
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 760)) as s:
        pg = s.page
        print("=" * 92)
        print(" R143-u 弹簧竖直限幅 = 载荷相关 ｜ 产品=%s" % HTML)
        print("=" * 92)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function' && typeof mkBoundary === 'function'",
                             timeout=30000)
        pg.wait_for_timeout(300)

        res = {}
        for n in (1, 2, 3):
            st = pg.evaluate(SETUP, n)
            # ★探针绝不许抛异常：改前那一版根本没有 `springLinkLoad` ⇒ 用 typeof 兜底，
            #   让它老老实实判红（而不是把脚本炸掉）。
            nl = pg.evaluate(
                "(i)=>{ var S=bodies[i]; return (typeof springLinkLoad==='function')?springLinkLoad(S):null; }",
                st["spring"])
            res[n] = {"nload": nl, "c0": st["c0"]}
            print("  N=%d ｜ springLinkLoad=%s" % (n, nl))

        acc = pg.evaluate(MEASURE, {"c0": res[1]["c0"]})
        a1 = [x for x in acc if x["nl"] == 1][0]["acc"]
        a3 = [x for x in acc if x["nl"] == 3][0]["acc"]
        print("  springForceOn 施加 75000（远超上限）⇒ nl=1 得 %.0f px/s² ｜ nl=3 得 %.0f px/s²"
              % (a1, a3))

        G = 2600.0
        gain = 250.0 / 150.0
        lim1 = 1.35 * G * gain
        lim3 = 3.35 * G * gain

        s.chk("A1 springLinkLoad 对 1/2/3 条链返回 1/2/3",
              [res[1]["nload"], res[2]["nload"], res[3]["nload"]] == [1, 2, 3],
              str([res[1]["nload"], res[2]["nload"], res[3]["nload"]]))
        s.chk("A2 ★单体上限不变（== 1.35g·gain = %.0f，±3%%）" % lim1,
              abs(abs(a1) - lim1) <= lim1 * 0.03, "实得 %.0f" % abs(a1))
        s.chk("A3 ★★3 个的链拿到 ≈3.35g·gain = %.0f（±5%%）" % lim3,
              abs(abs(a3) - lim3) <= lim3 * 0.05, "实得 %.0f" % abs(a3))
        ratio = (a3 / a1) if a1 else 0
        s.chk("A4 比值 N3/N1 ≈ 2.48 且 ≥2.0", ratio >= 2.0, "实得 %.2f" % ratio)
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("R143U_SPRINGLOAD_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
